"""Centralized resource and persistent-data paths for dev and PyInstaller builds."""

from __future__ import annotations

import sys
from pathlib import Path


def bundle_dir() -> Path:
    """Read-only root containing bundled `assets/` (handles PyInstaller `_MEIPASS`)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent


def app_dir() -> Path:
    """Writable root beside `TypingKhmer.exe` (or project root when run from source)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


ASSETS_DIR: Path = bundle_dir() / "assets"
DEFAULT_DATA_DIR: Path = app_dir() / "data"
