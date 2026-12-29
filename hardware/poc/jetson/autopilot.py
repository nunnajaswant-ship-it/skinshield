#!/usr/bin/env python3
"""SkinShield POC v1 - auto-detect the sensors, then start the live dashboard.

    sudo python3 autopilot.py
    sudo python3 autopilot.py --detect-only
    python3 autopilot.py --demo

It scans every I2C bus for the MAX30100 (0x57) and every 40-pin GPIO for the DHT11,
then starts poc_app.py on the bus / pin where the sensors really answer. If a sensor
is not found the dashboard still starts and keeps re-trying every few seconds, so a
wire can be fixed while the page is open. DS18B20 stays "not ready" until the UART
route in README section 6 is done; everything else works without it.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    ap = argparse.ArgumentParser(description='SkinShield POC v1 autopilot')
    ap.add_argument('--demo', action='store_true', help='simulated sensors, no hardware scan')
    ap.add_argument('--detect-only', action='store_true', help='scan the sensors and exit without the dashboard')
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--no-ds', action='store_true', help='do not start the DS18B20 backend')
    ap.add_argument('--ds-port', default='/dev/ttyTHS1')
    ap.add_argument('--i2c-bus', type=int, default=None, help='force the MAX30100 bus (skip the scan)')
    ap.add_argument('--dht-pin', type=int, default=None, help='force the DHT11 BCM pin (skip the scan)')
    args = ap.parse_args()

    app_cmd = [sys.executable, os.path.join(HERE, 'poc_app.py'),
               '--host', args.host, '--port', str(args.port)]
    if args.no_ds:
        app_cmd.append('--no-ds')
    if args.ds_port != '/dev/ttyTHS1':
        app_cmd += ['--ds-port', args.ds_port]

    if args.demo:
        app_cmd.append('--demo')
        os.execv(sys.executable, app_cmd)

    # I2C (/dev/i2c-*) and Jetson.GPIO (/dev/gpiochip0) need root: re-run with sudo.
    if hasattr(os, 'geteuid') and os.geteuid() != 0:
        print('Root is needed for I2C + GPIO - re-running with sudo ...')
        sys.stdout.flush()
        os.execvp('sudo', ['sudo', sys.executable] + sys.argv)

    from selftest import test_max30100, test_dht11, test_ds18b20
    print('SkinShield POC v1 - autopilot')
    bus = args.i2c_bus if args.i2c_bus is not None else test_max30100()
    pin = args.dht_pin if args.dht_pin is not None else test_dht11()
    ds = False if args.no_ds else test_ds18b20()
    n = int(bus is not None) + int(pin is not None) + int(ds)
    print('\nAUTOPILOT: %d / 3 sensors ready (MAX30100 %s, DHT11 %s, DS18B20 %s)' % (
        n,
        ('bus %d' % bus) if bus is not None else 'not found',
        ('BCM %d' % pin) if pin is not None else 'not found',
        'PASS' if ds else 'not ready'))
    if args.detect_only:
        return 0 if n == 3 else 1

    if bus is not None:
        app_cmd += ['--i2c-bus', str(bus)]
    if pin is not None:
        app_cmd += ['--dht-pin', str(pin)]
    if n < 3:
        print('Starting the dashboard anyway - it shows the errors and re-tries the sensors every few seconds.')
    print('Starting dashboard: http://%s:%d/' % (args.host, args.port))
    sys.stdout.flush()
    os.execv(sys.executable, app_cmd)
    return 0


if __name__ == '__main__':
    sys.exit(main())
