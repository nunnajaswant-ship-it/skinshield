#!/usr/bin/env python3
"""SkinShield POC v1 - sensor selftest for the Jetson Nano bring-up.

Run on the Jetson Nano (from this folder):
    sudo python3 selftest.py

Checks, one line each:
  [1/3] MAX30100 on I2C bus 1 (pin 3 SDA, pin 5 SCL, address 0x57)
  [2/3] DHT11 on Jetson pin 7 = GPIO9 = BCM 4
  [3/3] DS18B20 skin temperature (w1 sysfs or pydigitemp UART backend)
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _i2cdetect_has(bus, addr):
    """True/False if i2cdetect runs, None if i2cdetect is not installed.

    i2cdetect is authoritative: the python smbus driver on this Jetson returns junk
    values instead of raising an error when nothing ACKs at an address.
    """
    import subprocess
    try:
        out = subprocess.check_output(['i2cdetect', '-y', '-r', str(bus)], stderr=subprocess.STDOUT)
    except Exception:       # noqa: BLE001
        return None
    found = set()
    for line in out.decode('utf-8', 'replace').splitlines():
        if ':' not in line:
            continue
        row = line.split(':', 1)[0].strip()
        if not row or any(c not in '0123456789abcdefABCDEF' for c in row):
            continue
        base = int(row, 16)
        for i, c in enumerate(line.split(':', 1)[1].split()):
            cl = c.lower()
            if len(cl) == 2 and all(ch in '0123456789abcdef' for ch in cl):
                found.add(base + i)
            elif cl == 'uu':
                found.add(base + i)
    return addr in found


def test_max30100():
    print('\n[1/3] MAX30100 on I2C bus 1 (pin 3 SDA, pin 5 SCL, address 0x57)')
    try:
        from skinlib.max30100 import MAX30100
        present = _i2cdetect_has(1, 0x57)
        if present is None:
            print('      (i2cdetect not found - install with: sudo apt install -y i2c-tools)')
        elif present is False:
            raise RuntimeError('i2cdetect -y -r 1 shows NO device at 0x57 - the chip does not ACK '
                               '(SDA/SCL swapped or not seated? VIN/GND? R_SDA/R_SCL pull-ups?)')
        s = MAX30100(bus=1)
        pid = s.part_id() & 0xFF
        rev = s.revision() & 0xFF
        print('      PART_ID = 0x%02X   REV_ID = 0x%02X' % (pid, rev))
        if pid == 0x15:
            raise RuntimeError('PART_ID 0x15 means the module has a MAX30102 chip, not a MAX30100 - driver register map differs')
        if pid != 0x11:
            raise RuntimeError('unexpected PART_ID 0x%02X (MAX30100 should answer 0x11)' % pid)
        s.configure(sample_rate=50)
        time.sleep(0.2)
        t0 = time.time()
        n = 0
        last = None
        while time.time() - t0 < 2.0:
            smp = s.read_fifo()
            if smp:
                n += len(smp)
                last = smp[-1]
            time.sleep(0.04)
        print('      FIFO: %d samples in 2 s (%.0f sps)' % (n, n / 2.0))
        if last:
            print('      last sample: IR = %d, RED = %d   (no finger: small values; fingertip on the window: IR jumps to thousands)' % last)
        if n < 30:
            raise RuntimeError('FIFO nearly empty - check the module / re-run')
        print('      MAX30100: PASS')
        return True
    except Exception as e:      # noqa: BLE001
        msg = str(e)
        print('      MAX30100: FAIL - %s' % msg)
        if 'Permission' in msg or 'Errno 13' in msg:
            print('      -> PERMISSION problem: run the selftest with sudo:   sudo python3 selftest.py')
        elif 'Errno 121' in msg or 'Remote I/O' in msg:
            print('      -> the chip did not answer at 0x57: no 3V3/GND on the module, or SDA/SCL not seated.')
            print('         measure + rail hole vs - rail hole: must be ~3.3 V (if 0 V -> power-rail checklist in README)')
        print('      - run:  sudo i2cdetect -y -r 1      -> must list 57')
        print('      - check: SDA = pin 3, SCL = pin 5, VIN = col 25, GND = col 26, R_SDA / R_SCL 4.7k fitted')
        print('      - 3V3 rail ~3.3 V between + rail and - rail; the module LED lights while sampling')
        return False


def test_dht11():
    print('\n[2/3] DHT11 on Jetson pin 7 = GPIO9 = BCM 4 (DATA col 7, R_DHT 10k to + rail)')
    try:
        from skinlib.dht11 import DHT11
        d = DHT11(pin=4)
        t1, h1 = d.read()
        time.sleep(2.2)
        t2, h2 = d.read()
        print('      reading 1: %.1f C, %.1f %%RH' % (t1, h1))
        print('      reading 2: %.1f C, %.1f %%RH' % (t2, h2))
        if not (0.0 <= t1 <= 50.0 and 15.0 <= h1 <= 95.0):
            raise RuntimeError('reading outside the DHT11 range')
        d.close()
        print('      DHT11: PASS')
        return True
    except Exception as e:      # noqa: BLE001
        msg = str(e)
        print('      DHT11: FAIL - %s' % msg)
        if 'permission' in msg.lower():
            print('      -> PERMISSION problem: run the selftest with sudo:   sudo python3 selftest.py')
        elif 'stuck low' in msg:
            print('      -> the DATA line reads 0 V: the + rail is probably DEAD (no 3V3 from pin 1), or DATA is shorted to GND.')
            print('         measure + rail hole vs - rail hole: must be ~3.3 V (if 0 V -> power-rail checklist in README)')
        elif 'stuck high' in msg:
            print('      -> no pull-up seen: R_DHT 10k leg 1 col 7 row D, leg 2 + rail col 9; DATA jumper pin 7 -> col 7 row A')
        print('      - DATA leg in col 7 row E, R_DHT 10k, jumper pin 7 -> col 7 row A')
        print('      - run as root (sudo) or add your user to the gpio group (see README)')
        print('      - wait 2 s after power-up before the first read; retry')
        return False


def test_ds18b20():
    print('\n[3/3] DS18B20 skin temperature (1-Wire)')
    try:
        from skinlib.ds18b20 import open_backend
        b = open_backend()
        t1 = b.read()
        time.sleep(1.0)
        t2 = b.read()
        print('      backend: %s' % b.name)
        print('      reading 1: %.2f C   reading 2: %.2f C' % (t1, t2))
        if not (0.0 <= t1 <= 60.0):
            raise RuntimeError('temperature out of range')
        print('      DS18B20: PASS')
        return True
    except Exception as e:      # noqa: BLE001
        print('      DS18B20: NOT READY - %s' % e)
        print('      The Jetson Nano needs a real 1-Wire master for the DS18B20 (GPIO bit-bang is not usable on the Nano):')
        print('        A) UART route (recommended): DS18B20 DQ -> Jetson pins 8 (TXD) AND 10 (RXD), keep R_DQ 4.7k to 3V3,')
        print('           disable the serial console, install pydigitemp -> see README "DS18B20"')
        print('        B) kernel w1-gpio via device-tree overlay (advanced) -> /sys/bus/w1/devices/28-*')
        print('      The rest of the POC (DHT11 + MAX30100 + dashboard) works without the DS18B20.')
        return False


def main():
    print('SkinShield POC v1 - sensor selftest   %s' % time.strftime('%Y-%m-%d %H:%M:%S'))
    a = test_max30100()
    b = test_dht11()
    c = test_ds18b20()
    n = int(a) + int(b) + int(c)
    print('\nSummary: %d / 3 sensors ready  (MAX30100 %s, DHT11 %s, DS18B20 %s)' % (
        n, 'PASS' if a else 'FAIL', 'PASS' if b else 'FAIL', 'PASS' if c else 'NOT READY'))
    print('Next:  sudo python3 poc_app.py    then open http://127.0.0.1:8080 (or ./start_poc.sh for kiosk mode)')
    return 0 if n == 3 else 1


if __name__ == '__main__':
    sys.exit(main())
