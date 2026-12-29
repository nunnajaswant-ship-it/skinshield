"""Simulated POC sensors for poc_app.py --demo (no hardware needed).

Produces the same interface as the real drivers so the dashboard can be tried
on any PC before running it on the Jetson Nano.
"""
import math
import time


class SimDHT11:
    def __init__(self):
        self.t0 = time.time()

    def read(self, retries=1, min_interval=0.0):
        s = time.time() - self.t0
        tc = 26.0 + 0.8 * math.sin(s / 40.0)
        rh = 55.0 + 4.0 * math.sin(s / 55.0 + 1.0)
        return float(round(tc)), int(round(rh))


class SimDS18B20:
    def __init__(self):
        self.t0 = time.time()

    def read(self):
        s = time.time() - self.t0
        return round(32.5 + 0.4 * math.sin(s / 25.0), 2)


class SimMAX30100:
    """Synthetic PPG: 50 sps, HR 76 bpm, SpO2 ~97 %, IR DC >> finger threshold."""

    def __init__(self, hr_bpm=76.0, spo2=97.0, fs=50.0):
        self.fs = fs
        self.hr = hr_bpm
        self.spo2 = spo2
        self.t0 = time.time()
        self.n = 0

    def part_id(self):
        return 0x11

    def revision(self):
        return 0x00

    def configure(self, sample_rate=50):
        self.fs = float(sample_rate)

    def read_fifo(self):
        """Return the samples that "arrived" since the last call."""
        elapsed = time.time() - self.t0
        target = int(elapsed * self.fs)
        out = []
        while self.n < target:
            t = self.n / self.fs
            self.n += 1
            w = 2.0 * math.pi * (self.hr / 60.0) * t
            # crude PPG shape: main pulse + dicrotic bump
            pulse = math.sin(w) + 0.35 * math.sin(2.0 * w - 0.6) + 0.12 * math.sin(3.0 * w)
            noise = 0.04 * math.sin(37.0 * t) + 0.03 * math.sin(91.0 * t + 1.3)
            ac_ir = 2600.0 * (pulse + noise)
            r = (110.0 - self.spo2) / 25.0                 # ratio of ratios
            dc_ir = 30000.0
            dc_red = 24000.0
            ac_red = r * (dc_red / dc_ir) * ac_ir * 1.02
            ir = int(max(0, min(65535, dc_ir + ac_ir)))
            red = int(max(0, min(65535, dc_red + ac_red)))
            out.append((ir, red))
        return out
