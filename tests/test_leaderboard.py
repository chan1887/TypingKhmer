"""Tests for the Top 1..10,000+ student leaderboard ranking and virtualized table model."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.leaderboard import (
    RankEntry,
    build_leaderboard,
    filter_entries,
    format_rank,
    rank_of_user,
    sort_entries,
)
from src.leaderboard_dialog import LeaderboardDialog, LeaderboardTableModel
from src.lessons import get_lesson_by_id
from src.typing_engine import TypingSession
from src.user_store import UserStore


class _Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t

    def step(self, dt: float) -> None:
        self.t += dt


def _finish(pstore, lesson_id: str, dt: float) -> None:
    lesson = get_lesson_by_id(lesson_id)
    assert lesson is not None
    clk = _Clock()
    sess = TypingSession(lesson, zwsp_on_space=(lesson.language == "kh"), clock=clk)
    for st in sess.steps:
        sess.submit_key(st.key_id, st.layer)
        clk.step(dt)
    pstore.record_summary(sess.summary())


class TestLeaderboardRanking(unittest.TestCase):
    def test_ranking_tiebreakers_and_scopes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            a = ustore.create_user("Alice")
            b = ustore.create_user("Bob")
            c = ustore.create_user("Chan")

            # Alice: 1 KH + 1 EN (fast) -> 6 stars overall
            ap = ustore.progress_store_for(a.user_id)
            _finish(ap, "kh-01", 0.25)
            _finish(ap, "en-01", 0.20)

            # Bob: 2 EN (slower) -> 6 stars in EN, 0 in KH
            bp = ustore.progress_store_for(b.user_id)
            _finish(bp, "en-01", 0.30)
            _finish(bp, "en-02", 0.30)

            # Chan: 2 KH -> 6 stars in KH, 0 in EN
            cp = ustore.progress_store_for(c.user_id)
            _finish(cp, "kh-01", 0.35)
            _finish(cp, "kh-02", 0.35)

            overall = build_leaderboard(ustore, scope="all")
            self.assertEqual([e.rank for e in overall], [1, 2, 3])
            # All 3 have 6 stars & 2 lessons -> tie-break by best WPM (Alice fastest)
            self.assertEqual(overall[0].user_id, a.user_id)

            kh_only = build_leaderboard(ustore, scope="kh")
            self.assertEqual(kh_only[0].user_id, c.user_id)
            self.assertEqual(kh_only[-1].user_id, b.user_id)

            en_only = build_leaderboard(ustore, scope="en")
            self.assertEqual(en_only[0].user_id, b.user_id)
            self.assertEqual(en_only[-1].user_id, c.user_id)

            self.assertEqual(len(build_leaderboard(ustore, limit=2)), 2)
            self.assertEqual(rank_of_user(overall, a.user_id).rank, 1)  # type: ignore[union-attr]

    def test_format_and_filter_preserve_true_rank(self) -> None:
        self.assertEqual(format_rank(1), "Top 1")
        self.assertEqual(format_rank(10000), "Top 10,000")

        entries = sort_entries([
            RankEntry(0, f"u{i}", f"Student {i}", "cat", 10000 - i, 1, 12, 1, 10, 40.0, 96.0)
            for i in range(1, 505)
        ])
        self.assertEqual([e.rank for e in filter_entries(entries, "500")][:1], [500])
        self.assertEqual([e.rank for e in filter_entries(entries, "#500")], [500])
        self.assertEqual([e.rank for e in filter_entries(entries, "Top 500")], [500])
        hits = filter_entries(entries, "Student 42")
        self.assertTrue(any(e.rank == 42 for e in hits))


class TestLeaderboardScaleAndDialog(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_ten_thousand_rows_virtualized_model_and_dialog(self) -> None:
        entries = sort_entries([
            RankEntry(
                rank=0,
                user_id=f"id-{i}",
                name=f"Student {i}",
                avatar_id="cat",
                stars=10001 - i,
                kh_done=i % 13,
                kh_total=12,
                en_done=i % 11,
                en_total=10,
                best_wpm=20.0 + (i % 60),
                avg_accuracy=95.0,
            )
            for i in range(1, 10001)
        ])
        self.assertEqual(len(entries), 10000)
        self.assertEqual(entries[0].rank, 1)
        self.assertEqual(entries[9999].rank, 10000)

        model = LeaderboardTableModel(entries, active_user_id="id-10000")
        self.assertEqual(model.rowCount(), 10000)
        self.assertEqual(
            model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole),
            "Top 1",
        )
        self.assertEqual(
            model.data(model.index(9999, 0), Qt.ItemDataRole.DisplayRole),
            "Top 10,000",
        )
        self.assertEqual(model.row_of_user("id-10000"), 9999)

        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            dlg = LeaderboardDialog(ustore, precomputed_entries=entries)
            try:
                self.assertEqual(dlg.model.rowCount(), 10000)
                dlg.search_edit.setText("Top 10,000")
                self.assertEqual(dlg.model.rowCount(), 1)
                self.assertEqual(
                    dlg.model.data(dlg.model.index(0, 1), Qt.ItemDataRole.DisplayRole),
                    "Student 10000",
                )
            finally:
                dlg.close()


if __name__ == "__main__":
    unittest.main()
