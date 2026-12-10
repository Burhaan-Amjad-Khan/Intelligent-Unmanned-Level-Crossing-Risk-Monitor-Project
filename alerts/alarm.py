"""Optional audible warning: system beep on Windows, browser tone elsewhere."""

from __future__ import annotations

import math
import struct
import threading
import time
import wave
from io import BytesIO


class Alarm:
    MAX_TRACKED_KEYS = 32  # keys change with the objects in frame; cap the dict

    def __init__(self):
        self.muted = False
        self.error: str | None = None
        self._last: dict[str, float] = {}

    def trigger(self, key: str, cooldown: float) -> str | None:
        """Rate-limited alert. Returns 'system', 'web' or None when suppressed."""
        if self.muted:
            return None
        now = time.monotonic()
        if now - self._last.get(key, -cooldown * 2) < cooldown:
            return None
        self._last[key] = now
        if len(self._last) > self.MAX_TRACKED_KEYS:
            oldest = sorted(self._last, key=self._last.get)[: len(self._last) - self.MAX_TRACKED_KEYS]
            for stale in oldest:
                self._last.pop(stale, None)
        return "system" if self._beep_system() else "web"

    def _beep_system(self) -> bool:
        try:
            import winsound
        except ImportError:
            return False
        try:
            for frequency in (880, 1180):
                threading.Thread(target=winsound.Beep, args=(frequency, 170), daemon=True).start()
                time.sleep(0.18)
            self.error = None
            return True
        except Exception as exc:
            self.error = f"System sound unavailable: {exc}"
            return False


def tone_wav(frequency: float = 880.0, duration: float = 0.55,
             sample_rate: int = 22050) -> bytes:
    """Short two-pulse warning tone encoded in memory as WAV bytes."""
    total = int(sample_rate * duration)
    half = max(1, total // 2)
    frames = bytearray()
    for index in range(total):
        moment = index / sample_rate
        pitch = frequency * (1.35 if index >= half else 1.0)
        phase = index % half
        envelope = min(1.0, phase / 60, (half - phase) / 120)
        value = int(11000 * max(0.0, envelope) * math.sin(2 * math.pi * pitch * moment))
        frames += struct.pack("<h", value)
    buffer = BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(bytes(frames))
    return buffer.getvalue()
