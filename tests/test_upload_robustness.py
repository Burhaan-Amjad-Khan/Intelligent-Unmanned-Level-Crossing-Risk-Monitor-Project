"""Regression: an uploaded (looping) video must not stop on a single failed read.

Previously ``StreamWorker._read_loop`` treated *any* read failure on a file source as
end-of-stream, so one hiccup (loop-wrap seek, decoder hiccup) froze uploaded clips.
A looping file must get the same bounded-retry treatment as a webcam; only a
non-looping file (true EOF) ends immediately.
"""

from __future__ import annotations

import time
from unittest.mock import MagicMock

from monitoring.stream_worker import StreamWorker


class FlakyFileSource:
    """File-backed source that fails every 3rd read, then keeps succeeding."""

    def __init__(self, real_frames: int = 6):
        self.calls = 0
        self.real_frames = real_frames
        self.is_file = True
        self.loop = True
        self.loops = 0
        self.description = "Playing flaky.mp4"

    def read(self):
        self.calls += 1
        if self.calls % 3 == 0:  # simulated decoder hiccup
            return False, None
        if self.calls > self.real_frames * 4:
            return False, None  # keep the test bounded
        return True, f"frame-{self.calls}"

    @property
    def active(self):
        return True

    def release(self):
        pass


def _make_worker(source, zone=((0.3, 0.4), (0.7, 0.4), (0.9, 0.9), (0.1, 0.9))):
    processor = MagicMock()
    processor.process = lambda frame, zone, **kw: MagicMock(
        frame=None, objects=[], transitions=[],
        assessment=MagicMock(state="SAFE", score=0, reasons=[]))
    worker = StreamWorker(source, processor, zone, analysis_fps=None)
    return worker


def test_looping_file_survives_transient_read_failures():
    source = FlakyFileSource()
    worker = _make_worker(source)
    worker.start()
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline and worker.snapshot().frames < 5:
        time.sleep(0.02)
    worker.stop()
    # The pipeline must have processed real frames despite the intermittent failures —
    # it must NOT have ended on the first failed read.
    assert worker.snapshot().frames >= 5, (
        "looping uploaded video stopped on transient read failure")
    assert worker.error is None, f"unexpected worker error: {worker.error}"


def test_non_looping_file_stops_at_end_of_stream():
    source = FlakyFileSource()
    source.loop = False  # true EOF behaviour
    worker = _make_worker(source)
    worker.start()
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline and worker.running:
        time.sleep(0.02)
    worker.stop()
    assert worker.error is not None  # end-of-stream was reported cleanly