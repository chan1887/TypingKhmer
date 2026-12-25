"""Tests for the transparent hands overlay, opacity slider, and persistence."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.main_window import MainWindow
from src.user_store import UserStore


class TestHandsOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_hands_overlay_opacity_toggle_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Sok Dara")
            win = MainWindow(user_store=ustore, active_user=student)
            try:
                kb = win.keyboard
                self.assertTrue(kb._hands_overlay.has_assets())
                self.assertTrue(
                    kb._hands_overlay.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                )
                self.assertTrue(kb.hands_visible())
                self.assertEqual(kb.hands_opacity(), 35)
                self.assertEqual(kb.hands_opacity_label.text(), "35%")

                # Adjust slider -> updates opacity, label, and persists to ui_settings.json.
                kb.hands_opacity_slider.setValue(70)
                self.assertEqual(kb.hands_opacity(), 70)
                self.assertEqual(kb.hands_opacity_label.text(), "70%")
                self.assertFalse(kb._hands_overlay.isHidden())

                # Zero opacity hides overlay cleanly.
                kb.hands_opacity_slider.setValue(0)
                self.assertEqual(kb.hands_opacity(), 0)
                self.assertTrue(kb._hands_overlay.isHidden())

                kb.hands_opacity_slider.setValue(60)
                kb.hands_toggle_btn.setChecked(False)
                self.assertFalse(kb.hands_visible())
                self.assertFalse(kb.hands_opacity_slider.isEnabled())
                self.assertTrue(kb._hands_overlay.isHidden())
            finally:
                win.close()

            # Reopening restores saved opacity and visibility.
            win2 = MainWindow(user_store=ustore, active_user=student)
            try:
                self.assertFalse(win2.keyboard.hands_visible())
                self.assertEqual(win2.keyboard.hands_opacity(), 60)
                self.assertEqual(win2.keyboard.hands_opacity_label.text(), "60%")
            finally:
                win2.close()

    def test_active_fingertip_aligns_dead_center_on_every_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Sok Dara")
            win = MainWindow(user_store=ustore, active_user=student)
            win.show()
            win.resize(1120, 740)
            for _ in range(10):
                self.app.processEvents()
            try:
                kb = win.keyboard
                overlay = kb._hands_overlay
                for key_id in (
                    "a", "s", "d", "f", "g", "q", "w", "e", "r", "t",
                    "z", "x", "c", "v", "b", "h", "j", "k", "l", "semicolon",
                    "y", "u", "i", "o", "p", "n", "m", "comma", "period", "slash",
                ):
                    kb.set_target_key(key_id, "normal")
                    overlay.sync_target(key_id, immediate=True)
                    tip = overlay.active_fingertip_pos(key_id)
                    center = kb._buttons[key_id].geometry().center()
                    assert tip is not None
                    self.assertLessEqual(
                        abs(tip.x() - center.x()),
                        1.0,
                        msg=f"X mismatch on {key_id}: tip={tip.x()} center={center.x()}",
                    )
                    self.assertLessEqual(
                        abs(tip.y() - center.y()),
                        1.0,
                        msg=f"Y mismatch on {key_id}: tip={tip.y()} center={center.y()}",
                    )
            finally:
                win.close()


if __name__ == "__main__":
    unittest.main()
