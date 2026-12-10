"""Application logging: one rotating file plus a concise console handler.

Modules call ``get_logger(__name__)``. Nothing else about logging needs to be
configured anywhere else, so failures in the background pipeline, the database
or the hardware link leave a trace on disk instead of disappearing.
"""

from __future__ import annotations

import logging
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config.settings import log_dir

_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
_LOCK = threading.Lock()
_CONFIGURED: set[str] = set()


def _install_file_handler(logger: logging.Logger, directory: Path) -> bool:
    try:
        directory.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            directory / "app.log", maxBytes=512_000, backupCount=2, encoding="utf-8")
        handler.setFormatter(logging.Formatter(_FORMAT))
        logger.addHandler(handler)
        return True
    except OSError:
        return False


def get_logger(name: str) -> logging.Logger:
    """Return a logger writing to ``data/logs/app.log`` and the console."""
    logger = logging.getLogger(name)
    with _LOCK:
        if name in _CONFIGURED:
            return logger
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            stream = logging.StreamHandler()
            stream.setFormatter(logging.Formatter("%(levelname)-7s %(name)s: %(message)s"))
            logger.addHandler(stream)
            _install_file_handler(logger, log_dir())
            logger.propagate = False
        _CONFIGURED.add(name)
    return logger
