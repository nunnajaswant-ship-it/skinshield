#!/usr/bin/env python3
"""SkinShield POC v1 - live dashboard for the Jetson Nano bench proof of concept.

Sensors:
  MAX30100 (I2C bus 1, 0x57)  -> HR + SpO2  (raw red/IR PPG, algorithm on the Jetson)
  DHT11    (pin 7 = BCM 4)    -> room temperature + room humidity
  DS18B20  (1-Wire backend)   -> skin temperature (lesion / perilesional / contralateral capture)
  body temperature            -> manual entry on the page

Run on the Jetson Nano (from this folder):
    sudo python3 poc_app.py              # real hardware, dashboard on http://127.0.0.1:8080
    python3 poc_app.py --demo            # simulated sensors (try the UI anywhere)
    python3 poc_app.py --port 8080 --no-ds   # skip the DS18B20

The page auto-refreshes from /api/data every 0.4 s. Open http://127.0.0.1:8080 in
Chromium on the college PC monitor (start_poc.sh does it in kiosk mode).
"""
import argparse
import glob
import json
import os
import sys
import threading
import time
import socketserver
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SITES = ('lesion', 'perilesional', 'contralateral')


def _i2c_buses():
    out = []
    for dev in glob.glob('/dev/i2c-*'):
        try:
            out.append(int(dev.rsplit('-', 1)[1]))
        except Exception:       # noqa: BLE001
            pass
    return sorted(out)


class Hub(object):
    """Shared state between the sensor threads and the web server."""

    def __init__(self, demo=False, bus=None, dht_pin=4, ds_port='/dev/ttyTHS1', use_ds=True):
        self.lock = threading.Lock()
        self.demo = demo
        self.bus = bus
        self.state = {
            'ts': time.time(),
            'demo': demo,
            'max30100': {'ok': False, 'error': 'starting', 'finger': False, 'hr': None, 'spo2': None,
                         'quality': 0.0, 'ir': None, 'red': None, 'bus': None, 'chip': None},
            'dht11': {'ok': False, 'error': 'starting', 'temp_c': None, 'rh': None, 'ts': None},
            'ds18b20': {'ok': False, 'error': 'starting' if use_ds else 'disabled', 'temp_c': None,
                        'ts': None, 'backend': None},
            'wave': [],
            'body': {'value': None, 'ts': None},
            'sites': {s: {'value': None, 'ts': None} for s in SITES},
        }
        threading.Thread(target=self._loop_max30100, daemon=True).start()
        threading.Thread(target=self._loop_dht11, args=(dht_pin,), daemon=True).start()
        if use_ds:
            threading.Thread(target=self._loop_ds18b20, args=(ds_port,), daemon=True).start()

    def _open_max30100(self):
        """Find the MAX30100 on any i2c bus.

        i2cdetect decides which bus really has a 0x57 ACK (the python smbus on this
        Jetson returns junk instead of raising on a NACK); without i2cdetect fall back
        to two equal valid PART_ID reads.
        """
        from skinlib.max30100 import MAX30100
        from skinlib.max30102 import MAX30102
        all_buses = _i2c_buses()
        if self.bus is not None:
            buses = [self.bus]
        else:
            buses = [1] + [b for b in all_buses if b != 1]
        try:
            from selftest import i2cdetect_addrs
        except Exception:       # noqa: BLE001
            i2cdetect_addrs = None
        if i2cdetect_addrs is not None and self.bus is None:
            ack_buses = []
            scan_ok = False
            for b in buses:
                addrs, status = i2cdetect_addrs(b, timeout=2.0)
                if status == 'missing':
                    break
                if status == 'timeout':
                    if b == 1:
                        raise RuntimeError('i2cdetect timed out on /dev/i2c-1: SDA/SCL shorted or held low '
                                           '(SDA and SCL must be two separate columns; not tied to GND/rails)')
                    continue
                if status != 'ok':
                    continue
                scan_ok = True
                if 0x57 in addrs:
                    ack_buses.append(b)
                    break
            if scan_ok:
                buses = ack_buses
                if not buses:
                    raise RuntimeError('no device ACKs at 0x57 on any i2c bus '
                                       '(i2cdetect) - check SDA/SCL and the module pin labels')
        last = None
        for b in buses:
            try:
                probe = MAX30100(bus=b)
                p1 = probe.part_id() & 0xFF
                p2 = probe.part_id() & 0xFF
                if p1 == p2 and p1 == 0x11:
                    return probe, b, 'MAX30100'
                if p1 == p2 and p1 == 0x15:
                    return MAX30102(bus=b), b, 'MAX30102'
            except Exception as e:      # noqa: BLE001
                last = e
        raise RuntimeError('no MAX30100/2 answered at 0x57 on any i2c bus (%s)' % last)

    def _set(self, key, **kw):
        with self.lock:
            self.state[key].update(kw)
            self.state['ts'] = time.time()

    def _set_error(self, key, err):
        with self.lock:
            d = self.state[key]
            d['ok'] = False
            d['error'] = str(err)
            self.state['ts'] = time.time()

    # ------------------------------------------------------------------
    def _loop_max30100(self):
        from skinlib.hr_spo2 import PpgEstimator
        fs = 50.0
        while True:
            try:
                if self.demo:
                    from skinlib.sim import SimMAX30100 as _Dev
                    dev = _Dev()
                    bus = None
                    chip = 'simulated'
                else:
                    dev, bus, chip = self._open_max30100()
                dev.configure(sample_rate=50)
            except Exception as e:      # noqa: BLE001
                self._set_error('max30100', e)
                self._set('max30100', bus=None, chip=None, finger=False, hr=None, spo2=None, quality=0.0)
                time.sleep(3.0)         # keep retrying: wiring can be fixed while the app runs
                continue
            self._set('max30100', ok=True, error=None, bus=bus, chip=chip)
            est = PpgEstimator(fs=fs)
            while True:
                try:
                    smp = dev.read_fifo()
                    now = time.time()
                    n = len(smp)
                    last = None
                    for k, (ir, red) in enumerate(smp):
                        ts = now - (n - 1 - k) / fs
                        est.add(ts, ir, red)
                        last = (ir, red)
                    if last is not None or (int(now * 4) != int((now - 0.04) * 4)):
                        res = est._result()
                        with self.lock:
                            m = self.state['max30100']
                            m['ok'] = True
                            m['error'] = None
                            m['finger'] = res['finger']
                            m['hr'] = res['hr']
                            m['spo2'] = res['spo2']
                            m['quality'] = res['quality']
                            if last is not None:
                                m['ir'], m['red'] = last
                            self.state['wave'] = est.wave(120)
                            self.state['ts'] = now
                    time.sleep(0.02)
                except Exception as e:      # noqa: BLE001
                    self._set_error('max30100', e)
                    time.sleep(1.0)
                    break               # re-open the sensor
            time.sleep(0.5)

    def _loop_dht11(self, pin):
        while True:
            try:
                if self.demo:
                    from skinlib.sim import SimDHT11 as _Dev
                    dev = _Dev()
                else:
                    from skinlib.dht11 import DHT11 as _Dev
                    dev = _Dev(pin=pin)
            except Exception as e:      # noqa: BLE001
                self._set_error('dht11', e)
                time.sleep(3.0)
                continue
            while True:
                try:
                    tc, rh = dev.read()
                    with self.lock:
                        self.state['dht11'] = {'ok': True, 'error': None, 'temp_c': tc, 'rh': rh, 'ts': time.time()}
                        self.state['ts'] = time.time()
                    time.sleep(2.0)
                except Exception as e:      # noqa: BLE001
                    self._set_error('dht11', e)
                    time.sleep(2.0)
                    break

    def _loop_ds18b20(self, port):
        while True:
            try:
                if self.demo:
                    from skinlib.sim import SimDS18B20 as _Dev
                    dev = _Dev()
                    name = 'simulated'
                else:
                    from skinlib.ds18b20 import open_backend
                    dev = open_backend(port=port)
                    name = dev.name
            except Exception as e:      # noqa: BLE001
                self._set_error('ds18b20', e)
                time.sleep(5.0)
                continue
            while True:
                try:
                    tc = dev.read()
                    with self.lock:
                        d = self.state['ds18b20']
                        d.update({'ok': True, 'error': None, 'temp_c': round(float(tc), 2),
                                  'ts': time.time(), 'backend': name})
                        self.state['ts'] = time.time()
                    time.sleep(1.5)
                except Exception as e:      # noqa: BLE001
                    self._set_error('ds18b20', e)
                    time.sleep(2.0)
                    break


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SkinShield POC v1 - live readings</title>
<style>
 :root{--bg:#070d16;--panel:rgba(13,23,38,.92);--line:rgba(140,170,205,.22);--text:#e8eef7;--muted:#93a4ba;--accent:#ffb020;--ok:#46d39a;--bad:#ff6b5e;}
 *{box-sizing:border-box}
 html,body{margin:0;min-height:100%;background:var(--bg);color:var(--text);font-family:"Segoe UI",system-ui,Arial,sans-serif}
 body{padding:18px 24px;display:flex;flex-direction:column;gap:14px}
 header{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap}
 .brand{font-size:12px;letter-spacing:.16em;color:var(--accent);font-weight:700;text-transform:uppercase}
 h1{margin:2px 0 0;font-size:26px;font-weight:650}
 #clock{color:var(--muted);font-family:Consolas,monospace;font-size:14px}
 .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
 .card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:14px 16px;min-height:150px;display:flex;flex-direction:column;gap:6px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
 .card .k{color:var(--muted);font-size:12.5px;letter-spacing:.04em;text-transform:uppercase}
 .card .v{font-size:44px;font-weight:650;line-height:1.05}
 .card .u{font-size:16px;color:var(--muted);font-weight:400;margin-left:4px}
 .card .s{color:var(--muted);font-size:12px}
 .card.big{grid-column:span 2}
 .row{display:flex;gap:8px;flex-wrap:wrap;margin-top:auto}
 button{appearance:none;border:1px solid var(--line);background:rgba(20,34,54,.9);color:var(--text);padding:8px 12px;border-radius:10px;font-size:13px;cursor:pointer}
 button:hover{border-color:rgba(255,176,32,.6)}
 button.site.active{border-color:var(--accent);background:rgba(255,176,32,.15)}
 input[type=number]{background:rgba(20,34,54,.9);border:1px solid var(--line);color:var(--text);border-radius:10px;padding:8px 10px;font-size:16px;width:110px}
 canvas{width:100%;height:90px;display:block}
 .sites{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
 .foot{color:var(--muted);font-size:12.5px;line-height:1.5}
 .pill{display:inline-block;padding:2px 9px;border-radius:999px;border:1px solid var(--line);font-size:12px;margin-right:6px}
 .pill.on{border-color:rgba(70,211,154,.6);color:var(--ok)}
 .pill.off{border-color:rgba(255,107,94,.6);color:var(--bad)}
</style></head><body>
<header>
 <div><div class="brand">SkinShield · Proof of Concept v1</div><h1>Live readings — bench POC on the Jetson Nano</h1></div>
 <div id="clock">--</div>
</header>

<div class="grid">
  <div class="card"><div class="k">Room temperature · DHT11</div><div class="v" id="roomT">--<span class="u">°C</span></div><div class="s" id="roomTs">waiting…</div></div>
  <div class="card"><div class="k">Room humidity · DHT11</div><div class="v" id="roomRH">--<span class="u">%RH</span></div><div class="s" id="roomRHs">waiting…</div></div>
  <div class="card"><div class="k">Heart rate · MAX30100</div><div class="v" id="hr">--<span class="u">bpm</span></div><div class="s" id="hrs">put a fingertip on the MAX30100 window</div></div>
  <div class="card"><div class="k">SpO₂ · MAX30100</div><div class="v" id="spo2">--<span class="u">%</span></div><div class="s" id="spo2s">finger not detected</div></div>
</div>

<div class="grid">
  <div class="card big"><div class="k">PPG waveform (IR AC, 2 s)</div><canvas id="wave" width="760" height="90"></canvas><div class="s" id="waves">waiting for samples…</div></div>
  <div class="card"><div class="k">Skin temperature · DS18B20</div><div class="v" id="skinT">--<span class="u">°C</span></div><div class="s" id="skinTs">waiting…</div></div>
  <div class="card"><div class="k">Body temperature · manual</div><div class="row" style="align-items:center"><input id="bodyIn" type="number" step="0.1" min="30" max="45" placeholder="36.8"><button onclick="sendBody()">Enter</button></div><div class="s" id="bodyS">enter your own thermometer reading</div></div>
</div>

<div class="sites">
  <div class="card"><div class="k">Skin T — lesion</div><div class="v" id="site_lesion">--<span class="u">°C</span></div><div class="row"><button class="site" onclick="capSite('lesion', this)">Capture current skin T</button></div></div>
  <div class="card"><div class="k">Skin T — perilesional</div><div class="v" id="site_perilesional">--<span class="u">°C</span></div><div class="row"><button class="site" onclick="capSite('perilesional', this)">Capture current skin T</button></div></div>
  <div class="card"><div class="k">Skin T — contralateral</div><div class="v" id="site_contralateral">--<span class="u">°C</span></div><div class="row"><button class="site" onclick="capSite('contralateral', this)">Capture current skin T</button></div></div>
</div>

<div class="foot" id="foot">—</div>

<script>
var $ = function(id){ return document.getElementById(id); };
function fmt(v, d){ return (v === null || v === undefined) ? '--' : Number(v).toFixed(d); }
function ago(ts){ if (!ts) return '…'; var s = Math.max(0, Date.now()/1000 - ts); return s < 3 ? 'now' : Math.round(s) + ' s ago'; }
function pills(d){
  var m = d.max30100, h = d.dht11, s = d.ds18b20;
  function p(name, ok){ return '<span class="pill ' + (ok ? 'on' : 'off') + '">' + name + (ok ? ' ✓' : ' ✗') + '</span>'; }
  var html = p(m.chip || 'MAX30100', m.ok) + p('DHT11', h.ok) + p('DS18B20', s.ok);
  if (d.demo) html += '<span class="pill on">DEMO MODE — simulated sensors</span>';
  if (m.error && !m.ok) html += ' · <b>' + (m.chip || 'MAX30100/2') + ':</b> ' + m.error;
  if (h.error && !h.ok) html += ' · <b>DHT11:</b> ' + h.error;
  if (s.error && !s.ok) html += ' · <b>DS18B20:</b> ' + s.error + ' — see README (DS18B20 section)';
  return html;
}
function drawWave(w){
  var c = $('wave'), g = c.getContext('2d');
  g.clearRect(0, 0, c.width, c.height);
  g.strokeStyle = '#1d3550'; g.lineWidth = 1; g.beginPath(); g.moveTo(0, c.height/2); g.lineTo(c.width, c.height/2); g.stroke();
  if (w.length < 2) return;
  g.strokeStyle = '#4ea8ff'; g.lineWidth = 2.2; g.beginPath();
  for (var i = 0; i < w.length; i++){
    var x = i / (w.length - 1) * (c.width - 4) + 2;
    var y = c.height/2 - w[i] * (c.height/2 - 6);
    if (i === 0) g.moveTo(x, y); else g.lineTo(x, y);
  }
  g.stroke();
}
function refresh(){
  fetch('/api/data', {cache:'no-store'}).then(function(r){ return r.json(); }).then(function(d){
    $('clock').textContent = new Date().toLocaleTimeString() + (d.demo ? '  ·  DEMO MODE' : '');
    var dht = d.dht11;
    $('roomT').innerHTML = fmt(dht.temp_c, 1) + '<span class="u">°C</span>';
    $('roomRH').innerHTML = fmt(dht.rh, 0) + '<span class="u">%RH</span>';
    $('roomTs').textContent = dht.ok ? ('updated ' + ago(dht.ts)) : (dht.error || '…');
    $('roomRHs').textContent = dht.ok ? 'DHT11 · pin 7 (GPIO9)' : '';
    var m = d.max30100;
    $('hr').innerHTML = (m.ok && m.hr !== null) ? (m.hr + '<span class="u">bpm</span>') : '--<span class="u">bpm</span>';
    $('spo2').innerHTML = (m.ok && m.spo2 !== null) ? (m.spo2 + '<span class="u">%</span>') : '--<span class="u">%</span>';
    $('hrs').textContent = !m.ok ? (m.error || 'sensor error') : (m.finger ? ('finger detected · quality ' + Math.round(100*m.quality) + '%') : 'put a fingertip on the MAX30100 window');
    $('spo2s').textContent = !m.ok ? '' : (m.spo2 !== null ? 'SpO₂ (ratio-of-ratios, prototype)' : (m.finger ? 'stabilising…' : 'finger not detected'));
    var ds = d.ds18b20;
    $('skinT').innerHTML = (ds.ok && ds.temp_c !== null) ? (fmt(ds.temp_c, 1) + '<span class="u">°C</span>') : '--<span class="u">°C</span>';
    $('skinTs').textContent = ds.ok ? (ds.backend || 'DS18B20') : (ds.error || '…');
    ['lesion','perilesional','contralateral'].forEach(function(s){
      var v = d.sites[s];
      $('site_' + s).innerHTML = (v.value !== null) ? (fmt(v.value, 1) + '<span class="u">°C</span>') : '--<span class="u">°C</span>';
    });
    if (d.body.value !== null) $('bodyS').textContent = 'entered: ' + Number(d.body.value).toFixed(1) + ' °C';
    drawWave(d.wave || []);
    $('waves').textContent = m.ok ? ('IR ' + (m.ir === null ? '--' : m.ir) + ' · RED ' + (m.red === null ? '--' : m.red) + ' · ' + (m.finger ? 'finger ON' : 'no finger')) : 'no samples';
    $('foot').innerHTML = pills(d);
  }).catch(function(){ $('foot').textContent = 'connection lost - is poc_app.py running?'; });
}
function sendBody(){
  var v = parseFloat($('bodyIn').value);
  if (isNaN(v)) { $('bodyS').textContent = 'enter a number (e.g. 36.8)'; return; }
  fetch('/api/body', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({value: v})})
    .then(function(r){ return r.text().then(function(t){ $('bodyS').textContent = r.ok ? ('entered: ' + v.toFixed(1) + ' °C') : ('rejected: ' + t); }); });
}
function capSite(site, btn){
  fetch('/api/site', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({site: site})})
    .then(function(r){ if (r.ok) btn.classList.add('active'); else r.text().then(function(t){ btn.title = t; }); });
}
setInterval(refresh, 400);
refresh();
</script>
</body></html>
"""


class Handler(BaseHTTPRequestHandler):
    hub = None

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, ctype, body):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/' or self.path.startswith('/index'):
            self._send(200, 'text/html; charset=utf-8', PAGE)
        elif self.path.startswith('/api/data'):
            with self.hub.lock:
                data = json.dumps(self.hub.state)
            self._send(200, 'application/json', data)
        else:
            self._send(404, 'text/plain', 'not found')

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        try:
            body = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
        except Exception:       # noqa: BLE001
            body = {}
        if self.path == '/api/body':
            try:
                v = float(body.get('value'))
            except Exception:   # noqa: BLE001
                return self._send(400, 'text/plain', 'bad value')
            if not (30.0 <= v <= 45.0):
                return self._send(400, 'text/plain', 'body temperature must be 30..45 C')
            with self.hub.lock:
                self.hub.state['body'] = {'value': round(v, 1), 'ts': time.time()}
            self._send(200, 'application/json', '{"ok":true}')
        elif self.path == '/api/site':
            s = body.get('site')
            if s not in SITES:
                return self._send(400, 'text/plain', 'bad site')
            with self.hub.lock:
                t = self.hub.state['ds18b20'].get('temp_c')
                if t is None:
                    return self._send(409, 'text/plain', 'no skin temperature reading yet')
                self.hub.state['sites'][s] = {'value': t, 'ts': time.time()}
            self._send(200, 'application/json', '{"ok":true}')
        else:
            self._send(404, 'text/plain', 'not found')


class Server(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser(description='SkinShield POC v1 live dashboard')
    ap.add_argument('--demo', action='store_true', help='simulated sensors (no hardware / no Jetson.GPIO needed)')
    ap.add_argument('--port', type=int, default=8080, help='HTTP port (default 8080)')
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--no-ds', action='store_true', help='do not start the DS18B20 backend')
    ap.add_argument('--ds-port', default='/dev/ttyTHS1', help='UART port for pydigitemp backend')
    ap.add_argument('--i2c-bus', type=int, default=None, help='force the MAX30100 i2c bus number (default: auto-scan)')
    ap.add_argument('--dht-pin', type=int, default=4, help='BCM number of the DHT11 DATA pin (default 4 = pin 7)')
    args = ap.parse_args()

    hub = Hub(demo=args.demo, bus=args.i2c_bus, dht_pin=args.dht_pin, use_ds=not args.no_ds, ds_port=args.ds_port)
    Handler.hub = hub
    srv = Server((args.host, args.port), Handler)
    print('SkinShield POC v1 dashboard:  http://%s:%d/   (%s)' % (
        args.host, args.port, 'DEMO MODE - simulated sensors' if args.demo else 'hardware mode'))
    print('Press Ctrl+C to stop.')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('\nstopped')


if __name__ == '__main__':
    main()
