"""Pure-Qt flat-vector cartoon avatars for student profiles (zero image files)."""

from __future__ import annotations

import hashlib
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPolygonF
from PySide6.QtWidgets import QWidget

AVATAR_IDS: tuple[str, ...] = (
    "cat",
    "bear",
    "bunny",
    "frog",
    "panda",
    "fox",
    "owl",
    "chick",
    "koala",
    "robot",
)


def pick_random_avatar(rng: random.Random | None = None) -> str:
    chooser = rng or random
    return chooser.choice(AVATAR_IDS)


def fallback_avatar_for_name(name: str) -> str:
    digest = hashlib.sha1(name.encode("utf-8")).digest()
    return AVATAR_IDS[digest[0] % len(AVATAR_IDS)]


def _draw_eyes(
    p: QPainter,
    cx: float,
    cy: float,
    spread: float,
    r: float,
    *,
    color: str = "#1e293b",
    shine: bool = True,
) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    for dx in (-spread, spread):
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(cx + dx, cy), r, r)
        if shine:
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QPointF(cx + dx - r * 0.3, cy - r * 0.3), r * 0.32, r * 0.32)


def _draw_cheeks(p: QPainter, cx: float, cy: float, spread: float, r: float) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(251, 113, 133, 120))
    for dx in (-spread, spread):
        p.drawEllipse(QPointF(cx + dx, cy), r * 1.15, r * 0.72)


def _draw_smile(p: QPainter, cx: float, cy: float, w: float, h: float, color: str = "#1e293b") -> None:
    pen = p.pen()
    pen.setColor(QColor(color))
    pen.setWidthF(max(1.2, w * 0.14))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(cx - w / 2, cy - h / 2, w, h), 200 * 16, 140 * 16)


def draw_avatar(p: QPainter, rect: QRectF, avatar_id: str) -> None:
    """Draw a circular cartoon avatar filling `rect`."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    size = min(rect.width(), rect.height())
    cx = rect.center().x()
    cy = rect.center().y()
    u = size / 100.0  # Normalized 0..100 drawing unit.

    bg_map = {
        "cat": "#fef3c7",
        "bear": "#fde68a",
        "bunny": "#fce7f3",
        "frog": "#dcfce7",
        "panda": "#e0f2fe",
        "fox": "#ffedd5",
        "owl": "#e0e7ff",
        "chick": "#dbeafe",
        "koala": "#f1f5f9",
        "robot": "#cffafe",
    }
    bg = QColor(bg_map.get(avatar_id, "#e0e7ff"))

    circle_rect = QRectF(cx - 48 * u, cy - 48 * u, 96 * u, 96 * u)
    clip = QPainterPath()
    clip.addEllipse(circle_rect)
    p.setClipPath(clip)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(bg)
    p.drawRect(circle_rect)

    if avatar_id == "cat":
        # Pointy ears
        p.setBrush(QColor("#f97316"))
        for sign in (-1, 1):
            ear = QPolygonF([
                QPointF(cx + sign * 30 * u, cy - 8 * u),
                QPointF(cx + sign * 30 * u, cy - 36 * u),
                QPointF(cx + sign * 8 * u, cy - 22 * u),
            ])
            p.drawPolygon(ear)
            inner = QPolygonF([
                QPointF(cx + sign * 26 * u, cy - 12 * u),
                QPointF(cx + sign * 26 * u, cy - 29 * u),
                QPointF(cx + sign * 13 * u, cy - 20 * u),
            ])
            p.setBrush(QColor("#fda4af"))
            p.drawPolygon(inner)
            p.setBrush(QColor("#f97316"))
        # Head
        p.drawEllipse(QPointF(cx, cy + 8 * u), 32 * u, 28 * u)
        # Cream snout
        p.setBrush(QColor("#fff7ed"))
        p.drawEllipse(QPointF(cx, cy + 16 * u), 14 * u, 10 * u)
        _draw_eyes(p, cx, cy + 3 * u, 13 * u, 4.6 * u)
        _draw_cheeks(p, cx, cy + 11 * u, 21 * u, 5 * u)
        # Nose & smile
        p.setBrush(QColor("#f43f5e"))
        p.drawPolygon(QPolygonF([
            QPointF(cx - 4.5 * u, cy + 10 * u),
            QPointF(cx + 4.5 * u, cy + 10 * u),
            QPointF(cx, cy + 15 * u),
        ]))
        _draw_smile(p, cx, cy + 16 * u, 16 * u, 9 * u)

    elif avatar_id == "bear":
        p.setBrush(QColor("#92400e"))
        for dx in (-24, 24):
            p.drawEllipse(QPointF(cx + dx * u, cy - 18 * u), 12 * u, 12 * u)
        p.setBrush(QColor("#d97706"))
        for dx in (-24, 24):
            p.drawEllipse(QPointF(cx + dx * u, cy - 18 * u), 6.5 * u, 6.5 * u)
        p.setBrush(QColor("#92400e"))
        p.drawEllipse(QPointF(cx, cy + 7 * u), 33 * u, 29 * u)
        p.setBrush(QColor("#fde68a"))
        p.drawEllipse(QPointF(cx, cy + 16 * u), 14 * u, 11 * u)
        _draw_eyes(p, cx, cy + 1 * u, 13 * u, 4.5 * u)
        _draw_cheeks(p, cx, cy + 10 * u, 21 * u, 4.8 * u)
        p.setBrush(QColor("#451a03"))
        p.drawEllipse(QPointF(cx, cy + 12 * u), 5.5 * u, 3.8 * u)
        _draw_smile(p, cx, cy + 17 * u, 15 * u, 9 * u, "#451a03")

    elif avatar_id == "bunny":
        # Long ears
        for sign in (-1, 1):
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QPointF(cx + sign * 14 * u, cy - 22 * u), 9 * u, 23 * u)
            p.setBrush(QColor("#fbcfe8"))
            p.drawEllipse(QPointF(cx + sign * 14 * u, cy - 20 * u), 4.8 * u, 16 * u)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cx, cy + 12 * u), 31 * u, 27 * u)
        _draw_eyes(p, cx, cy + 8 * u, 12 * u, 4.5 * u)
        _draw_cheeks(p, cx, cy + 16 * u, 19 * u, 5.2 * u)
        p.setBrush(QColor("#ec4899"))
        p.drawEllipse(QPointF(cx, cy + 14 * u), 4 * u, 3 * u)
        _draw_smile(p, cx, cy + 18 * u, 13 * u, 7 * u, "#475569")

    elif avatar_id == "frog":
        p.setBrush(QColor("#22c55e"))
        for dx in (-18, 18):
            p.drawEllipse(QPointF(cx + dx * u, cy - 12 * u), 12 * u, 12 * u)
        p.drawEllipse(QPointF(cx, cy + 10 * u), 34 * u, 26 * u)
        p.setBrush(QColor("#86efac"))
        p.drawEllipse(QPointF(cx, cy + 18 * u), 22 * u, 13 * u)
        for dx in (-18, 18):
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QPointF(cx + dx * u, cy - 12 * u), 7.5 * u, 7.5 * u)
        _draw_eyes(p, cx, cy - 12 * u, 18 * u, 4.2 * u)
        _draw_cheeks(p, cx, cy + 10 * u, 21 * u, 5.2 * u)
        _draw_smile(p, cx, cy + 11 * u, 28 * u, 14 * u, "#14532d")

    elif avatar_id == "panda":
        p.setBrush(QColor("#1e293b"))
        for dx in (-24, 24):
            p.drawEllipse(QPointF(cx + dx * u, cy - 18 * u), 11 * u, 11 * u)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(cx, cy + 7 * u), 33 * u, 29 * u)
        p.setBrush(QColor("#1e293b"))
        for sign in (-1, 1):
            p.save()
            p.translate(cx + sign * 13 * u, cy + 4 * u)
            p.rotate(sign * -18)
            p.drawEllipse(QPointF(0, 0), 9 * u, 11 * u)
            p.restore()
        _draw_eyes(p, cx, cy + 3 * u, 13 * u, 4 * u, color="#ffffff", shine=False)
        _draw_eyes(p, cx, cy + 3 * u, 13 * u, 2.2 * u, color="#0f172a", shine=True)
        _draw_cheeks(p, cx, cy + 14 * u, 21 * u, 5 * u)
        p.setBrush(QColor("#1e293b"))
        p.drawEllipse(QPointF(cx, cy + 14 * u), 5 * u, 3.5 * u)
        _draw_smile(p, cx, cy + 19 * u, 14 * u, 8 * u)

    elif avatar_id == "fox":
        p.setBrush(QColor("#ea580c"))
        for sign in (-1, 1):
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 30 * u, cy - 4 * u),
                QPointF(cx + sign * 31 * u, cy - 36 * u),
                QPointF(cx + sign * 7 * u, cy - 20 * u),
            ]))
            p.setBrush(QColor("#1e293b"))
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 30 * u, cy - 24 * u),
                QPointF(cx + sign * 31 * u, cy - 36 * u),
                QPointF(cx + sign * 19 * u, cy - 28 * u),
            ]))
            p.setBrush(QColor("#ea580c"))
        p.drawEllipse(QPointF(cx, cy + 6 * u), 33 * u, 28 * u)
        p.setBrush(QColor("#ffffff"))
        for sign in (-1, 1):
            p.drawEllipse(QPointF(cx + sign * 16 * u, cy + 18 * u), 17 * u, 13 * u)
        p.drawEllipse(QPointF(cx, cy + 20 * u), 16 * u, 12 * u)
        _draw_eyes(p, cx, cy + 2 * u, 13 * u, 4.4 * u)
        p.setBrush(QColor("#1e293b"))
        p.drawEllipse(QPointF(cx, cy + 15 * u), 5.2 * u, 3.8 * u)
        _draw_smile(p, cx, cy + 20 * u, 12 * u, 6 * u)

    elif avatar_id == "owl":
        # Ear tufts
        p.setBrush(QColor("#4f46e5"))
        for sign in (-1, 1):
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 28 * u, cy - 10 * u),
                QPointF(cx + sign * 24 * u, cy - 35 * u),
                QPointF(cx + sign * 8 * u, cy - 18 * u),
            ]))
        p.drawEllipse(QPointF(cx, cy + 8 * u), 33 * u, 30 * u)
        # Belly patch
        p.setBrush(QColor("#c7d2fe"))
        p.drawEllipse(QPointF(cx, cy + 24 * u), 22 * u, 16 * u)
        # Big golden eyes
        for dx in (-13, 13):
            p.setBrush(QColor("#fef08a"))
            p.drawEllipse(QPointF(cx + dx * u, cy + 1 * u), 12 * u, 12 * u)
        _draw_eyes(p, cx, cy + 1 * u, 13 * u, 6 * u)
        p.setBrush(QColor("#f59e0b"))
        p.drawPolygon(QPolygonF([
            QPointF(cx - 5.5 * u, cy + 9 * u),
            QPointF(cx + 5.5 * u, cy + 9 * u),
            QPointF(cx, cy + 18 * u),
        ]))

    elif avatar_id == "chick":
        p.setBrush(QColor("#facc15"))
        p.drawEllipse(QPointF(cx, cy - 28 * u), 6 * u, 10 * u)
        p.drawEllipse(QPointF(cx - 8 * u, cy - 25 * u), 5 * u, 8 * u)
        p.drawEllipse(QPointF(cx, cy + 7 * u), 33 * u, 31 * u)
        _draw_eyes(p, cx, cy + 2 * u, 13 * u, 4.6 * u)
        _draw_cheeks(p, cx, cy + 10 * u, 21 * u, 5.4 * u)
        p.setBrush(QColor("#f97316"))
        p.drawPolygon(QPolygonF([
            QPointF(cx - 7 * u, cy + 8 * u),
            QPointF(cx + 7 * u, cy + 8 * u),
            QPointF(cx, cy + 18 * u),
        ]))

    elif avatar_id == "koala":
        p.setBrush(QColor("#94a3b8"))
        for dx in (-26, 26):
            p.drawEllipse(QPointF(cx + dx * u, cy - 8 * u), 15 * u, 15 * u)
        p.setBrush(QColor("#e2e8f0"))
        for dx in (-26, 26):
            p.drawEllipse(QPointF(cx + dx * u, cy - 8 * u), 8 * u, 8 * u)
        p.setBrush(QColor("#94a3b8"))
        p.drawEllipse(QPointF(cx, cy + 8 * u), 30 * u, 27 * u)
        _draw_eyes(p, cx, cy + 2 * u, 13 * u, 4 * u)
        _draw_cheeks(p, cx, cy + 11 * u, 21 * u, 4.8 * u)
        p.setBrush(QColor("#334155"))
        p.drawEllipse(QPointF(cx, cy + 11 * u), 7.5 * u, 10 * u)

    elif avatar_id == "robot":
        # Antenna
        pen = p.pen()
        pen.setColor(QColor("#0e7490"))
        pen.setWidthF(max(1.5, 4 * u))
        p.setPen(pen)
        p.drawLine(QPointF(cx, cy - 18 * u), QPointF(cx, cy - 32 * u))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#f43f5e"))
        p.drawEllipse(QPointF(cx, cy - 34 * u), 6 * u, 6 * u)
        # Ears
        p.setBrush(QColor("#0891b2"))
        p.drawRoundedRect(QRectF(cx - 38 * u, cy - 2 * u, 10 * u, 20 * u), 4 * u, 4 * u)
        p.drawRoundedRect(QRectF(cx + 28 * u, cy - 2 * u, 10 * u, 20 * u), 4 * u, 4 * u)
        # Head
        p.setBrush(QColor("#06b6d4"))
        p.drawRoundedRect(QRectF(cx - 30 * u, cy - 18 * u, 60 * u, 50 * u), 12 * u, 12 * u)
        # Visor screen
        p.setBrush(QColor("#0f172a"))
        p.drawRoundedRect(QRectF(cx - 22 * u, cy - 8 * u, 44 * u, 20 * u), 8 * u, 8 * u)
        _draw_eyes(p, cx, cy + 2 * u, 11 * u, 5 * u, color="#67e8f9", shine=False)
        _draw_smile(p, cx, cy + 17 * u, 18 * u, 9 * u, "#ecfeff")

    # Crisp subtle circular border around every avatar.
    p.setClipping(False)
    border_pen = p.pen()
    border_pen.setColor(QColor(0, 0, 0, 26))
    border_pen.setWidthF(max(1.0, 2.0 * u))
    p.setPen(border_pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(circle_rect)

    p.restore()


class AvatarWidget(QWidget):
    """Widget displaying a student's assigned circular cartoon avatar."""

    def __init__(self, avatar_id: str = "cat", size: int = 72, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._avatar_id = avatar_id if avatar_id in AVATAR_IDS else "cat"
        self.setFixedSize(size, size)

    def set_avatar(self, avatar_id: str) -> None:
        resolved = avatar_id if avatar_id in AVATAR_IDS else "cat"
        if resolved != self._avatar_id:
            self._avatar_id = resolved
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        draw_avatar(painter, self.rect().toRectF(), self._avatar_id)
