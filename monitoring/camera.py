import os

import cv2

from config.settings import is_cloud


class VideoSource:
    def __init__(self):
        self.capture = None
        self.description = "Stopped"
        self.source = None

    def open(self, source):
        self.release()
        try:
            if isinstance(source, int) or (isinstance(source, str) and source.isdigit()):
                if is_cloud() or os.getenv("DISABLE_WEBCAM", "").lower() in {"1", "true", "yes"}:
                    self.description = (
                        "Webcam is not available on Streamlit Cloud. Upload a video file instead, "
                        "or run locally with a connected camera."
                    )
                    return False
                source = int(source)
            self.capture = cv2.VideoCapture(source)
            if self.capture is None or not self.capture.isOpened():
                self.release()
                self.description = f"Unable to open source: {source}"
                return False
            self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.source = source
            self.description = f"Active: {source}"
            return True
        except Exception as exc:
            self.description = f"Source error: {exc}"
            return False

    def read(self):
        if self.capture is None:
            return False, None
        ok, frame = self.capture.read()
        if not ok:
            self.description = "End of stream or frame-read error"
        return ok, frame

    def release(self):
        if self.capture is not None:
            try:
                self.capture.release()
            except Exception:
                pass
        self.capture = None
        self.source = None
        self.description = "Stopped"
