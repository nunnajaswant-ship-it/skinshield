#!/usr/bin/env python3
"""SkinShield POC v1 - sensor selftest for the Jetson Nano bring-up.

Run on the Jetson (from this folder):
    sudo python3 selftest.py

It HUNTS for the sensors instead of assuming one bus/pin:
  [1/3] MAX30100: runs `i2cdetect` on every /dev/i2c-N and uses the bus where 0x57
        really ACKs (prints PART_ID: 0x11 = MAX30100, 0x15 = MAX30102).
  [2/3] DHT11: reads on pin 7 (BCM 4); if that line is stuck low, scans the other
        40-pin GPIOs for a pulled-up line that answers like a DHT11 and prints the
        BCM number to use (poc_app.py --dht-pin <bcm>).
  [3/3] DS18B20 skin temperature (w1 sysfs or pydigitemp UART backend).
"""
import glob
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# Jetson Nano 40-pin header: BCM number -> physical pin (Jetson.GPIO BCM numbering)
BCM2PIN = {4: 7, 17: 11, 18: 12, 27: 13, 22: 15, 23: 16, 24: 18, 25: 22, 11: 23, 8: 24,
           7: 26, 5: 29, 6: 31, 12: 32, 13: 33, 19: 35, 16: 36, 26: 37, 20: 38, 21: 40}


def i2c_buses():
    out = []
    for dev in glob.glob('/dev/i2c-*'):
        try:
            out.append(int(dev.rsplit('-', 1)[1]))
        except Exception:       # noqa: BLE001
            pass
    return sorted(out)


def i2cdetect_addrs(bus, timeout=3.0):
    """Scan /dev/i2c-<bus> for ACKing addresses.

    Returns (addresses, status):
      addresses = set of ints (empty on timeout/error)
      status    = 'ok' | 'timeout' | 'missing' (i2cdetect not installed) | 'error: ...'
    A hard timeout is required: if SDA/SCL are shorted or held low, the kernel
    transfer can block for a long time and the old code looked frozen.
    """
    try:
        out = subprocess.check_output(['i2cdetect', '-y', '-r', str(bus)],
                                      stderr=subprocess.STDOUT, timeout=timeout)
    except FileNotFoundError:
        return None, 'missing'
    except subprocess.TimeoutExpired:
        return None, 'timeout'
    except Exception as e:      # noqa: BLE001
        return None, 'error: %s' % e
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
    return found, 'ok'


def probe_max30100(bus):
    """Return (pid, rev) if a MAX30100/2 answers on this bus, else None.

    NOTE: the python smbus on this Jetson returns junk values instead of raising when
    nothing ACKs, so accept only the same valid PART_ID (0x11 or 0x15) on two reads.
    """
    try:
        from skinlib.max30100 import MAX30100
        s = MAX30100(bus=bus)
        a = s.part_id() & 0xFF
        b = s.part_id() & 0xFF
        if a == b and a in (0x11, 0x15):
            return a, (s.revision() & 0xFF)
    except Exception:       # noqa: BLE001
        pass
    return None


def test_max30100():
    print('\n[1/3] MAX30100 on I2C (scans every /dev/i2c-N for 0x57)')
    try:
        from skinlib.max30100 import MAX30100
        buses = i2c_buses()
        print('      i2c buses: %s' % (', '.join('/dev/i2c-%d' % n for n in buses) or 'none'))
        order = ([1] + [n for n in buses if n != 1]) if 1 in buses else list(buses)

        # 1) authoritative scan with i2cdetect when it is installed.
        #    Each bus has a hard timeout: a shorted / held-low SDA or SCL makes the
        #    kernel transfer block, which used to look like the script was frozen.
        found_bus = None
        i2cdetect_ok = False
        i2cdetect_missing = False
        stuck_bus = None
        for bus in order:
            print('      scanning /dev/i2c-%d ... ' % bus, end='')
            sys.stdout.flush()
            addrs, status = i2cdetect_addrs(bus, timeout=3.0)
            if status == 'missing':
                print('i2cdetect not installed')
                i2cdetect_missing = True
                break
            if status == 'timeout':
                print('TIMEOUT - bus held low or shorted!')
                if stuck_bus is None:
                    stuck_bus = bus
                if bus == 1:
                    break       # header bus 1 is stuck: scanning others is pointless
                continue
            if status != 'ok':
                print(status)
                continue
            i2cdetect_ok = True
            if 0x57 in addrs:
                print('0x57 ACKs')
                found_bus = bus
                break
            print('no 0x57')

        # 2) fallback for machines without i2cdetect: repeated valid PART_ID only
        found = None
        if found_bus is not None:
            found = probe_max30100(found_bus)
            if found is None:
                raise RuntimeError('0x57 ACKs on /dev/i2c-%d but PART_ID reads fail '
                                   '(chip not a MAX30100/2, or the bus is being disturbed)' % found_bus)
        elif stuck_bus == 1:
            raise RuntimeError('i2cdetect TIMED OUT on /dev/i2c-1: SDA and/or SCL is shorted, '
                               'held low, or tied to a rail. Power off and fix the two signal columns.')
        elif i2cdetect_missing:
            for bus in order:
                if bus == stuck_bus:
                    continue
                found = probe_max30100(bus)
                if found is not None:
                    found_bus = bus
                    break
            if found is None:
                raise RuntimeError('no chip answered 0x11/0x15 at 0x57 on any i2c bus')
        elif i2cdetect_ok:
            raise RuntimeError('no device ACKs at 0x57 on any i2c bus')
        else:
            raise RuntimeError('no i2c bus could be scanned')

        pid, rev = found
        print('      0x57 found on /dev/i2c-%d   PART_ID = 0x%02X  REV_ID = 0x%02X' % (found_bus, pid, rev))
        if pid == 0x15:
            from skinlib.max30102 import MAX30102
            chip = 'MAX30102'
            s = MAX30102(bus=found_bus)
        elif pid == 0x11:
            chip = 'MAX30100'
            s = MAX30100(bus=found_bus)
        else:
            raise RuntimeError('PART_ID 0x%02X is unknown (expected 0x11 = MAX30100 or 0x15 = MAX30102)' % pid)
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
        print('      chip: %s   FIFO: %d samples in 2 s (%.0f sps)' % (chip, n, n / 2.0))
        if last:
            print('      last sample: IR = %d, RED = %d   (no finger: small values; fingertip on the window: IR jumps to thousands)' % last)
        if n < 30:
            raise RuntimeError('FIFO nearly empty - check the module / re-run')
        print('      %s: PASS  (bus /dev/i2c-%d)' % (chip, found_bus))
        return found_bus
    except Exception as e:      # noqa: BLE001
        msg = str(e)
        print('      MAX30100/2: FAIL - %s' % msg)
        if 'Permission' in msg or 'Errno 13' in msg:
            print('      -> PERMISSION problem: run the selftest with sudo:   sudo python3 selftest.py')
        elif 'TIMED OUT' in msg or 'shorted' in msg:
            print('      -> BUS STUCK: SDA (pin 3) or SCL (pin 5) is shorted to GND, shorted to each')
            print('         other, or tied to a power rail. POWER OFF, then check with a meter:')
            print('         - SDA column and SCL column must be TWO SEPARATE columns (not the same one)')
            print('         - SDA<->SCL, SDA<->GND, SCL<->GND: must NOT read 0 ohm / beep')
            print('         - only VIN and GND may touch a rail; SDA/SCL touch + rail only through 4.7k')
            print('         Power on: SDA-GND and SCL-GND at idle should both be 2.5-3.3 V (0 V = short).')
        elif 'no device ACKs' in msg or 'no chip answered' in msg:
            print('      -> 0x57 is silent: the Jetson does not see the sensor. Power is fine, so it is the')
            print('         two signal wires: pin 3 = SDA, pin 5 = SCL, each in the SAME column strip as')
            print('         the matching module leg (check the module silkscreen: SDA before SCL on many')
            print('         boards -> swap the pin 3 / pin 5 jumpers at the breadboard).')
            print('         R_SDA / R_SCL 4.7k from each signal strip to the + rail.')
        return None


def _steady_high_pins(GPIO):
    out = []
    for bcm, phys in sorted(BCM2PIN.items(), key=lambda kv: kv[1]):
        try:
            GPIO.setup(bcm, GPIO.IN)
            vals = [GPIO.input(bcm) for _ in range(12)]
        except Exception:       # noqa: BLE001
            continue
        if all(v == 1 for v in vals):
            out.append((bcm, phys))
    return out


def test_dht11():
    print('\n[2/3] DHT11 (pin 7 = GPIO9 = BCM 4; DATA col 7, R_DHT 10k to + rail)')
    try:
        from skinlib.dht11 import DHT11
    except Exception as e:      # noqa: BLE001
        print('      DHT11: FAIL - %s (run: sudo pip3 install Jetson.GPIO)' % e)
        return None
    # 1) the guide pin: pin 7 = BCM 4
    try:
        d = DHT11(pin=4)
        t1, h1 = d.read()
        time.sleep(2.2)
        t2, h2 = d.read()
        if not (0.0 <= t1 <= 50.0 and 15.0 <= h1 <= 95.0):
            raise RuntimeError('reading outside the DHT11 range')
        print('      reading 1: %.1f C, %.1f %%RH' % (t1, h1))
        print('      reading 2: %.1f C, %.1f %%RH' % (t2, h2))
        print('      DHT11: PASS  (pin 7, BCM 4)')
        return 4
    except Exception as e:      # noqa: BLE001
        msg = str(e)
        print('      pin 7 (BCM 4): %s' % msg)
        if 'permission' in msg.lower():
            print('      -> PERMISSION problem: run with sudo:   sudo python3 selftest.py')
            return None
    # 2) hunt: any other 40-pin GPIO sitting steady-high and answering like a DHT11
    print('      hunting other GPIO pins (a pulled-up DATA line that answers as a DHT11)...')
    try:
        import Jetson.GPIO as GPIO
        highs = _steady_high_pins(GPIO)
        tried = []
        for bcm, phys in highs:
            if bcm == 4:
                continue
            tried.append('pin %d (BCM %d)' % (phys, bcm))
            try:
                d = DHT11(pin=bcm)
                t1, h1 = d.read(retries=2, min_interval=1.1)
                print('      DHT11 ANSWERED on pin %d (BCM %d): %.1f C, %.1f %%RH' % (phys, bcm, t1, h1))
                print('      -> use it:  sudo python3 poc_app.py --dht-pin %d' % bcm)
                return bcm
            except Exception:   # noqa: BLE001
                continue
        print('      steady-high GPIO pins checked: %s' % (', '.join(tried) if tried else 'none'))
    except Exception as e:      # noqa: BLE001
        print('      GPIO hunt skipped: %s' % e)
    print('      DHT11: FAIL - no pin answered as a DHT11')
    print('      - DATA line is LOW (pin 7 = 0 V): check the DHT11 module power pin order.')
    print('        The module prints its own labels: VCC (+) leg in a column wired to the + rail,')
    print('        GND (-) leg in a column wired to the - rail, DATA in the pin-7 column.')
    print('        A module whose order is GND-DATA-VCC is powered backwards -> DATA sits at 0 V.')
    print('        Measure the module VCC leg against its GND leg: must be +3.3 V (not -3.3 V).')
    print('      - or R_DHT is not pulling DATA up: R_DHT 10k leg 1 col 7 row D, leg 2 + rail col 9;')
    print('        col 7 to GND should read 3.3 V idle. 4-pin module: NC leg stays empty.')
    return None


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
    try:
        from Jetson.GPIO import gpio_pin_data
        print('Jetson model (Jetson.GPIO): %s' % (gpio_pin_data.get_data()[0],))
    except Exception:       # noqa: BLE001
        pass
    bus = test_max30100()
    pin = test_dht11()
    c = test_ds18b20()
    n = int(bus is not None) + int(pin is not None) + int(c)
    print('\nSummary: %d / 3 sensors ready  (MAX30100/2 %s, DHT11 %s, DS18B20 %s)' % (
        n,
        ('PASS bus %d' % bus) if bus is not None else 'FAIL',
        ('PASS pin %d' % pin) if pin is not None else 'FAIL',
        'PASS' if c else 'NOT READY'))
    if pin is not None and pin != 4:
        print('NOTE: DHT11 is on BCM %d (Jetson pin %d) -> run: sudo python3 poc_app.py --dht-pin %d' % (pin, BCM2PIN[pin], pin))
    print('Next:  sudo python3 autopilot.py   (auto-detects + starts the dashboard; or ./start_poc.sh for kiosk mode)')
    return 0 if n == 3 else 1


if __name__ == '__main__':
    sys.exit(main())
