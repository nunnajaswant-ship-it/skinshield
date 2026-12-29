"""Heart-rate + SpO2 estimator from MAX30100 raw red/IR PPG samples.

Prototype algorithm for the SkinShield bench POC - NOT a medical device.
  * finger detection on the IR DC level (IR rises strongly when a finger covers the window)
  * AC waveform = sample minus moving average (0.6 s window)
  * heart rate = median inter-beat interval of IR AC peaks (refractory 0.30 s)
  * SpO2 = ratio of ratios: R = (ACred/DCred) / (ACir/DCir);  SpO2 = 110 - 25*R  (empirical)
"""
import math


class PpgEstimator:
    def __init__(self, fs=50.0, window_s=8.0, dc_threshold=5000.0):
        self.fs = float(fs)
        self.window_s = float(window_s)
        self.dc_threshold = float(dc_threshold)
        self.t = []
        self.ir = []
        self.red = []
        self.peaks = []
        self.hr = None
        self.spo2 = None
        self.finger = False
        self.quality = 0.0

    # ------------------------------------------------------------------
    def add(self, t, ir, red):
        """Feed one sample; returns the current result dict."""
        self.t.append(float(t))
        self.ir.append(float(ir))
        self.red.append(float(red))
        cut = t - self.window_s
        while len(self.t) > 2 and self.t[0] < cut:
            self.t.pop(0)
            self.ir.pop(0)
            self.red.pop(0)
        return self._update(t)

    def _ac(self, x):
        n = len(x)
        w = max(3, int(0.6 * self.fs))
        out = [0.0] * n
        for i in range(1, n - 1):
            a = max(0, i - w // 2)
            b = min(n, i + w // 2 + 1)
            m = sum(x[a:b]) / (b - a)
            out[i] = x[i] - m
        return out

    def _update(self, t):
        n = len(self.t)
        if n < 20:
            return self._result()
        dc_ir = sum(self.ir) / n
        dc_red = sum(self.red) / n
        self.finger = dc_ir > self.dc_threshold
        if not self.finger:
            self.hr = None
            self.spo2 = None
            self.quality = 0.0
            self.peaks = []
            return self._result()

        ac_ir = self._ac(self.ir)
        ac_red = self._ac(self.red)

        # --- peak detection on IR AC over the last 2 s -------------------
        tail = max(10, int(2.0 * self.fs))
        seg = ac_ir[-tail:]
        amp = max(seg) if seg else 0.0
        if amp > 0:
            i0 = max(1, n - tail)
            for i in range(i0, n - 1):
                if ac_ir[i] > ac_ir[i - 1] and ac_ir[i] >= ac_ir[i + 1] and ac_ir[i] > 0.35 * amp:
                    tp = self.t[i]
                    if not self.peaks or tp > self.peaks[-1]:
                        if not self.peaks or (tp - self.peaks[-1]) >= 0.30:
                            self.peaks.append(tp)
        self.peaks = [tp for tp in self.peaks if tp >= t - self.window_s]

        # --- heart rate from median IBI -----------------------------------
        if len(self.peaks) >= 2:
            ibis = [self.peaks[k + 1] - self.peaks[k] for k in range(len(self.peaks) - 1)]
            ibis = [x for x in ibis if 0.30 <= x <= 1.60]
            if ibis:
                ibis.sort()
                self.hr = 60.0 / ibis[len(ibis) // 2]

        # --- SpO2 from ratio of ratios ------------------------------------
        if self.hr is not None and n >= int(3.0 * self.fs) and dc_red > 0 and dc_ir > 0:
            rms_ir = math.sqrt(sum(v * v for v in ac_ir) / n)
            rms_red = math.sqrt(sum(v * v for v in ac_red) / n)
            if rms_ir > 0.002 * dc_ir and rms_red > 0:
                r = (rms_red / dc_red) / (rms_ir / dc_ir)
                spo2 = 110.0 - 25.0 * r
                if 70.0 <= spo2 <= 100.0:
                    self.spo2 = spo2

        # --- signal quality: beats seen vs beats expected in the last 4 s --
        seen = len([p for p in self.peaks if p >= t - 4.0])
        if self.hr:
            exp = 4.0 * self.hr / 60.0
            self.quality = max(0.0, min(1.0, seen / exp if exp > 0 else 0.0))
        return self._result()

    def _result(self):
        return {
            'finger': bool(self.finger),
            'hr': (round(self.hr) if self.hr is not None else None),
            'spo2': (round(self.spo2) if self.spo2 is not None else None),
            'quality': round(self.quality, 2),
        }

    def wave(self, n=120):
        """Last n AC IR samples normalised to [-1, 1] (for the dashboard sparkline)."""
        if len(self.t) < 10:
            return []
        ac = self._ac(self.ir)
        seg = ac[-n:]
        m = max(1e-9, max(abs(v) for v in seg))
        return [round(v / m, 3) for v in seg]
