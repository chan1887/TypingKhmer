"""Local JSON persistence for student typing progress and weak keys."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from src.lessons import LanguageCode
from src.paths import DEFAULT_DATA_DIR
from src.typing_engine import SessionSummary

DEFAULT_PROGRESS_PATH = DEFAULT_DATA_DIR / "progress.json"


def _empty_state() -> dict[str, Any]:
    return {"lessons": {}, "weak_keys": {"kh": {}, "en": {}}}


class ProgressStore:
    """Stores per-lesson best scores and accumulated weak-key error counts."""

    def __init__(self, path: Path = DEFAULT_PROGRESS_PATH) -> None:
        self.path = path
        self._data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return _empty_state()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValueError):
            return _empty_state()
        if not isinstance(raw, dict):
            return _empty_state()
        raw.setdefault("lessons", {})
        raw.setdefault("weak_keys", {"kh": {}, "en": {}})
        raw["weak_keys"].setdefault("kh", {})
        raw["weak_keys"].setdefault("en", {})
        return raw

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self._data, indent=2, ensure_ascii=False)
        fd, tmp_name = tempfile.mkstemp(
            prefix=".progress-", suffix=".tmp", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp_name, self.path)
        except OSError:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass

    def record_summary(self, summary: SessionSummary) -> dict[str, Any]:
        """Update best metrics for a lesson and merge weak-key counts."""
        lessons = self._data["lessons"]
        entry = dict(lessons.get(summary.lesson_id, {}))
        entry["attempts"] = int(entry.get("attempts", 0)) + 1
        entry["best_wpm"] = max(float(entry.get("best_wpm", 0.0)), round(summary.wpm, 1))
        entry["best_cpm"] = max(float(entry.get("best_cpm", 0.0)), round(summary.cpm, 1))
        entry["best_accuracy"] = max(
            float(entry.get("best_accuracy", 0.0)), round(summary.accuracy, 1)
        )
        entry["stars"] = max(int(entry.get("stars", 0)), summary.stars)
        lessons[summary.lesson_id] = entry

        weak = self._data["weak_keys"].setdefault(summary.language, {})
        for key_id, count in summary.weak_keys:
            weak[key_id] = int(weak.get(key_id, 0)) + count

        self._save()
        return entry

    def lesson_stats(self, lesson_id: str) -> dict[str, Any]:
        return dict(self._data["lessons"].get(lesson_id, {}))

    def top_weak_keys(self, language: LanguageCode, limit: int = 6) -> list[str]:
        weak: dict[str, int] = self._data["weak_keys"].get(language, {})
        ordered = sorted(weak.items(), key=lambda pair: pair[1], reverse=True)
        return [key_id for key_id, count in ordered[:limit] if count > 0]

    def reset_language(self, language: LanguageCode) -> None:
        prefix = f"{language}-"
        self._data["lessons"] = {
            lid: val
            for lid, val in self._data["lessons"].items()
            if not lid.startswith(prefix)
        }
        self._data["weak_keys"][language] = {}
        self._save()
