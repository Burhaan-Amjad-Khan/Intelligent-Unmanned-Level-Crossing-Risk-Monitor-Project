import time

import cv2
import numpy as np
import pytest

from monitoring.camera import VideoSource


@pytest.fixture()
def clip(tmp_path):
    path = tmp_path / "clip.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 120))
    for index in range(20):
        frame = np.full((120, 160, 3), index * 10 % 255, np.uint8)
        writer.write(frame)
    writer.release()
    return path


def test_opens_a_clip_and_reports_fps(clip):
    source = VideoSource()
    assert source.open(str(clip)) is True
    assert source.is_file is True
    assert 9.0 <= source.fps <= 11.0
    ok, frame = source.read()
    assert ok and frame.shape == (120, 160, 3)
    source.release()
    assert source.active is False


def test_playback_skips_frames_to_track_wall_clock(clip):
    source = VideoSource()
    source.open(str(clip))
    source.read()
    source._last_read = time.monotonic() - 0.8  # pretend the tick was 0.8 s late
    position_before = source.capture.get(cv2.CAP_PROP_POS_FRAMES)
    ok, _ = source.read()
    assert ok
    assert source.capture.get(cv2.CAP_PROP_POS_FRAMES) - position_before >= 4


def test_clip_loops_at_the_end(clip):
    source = VideoSource()
    source.open(str(clip))
    frames = 0
    while frames < 40:  # clip has 20 frames, so a loop must happen
        ok, _ = source.read()
        assert ok is True
        frames += 1
    source.release()


def test_loop_counter_marks_each_restart(clip):
    source = VideoSource()
    source.open(str(clip))
    for _ in range(25):  # the clip holds 20 frames, so at least one loop must happen
        source.read()
    assert source.loops >= 1
    source.release()
    assert source.loops == 0


def test_missing_file_and_unsupported_extension(tmp_path):
    source = VideoSource()
    assert source.open(str(tmp_path / "nope.mp4")) is False
    assert "not found" in source.description
    text_file = tmp_path / "notes.txt"
    text_file.write_text("x", encoding="utf-8")
    assert source.open(str(text_file)) is False
    assert "Unsupported file type" in source.description


def test_read_without_a_source():
    assert VideoSource().read() == (False, None)

def test_playback_holds_the_clips_real_frame_rate(clip):
    """A fast decode must not race ahead: consecutive reads take at least one frame slot."""
    source = VideoSource()
    source.open(str(clip))
    source.read()
    start = time.monotonic()
    for _ in range(3):     # three more frames need at least two frame slots (with jitter)
        source.read()
    elapsed = time.monotonic() - start
    assert elapsed >= 1.4 / source.fps
    source.release()


def test_pacing_reanchors_after_a_long_pause(clip):
    source = VideoSource()
    source.open(str(clip))
    source.read()
    source._due = time.monotonic() - 5.0   # pretend the reader was blocked for seconds
    start = time.monotonic()
    ok, _ = source.read()
    assert ok
    assert time.monotonic() - start < 0.6  # no burst-sleep to catch up
    source.release()
