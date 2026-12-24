"""Sample-clip bundling: parts decode to the fingerprinted MP4 exactly once."""

import base64
import hashlib
from pathlib import Path

import pytest

from config import settings


def test_bundled_sample_parts_decode_to_the_fingerprinted_clip(tmp_path, monkeypatch):
    raw = b"fake mp4 payload" * 64
    digest = hashlib.md5(raw).hexdigest()
    assets = tmp_path / "assets"
    assets.mkdir()
    data_root = tmp_path / "data"
    (assets / "sample_crossing.mp4.b64.001").write_text(
        base64.b64encode(raw).decode("ascii"), encoding="ascii")
    (assets / "sample_crossing.md5").write_text(digest, encoding="ascii")

    import monitoring.sample_clip as module
    monkeypatch.setattr(module, "SAMPLE_CLIP_PARTS",
                        tuple(sorted(assets.glob("sample_crossing.mp4.b64.*"))), raising=False)
    monkeypatch.setattr(module, "ASSETS_DIR", assets, raising=False)
    monkeypatch.setattr(module, "data_dir", lambda: data_root, raising=False)
    monkeypatch.setattr(module, "_MEMO", None, raising=False)
    monkeypatch.setattr("config.settings.data_dir", lambda: data_root)

    resolved = module.sample_clip_path()
    assert resolved is not None
    assert resolved.read_bytes() == raw


def test_missing_clip_returns_none(tmp_path, monkeypatch):
    import monitoring.sample_clip as module
    monkeypatch.setattr(module, "ASSETS_DIR", tmp_path / "empty", raising=False)
    monkeypatch.setattr(module, "SAMPLE_CLIP_PARTS", (), raising=False)
    monkeypatch.setattr(module, "_MEMO", None, raising=False)
    assert module.sample_clip_path() is None


def test_repository_ships_the_sample_clip_assets():
    # The real project folder must carry the encoded clip so the sidebar button works.
    parts = settings.SAMPLE_CLIP_PARTS
    fingerprint = Path(__file__).resolve().parents[1] / "assets" / "sample_crossing.md5"
    if not parts:
        pytest.skip("sample assets not present in this checkout")
    assert fingerprint.exists()
    raw = base64.b64decode("".join(part.read_text(encoding="ascii")
                                   .strip() for part in parts), validate=True)
    assert hashlib.md5(raw).hexdigest() == fingerprint.read_text(encoding="ascii").strip()


def test_raw_clip_in_assets_is_used_directly(tmp_path, monkeypatch):
    import monitoring.sample_clip as module
    assets = tmp_path / "assets"
    assets.mkdir()
    clip = assets / "sample_crossing.mp4"
    clip.write_bytes(b"RAWMP4DATA")
    monkeypatch.setattr(module, "ASSETS_DIR", assets, raising=False)
    monkeypatch.setattr(module, "SAMPLE_CLIP_PARTS", (), raising=False)
    monkeypatch.setattr(module, "_MEMO", None, raising=False)
    resolved = module.sample_clip_path()
    assert resolved == clip
