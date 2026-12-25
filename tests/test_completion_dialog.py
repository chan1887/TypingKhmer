"""Tests for the animated LessonCompleteDialog popup."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.completion_dialog import LessonCompleteDialog
from src.typing_engine import SessionSummary


def _sample_summary(stars: int = 3, errors: int = 0) -> SessionSummary:
    return SessionSummary(
        lesson_id="kh-01",
        language="kh",
        wpm=24.5,
        cpm=122.5,
        accuracy=98.2,
        elapsed_seconds=32.0,
        errors=errors,
        total_steps=40,
        stars=stars,
        weak_keys=[("k", 2)] if errors else [],
    )


class TestLessonCompleteDialog(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_try_again_and_next_lesson_actions(self) -> None:
        dlg = LessonCompleteDialog(_sample_summary(stars=3), lesson_title="Home Row")
        retries: list[bool] = []
        dlg.tryAgainRequested.connect(lambda: retries.append(True))
        dlg.show()
        self.assertIsNotNone(dlg._fade_anim)
        dlg.try_again_btn.click()
        self.assertEqual(dlg.action, "retry")
        self.assertEqual(retries, [True])

        dlg2 = LessonCompleteDialog(_sample_summary(stars=1, errors=3), lesson_title="Home Row")
        nexts: list[bool] = []
        dlg2.nextLessonRequested.connect(lambda: nexts.append(True))
        dlg2.show()
        dlg2.next_lesson_btn.click()
        self.assertEqual(dlg2.action, "next")
        self.assertEqual(nexts, [True])

    def test_counter_animation_reaches_final_stats(self) -> None:
        summary = _sample_summary(stars=2, errors=1)
        dlg = LessonCompleteDialog(summary, lesson_title="Lesson 2")
        dlg.show()
        for _ in range(40):
            dlg._tick_counters()
        self.assertEqual(dlg._wpm_tile.value_lbl.text(), f"{summary.wpm:.1f}")
        self.assertEqual(dlg._acc_tile.value_lbl.text(), f"{summary.accuracy:.1f}%")
        dlg.close()


if __name__ == "__main__":
    unittest.main()
