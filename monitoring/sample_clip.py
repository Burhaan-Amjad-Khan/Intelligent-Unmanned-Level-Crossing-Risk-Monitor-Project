"""Built-in sample crossing clip: a real MP4 in ``assets/`` or bundled base64 parts.

Two ways the clip can be present:

1. ``assets/sample_crossing.mp4`` — a raw clip dropped next to the code (the simple
   path for local installs: copy the file into the folder, done).
2. ``assets/sample_crossing.mp4.b64.*`` text parts plus an ``.md5`` fingerprint —
   used when a checkout ships the clip encoded; first use decodes them into the
   writable data folder and later sessions reuse that cache.
"""

from __future__ import annotations

import base64
import hashlib
import tempfile
from pathlib import Path

from config.settings import ASSETS_DIR, SAMPLE_CLIP_PARTS, data_dir

_MEMO: Path | None = None


def sample_clip_path() -> Path | None:
    """Return a playable path for the built-in clip, or ``None`` when it is absent."""
    global _MEMO
    if _MEMO is not None and _MEMO.exists():
        return _MEMO

    # 1) A raw clip sitting in the assets folder is used directly.
    raw = ASSETS_DIR / "sample_crossing.mp4"
    if raw.exists():
        _MEMO = raw
        return raw

    # 2) Encoded parts, decoded once and cached in the writable data folder.
    if not SAMPLE_CLIP_PARTS:
        return None

    fingerprint = ASSETS_DIR / "sample_crossing.md5"
    expected = fingerprint.read_text(encoding="ascii").strip() if fingerprint.exists() else None

    cache = data_dir() / "sample_crossing.mp4"
    if cache.exists():
        if expected is None or _md5(cache) == expected:
            _MEMO = cache
            return cache

    try:
        decoded = base64.b64decode("".join(
            part.read_text(encoding="ascii").strip() for part in SAMPLE_CLIP_PARTS),
            validate=True)
    except Exception:
        return None
    if expected is not None and _md5_bytes(decoded) != expected:
        return None  # a truncated download must never reach the video player

    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(decoded)
        _MEMO = cache
        return cache
    except OSError:
        try:
            fallback = Path(tempfile.gettempdir()) / "crossing_sample_clip.mp4"
            fallback.write_bytes(decoded)
            _MEMO = fallback
            return fallback
        except OSError:
            return None


def _md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _md5_bytes(raw: bytes) -> str:
    return hashlib.md5(raw).hexdigest()
