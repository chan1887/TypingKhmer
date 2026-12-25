"""Tests for the 500 unique pure-Qt student avatars."""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from src.avatars import (
    AVATAR_IDS,
    BASE_SPECIES,
    draw_avatar,
    fallback_avatar_for_name,
    is_valid_avatar,
    parse_avatar_id,
    pick_random_avatar,
)


class TestAvatars500(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_exactly_500_unique_avatars_and_legacy_support(self) -> None:
        self.assertEqual(len(AVATAR_IDS), 500)
        self.assertEqual(len(set(AVATAR_IDS)), 500)
        self.assertIn(pick_random_avatar(), AVATAR_IDS)
        self.assertIn(fallback_avatar_for_name("Sok Dara"), AVATAR_IDS)
        for legacy in BASE_SPECIES:
            self.assertTrue(is_valid_avatar(legacy))
            self.assertEqual(parse_avatar_id(legacy)[0], legacy)

    def test_all_500_avatars_render_cleanly(self) -> None:
        img = QImage(48, 48, QImage.Format.Format_ARGB32)
        rect = QRectF(0, 0, 48, 48)
        for aid in AVATAR_IDS:
            p = QPainter(img)
            draw_avatar(p, rect, aid)
            p.end()


if __name__ == "__main__":
    unittest.main()
