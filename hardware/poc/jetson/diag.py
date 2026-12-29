#!/usr/bin/env python3
"""SkinShield POC v1 - diagnostic report (run on the Jetson Nano with sudo).

    sudo python3 diag.py

Prints one compact report: user/python, i2c devices, whether 0x57 answers on EVERY
i2c bus (with PART_ID), the idle level of pin 7 (DHT11 DATA), a DHT11 read attempt
with the full error text, and the DS18B20 backends. Paste the whole output.
"""
import glob
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    print('SkinShield POC diag   %s' % time.strftime('%Y-%m-%d %H:%M:%S'))
    uid = os.geteuid() if hasattr(os, 'geteuid') else 'n/a'
    print('host=%s  uid=%s  python=%s  %s' % (platform.node(), uid, platform.python_version(), platform.platform()))
    print('i2c devices: %s' % (sorted(glob.glob('/dev/i2c-*')) or 'NONE'))

    try:
        import smbus
        print('smbus: OK')
    except Exception as e:      # noqa: BLE001
        smbus = None
        print('smbus: MISSING (%s) -> sudo apt install -y python3-smbus' % e)
    try:
        import Jetson.GPIO as GPIO
        print('Jetson.GPIO: OK')
    except Exception as e:      # noqa: BLE001
        GPIO = None
        print('Jetson.GPIO: MISSING (%s) -> sudo pip3 install Jetson.GPIO' % e)

    print('\n[I2C] scan for 0x57 (MAX30100/2) on every /dev/i2c-N:')
    if smbus is None:
        print('  skipped (no smbus)')
    else:
        for dev in sorted(glob.glob('/dev/i2c-*')):
            try:
                num = int(dev.rsplit('-', 1)[1])
            except Exception:       # noqa: BLE001
                continue
            try:
                b = smbus.SMBus(num)
            except Exception as e:  # noqa: BLE001
                print('  /dev/i2c-%d: cannot open (%s)' % (num, e))
                continue
            try:
                pid = b.read_byte_data(0x57, 0xFF)
                rev = b.read_byte_data(0x57, 0xFE)
                tag = '(MAX30100)' if pid == 0x11 else ('(MAX30102!)' if pid == 0x15 else '')
                print('  /dev/i2c-%d: 0x57 ACKS!  PART_ID=0x%02X REV_ID=0x%02X %s' % (num, pid, rev, tag))
            except Exception as e:  # noqa: BLE001
                print('  /dev/i2c-%d: no device at 0x57 (%s)' % (num, e))

    print('\n[GPIO] pin 7 = GPIO9 = BCM 4 (DHT11 DATA) idle level:')
    if GPIO is None:
        print('  skipped (no Jetson.GPIO)')
    else:
        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(4, GPIO.IN)
            vals = [GPIO.input(4) for _ in range(20)]
            print('  pin 7 reads %s  (idle 1 = pulled high by R_DHT; 0 = line low / dead rail)' % ('1' if sum(vals) > 10 else '0'))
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
