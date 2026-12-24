"""Background frame pipeline: capture, detection and risk scoring off the UI thread.

Streamlit reruns the monitor panel on a timer. Doing capture and YOLO inside that tick meant one
slow inference froze the page, stalled the Stop button, and stopped a recorded clip from running at
its own speed. ``StreamWorker`` moves that work to daemon threads and publishes a small immutable
snapshot; the UI only reads it.

Reading and inference run on separate threads on purpose. A reader thread walks the video frame by
frame and hands frames to the worker through a tiny drop-oldest queue, so a recorded clip keeps
playing at its own pace even when inference is slower than the clip: the worker simply scores the
newest frames it can instead of dragging the video behind wall clock time.
"""

from __future__ import annotations

import queue
import threading
import time

import cv2

from config.logging_setup import get_logger
from config.settings import ANALYSIS_TARGET_FPS, FRAME_DISPLAY_WIDTH, FRAME_JPEG_QUALITY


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


# Queued instead of a frame so the worker can tell "clip finished" from "no frame yet".
_SOURCE_ENDED = object()


class StreamWorker:
    """Runs one video source until it stops, fails or reaches the end.

    Two daemon threads: ``_read_loop`` walks the source as fast as the decoder
    allows and ``_run`` scores the freshest queued frame. When inference is
    slower than the source, the queue drops the oldest unread frames, which
    keeps the displayed clip moving instead of piling up a backlog.
    """

    QUEUE_DEPTH = 8
    MAX_PENDING = 240
    MAX_CONSECUTIVE_READ_FAILURES = 25  # webcams hiccup; tolerate short gaps before giving up

    def __init__(self, source, processor, zone, *, confidence: float = 0.35,
                 source_label: str = "LIVE YOLO (REAL CAMERA)", approach_provider=None,
                 analysis_fps: float | None = ANALYSIS_TARGET_FPS):
        self.source = source
        self.processor = processor
        self.zone = [tuple(point) for point in zone]
        self.confidence = float(confidence)
        self.source_label = source_label
        self.approach_provider = approach_provider
        # Cap the scored frame rate. Watching a clip does not need 30 inferences a second;
        # on a laptop CPU this is the difference between a smooth video and a stuttering one.
        self.analysis_fps = analysis_fps
        self.error: str | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._frames: queue.Queue = queue.Queue(maxsize=self.QUEUE_DEPTH)
        self._source_error: str | None = None
        self._pending: list[FrameRecord] = []
        self._snapshot = Snapshot()
        self._running = False
        self._thread: threading.Thread | None = None
        self._reader: threading.Thread | None = None
        self._fps = 0.0
        self._frames_seen = 0
        self._loops = 0
        self._last_process = 0.0

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        with self._lock:
            self._running = True
        self._reader = threading.Thread(target=self._read_loop, name="crossing-reader", daemon=True)
        self._reader.start()
        self._thread = threading.Thread(target=self._run, name="crossing-stream", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        """Ask both threads to stop and wait for the current frame to finish."""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout)
        reader = self._reader
        if reader is not None and reader.is_alive():
            reader.join(1.0)
        with self._lock:
            self._running = False
        self._release_source()

    def _release_source(self) -> None:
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
            return Snapshot(latest.jpeg, latest.record, self._fps, self._frames_seen,
                            self.running)

    # ------------------------------------------------------------------ reader
    def _read_loop(self) -> None:
        logger = get_logger("monitoring.stream_worker")
        failures = 0
        try:
            while not self._stop.is_set():
                ok, frame = self.source.read()
                if not ok:
                    failures += 1
                    is_file = bool(getattr(self.source, "is_file", False))
                    looping = bool(getattr(self.source, "loop", False))
                    # A looping file must never end on a single failed read: after the
                    # internal loop-wrap seek (CAP_PROP_POS_FRAMES) some decoders return
                    # one bad frame before recovering. Ending there froze uploaded
                    # videos. Only a non-looping file (true EOF) ends immediately.
                    if is_file and not looping:
                        self._source_error = self.source.description
                        self._signal_end(logger)
                        break
                    if failures >= self.MAX_CONSECUTIVE_READ_FAILURES:
                        self._source_error = self.source.description
                        self._signal_end(logger)
                        break
                    logger.info("transient read failure %d/%d (source keeps retrying)",
                                failures, self.MAX_CONSECUTIVE_READ_FAILURES)
                    time.sleep(0.05)
                    continue
                failures = 0
                self._offer_frame(frame)
        except Exception as exc:
            self._source_error = f"Video capture failed: {type(exc).__name__}: {exc}"
            logger.exception("video reader stopped")
            self._signal_end(logger)

    def _signal_end(self, logger) -> None:
        """Tell the worker the source finished; retried because the queue may be full."""
        while not self._stop.is_set():
            try:
                self._frames.put(_SOURCE_ENDED, timeout=0.25)
                break
            except queue.Full:
                continue

    def _offer_frame(self, frame) -> None:
        """Hand the frame to the worker, dropping the oldest only when it truly cannot keep up.

        The short wait lets the queue drain when the worker is merely a burst
        behind, so a fast pipeline never loses frames; when the worker is
        genuinely slower than the source the wait expires and the oldest frame
        is dropped instead, which keeps the clip playing at its own pace.
        """
        try:
            self._frames.put(frame, timeout=0.02)
        except queue.Full:
            try:
                self._frames.get_nowait()
            except queue.Empty:
                pass
            try:
                self._frames.put_nowait(frame)
            except queue.Full:  # pragma: no cover - another reader beat us to it
                pass

    # ------------------------------------------------------------------ worker
    def _run(self) -> None:
        logger = get_logger("monitoring.stream_worker")
        try:
            while not self._stop.is_set():
                try:
                    item = self._frames.get(timeout=0.25)
                except queue.Empty:
                    continue
                if item is _SOURCE_ENDED:
                    self.error = self._source_error or self.source.description
                    logger.warning("worker stopping: %s", self.error)
                    break
                if self._stop.is_set():
                    break
                self._hold_analysis_rate()
                self._reset_on_loop()
                approach, approach_source, sensor = self._approach()
                result = self.processor.process(
                    item, self.zone, confidence=self.confidence, approach=approach,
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
            self._stop.set()  # the pipeline is over: the reader must not keep decoding
            with self._lock:
                self._running = False
            self._release_source()

    def _hold_analysis_rate(self) -> None:
        """Pause between inferences so analysis never runs flat out for nothing.

        The reader keeps playing the clip at real speed; this only slows the scoring
        thread to ``analysis_fps``. Waiting on the stop event keeps Stop responsive.
        """
        if not self.analysis_fps or self.analysis_fps <= 0:
            return
        interval = 1.0 / float(self.analysis_fps)
        wait = self._last_process + interval - time.monotonic()
        if wait > 0:
            self._stop.wait(min(wait, 0.5))
        self._last_process = time.monotonic()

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
            self._frames_seen += 1
            self._snapshot = Snapshot(jpeg, record, self._fps, self._frames_seen, True)
            self._pending.append(record)
            if len(self._pending) > self.MAX_PENDING:
                del self._pending[: len(self._pending) - self.MAX_PENDING]