"""cava-like bars for the music player (Qt-free; needs numpy).

The player feeds the decoded samples (mono floats, with the media time of
their first sample) as they come; each animation frame asks for the bar
heights at the time being heard now. A frame takes the last WINDOW samples
before that time, makes a spectrum (Hann window + FFT), sums it into bands on
a log scale (bass on the left), scales by a slowly falling peak (cava's
auto sensitivity) and lets the bars fall with gravity, so they jump up fast
and drop back smoothly.
"""

from collections import deque
from typing import Any

np: Any = None
try:
    import numpy as np
except ImportError:  # the player then has no bars
    pass

RATE = 22050  # samples per second asked of the decoder: up to 11 kHz is plenty for bars
WINDOW = 2048  # samples per spectrum: 93 ms, 10.8 Hz per bin
LOW, HIGH = 45.0, 10000.0  # Hz of the first and last band
GRAVITY = 5.0  # how fast a falling bar speeds up (heights per second²)
PEAK_FALL = 0.6  # the scale's peak keeps this share per second: quiet parts grow back
FLOOR = 1e-3  # below this the music counts as silence (no scaling up)
KEEP_US = 1_000_000  # µs of samples kept


def available() -> bool:
    return np is not None


def band_edges(bands: int, rate: int = RATE, window: int = WINDOW,
               low: float = LOW, high: float = HIGH) -> list[tuple[int, int]]:
    """FFT bin ranges [start, end) of `bands` log-spaced bands, each at least one bin."""
    top = window // 2
    high = min(high, rate / 2)
    edges = []
    for i in range(bands):
        lo = low * (high / low) ** (i / bands)
        hi = low * (high / low) ** ((i + 1) / bands)
        a = max(1, min(top - 1, int(round(lo * window / rate))))
        b = max(a + 1, min(top, int(round(hi * window / rate))))
        edges.append((a, b))
    return edges


class Spectrum:
    def __init__(self, bands: int = 32, rate: int = RATE):
        self.rate = rate
        self.chunks: deque = deque()  # (start µs, float32 array)
        self.heights: Any = np.zeros(0) if np is not None else []
        self.fall: Any = self.heights
        self.peak = FLOOR
        self._hann = np.hanning(WINDOW).astype(np.float32) if np is not None else None
        self.set_bands(bands)

    def set_bands(self, bands: int) -> None:
        bands = max(1, int(bands))
        if np is None or len(self.heights) == bands:
            return
        self.edges = band_edges(bands, self.rate)
        starts = np.array([a for a, _ in self.edges])
        ends = np.array([b for _, b in self.edges])
        self._starts, self._widths = starts, ends - starts
        centre = (starts + ends) / 2 * self.rate / WINDOW
        self._tilt = (centre / LOW) ** 0.35  # music is quieter up high: lift the treble a bit
        self.heights = np.zeros(bands)
        self.fall = np.zeros(bands)

    @property
    def bands(self) -> int:
        return len(self.heights)

    def clear(self) -> None:
        self.chunks.clear()

    def feed(self, samples, start_us: int) -> None:
        """Samples (mono floats) whose first one plays at media time `start_us`."""
        if np is None:
            return
        data = np.frombuffer(samples, dtype=np.float32) if not isinstance(samples, np.ndarray) \
            else samples.astype(np.float32, copy=False)
        if not len(data):
            return
        if self.chunks:
            last_start, last = self.chunks[-1]
            expected = last_start + len(last) * 1_000_000 // self.rate
            if start_us < last_start or abs(start_us - expected) > 250_000:
                self.chunks.clear()  # a seek or another track
        self.chunks.append((start_us, data.copy()))
        while len(self.chunks) > 1 and self.chunks[-1][0] - self.chunks[1][0] > KEEP_US:
            self.chunks.popleft()

    def end_us(self) -> int | None:
        """Media time just after the last sample fed."""
        if not self.chunks:
            return None
        start, data = self.chunks[-1]
        return start + len(data) * 1_000_000 // self.rate

    def window_at(self, t_us: int):
        """The WINDOW samples before media time `t_us` (zeros where there are none)."""
        out = np.zeros(WINDOW, dtype=np.float32)
        if not self.chunks:
            return out
        first = self.chunks[0][0]
        samples = np.concatenate([d for _, d in self.chunks])
        end = min(len(samples), int((t_us - first) * self.rate // 1_000_000))
        if end <= 0:
            return out
        piece = samples[max(0, end - WINDOW):end]
        out[WINDOW - len(piece):] = piece
        return out

    def levels(self, samples):
        """Raw band levels (not scaled) of WINDOW samples."""
        mags = np.abs(np.fft.rfft(samples * self._hann))
        total = np.concatenate(([0.0], np.cumsum(mags)))
        sums = total[self._starts + self._widths] - total[self._starts]  # low bands may share a bin
        return np.sqrt(sums / self._widths) * self._tilt / WINDOW

    def frame(self, t_us: int | None, dt: float) -> list[float]:
        """Bar heights 0..1 at media time `t_us` (None: silence), `dt` seconds after the last frame."""
        if np is None:
            return []
        dt = max(0.0, min(dt, 0.2))
        if t_us is None or not self.chunks:
            target = np.zeros(self.bands)
        else:
            level = self.levels(self.window_at(t_us))
            loudest = float(level.max())
            self.peak = max(loudest, self.peak * PEAK_FALL ** dt, FLOOR)
            target = np.clip(level / self.peak, 0.0, 1.0) if loudest > FLOOR / 10 else np.zeros(self.bands)
        rising = target >= self.heights
        self.heights = np.where(rising, self.heights + (target - self.heights) * 0.7, self.heights)
        self.fall = np.where(rising, 0.0, self.fall + GRAVITY * dt)
        self.heights = np.where(rising, self.heights, np.maximum(target, self.heights - self.fall * dt))
        return self.heights.tolist()

    def resting(self) -> bool:
        """All bars are down: the animation can stop."""
        return np is None or not len(self.heights) or float(self.heights.max()) < 0.002
