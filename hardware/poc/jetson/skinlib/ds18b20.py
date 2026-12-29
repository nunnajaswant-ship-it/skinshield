"""DS18B20 skin-temperature reader - the two backends that work on a Jetson Nano.

The Jetson Nano has no usable user-space 1-Wire master on a plain GPIO (bit-banging
1-Wire needs sub-10-us timing that sysfs/cdev GPIO cannot give), and the stock
JetPack 4.6 kernel has no w1-gpio driver active.  Two practical routes:

1) W1Backend - kernel w1-gpio driver (only if enabled by a device-tree overlay):
   /sys/bus/w1/devices/28-*/w1_slave
2) DigiTempBackend - pydigitemp over the Jetson UART ("pip3 install pydigitemp"):
   DS18B20 DQ goes to BOTH UART pins 8 (TXD) and 10 (RXD), 4.7k pull-up to 3V3 stays,
   serial console disabled (nvgetty), port /dev/ttyTHS1.
"""
import glob
import os


class W1Backend:
    name = 'w1 sysfs (/sys/bus/w1)'

    def __init__(self, pattern='/sys/bus/w1/devices/28-*'):
        devs = sorted(glob.glob(pattern))
        if not devs:
            raise RuntimeError('no /sys/bus/w1/devices/28-* device (w1-gpio kernel driver not enabled)')
        self.path = os.path.join(devs[0], 'w1_slave')

    def read(self):
        with open(self.path, 'r') as f:
            txt = f.read()
        lines = txt.strip().split('\n')
        if len(lines) < 2 or 'YES' not in lines[0]:
            raise RuntimeError('DS18B20 CRC error')
        tpos = lines[1].find('t=')
        if tpos < 0:
            raise RuntimeError('no t= in w1_slave')
        return int(lines[1][tpos + 2:]) / 1000.0


class DigiTempBackend:
    name = 'pydigitemp UART'

    def __init__(self, port='/dev/ttyTHS1', rom=None):
        from digitemp.master import UART_Adapter
        from digitemp.device import DS18B20
        self.bus = UART_Adapter(port)
        if rom is None:
            roms = self.bus.get_connected_ROMs()
            if not roms:
                raise RuntimeError('no 1-Wire ROM found on %s' % port)
            rom = roms[0]
        self.rom = rom
        self.sensor = DS18B20(self.bus, rom=rom)

    def read(self):
        return float(self.sensor.get_temperature())


def open_backend(port='/dev/ttyTHS1'):
    """Return the first working DS18B20 backend, or raise RuntimeError."""
    errors = []
    for name, fn in (('w1', lambda: W1Backend()), ('digitemp', lambda: DigiTempBackend(port=port))):
        try:
            b = fn()
            return b
        except Exception as e:      # noqa: BLE001
            errors.append('%s: %s' % (name, e))
    raise RuntimeError('no DS18B20 backend available (%s). See README: DS18B20 section.' % '; '.join(errors))
