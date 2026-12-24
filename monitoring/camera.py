"""Webcam and video-file capture with readable failures and file looping."""

from __future__ import annotations

import time
from pathlib import Path

import cv2

from config.settings import is_cloud

VIDEO_SUFFIXES = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


class VideoSource:
    def __init__(self):
        self.capture = None
        self.description = "No video source open."
        self.path: str | None = None
        self.is_file = False
        self.frames = 0
        self.loops = 0
        self.loop = True
        self.fps = 0.0
        self._last_read: float | None = None
        self._due: float | None = None

    @property
    def active(self) -> bool:
        return self.capture is not None and self.capture.isOpened()

    def open(self, source, loop: bool = True) -> bool:
        self.release()
        self.loop = loop
        try:
            if isinstance(source, str) and source.isdigit():
                source = int(source)
            if isinstance(source, int):
                if is_cloud():
                    self.description = (
                        "A hosted app cannot open a webcam. Upload a video file or use the demo scene."
                    )
                    return False
                label = f"webcam {source}"
            else:
                path = Path(str(source)).expanduser()
                if not path.exists():
                    self.description = f"Video file not found: {path}"
                    return False
                if path.suffix.lower() not in VIDEO_SUFFIXES:
                    self.description = (
                        f"Unsupported file type '{path.suffix}'. Use MP4, AVI, MOV, MKV or WEBM."
                    )
                    return False
                source, self.is_file, label = str(path), True, path.name

            self.capture = cv2.VideoCapture(source)
            if not self.capture or not self.capture.isOpened():
                self.capture = None
                self.description = (
                    f"Could not open {label}. The camera may be in use, or the file may use an "
                    "unsupported codec (try re-encoding to H.264 MP4)."
                )
                return False
            self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            reported_fps = float(self.capture.get(cv2.CAP_PROP_FPS) or 0)
            self.fps = reported_fps if 1.0 <= reported_fps <= 120.0 else 0.0
            self.path = str(source)
            self.frames = 0
            self.loops = 0
            self._last_read = None
            self._due = None
            self.description = f"Playing {label}" if self.is_file else f"Webcam {source} open"
            return True
        except Exception as exc:
            self.capture = None
            self.description = f"Video source error: {exc}"
            return False

    def read(self):
        if not self.active:
            return False, None
        if self.is_file:
            self._hold_frame_rate()
            self._skip_to_wall_clock()
        ok, frame = self.capture.read()
        if ok:
            self.frames += 1
            self._last_read = time.monotonic()
            return True, frame
        if self.is_file and self.loop:
            # Some decoders return a bad frame right after an absolute seek; retry the
            # read before deciding the clip is over, and re-open the file if the seek
            # itself failed (uploaded clips occasionally land in a broken decode state).
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.loops += 1
            ok, frame = self.capture.read()
            if ok:
                self.frames += 1
                self._last_read = time.monotonic()
                return True, frame
            if self.capture.get(cv2.CAP_PROP_POS_FRAMES) <= 0 and self.path:
                path = self.path
                if self.open(path, loop=True):
                    ok, frame = self.capture.read()
                    if ok:
                        self.frames += 1
                        self._last_read = time.monotonic()
                        return True, frame
        self.description = (
            "End of video reached." if self.is_file else "The webcam stopped returning frames."
        )
        return False, None

    def _hold_frame_rate(self) -> None:
        """Hold a recorded clip to its real frame rate while the reader is ahead of schedule.

        Without this the reader thread decodes as fast as the CPU allows and floods the
        pipeline with frames the analyser then has to drop, which reads as a video that
        races and stutters. Sleeping until the next frame slot keeps playback at 1x and
        cuts wasted decode work — decisive for heavy 4K uploads.
        """
        if self.fps <= 0:
            return
        now = time.monotonic()
        if self._due is None:
            self._due = now + 1.0 / self.fps  # the following frame is due one slot later
            return
        if now < self._due:
            time.sleep(min(self._due - now, 0.5))
            now = time.monotonic()
        # Re-anchor when far behind (UI pauses, debugger, …) instead of bursting to catch up.
        self._due = max(self._due + 1.0 / self.fps, now - 0.5)

    def _skip_to_wall_clock(self) -> None:
        """Drop frames so a recorded clip plays at its real speed, not one frame per tick."""
        if self.fps <= 0 or self._last_read is None:
            return
        behind = int((time.monotonic() - self._last_read) * self.fps) - 1
        for _ in range(max(0, min(behind, 90))):
            if not self.capture.grab():
                break

    def release(self) -> None:
        if self.capture is not None:
            try:
                self.capture.release()
            except Exception:
                pass
        self.capture = None
        self.path = None
        self.is_file = False
        self.frames = 0
        self.loops = 0
        self.fps = 0.0
        self._last_read = None
        self._due = None
        self.description = "No video source open."