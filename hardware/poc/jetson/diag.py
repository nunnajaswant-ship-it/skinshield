#!/usr/bin/env python3
"""SkinShield POC v1 - diagnostic report (run on the Jetson Nano with sudo).

    sudo python3 diag.py

Prints one compact report: user/python, i2c devices, an i2cdetect scan for 0x57 on
every /dev/i2c-N (i2cdetect is authoritative: the python smbus on this Jetson
returns junk instead of raising on a NACK), PART_ID/REV_ID if 0x57 is present, the
idle level of pin 7 (DHT11 DATA), a DHT11 read attempt with the full error text,
and the DS18B20 backends. Paste the whole output.
"""
import glob
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def i2cdetect_scan(bus):
    """Return (set_of_addresses, raw_output) or (None, error_text)."""
    try:
        out = subprocess.check_output(['i2cdetect', '-y', '-r', str(bus)], stderr=subprocess.STDOUT, timeout=3.0)
    except subprocess.TimeoutExpired:
        return None, 'TIMEOUT (bus held low or shorted)'
    except Exception as e:      # noqa: BLE001
        return None, str(e)
    text = out.decode('utf-8', 'replace')
    found = set()
    for line in text.splitlines():
        if ':' not in line:
            continue
        row = line.split(':', 1)[0].strip()
        if not row or any(c not in '0123456789abcdefABCDEF' for c in row):
            continue
        base = int(row, 16)
        cells = line.split(':', 1)[1].split()
        for i, c in enumerate(cells):
            cl = c.lower()
            if len(cl) == 2 and all(ch in '0123456789abcdef' for ch in cl):
                found.add(base + i)
            elif cl == 'uu':
                found.add(base + i)
    return found, text


def main():
    print('SkinShield POC diag   %s' % time.strftime('%Y-%m-%d %H:%M:%S'))
    uid = os.geteuid() if hasattr(os, 'geteuid') else 'n/a'
    print('host=%s  uid=%s  python=%s  %s' % (platform.node(), uid, platform.python_version(), platform.platform()))
    print('i2c devices: %s' % (sorted(glob.glob('/dev/i2c-*')) or 'NONE'))

    try:
        import smbus  # noqa: F401
        print('smbus: OK')
    except Exception as e:      # noqa: BLE001
        print('smbus: MISSING (%s) -> sudo apt install -y python3-smbus' % e)
    try:
        import Jetson.GPIO as GPIO
        print('Jetson.GPIO: OK')
    except Exception as e:      # noqa: BLE001
        GPIO = None
        print('Jetson.GPIO: MISSING (%s) -> sudo pip3 install Jetson.GPIO' % e)

    print('\n[I2C] i2cdetect -y -r N on every /dev/i2c-N (looking for 0x57):')
    for dev in sorted(glob.glob('/dev/i2c-*')):
        try:
            num = int(dev.rsplit('-', 1)[1])
        except Exception:       # noqa: BLE001
            continue
        found, text = i2cdetect_scan(num)
        if found is None:
            print('  /dev/i2c-%d: i2cdetect failed (%s)' % (num, text.splitlines()[0] if text else '?'))
            if num == 1 and 'TIMEOUT' in text:
                print('              header I2C bus is stuck (SDA/SCL shorted or held low) - stopping scan')
                break
            continue
        addrs = ','.join('0x%02X' % a for a in sorted(found)) or 'none'
        flag = '  <-- 0x57 HERE' if 0x57 in found else ''
        print('  /dev/i2c-%d: %s%s' % (num, addrs, flag))
        if 0x57 in found:
            try:
                import smbus
                b = smbus.SMBus(num)
                pid = b.read_byte_data(0x57, 0xFF) & 0xFF
                rev = b.read_byte_data(0x57, 0xFE) & 0xFF
                tag = '(MAX30100)' if pid == 0x11 else ('(MAX30102)' if pid == 0x15 else '')
                print('              PART_ID=0x%02X REV_ID=0x%02X %s' % (pid, rev, tag))
            except Exception as e:      # noqa: BLE001
                print('              PART_ID read failed: %s' % e)

    print('\n[GPIO] pin 7 = GPIO9 = BCM 4 (DHT11 DATA) idle level:')
    if GPIO is None:
        print('  skipped (no Jetson.GPIO)')
    else:
        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(4, GPIO.IN)
            vals = [GPIO.input(4) for _ in range(20)]
            lvl = 1 if sum(vals) > 10 else 0
            print('  pin 7 reads %d  (idle 1 = pulled high by R_DHT; 0 = line low: R_DHT to - rail? jumper to GND? DHT11 unpowered?)' % lvl)
        except Exception as e:      # noqa: BLE001
            print('  GPIO test failed: %s' % e)

    print('\n[DHT11] read attempt (full error text):')
    try:
        from skinlib.dht11 import DHT11
        d = DHT11(pin=4)
        t1, h1 = d.read(retries=3)
        print('  OK: %.1f C, %.1f %%RH' % (t1, h1))
    except Exception as e:      # noqa: BLE001
        print('  FAIL: %s' % e)

    print('\n[DS18B20] backends:')
    try:
        from skinlib.ds18b20 import open_backend
        b = open_backend()
        print('  OK: %s -> %.2f C' % (b.name, b.read()))
    except Exception as e:      # noqa: BLE001
        print('  not ready: %s' % e)

    print('\nPaste this whole output (plus: sudo i2cdetect -y -r 1).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
