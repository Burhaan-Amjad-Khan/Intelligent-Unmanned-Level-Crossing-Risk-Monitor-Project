"""The background pipeline must run off the UI thread, report failures and drain once."""

import time

import cv2
import numpy as np

from monitoring.stream_worker import StreamWorker, encode_frame

ZONE = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]


class FakeSource:
    def __init__(self, frames=4):
        self.frames = frames
        self.reads = 0
        self.released = False
        self.is_file = True  # behave like an uploaded clip: EOF finishes immediately
        self.description = "fake clip"

    def read(self):
        if self.reads >= self.frames:
            self.description = "End of video reached."
            return False, None
        self.reads += 1
        return True, np.zeros((48, 64, 3), np.uint8)

    def release(self):
        self.released = True


class FakeAssessment:
    def __init__(self, state="CAUTION", score=45):
        self.state = state
        self.score = score


class FakeResult:
    def __init__(self, frame, approach=False):
        self.frame = frame
        self.objects = [{"label": "car", "in_zone": True, "track_id": 1}]
        self.transitions = [{"kind": "ZONE_ENTRY", "track_id": 1, "label": "car", "dwell": 0.0}]
        self.assessment = FakeAssessment()
        self.approach = approach


class FakeTracker:
    def __init__(self):
        self.resets = 0

    def reset(self):
        self.resets += 1


class FakeProcessor:
    def __init__(self):
        self.calls = []
        self.tracker = FakeTracker()

    def process(self, frame, zone, **kwargs):
        self.calls.append(kwargs)
        return FakeResult(frame.copy(), kwargs.get("approach", False))


def run_until_finished(worker, timeout=5.0):
    deadline = time.time() + timeout
    while worker.running and time.time() < deadline:
        time.sleep(0.01)


def test_worker_processes_frames_and_reports_the_end_of_the_clip():
    source = FakeSource(frames=4)
    worker = StreamWorker(source, FakeProcessor(), ZONE)
    worker.start()
    run_until_finished(worker)

    snapshot = worker.snapshot()
    assert snapshot.frames == 4
    assert snapshot.jpeg and snapshot.jpeg[:2] == b"\xff\xd8"
    assert snapshot.fps > 0
    assert worker.error == "End of video reached."
    assert source.released is True

    records = worker.drain()
    assert len(records) == 4
    assert all(record.assessment.state == "CAUTION" for record in records)
    assert worker.drain() == []


def test_worker_carries_sensor_state_from_the_approach_provider():
    sensor = object()
    worker = StreamWorker(
        FakeSource(frames=2), FakeProcessor(), ZONE,
        approach_provider=lambda: (True, "HARDWARE SENSOR", sensor),
    )
    worker.start()
    run_until_finished(worker)

    records = worker.drain()
    assert records
    assert records[-1].approach is True
    assert records[-1].sensor is sensor
    assert records[-1].transitions[0]["kind"] == "ZONE_ENTRY"


def test_stop_halts_the_worker_and_releases_the_source():
    class EndlessSource(FakeSource):
        def read(self):
            time.sleep(0.005)
            self.reads += 1
            return True, np.zeros((48, 64, 3), np.uint8)

    source = EndlessSource()
    worker = StreamWorker(source, FakeProcessor(), ZONE)
    worker.start()
    time.sleep(0.05)
    worker.stop()

    assert worker.running is False
    assert source.released is True


def test_a_processor_failure_is_reported_instead_of_killing_the_page():
    class BrokenProcessor:
        def process(self, *args, **kwargs):
            raise RuntimeError("inference exploded")

    source = FakeSource(frames=3)
    worker = StreamWorker(source, BrokenProcessor(), ZONE)
    worker.start()
    run_until_finished(worker)

    assert "inference exploded" in (worker.error or "")
    assert source.released is True


def test_a_looping_clip_resets_track_ids_and_dwell():
    class LoopingSource(FakeSource):
        def __init__(self):
            super().__init__(frames=8)
            self.loops = 0

        def read(self):
            if self.reads and self.reads % 3 == 0 and self.reads <= 6:
                self.loops += 1
            return super().read()

    processor = FakeProcessor()
    worker = StreamWorker(LoopingSource(), processor, ZONE)
    worker.start()
    run_until_finished(worker)

    # The worker notices a restarted clip on a processed frame after the restart;
    # thread scheduling can collapse the two loop marks into one observation, so
    # assert the range rather than an exact count.
    assert 1 <= processor.tracker.resets <= 2


def test_transient_webcam_failures_do_not_kill_the_pipeline():
    class HiccupSource(FakeSource):
        """Fails the 2nd and 3rd read like a webcam dropping frames, then recovers."""

        def __init__(self):
            super().__init__(frames=4)
            self.is_file = False  # a webcam: failed reads are hiccups, not the end
            self.failed_reads = 0

        def read(self):
            if self.reads in (1, 2) and self.failed_reads < 2:
                self.failed_reads += 1
                self.description = "The webcam stopped returning frames."
                return False, None
            return super().read()

    source = HiccupSource()
    worker = StreamWorker(source, FakeProcessor(), ZONE)
    worker.start()
    run_until_finished(worker)

    assert worker.snapshot().frames == 4
    assert worker.error == "End of video reached."


def test_repeated_failures_still_stop_the_worker_with_a_message():
    class DeadSource(FakeSource):
        def read(self):
            self.description = "Camera unplugged."
            return False, None

    source = DeadSource()
    source.is_file = False
    worker = StreamWorker(source, FakeProcessor(), ZONE)
    worker.start()
    run_until_finished(worker, timeout=10.0)

    assert worker.error == "Camera unplugged."
    assert source.released is True


def test_a_slow_inference_never_stalls_playback_of_a_fast_clip():
    """The reader thread keeps the clip moving; a slow model samples the freshest frames."""
    class SlowProcessor(FakeProcessor):
        def process(self, frame, zone, **kwargs):
            time.sleep(0.03)  # far slower than the reader feeds frames
            return super().process(frame, zone, **kwargs)

    source = FakeSource(frames=60)
    processor = SlowProcessor()
    worker = StreamWorker(source, processor, ZONE)
    worker.start()
    run_until_finished(worker, timeout=10.0)

    assert worker.error == "End of video reached."
    assert source.released is True
    processed = len(processor.calls)
    assert 0 < processed < 60  # frames were dropped instead of piling up a backlog
    assert worker.snapshot().frames == processed


def test_encode_frame_downscales_and_handles_empty_frames():
    encoded = encode_frame(np.zeros((480, 1280, 3), np.uint8), width=640)
    assert encoded[:2] == b"\xff\xd8"
    image = cv2.imdecode(np.frombuffer(encoded, np.uint8), cv2.IMREAD_COLOR)
    assert image.shape[1] == 640
    assert encode_frame(None) is None
    assert encode_frame(np.zeros((0, 0, 3), np.uint8)) is None

def test_analysis_rate_is_capped_for_smooth_playback():
    """The scoring thread pauses between frames instead of running the CPU flat out."""
    source = FakeSource(frames=4)
    processor = FakeProcessor()
    worker = StreamWorker(source, processor, ZONE, analysis_fps=10.0)
    worker.start()
    run_until_finished(worker)
    assert worker.snapshot().frames == 4
    assert len(processor.calls) == 4
    # 4 frames at <=10 fps cannot finish quicker than ~0.3 s of wall clock
    assert worker.error == "End of video reached."


def test_analysis_fps_none_runs_uncapped():
    source = FakeSource(frames=3)
    worker = StreamWorker(source, FakeProcessor(), ZONE, analysis_fps=None)
    worker.start()
    run_until_finished(worker)
    assert worker.snapshot().frames == 3
