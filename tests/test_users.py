"""Tests for name-only student profiles, Facebook-style login gate, and isolation."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.avatars import AVATAR_IDS
from src.main_window import MainWindow
from src.user_dialog import StudentProgressDialog
from src.user_store import UserStore


class TestUserStore(unittest.TestCase):
    def test_create_list_filter_update_and_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = UserStore(Path(tmp))
            u1 = store.create_user("Sok Dara")
            u2 = store.create_user("សុខ ដារ៉ា")

            self.assertIn(u1.avatar_id, AVATAR_IDS)
            self.assertIn(u2.avatar_id, AVATAR_IDS)
            reloaded = UserStore(Path(tmp))
            self.assertEqual(reloaded.get_user(u1.user_id).avatar_id, u1.avatar_id)  # type: ignore[union-attr]

            self.assertEqual(len(store.list_users()), 2)
            self.assertEqual([u.user_id for u in store.list_users("ដារ៉ា")], [u2.user_id])
            self.assertEqual([u.user_id for u in store.list_users("dara")], [u1.user_id])
            self.assertEqual(store.find_by_name("  sok  DARA ").user_id, u1.user_id)  # type: ignore[union-attr]

            # Duplicate name (case/space-insensitive) and blank name are blocked.
            with self.assertRaises(ValueError):
                store.create_user("  sok   dara ")
            with self.assertRaises(ValueError):
                store.create_user("   ")

            # Rename
            store.update_user(u1.user_id, "Sok Dara Jr")
            self.assertEqual(store.get_user(u1.user_id).name, "Sok Dara Jr")  # type: ignore[union-attr]
            with self.assertRaises(ValueError):
                store.update_user(u1.user_id, "សុខ ដារ៉ា")

            # Deleting removes both profile and progress file.
            p_store = store.progress_store_for(u2.user_id)
            p_store.path.parent.mkdir(parents=True, exist_ok=True)
            p_store.path.write_text("{}", encoding="utf-8")
            self.assertTrue(store.delete_user(u2.user_id))
            self.assertFalse(p_store.path.exists())
            self.assertFalse(store.delete_user("missing-id"))

    def test_legacy_user_without_avatar_gets_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "users.json").write_text(
                '[{"user_id": "abc123", "name": "Dara"}]',
                encoding="utf-8",
            )
            store = UserStore(root)
            user = store.get_user("abc123")
            assert user is not None
            self.assertIn(user.avatar_id, AVATAR_IDS)

    def test_corrupt_users_json_recovers_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "users.json").write_text("{bad json", encoding="utf-8")
            store = UserStore(root)
            self.assertEqual(store.list_users(), [])


class TestLoginGateAndIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_window_starts_on_login_gate_and_isolates_students(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ustore = UserStore(Path(tmp))
            dara = ustore.create_user("Sok Dara")
            sreyleak = ustore.create_user("Sreyleak")

            win = MainWindow(user_store=ustore)
            try:
                # Gate page (index 0) is shown before any typing access.
                self.assertEqual(win._stack.currentIndex(), 0)
                self.assertIsNone(win.active_user)

                # Blank name shows inline error and stays on gate screen.
                win.login_view.name_edit.setText("   ")
                win.login_view.continue_with_name()
                self.assertEqual(win._stack.currentIndex(), 0)
                self.assertFalse(win.login_view._error_label.isHidden())

                # New name is created & saved automatically.
                win.login_view.name_edit.setText("New Student")
                win.login_view.continue_with_name()
                self.assertEqual(win._stack.currentIndex(), 1)
                self.assertEqual(win.active_user.name, "New Student")  # type: ignore[union-attr]
                self.assertIsNotNone(ustore.find_by_name("New Student"))

                # Existing name (case-insensitive) resumes that student without duplicating.
                count_before = len(ustore.list_users())
                win.switch_user()
                self.assertEqual(win._stack.currentIndex(), 0)
                win.login_view.name_edit.setText("sok dara")
                win.login_view.continue_with_name()
                self.assertEqual(len(ustore.list_users()), count_before)
                self.assertEqual(win._stack.currentIndex(), 1)
                self.assertEqual(win.active_user.user_id, dara.user_id)  # type: ignore[union-attr]
                self.assertEqual(win.tutor.lesson_combo.currentData(), "kh-01")
                for step in list(win.tutor.session.steps):  # type: ignore[union-attr]
                    win.tutor._submit_attempt(step.key_id, step.layer)
                self.assertIn("1/20", win.tutor._done_pill.text())

                # Switch back to student selection screen.
                win.switch_user()
                self.assertEqual(win._stack.currentIndex(), 0)

                # Sreyleak starts fresh at kh-01 with 0/20 done.
                win.select_user(sreyleak)
                self.assertEqual(win.tutor.lesson_combo.currentData(), "kh-01")
                self.assertIn("0/20", win.tutor._done_pill.text())

                # Re-login Dara auto-jumps to kh-02.
                win.switch_user()
                win.select_user(dara)
                self.assertEqual(win.tutor.lesson_combo.currentData(), "kh-02")
                self.assertIn("1/20", win.tutor._done_pill.text())

                # Progress dialog lists all 30 lessons (20 KH + 10 EN).
                dlg = StudentProgressDialog(
                    dara, ustore.progress_store_for(dara.user_id), parent=win
                )
                self.assertEqual(dlg._table.rowCount(), 30)
                dlg.close()
            finally:
                win.close()


if __name__ == "__main__":
    unittest.main()
