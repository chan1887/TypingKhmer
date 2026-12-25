"""Tests for the bilingual Typing Tutor curriculum, engine, progress store, and UI."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from src.lessons import (
    FINGER_BY_KEY_ID,
    Lesson,
    get_lessons,
    tokenize_text,
)
from src.main_window import MainWindow
from src.nida_layout import ALL_KEYS
from src.progress_store import ProgressStore
from src.typing_engine import TypingSession, build_weak_key_drill
from src.user_store import UserStore


class _FakeClock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestLessonsAndTokenization(unittest.TestCase):
    def test_every_key_has_finger_assignment(self) -> None:
        for mapping in ALL_KEYS:
            self.assertIn(mapping.key_id, FINGER_BY_KEY_ID)

    def test_all_lessons_roundtrip_without_dropped_chars(self) -> None:
        for lang in ("kh", "en"):
            lessons = get_lessons(lang)  # type: ignore[arg-type]
            self.assertGreaterEqual(len(lessons), 10)
            for lesson in lessons:
                steps = tokenize_text(lesson.text, lesson.language, zwsp_on_space=False)
                reconstructed = "".join(step.output for step in steps)
                self.assertEqual(
                    reconstructed,
                    lesson.text,
                    msg=f"Lesson {lesson.lesson_id} had unmapped characters",
                )

    def test_khmer_compound_vowels_match_as_single_keystep(self) -> None:
        cases = {
            "កាំ": [("k", "normal"), ("a", "shift")],
            "នេះ": [("n", "normal"), ("v", "shift")],
            "នោះ": [("n", "normal"), ("semicolon", "shift")],
            "សុំ": [("s", "normal"), ("comma", "normal")],
            "ចុះ": [("c", "normal"), ("comma", "shift")],
            "ខ្មែរ": [
                ("x", "normal"),
                ("j", "normal"),
                ("m", "normal"),
                ("e", "shift"),
                ("r", "normal"),
            ],
        }
        for word, expected in cases.items():
            steps = tokenize_text(word, "kh", zwsp_on_space=False)
            actual = [(s.key_id, s.layer) for s in steps]
            self.assertEqual(actual, expected, msg=f"Tokenization mismatch for {word}")

    def test_khmer_space_layer_follows_zwsp_setting(self) -> None:
        s_normal = tokenize_text("ក ល", "kh", zwsp_on_space=False)[1]
        self.assertEqual((s_normal.key_id, s_normal.layer), ("space", "normal"))
        s_zwsp = tokenize_text("ក ល", "kh", zwsp_on_space=True)[1]
        self.assertEqual((s_zwsp.key_id, s_zwsp.layer), ("space", "shift"))


class TestTypingSessionAndProgress(unittest.TestCase):
    def test_guided_session_tracks_accuracy_wpm_and_stars(self) -> None:
        clock = _FakeClock()
        lesson = Lesson("en-t", "en", "Test", "Test", "", "ab cd", target_wpm=10)
        session = TypingSession(lesson, clock=clock)

        self.assertEqual(session.elapsed_seconds(), 0.0)
        self.assertEqual(session.accuracy(), 100.0)

        # Wrong key does not advance cursor and records weak key.
        r1 = session.submit_key("x", "normal")
        self.assertFalse(r1.correct)
        self.assertEqual(session.cursor, 0)
        self.assertEqual(session.errors_by_key["a"], 1)

        # Type the 5-char text in 6 seconds => 10 WPM (50 CPM).
        for key_id in ("a", "b", "space", "c", "d"):
            clock.advance(1.2)
            res = session.submit_key(key_id, "normal")
            self.assertTrue(res.correct)

        self.assertTrue(session.is_complete)
        summary = session.summary()
        self.assertEqual(summary.errors, 1)
        self.assertAlmostEqual(summary.accuracy, (5 / 6) * 100.0, places=1)
        self.assertAlmostEqual(summary.cpm, 50.0, places=1)
        self.assertAlmostEqual(summary.wpm, 10.0, places=1)
        self.assertEqual(summary.stars, 1)  # accuracy < 90%

    def test_perfect_fast_run_earns_three_stars(self) -> None:
        clock = _FakeClock()
        lesson = Lesson("en-3", "en", "Test", "Test", "", "asdfj", target_wpm=12)
        session = TypingSession(lesson, clock=clock)
        for key_id in "asdfj":
            res = session.submit_key(key_id, "normal")
            self.assertTrue(res.correct)
            clock.advance(0.5)
        self.assertGreaterEqual(session.wpm(), 12.0)
        self.assertEqual(session.stars(), 3)

    def test_timeout_ends_sprint_session(self) -> None:
        clock = _FakeClock()
        lesson = Lesson("en-s", "en", "Sprint", "Sprint", "", "abcdef", target_wpm=10)
        session = TypingSession(lesson, time_limit_seconds=5.0, clock=clock)
        session.submit_key("a", "normal")
        clock.advance(6.0)
        self.assertTrue(session.check_timeout())
        self.assertTrue(session.is_complete)
        self.assertAlmostEqual(session.elapsed_seconds(), 5.0, places=2)

    def test_progress_store_roundtrip_and_corrupt_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "progress.json"
            path.write_text("{not-valid-json", encoding="utf-8")
            store = ProgressStore(path)
            self.assertEqual(store.top_weak_keys("kh"), [])

            clock = _FakeClock()
            lesson = Lesson("kh-01", "kh", "1", "Home", "", "កល", target_wpm=5)
            session = TypingSession(lesson, zwsp_on_space=False, clock=clock)
            session.submit_key("s", "normal")  # miss ក
            clock.advance(1.0)
            session.submit_key("k", "normal")
            clock.advance(1.0)
            session.submit_key("l", "normal")
            store.record_summary(session.summary())

            reloaded = ProgressStore(path)
            stats = reloaded.lesson_stats("kh-01")
            self.assertEqual(stats["attempts"], 1)
            self.assertEqual(reloaded.top_weak_keys("kh"), ["k"])

            reloaded.reset_language("kh")
            self.assertEqual(reloaded.lesson_stats("kh-01"), {})
            self.assertEqual(reloaded.top_weak_keys("kh"), [])

    def test_weak_key_drill_builder(self) -> None:
        kh_drill = build_weak_key_drill("kh", ["k", "a", "j"], zwsp_on_space=False)
        self.assertIsNotNone(kh_drill)
        assert kh_drill is not None
        self.assertEqual(kh_drill.language, "kh")
        self.assertTrue(tokenize_text(kh_drill.text, "kh", zwsp_on_space=False))

        en_drill = build_weak_key_drill("en", ["f", "j"])
        self.assertIsNotNone(en_drill)
        assert en_drill is not None
        self.assertEqual(en_drill.language, "en")
        self.assertIsNone(build_weak_key_drill("en", []))


class TestTutorWidgetIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_tutor_switches_languages_and_completes_lesson(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Sok Dara")
            store = ustore.progress_store_for(student.user_id)
            win = MainWindow(user_store=ustore, active_user=student, progress_store=store)
            try:
                self.assertEqual(win.tutor.language, "kh")
                win.tutor.set_language("en")
                self.assertEqual(win.tutor.language, "en")
                assert win.tutor.session is not None

                # Wrong key increments errors without advancing cursor.
                wrong_ev = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Z, Qt.KeyboardModifier.NoModifier, "z")
                win.tutor.keyPressEvent(wrong_ev)
                self.assertEqual(win.tutor.session.errors, 1)
                self.assertEqual(win.tutor.session.cursor, 0)

                # Type the entire first English lesson cleanly.
                for step in list(win.tutor.session.steps):
                    win.tutor._submit_attempt(step.key_id, step.layer)
                self.assertTrue(win.tutor.session.is_complete)
                self.assertFalse(win.tutor._result_card.isHidden())
                self.assertGreaterEqual(store.lesson_stats("en-01")["attempts"], 1)
            finally:
                win.close()

    def test_khmer_tutor_requires_shift_space_for_visible_space(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Sreyleak")
            win = MainWindow(user_store=ustore, active_user=student)
            try:
                self.assertEqual(win.tutor.language, "kh")
                assert win.tutor.session is not None
                # Type first word in kh-01 ("សស")
                win.tutor._submit_attempt("s", "normal")
                win.tutor._submit_attempt("s", "normal")

                step = win.tutor.session.current_step
                assert step is not None
                self.assertEqual((step.key_id, step.layer), ("space", "shift"))
                self.assertEqual(step.shortcut_hint(), "Shift + Space")

                # Plain Space (ZWSP) must be rejected when a visible space is expected.
                win.tutor._submit_attempt("space", "normal")
                self.assertEqual(win.tutor.session.errors, 1)
                self.assertEqual(win.tutor.session.cursor, 2)

                # Shift + Space must advance cleanly.
                win.tutor._submit_attempt("space", "shift")
                self.assertEqual(win.tutor.session.cursor, 3)
            finally:
                win.close()

    def test_opposite_hand_shift_highlight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Dara")
            win = MainWindow(user_store=ustore, active_user=student)
            try:
                kb = win.keyboard
                # Left-hand key 'a' -> highlight Right Shift only.
                kb.set_target_key("a", "shift")
                self.assertEqual(kb._lshift_btn.property("targetMod"), "false")
                self.assertEqual(kb._rshift_btn.property("targetMod"), "true")

                # Right-hand key 'l' -> highlight Left Shift only.
                kb.set_target_key("l", "shift")
                self.assertEqual(kb._lshift_btn.property("targetMod"), "true")
                self.assertEqual(kb._rshift_btn.property("targetMod"), "false")

                # Thumb 'space' -> highlight both Shift keys.
                kb.set_target_key("space", "shift")
                self.assertEqual(kb._lshift_btn.property("targetMod"), "true")
                self.assertEqual(kb._rshift_btn.property("targetMod"), "true")
            finally:
                win.close()

    def test_prompt_renders_single_non_wrapping_line(self) -> None:
        from src.tutor_widget import _build_word_spans_html
        from src.lessons import get_lesson_by_id
        from src.typing_engine import TypingSession

        lesson = get_lesson_by_id("kh-12")
        assert lesson is not None
        session = TypingSession(lesson, zwsp_on_space=True)
        html_out = _build_word_spans_html(session, font_family="Khmer OS Battambang", font_size=24)
        self.assertIn("white-space:nowrap", html_out)
        self.assertNotIn("<br", html_out)


if __name__ == "__main__":
    unittest.main()
