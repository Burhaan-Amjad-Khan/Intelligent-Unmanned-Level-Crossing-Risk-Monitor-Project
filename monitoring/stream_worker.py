"""Background frame pipeline: capture, detection and risk scoring off the UI thread.

Streamlit reruns the monitor panel on a timer. Doing capture and YOLO inside that tick meant one
slow inference froze the page, stalled the Stop button, and stopped a recorded clip from running at
its own speed. ``StreamWorker`` moves that work to a daemon thread and publishes a small immutable
snapshot; the UI only reads it.
"""

from __future__ import annotations

import threading
import time

import cv2

from config.logging_setup import get_logger
from config.settings import FRAME_DISPLAY_WIDTH, FRAME_JPEG_QUALITY


def encode_frame(frame, width: int = FRAME_DISPLAY_WIDTH,
                 quality: int = FRAME_JPEG_QUALITY) -> bytes | None:
    """Downscale and JPEG-encode an annotated frame for the browser."""
    if frame is None or getattr(frame, "size", 0) == 0:
        return None
    height, frame_width = frame.shape[:2]
    if width and frame_width > width:
        scale = width / frame_width
        frame = cv2.resize(frame, (width, max(1, int(height * scale))),
                           interpolation=cv2.INTER_AREA)
    ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buffer.tobytes() if ok else None


class FrameRecord:
    """What one processed frame produced. Carries no image data, so records can queue cheaply."""

    __slots__ = ("objects", "transitions", "assessment", "approach", "sensor", "processed_at")

    def __init__(self, objects, transitions, assessment, approach, sensor, processed_at):
        self.objects = tuple(objects)
        self.transitions = tuple(transitions)
        self.assessment = assessment
        self.approach = approach
        self.sensor = sensor
        self.processed_at = processed_at

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"FrameRecord(state={getattr(self.assessment, 'state', '?')}, objects={len(self.objects)})"


class Snapshot:
    """Latest rendered frame plus the numbers the UI displays."""

    __slots__ = ("jpeg", "record", "fps", "frames", "running")

    def __init__(self, jpeg=None, record=None, fps=0.0, frames=0, running=False):
        self.jpeg = jpeg
        self.record = record
        self.fps = fps
        self.frames = frames
        self.running = running


class StreamWorker:
    """Runs one video source in a daemon thread until it stops, fails or reaches the end."""

    MAX_PENDING = 240
    MAX_CONSECUTIVE_READ_FAILURES = 25  # webcams hiccup; tolerate short gaps before giving up

    def __init__(self, source, processor, zone, *, confidence: float = 0.35,
                 source_label: str = "LIVE YOLO (REAL CAMERA)", approach_provider=None):
        self.source = source
        self.processor = processor
        self.zone = [tuple(point) for point in zone]
        self.confidence = float(confidence)
        self.source_label = source_label
        self.approach_provider = approach_provider
        self.error: str | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._pending: list[FrameRecord] = []
        self._snapshot = Snapshot()
        self._running = False
        self._thread: threading.Thread | None = None
        self._fps = 0.0
        self._frames = 0
        self._loops = 0
        self._read_failures = 0

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        with self._lock:
            self._running = True
        self._thread = threading.Thread(target=self._run, name="crossing-stream", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        """Ask the worker to stop and wait for the current frame to finish."""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout)
        with self._lock:
            self._running = False
        if self.source is not None:
            try:
                self.source.release()
            except Exception:
                pass

    @property
    def running(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    # ------------------------------------------------------------------ UI side
    def drain(self) -> list[FrameRecord]:
        """Return the frames processed since the last call, oldest first."""
        with self._lock:
            records, self._pending = self._pending, []
        return records

    def snapshot(self) -> Snapshot:
        with self._lock:
            latest = self._snapshot
            return Snapshot(latest.jpeg, latest.record, self._fps, self._frames,
                            self.running)

    # ------------------------------------------------------------------ worker
    def _run(self) -> None:
        logger = get_logger("monitoring.stream_worker")
        try:
            while not self._stop.is_set():
                ok, frame = self.source.read()
                if not ok:
                    self._read_failures += 1
                    is_file = bool(getattr(self.source, "is_file", False))
                    if is_file or self._read_failures >= self.MAX_CONSECUTIVE_READ_FAILURES:
                        self.error = self.source.description
                        logger.warning("worker stopping: %s", self.error)
                        break
                    logger.info("transient read failure %d/%d (webcam)",
                                self._read_failures, self.MAX_CONSECUTIVE_READ_FAILURES)
                    time.sleep(0.05)
                    continue
                self._read_failures = 0
                self._reset_on_loop()
                approach, approach_source, sensor = self._approach()
                result = self.processor.process(
                    frame, self.zone, confidence=self.confidence, approach=approach,
                    approach_source=approach_source, source_label=self.source_label,
                )
                self._publish(encode_frame(result.frame), FrameRecord(
                    result.objects, result.transitions, result.assessment,
                    result.approach, sensor, time.monotonic(),
                ))
        except Exception as exc:  # a dead thread must not take the page down silently
            self.error = f"Live pipeline stopped: {type(exc).__name__}: {exc}"
            logger.exception("live pipeline stopped")
        finally:
            with self._lock:
                self._running = False
            try:
                self.source.release()
            except Exception:
                pass

    def _reset_on_loop(self) -> None:
        """A looping clip restarts, so old track IDs and dwell times must not carry over."""
        loops = getattr(self.source, "loops", 0)
        if loops == self._loops:
            return
        self._loops = loops
        tracker = getattr(self.processor, "tracker", None)
        if tracker is not None and hasattr(tracker, "reset"):
            tracker.reset()

    def _approach(self):
        if self.approach_provider is None:
            return False, "NO TRAIN FEED", None
        try:
            return self.approach_provider()
        except Exception as exc:
            self.error = f"Sensor input failed: {exc}"
            return False, "NO TRAIN FEED", None

    def _publish(self, jpeg, record: FrameRecord) -> None:
        now = record.processed_at
        with self._lock:
            previous = self._snapshot.record.processed_at if self._snapshot.record else None
            if previous is not None:
                instantaneous = 1.0 / max(1e-3, now - previous)
                self._fps = (0.75 * self._fps + 0.25 * instantaneous if self._fps
                             else instantaneous)
            self._frames += 1
            self._snapshot = Snapshot(jpeg, record, self._fps, self._frames, True)
            self._pending.append(record)
            if len(self._pending) > self.MAX_PENDING:
                del self._pending[: len(self._pending) - self.MAX_PENDING]
