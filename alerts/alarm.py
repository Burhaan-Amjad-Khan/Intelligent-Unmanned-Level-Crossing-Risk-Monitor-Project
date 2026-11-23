import math
import struct
import threading
import time
import wave
from io import BytesIO


class Alarm:
    def __init__(self):
        self.muted = False
        self.last = {}
        self.error = None

    def beep(self, key, cooldown=12):
        if self.muted or time.time() - self.last.get(key, 0) < cooldown:
            return False
        self.last[key] = time.time()
        try:
            import winsound

            threading.Thread(target=lambda: winsound.Beep(1100, 350), daemon=True).start()
            self.error = None
            return True
        except Exception:
            return self._browser_tone()

    def _browser_tone(self):
        try:
            import streamlit as st

            st.audio(_tone_wav(), format="audio/wav", autoplay=True)
            self.error = None
            return True
        except Exception as exc:
            self.error = f"Audio unavailable in this environment: {exc}"
            return False


def _tone_wav(frequency=880, duration_ms=280, sample_rate=22050):
    n = int(sample_rate * duration_ms / 1000)
    buf = BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n):
            envelope = min(1.0, i / 80, (n - i) / 120)
            sample = int(12000 * envelope * math.sin(2 * math.pi * frequency * i / sample_rate))
            frames.extend(struct.pack("<h", sample))
        wav.writeframes(frames)
    return buf.getvalue()
