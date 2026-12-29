"""DHT11 single-wire reader for the Jetson Nano (Jetson.GPIO, BCM numbering).

POC v1 wiring: DHT11 DATA -> Jetson 40-pin pin 7 = GPIO9 (tegra-gpio line 216) = BCM 4,
with R_DHT 10k pull-up to 3V3. VCC -> 3V3 rail, GND -> GND.

Protocol (DHT11 datasheet):
  host drives low >= 18 ms, releases -> sensor answers 80 us low + 80 us high ->
  40 bits: each bit = 50 us low + (26-28 us high = 0, 70 us high = 1) -> 5 bytes
  (RH int, RH dec, T int, T dec, checksum).  1 read per second max.
"""
import time


class DHT11:
    def __init__(self, pin=4):
        import Jetson.GPIO as GPIO
        self.GPIO = GPIO
        self.pin = pin
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(pin, GPIO.IN)
        self._last_read = 0.0

    def close(self):
        try:
            self.GPIO.cleanup(self.pin)
        except Exception:
            pass

    def read(self, retries=5, min_interval=1.1):
        """Return (temperature_C, humidity_pct). Retries on any timing/checksum error."""
        wait = self._last_read + min_interval - time.time()
        if wait > 0:
            time.sleep(wait)
        last = None
        for _ in range(retries):
            try:
                res = self._read_once()
                self._last_read = time.time()
                return res
            except Exception as e:      # noqa: BLE001 - report the last reason
                last = e
                time.sleep(0.12)
        self._last_read = time.time()
        raise RuntimeError('DHT11 read failed after %d tries: %s' % (retries, last))

    # ------------------------------------------------------------------
    def _read_once(self):
        GPIO = self.GPIO
        pin = self.pin

        # start signal: drive low >= 18 ms
        GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)
        time.sleep(0.020)
        GPIO.setup(pin, GPIO.IN)                # release; R_DHT pulls the line up

        # wait for the sensor response: low 80 us, then high 80 us
        t0 = time.perf_counter()
        while GPIO.input(pin) == GPIO.HIGH:
            if time.perf_counter() - t0 > 0.0003:
                raise RuntimeError('no response (line stuck high)')
        t0 = time.perf_counter()
        while GPIO.input(pin) == GPIO.LOW:
            if time.perf_counter() - t0 > 0.0004:
                raise RuntimeError('no response (line stuck low)')
        t0 = time.perf_counter()
        while GPIO.input(pin) == GPIO.HIGH:
            if time.perf_counter() - t0 > 0.0004:
                raise RuntimeError('no response (stuck high)')

        data = [0, 0, 0, 0, 0]
        for i in range(40):
            t0 = time.perf_counter()
            while GPIO.input(pin) == GPIO.LOW:      # 50 us low
                if time.perf_counter() - t0 > 0.0002:
                    raise RuntimeError('bit %d: low too long' % i)
            t0 = time.perf_counter()
            while GPIO.input(pin) == GPIO.HIGH:     # 26-28 us = 0, 70 us = 1
                if time.perf_counter() - t0 > 0.0002:
                    raise RuntimeError('bit %d: high too long' % i)
            dt = time.perf_counter() - t0
            if dt > 0.000050:
                data[i // 8] |= 1 << (7 - (i % 8))

        if ((sum(data[:4])) & 0xFF) != data[4]:
            raise RuntimeError('checksum mismatch %s' % data)
        rh = data[0] + data[1] * 0.1
        tc = data[2] + data[3] * 0.1
        return round(tc, 1), round(rh, 1)
