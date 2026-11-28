"""Webcam and video-file capture with readable failures and file looping."""

from __future__ import annotations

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
        self.loop = True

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
            self.path = str(source)
            self.frames = 0
            self.description = f"Playing {label}" if self.is_file else f"Webcam {source} open"
            return True
        except Exception as exc:
            self.capture = None
            self.description = f"Video source error: {exc}"
            return False

    def read(self):
        if not self.active:
            return False, None
        ok, frame = self.capture.read()
        if ok:
            self.frames += 1
            return True, frame
        if self.is_file and self.loop:
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.capture.read()
            if ok:
                self.frames += 1
                return True, frame
        self.description = (
            "End of video reached." if self.is_file else "The webcam stopped returning frames."
        )
        return False, None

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
        self.description = "No video source open."
