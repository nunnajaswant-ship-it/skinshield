"""MAX30102 pulse-oximeter / heart-rate driver (I2C address 0x57) for the Jetson Nano.

Drop-in alternative to the MAX30100 driver: some GY-MAX30100 boards ship with a
MAX30102 chip instead (PART_ID 0xFF = 0x15). Register map and FIFO layout differ:
  - FIFO pointers 0x04/0x05/0x06, FIFO data 0x07, FIFO config 0x08,
    mode 0x09, SpO2 config 0x0A, LED1 (RED) 0x0C, LED2 (IR) 0x0D
  - one SpO2 sample = 6 bytes: RED 18-bit (3 bytes), then IR 18-bit (3 bytes)
Same interface as max30100.MAX30100: configure(), read_fifo() -> [(ir, red), ...].
"""
import time

ADDR = 0x57

REG_INTR_STATUS_1 = 0x00
REG_INTR_STATUS_2 = 0x01
REG_INTR_ENABLE_1 = 0x02
REG_INTR_ENABLE_2 = 0x03
REG_FIFO_WR_PTR = 0x04
REG_OVF_COUNTER = 0x05
REG_FIFO_RD_PTR = 0x06
REG_FIFO_DATA = 0x07
REG_FIFO_CONFIG = 0x08
REG_MODE_CONFIG = 0x09
REG_SPO2_CONFIG = 0x0A
REG_LED1_PA = 0x0C
REG_LED2_PA = 0x0D
REG_TEMP_INT = 0x1F
REG_TEMP_FRAC = 0x20
REG_REV_ID = 0xFE
REG_PART_ID = 0xFF

MODE_SPO2 = 0x03
PART_ID_MAX30102 = 0x15
LED_CURRENT = 0x3C      # about 12 mA per LED


class MAX30102:
    def __init__(self, bus=1, addr=ADDR, led_current=LED_CURRENT):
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
        time.sleep(0.05)
        try:
            self._rd(REG_INTR_STATUS_1)
            self._rd(REG_INTR_STATUS_2)
        except Exception:       # noqa: BLE001
            pass

    def reset_fifo(self):
        self._wr(REG_FIFO_WR_PTR, 0x00)
        self._wr(REG_OVF_COUNTER, 0x00)
        self._wr(REG_FIFO_RD_PTR, 0x00)

    def configure(self, sample_rate=50):
        """SpO2 mode (RED + IR), 50 sps, 411 us LED pulse width, 18-bit.

        SPO2_CONFIG 0x0A: ADC range 4096 nA (01) | SR 50 Hz (000) | PW 411 us (11)
        -> 0x23. FIFO_CONFIG 0x08 = 0x0F: no sample averaging, rollover off,
        almost-full at 17 samples (effective FIFO rate = 50 sps, like the MAX30100).
        """
        self.reset()
        self.reset_fifo()
        self._wr(REG_INTR_ENABLE_1, 0x00)   # polling only, INT pin not used
        self._wr(REG_INTR_ENABLE_2, 0x00)
        self._wr(REG_FIFO_CONFIG, 0x0F)
        self._wr(REG_SPO2_CONFIG, 0x23 if sample_rate == 50 else 0x27)
        self._wr(REG_LED1_PA, self.led_current)     # RED
        self._wr(REG_LED2_PA, self.led_current)     # IR
        self._wr(REG_MODE_CONFIG, MODE_SPO2)
        self._sample_rate = float(sample_rate)
        time.sleep(0.05)

    # ---- FIFO ------------------------------------------------------------
    def read_fifo(self):
        """Return a list of (ir, red) samples since the last call (raw 18-bit codes)."""
        wr = self._rd(REG_FIFO_WR_PTR) & 0x1F
        rd = self._rd(REG_FIFO_RD_PTR) & 0x1F
        n = (wr - rd) & 0x1F
        if n == 0:
            return []
        if n > 32:
            n = 32
        raw = self._bus.read_i2c_block_data(self.addr, REG_FIFO_DATA, n * 6)
        out = []
        for i in range(n):
            b_red = raw[6 * i:6 * i + 3]        # RED first, then IR
            b_ir = raw[6 * i + 3:6 * i + 6]
            red = ((b_red[0] << 16) | (b_red[1] << 8) | b_red[2]) & 0x03FFFF
            ir = ((b_ir[0] << 16) | (b_ir[1] << 8) | b_ir[2]) & 0x03FFFF
            out.append((ir, red))
        return out

    def temperature_c(self):
        t = self._rd(REG_TEMP_INT)
        if t >= 128:
            t -= 256
        f = self._rd(REG_TEMP_FRAC) & 0x0F
        return t + f * 0.0625
