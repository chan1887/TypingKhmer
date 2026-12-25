"""Responsive window-size and dialog-clamp tests across common screen sizes."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.leaderboard_dialog import LeaderboardDialog
from src.main_window import MainWindow
from src.user_dialog import StudentProgressDialog, _ManageStudentsDialog
from src.user_store import UserStore


class TestResponsiveWindows(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def _pump(self) -> None:
        for _ in range(5):
            self.app.processEvents()

    def test_welcome_and_tutor_adapt_across_window_sizes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Sok Dara")
            for name in ("Sreyleak", "Chantha", "Vibol", "Bopha"):
                ustore.create_user(name)

            win = MainWindow(user_store=ustore)
            win.show()
            try:
                # Welcome screen breakpoints: 2 -> 3 -> 4 columns
                for w, h, expected_cols in (
                    (840, 600, 2),
                    (1024, 700, 2),
                    (1366, 768, 4),
                    (1920, 1080, 4),
                ):
                    win.resize(w, h)
                    self._pump()
                    self.assertEqual(win.login_view._last_cols, expected_cols)
                    self.assertLessEqual(win.width(), w + 2)
                    self.assertLessEqual(win.height(), h + 2)

                win.resize(1120, 720)
                self._pump()
                self.assertEqual(win.login_view._last_cols, 3)

                # Tutor screen + responsive keyboard heights + compact header
                win.select_user(student)
                win.tutor._os_layout_provider = lambda: "kh"
                win.tutor.check_os_keyboard_layout()

                heights: dict[int, int] = {}
                for w, h in ((840, 600), (1024, 700), (1366, 768), (1920, 1080)):
                    win.resize(w, h)
                    self._pump()
                    key_h = win.keyboard._buttons["a"].height()
                    heights[h] = key_h
                    self.assertGreaterEqual(key_h, 32)
                    self.assertLessEqual(key_h, 180)
                    self.assertLessEqual(win.minimumSize().width(), 840)
                    self.assertLessEqual(win.minimumSize().height(), 600)

                # Keyboard must grow taller on big monitors than on small laptops.
                self.assertGreater(heights[1080], heights[600])
                self.assertGreater(heights[768], heights[600])

                # Compact toolbar labels on narrow windows, full labels when wide.
                win.resize(840, 600)
                self._pump()
                self.assertEqual(win.my_progress_btn.text(), "Progress")
                self.assertTrue(win._font_label.isHidden())
                self.assertTrue(win.keyboard._hint_label.isHidden())

                win.resize(1366, 768)
                self._pump()
                self.assertEqual(win.my_progress_btn.text(), "My Progress")
                self.assertFalse(win._font_label.isHidden())
                self.assertFalse(win.keyboard._hint_label.isHidden())

                # Warning banner visible still fits small laptop window height.
                win.tutor._os_layout_provider = lambda: "en"
                win.tutor.check_os_keyboard_layout()
                win.resize(840, 600)
                self._pump()
                self.assertFalse(win.tutor._layout_warning.isHidden())
                self.assertLessEqual(win.minimumSizeHint().height(), 640)
            finally:
                win.close()

    def test_dialogs_clamp_to_available_screen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            student = ustore.create_user("Sok Dara")
            pstore = ustore.progress_store_for(student.user_id)
            screen = QApplication.primaryScreen()
            avail = screen.availableGeometry() if screen else None

            for dlg in (
                LeaderboardDialog(ustore, active_user=student),
                StudentProgressDialog(student, pstore),
                _ManageStudentsDialog(ustore),
            ):
                if avail is not None:
                    self.assertLessEqual(dlg.width(), avail.width())
                    self.assertLessEqual(dlg.height(), avail.height())
                dlg.close()


if __name__ == "__main__":
    unittest.main()
