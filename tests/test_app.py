"""Tests for shared keyboard modifier/shortcut helpers."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from src.key_input import event_fallback_char, is_shortcut_chord


def _make_key_event(
    key: Qt.Key,
    modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier,
    text: str = "",
) -> QKeyEvent:
    return QKeyEvent(QEvent.Type.KeyPress, key, modifiers, text)


class TestKeyInputHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_shortcut_chord_detection(self) -> None:
        self.assertTrue(
            is_shortcut_chord(
                _make_key_event(Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier, "c")
            )
        )
        self.assertTrue(
            is_shortcut_chord(
                _make_key_event(Qt.Key.Key_F4, Qt.KeyboardModifier.AltModifier, "")
            )
        )
        self.assertTrue(
            is_shortcut_chord(
                _make_key_event(Qt.Key.Key_Q, Qt.KeyboardModifier.MetaModifier, "q")
            )
        )
        # Ctrl+Alt (AltGr chord on Windows) must NOT be bypassed as a shortcut.
        self.assertFalse(
            is_shortcut_chord(
                _make_key_event(
                    Qt.Key.Key_O,
                    Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier,
                    "",
                )
            )
        )
        self.assertFalse(is_shortcut_chord(_make_key_event(Qt.Key.Key_K, text="k")))
        self.assertFalse(
            is_shortcut_chord(
                _make_key_event(Qt.Key.Key_K, Qt.KeyboardModifier.ShiftModifier, "K")
            )
        )

    def test_fallback_char_extraction(self) -> None:
        self.assertEqual(event_fallback_char(_make_key_event(Qt.Key.Key_A, text="a")), "A")
        self.assertEqual(event_fallback_char(_make_key_event(Qt.Key.Key_Exclam, text="!")), "!")
        self.assertEqual(event_fallback_char(_make_key_event(Qt.Key.Key_Return)), "")


if __name__ == "__main__":
    unittest.main()
