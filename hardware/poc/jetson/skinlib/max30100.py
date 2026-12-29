"""MAX30100 pulse-oximeter / heart-rate driver (I2C address 0x57) for the Jetson Nano.

Bus 1 = /dev/i2c-1  (Jetson 40-pin pin 3 SDA, pin 5 SCL)
POC wiring: VIN -> 3V3 rail (col 25), GND (col 26), SCL (27), SDA (28), INT nc.
Register map: Maxim MAX30100 datasheet (rev 2014).
"""
import time

ADDR = 0x57

REG_INT_STATUS = 0x00
REG_INT_ENABLE = 0x01
REG_FIFO_WR_PTR = 0x02
REG_OVF_COUNTER = 0x03
REG_FIFO_RD_PTR = 0x04
REG_FIFO_DATA = 0x05
REG_MODE_CONFIG = 0x06
REG_SPO2_CONFIG = 0x07
REG_LED_CONFIG = 0x09
REG_TEMP_INT = 0x16
REG_TEMP_FRAC = 0x17
REG_REV_ID = 0xFE
REG_PART_ID = 0xFF

MODE_SPO2 = 0x03        # SPO2 + HR mode, chip active
PART_ID_MAX30100 = 0x11
PART_ID_MAX30102 = 0x15


class MAX30100:
    def __init__(self, bus=1, addr=ADDR, led_current=0x77):
        """led_current: high nibble = red LED, low nibble = IR LED (0x77 = 24 mA each)."""
        import smbus
        self.addr = addr
        self.led_current = led_current
        self._bus = smbus.SMBus(bus)
        self._sample_rate = 50.0

    # ---- raw register access -------------------------------------------
    def _rd(self, reg):
        return self._bus.read_byte_data(self.addr, reg)

    def _wr(self, reg, val):
        self._bus.write_byte_data(self.addr, reg, val)

    def part_id(self):
        return self._rd(REG_PART_ID)

    def revision(self):
        return self._rd(REG_REV_ID)

    # ---- configuration ---------------------------------------------------
    def reset(self):
        self._wr(REG_MODE_CONFIG, 0x40)     # RESET bit (self clearing)
        time.sleep(0.02)

    def reset_fifo(self):
        self._wr(REG_FIFO_WR_PTR, 0x00)
        self._wr(REG_OVF_COUNTER, 0x00)
        self._wr(REG_FIFO_RD_PTR, 0x00)

    def configure(self, sample_rate=50):
        """SpO2 mode, 50 sps, 1600 us LED pulse width, 16-bit high-res, LEDs at led_current.

        SPO2_CONFIG (0x07): bit6 HI_RES_EN | bits4:2 SPO2_SR (000 = 50 sps) | bits1:0 LED_PW (11 = 1600 us)
        -> 0x43.  50 sps x 4 bytes = 200 FIFO bytes/s; the 16-sample FIFO holds 320 ms.
        """
        self.reset()
        self.reset_fifo()
        self._wr(REG_INT_ENABLE, 0x00)      # polling only, INT pin not used
        self._wr(REG_SPO2_CONFIG, 0x43 if sample_rate == 50 else 0x47)
        self._wr(REG_LED_CONFIG, self.led_current)
        self._wr(REG_MODE_CONFIG, MODE_SPO2)
        self._sample_rate = float(sample_rate)
        time.sleep(0.05)

    # ---- FIFO ------------------------------------------------------------
    def read_fifo(self):
        """Return a list of (ir, red) samples since the last call (raw 16-bit codes).

        MAX30100 FIFO sample in SpO2 mode = 4 bytes: IR MSB, IR LSB, RED MSB, RED LSB.
        """
        wr = self._rd(REG_FIFO_WR_PTR) & 0x1F
        rd = self._rd(REG_FIFO_RD_PTR) & 0x1F
        n = (wr - rd) & 0x1F
        if n == 0:
            return []
        if n > 16:
            n = 16
        raw = self._bus.read_i2c_block_data(self.addr, REG_FIFO_DATA, n * 4)
        out = []
        for i in range(n):
            ir = (raw[4 * i] << 8) | raw[4 * i + 1]
            red = (raw[4 * i + 2] << 8) | raw[4 * i + 3]
            out.append((ir, red))
        return out

    def temperature_c(self):
        """Die temperature (not used for readings; handy sanity check)."""
        t = self._rd(REG_TEMP_INT)
        if t >= 128:
            t -= 256
        f = self._rd(REG_TEMP_FRAC) & 0x0F
        return t + f * 0.0625
