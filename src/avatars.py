"""Pure-Qt flat-vector cartoon avatars: 500 unique combinations (zero image files)."""

from __future__ import annotations

import hashlib
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

BASE_SPECIES: tuple[str, ...] = (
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

# 5 cute pastel background + body/accent palettes per species -> 10 * 5 = 50 looks.
_SPECIES_PALETTES: dict[str, tuple[tuple[str, str, str, str], ...]] = {
    # (bg, primary, secondary/inner, accent/snout)
    "cat": (
        ("#fef3c7", "#f97316", "#fda4af", "#fff7ed"),  # ginger
        ("#f3e8ff", "#a78bfa", "#f9a8d4", "#faf5ff"),  # lavender
        ("#dcfce7", "#475569", "#fda4af", "#f8fafc"),  # tuxedo
        ("#fce7f3", "#fb7185", "#fed7aa", "#fff1f2"),  # peach-pink
        ("#e0f2fe", "#d97706", "#fca5a5", "#fffbeb"),  # golden
    ),
    "bear": (
        ("#fde68a", "#92400e", "#d97706", "#fde68a"),  # brown
        ("#e0f2fe", "#f8fafc", "#cbd5e1", "#e2e8f0"),  # polar
        ("#ffedd5", "#c2410c", "#fb923c", "#ffedd5"),  # cinnamon
        ("#fce7f3", "#be185d", "#f472b6", "#fce7f3"),  # berry
        ("#f3e8ff", "#6d28d9", "#a78bfa", "#ede9fe"),  # plush violet
    ),
    "bunny": (
        ("#fce7f3", "#ffffff", "#fbcfe8", "#ec4899"),  # white-pink
        ("#e0e7ff", "#f8fafc", "#a5b4fc", "#6366f1"),  # snow-indigo
        ("#fef3c7", "#fde68a", "#f9a8d4", "#f97316"),  # buttercream
        ("#dcfce7", "#f1f5f9", "#86efac", "#10b981"),  # mint-bunny
        ("#ffedd5", "#fed7aa", "#fda4af", "#e11d48"),  # apricot
    ),
    "frog": (
        ("#dcfce7", "#22c55e", "#86efac", "#14532d"),  # classic green
        ("#e0f2fe", "#14b8a6", "#5eead4", "#134e4a"),  # teal
        ("#fef9c3", "#84cc16", "#d9f99d", "#365314"),  # lime
        ("#f3e8ff", "#10b981", "#a7f3d0", "#064e3b"),  # emerald
        ("#ffedd5", "#38bdf8", "#bae6fd", "#0c4a6e"),  # sky-frog
    ),
    "panda": (
        ("#e0f2fe", "#ffffff", "#1e293b", "#f43f5e"),  # classic
        ("#fce7f3", "#fff5f5", "#4c1d95", "#ec4899"),  # berry panda
        ("#dcfce7", "#f8fafc", "#14532d", "#10b981"),  # bamboo panda
        ("#fef3c7", "#fffbeb", "#78350f", "#f59e0b"),  # choco panda
        ("#e0e7ff", "#f8fafc", "#312e81", "#6366f1"),  # starry panda
    ),
    "fox": (
        ("#ffedd5", "#ea580c", "#1e293b", "#ffffff"),  # red fox
        ("#e0f2fe", "#f8fafc", "#64748b", "#e2e8f0"),  # arctic fox
        ("#fef3c7", "#d97706", "#451a03", "#fffbeb"),  # golden fox
        ("#fce7f3", "#e11d48", "#881337", "#fff1f2"),  # sakura fox
        ("#f3e8ff", "#7c3aed", "#2e1065", "#f5f3ff"),  # mystic fox
    ),
    "owl": (
        ("#e0e7ff", "#4f46e5", "#c7d2fe", "#fef08a"),  # indigo
        ("#fef3c7", "#b45309", "#fde68a", "#fef9c3"),  # barn owl
        ("#dcfce7", "#0d9488", "#99f6e4", "#fef08a"),  # forest owl
        ("#fce7f3", "#db2777", "#fbcfe8", "#fef08a"),  # rosy owl
        ("#e0f2fe", "#334155", "#cbd5e1", "#fde047"),  # snowy owl
    ),
    "chick": (
        ("#dbeafe", "#facc15", "#eab308", "#f97316"),  # sunny
        ("#fce7f3", "#fde047", "#f59e0b", "#fb7185"),  # pastel
        ("#dcfce7", "#fef08a", "#facc15", "#ea580c"),  # spring
        ("#f3e8ff", "#f9a8d4", "#f472b6", "#f59e0b"),  # pink chick
        ("#ffedd5", "#7dd3fc", "#38bdf8", "#f97316"),  # blue bird
    ),
    "koala": (
        ("#f1f5f9", "#94a3b8", "#e2e8f0", "#334155"),  # slate
        ("#e0f2fe", "#64748b", "#cbd5e1", "#1e293b"),  # blue-gray
        ("#fef3c7", "#a8a29e", "#e7e5e4", "#44403c"),  # warm gray
        ("#fce7f3", "#b49ab8", "#f3e8ff", "#581c87"),  # lilac koala
        ("#dcfce7", "#7c9a8b", "#d1fae5", "#14532d"),  # sage koala
    ),
    "robot": (
        ("#cffafe", "#06b6d4", "#0891b2", "#67e8f9"),  # cyan
        ("#e0e7ff", "#6366f1", "#4f46e5", "#a5b4fc"),  # indigo
        ("#fce7f3", "#ec4899", "#db2777", "#fbcfe8"),  # pink bot
        ("#dcfce7", "#10b981", "#059669", "#a7f3d0"),  # mint bot
        ("#fef3c7", "#f59e0b", "#d97706", "#fef08a"),  # gold bot
    ),
}

ACCESSORIES: tuple[str, ...] = ("none", "bow", "glasses", "crown", "sprout")
EXPRESSIONS: tuple[str, ...] = ("happy", "wink")

# Exactly 10 species * 5 color themes * 5 accessories * 2 expressions = 500 unique avatars.
AVATAR_IDS: tuple[str, ...] = tuple(
    f"{species}__c{color_idx}__{acc}__{expr}"
    for species in BASE_SPECIES
    for color_idx in range(5)
    for acc in ACCESSORIES
    for expr in EXPRESSIONS
)
_AVATAR_ID_SET: frozenset[str] = frozenset(AVATAR_IDS)
_LEGACY_SET: frozenset[str] = frozenset(BASE_SPECIES)


def is_valid_avatar(avatar_id: str) -> bool:
    return avatar_id in _AVATAR_ID_SET or avatar_id in _LEGACY_SET


def parse_avatar_id(avatar_id: str) -> tuple[str, int, str, str]:
    """Return `(species, color_idx, accessory, expression)`, supporting legacy IDs."""
    if avatar_id in _LEGACY_SET:
        return avatar_id, 0, "none", "happy"
    parts = avatar_id.split("__")
    if len(parts) == 4:
        species, c_part, acc, expr = parts
        if species in _LEGACY_SET and c_part.startswith("c") and c_part[1:].isdigit():
            c_idx = int(c_part[1:]) % 5
            if acc in ACCESSORIES and expr in EXPRESSIONS:
                return species, c_idx, acc, expr
    return "cat", 0, "none", "happy"


def pick_random_avatar(rng: random.Random | None = None) -> str:
    chooser = rng or random
    return chooser.choice(AVATAR_IDS)


def fallback_avatar_for_name(name: str) -> str:
    digest = hashlib.sha256(name.encode("utf-8")).digest()
    idx = int.from_bytes(digest[:4], "big") % len(AVATAR_IDS)
    return AVATAR_IDS[idx]


def _draw_eyes(
    p: QPainter,
    cx: float,
    cy: float,
    spread: float,
    r: float,
    *,
    color: str = "#1e293b",
    shine: bool = True,
    wink: bool = False,
) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    for idx, dx in enumerate((-spread, spread)):
        ex = cx + dx
        if wink and idx == 1:
            pen = QPen(QColor(color), max(1.4, r * 0.42))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(ex - r * 1.15, cy - r * 0.55, r * 2.3, r * 1.5), 15 * 16, 150 * 16)
            p.setPen(Qt.PenStyle.NoPen)
            continue
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(ex, cy), r, r)
        if shine:
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QPointF(ex - r * 0.3, cy - r * 0.3), r * 0.32, r * 0.32)


def _draw_cheeks(p: QPainter, cx: float, cy: float, spread: float, r: float) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(251, 113, 133, 125))
    for dx in (-spread, spread):
        p.drawEllipse(QPointF(cx + dx, cy), r * 1.15, r * 0.72)


def _draw_smile(
    p: QPainter,
    cx: float,
    cy: float,
    w: float,
    h: float,
    color: str = "#1e293b",
) -> None:
    pen = p.pen()
    pen.setColor(QColor(color))
    pen.setWidthF(max(1.2, w * 0.14))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(cx - w / 2, cy - h / 2, w, h), 200 * 16, 140 * 16)


def _draw_accessory(
    p: QPainter,
    acc: str,
    cx: float,
    cy: float,
    u: float,
    color_idx: int,
    eye_y: float,
    eye_spread: float,
) -> None:
    if acc == "none":
        return

    bow_colors = ("#ec4899", "#f43f5e", "#8b5cf6", "#0ea5e9", "#f97316")
    if acc == "bow":
        bc = QColor(bow_colors[color_idx % len(bow_colors)])
        bx, by = cx + 16 * u, cy - 19 * u
        p.save()
        p.translate(bx, by)
        p.rotate(18)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bc)
        p.drawEllipse(QPointF(-8 * u, 0), 7.5 * u, 5.2 * u)
        p.drawEllipse(QPointF(8 * u, 0), 7.5 * u, 5.2 * u)
        p.setBrush(bc.lighter(130))
        p.drawEllipse(QPointF(0, 0), 3.6 * u, 3.6 * u)
        p.restore()
    elif acc == "glasses":
        frame = QColor(("#1e293b", "#7c2d12", "#312e81", "#be123c", "#0f766e")[color_idx % 5])
        pen = QPen(frame, max(1.4, 2.3 * u))
        p.setPen(pen)
        p.setBrush(QColor(255, 255, 255, 45))
        gr = 9.2 * u
        for dx in (-eye_spread, eye_spread):
            p.drawEllipse(QPointF(cx + dx, eye_y), gr, gr)
        p.drawLine(
            QPointF(cx - eye_spread + gr, eye_y),
            QPointF(cx + eye_spread - gr, eye_y),
        )
    elif acc == "crown":
        p.setPen(QPen(QColor("#b45309"), max(0.9, 1.4 * u)))
        p.setBrush(QColor("#fbbf24"))
        top = cy - 34 * u
        bot = cy - 18 * u
        crown = QPolygonF([
            QPointF(cx - 15 * u, bot),
            QPointF(cx - 17 * u, top + 3 * u),
            QPointF(cx - 7 * u, top + 10 * u),
            QPointF(cx, top - 1 * u),
            QPointF(cx + 7 * u, top + 10 * u),
            QPointF(cx + 17 * u, top + 3 * u),
            QPointF(cx + 15 * u, bot),
        ])
        p.drawPolygon(crown)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#f43f5e"))
        p.drawEllipse(QPointF(cx, bot - 4.5 * u), 2.3 * u, 2.3 * u)
    elif acc == "sprout":
        stem_pen = QPen(QColor("#16a34a"), max(1.4, 2.8 * u))
        stem_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(stem_pen)
        p.drawLine(QPointF(cx, cy - 18 * u), QPointF(cx, cy - 31 * u))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#4ade80"))
        for sign in (-1, 1):
            p.save()
            p.translate(cx + sign * 8 * u, cy - 33 * u)
            p.rotate(sign * -28)
            p.drawEllipse(QPointF(0, 0), 8.5 * u, 4.6 * u)
            p.restore()


def draw_avatar(p: QPainter, rect: QRectF, avatar_id: str) -> None:
    """Draw a circular cartoon avatar filling `rect`."""
    species, color_idx, acc, expr = parse_avatar_id(avatar_id)
    bg_hex, primary_hex, secondary_hex, accent_hex = _SPECIES_PALETTES[species][color_idx]
    wink = expr == "wink"

    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    size = min(rect.width(), rect.height())
    cx = rect.center().x()
    cy = rect.center().y()
    u = size / 100.0

    circle_rect = QRectF(cx - 48 * u, cy - 48 * u, 96 * u, 96 * u)
    clip = QPainterPath()
    clip.addEllipse(circle_rect)
    p.setClipPath(clip)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(bg_hex))
    p.drawRect(circle_rect)

    # Default eye geometry for optional glasses overlay
    eye_y = cy + 2 * u
    eye_spread = 13 * u

    if species == "cat":
        p.setBrush(QColor(primary_hex))
        for sign in (-1, 1):
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 30 * u, cy - 8 * u),
                QPointF(cx + sign * 30 * u, cy - 36 * u),
                QPointF(cx + sign * 8 * u, cy - 22 * u),
            ]))
            p.setBrush(QColor(secondary_hex))
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 26 * u, cy - 12 * u),
                QPointF(cx + sign * 26 * u, cy - 29 * u),
                QPointF(cx + sign * 13 * u, cy - 20 * u),
            ]))
            p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy + 8 * u), 32 * u, 28 * u)
        p.setBrush(QColor(accent_hex))
        p.drawEllipse(QPointF(cx, cy + 16 * u), 14 * u, 10 * u)
        eye_y = cy + 3 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4.6 * u, wink=wink)
        _draw_cheeks(p, cx, cy + 11 * u, 21 * u, 5 * u)
        p.setBrush(QColor("#f43f5e"))
        p.drawPolygon(QPolygonF([
            QPointF(cx - 4.5 * u, cy + 10 * u),
            QPointF(cx + 4.5 * u, cy + 10 * u),
            QPointF(cx, cy + 15 * u),
        ]))
        _draw_smile(p, cx, cy + 16 * u, 16 * u, 9 * u)

    elif species == "bear":
        p.setBrush(QColor(primary_hex))
        for dx in (-24, 24):
            p.drawEllipse(QPointF(cx + dx * u, cy - 18 * u), 12 * u, 12 * u)
        p.setBrush(QColor(secondary_hex))
        for dx in (-24, 24):
            p.drawEllipse(QPointF(cx + dx * u, cy - 18 * u), 6.5 * u, 6.5 * u)
        p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy + 7 * u), 33 * u, 29 * u)
        p.setBrush(QColor(accent_hex))
        p.drawEllipse(QPointF(cx, cy + 16 * u), 14 * u, 11 * u)
        eye_y = cy + 1 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4.5 * u, wink=wink)
        _draw_cheeks(p, cx, cy + 10 * u, 21 * u, 4.8 * u)
        p.setBrush(QColor("#334155"))
        p.drawEllipse(QPointF(cx, cy + 12 * u), 5.5 * u, 3.8 * u)
        _draw_smile(p, cx, cy + 17 * u, 15 * u, 9 * u, "#334155")

    elif species == "bunny":
        for sign in (-1, 1):
            p.setBrush(QColor(primary_hex))
            p.drawEllipse(QPointF(cx + sign * 14 * u, cy - 22 * u), 9 * u, 23 * u)
            p.setBrush(QColor(secondary_hex))
            p.drawEllipse(QPointF(cx + sign * 14 * u, cy - 20 * u), 4.8 * u, 16 * u)
        p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy + 12 * u), 31 * u, 27 * u)
        eye_y = cy + 8 * u
        eye_spread = 12 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4.5 * u, wink=wink)
        _draw_cheeks(p, cx, cy + 16 * u, 19 * u, 5.2 * u)
        p.setBrush(QColor(accent_hex))
        p.drawEllipse(QPointF(cx, cy + 14 * u), 4 * u, 3 * u)
        _draw_smile(p, cx, cy + 18 * u, 13 * u, 7 * u, "#475569")

    elif species == "frog":
        p.setBrush(QColor(primary_hex))
        for dx in (-18, 18):
            p.drawEllipse(QPointF(cx + dx * u, cy - 12 * u), 12 * u, 12 * u)
        p.drawEllipse(QPointF(cx, cy + 10 * u), 34 * u, 26 * u)
        p.setBrush(QColor(secondary_hex))
        p.drawEllipse(QPointF(cx, cy + 18 * u), 22 * u, 13 * u)
        for dx in (-18, 18):
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QPointF(cx + dx * u, cy - 12 * u), 7.5 * u, 7.5 * u)
        eye_y = cy - 12 * u
        eye_spread = 18 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4.2 * u, wink=wink)
        _draw_cheeks(p, cx, cy + 10 * u, 21 * u, 5.2 * u)
        _draw_smile(p, cx, cy + 11 * u, 28 * u, 14 * u, accent_hex)

    elif species == "panda":
        p.setBrush(QColor(secondary_hex))
        for dx in (-24, 24):
            p.drawEllipse(QPointF(cx + dx * u, cy - 18 * u), 11 * u, 11 * u)
        p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy + 7 * u), 33 * u, 29 * u)
        p.setBrush(QColor(secondary_hex))
        for sign in (-1, 1):
            p.save()
            p.translate(cx + sign * 13 * u, cy + 4 * u)
            p.rotate(sign * -18)
            p.drawEllipse(QPointF(0, 0), 9 * u, 11 * u)
            p.restore()
        eye_y = cy + 3 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4 * u, color="#ffffff", shine=False, wink=wink)
        if not wink:
            _draw_eyes(p, cx, eye_y, eye_spread, 2.2 * u, color="#0f172a", shine=True)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#0f172a"))
            p.drawEllipse(QPointF(cx - eye_spread, eye_y), 2.2 * u, 2.2 * u)
        _draw_cheeks(p, cx, cy + 14 * u, 21 * u, 5 * u)
        p.setBrush(QColor(secondary_hex))
        p.drawEllipse(QPointF(cx, cy + 14 * u), 5 * u, 3.5 * u)
        _draw_smile(p, cx, cy + 19 * u, 14 * u, 8 * u, secondary_hex)

    elif species == "fox":
        p.setBrush(QColor(primary_hex))
        for sign in (-1, 1):
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 30 * u, cy - 4 * u),
                QPointF(cx + sign * 31 * u, cy - 36 * u),
                QPointF(cx + sign * 7 * u, cy - 20 * u),
            ]))
            p.setBrush(QColor(secondary_hex))
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 30 * u, cy - 24 * u),
                QPointF(cx + sign * 31 * u, cy - 36 * u),
                QPointF(cx + sign * 19 * u, cy - 28 * u),
            ]))
            p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy + 6 * u), 33 * u, 28 * u)
        p.setBrush(QColor(accent_hex))
        for sign in (-1, 1):
            p.drawEllipse(QPointF(cx + sign * 16 * u, cy + 18 * u), 17 * u, 13 * u)
        p.drawEllipse(QPointF(cx, cy + 20 * u), 16 * u, 12 * u)
        eye_y = cy + 2 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4.4 * u, wink=wink)
        p.setBrush(QColor(secondary_hex))
        p.drawEllipse(QPointF(cx, cy + 15 * u), 5.2 * u, 3.8 * u)
        _draw_smile(p, cx, cy + 20 * u, 12 * u, 6 * u, secondary_hex)

    elif species == "owl":
        p.setBrush(QColor(primary_hex))
        for sign in (-1, 1):
            p.drawPolygon(QPolygonF([
                QPointF(cx + sign * 28 * u, cy - 10 * u),
                QPointF(cx + sign * 24 * u, cy - 35 * u),
                QPointF(cx + sign * 8 * u, cy - 18 * u),
            ]))
        p.drawEllipse(QPointF(cx, cy + 8 * u), 33 * u, 30 * u)
        p.setBrush(QColor(secondary_hex))
        p.drawEllipse(QPointF(cx, cy + 24 * u), 22 * u, 16 * u)
        for dx in (-13, 13):
            p.setBrush(QColor(accent_hex))
            p.drawEllipse(QPointF(cx + dx * u, cy + 1 * u), 12 * u, 12 * u)
        eye_y = cy + 1 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 5.5 * u, wink=wink)
        p.setBrush(QColor("#f59e0b"))
        p.drawPolygon(QPolygonF([
            QPointF(cx - 5.5 * u, cy + 9 * u),
            QPointF(cx + 5.5 * u, cy + 9 * u),
            QPointF(cx, cy + 18 * u),
        ]))

    elif species == "chick":
        p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy - 28 * u), 6 * u, 10 * u)
        p.drawEllipse(QPointF(cx - 8 * u, cy - 25 * u), 5 * u, 8 * u)
        p.drawEllipse(QPointF(cx, cy + 7 * u), 33 * u, 31 * u)
        eye_y = cy + 2 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4.6 * u, wink=wink)
        _draw_cheeks(p, cx, cy + 10 * u, 21 * u, 5.4 * u)
        p.setBrush(QColor(accent_hex))
        p.drawPolygon(QPolygonF([
            QPointF(cx - 7 * u, cy + 8 * u),
            QPointF(cx + 7 * u, cy + 8 * u),
            QPointF(cx, cy + 18 * u),
        ]))

    elif species == "koala":
        p.setBrush(QColor(primary_hex))
        for dx in (-26, 26):
            p.drawEllipse(QPointF(cx + dx * u, cy - 8 * u), 15 * u, 15 * u)
        p.setBrush(QColor(secondary_hex))
        for dx in (-26, 26):
            p.drawEllipse(QPointF(cx + dx * u, cy - 8 * u), 8 * u, 8 * u)
        p.setBrush(QColor(primary_hex))
        p.drawEllipse(QPointF(cx, cy + 8 * u), 30 * u, 27 * u)
        eye_y = cy + 2 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 4 * u, wink=wink)
        _draw_cheeks(p, cx, cy + 11 * u, 21 * u, 4.8 * u)
        p.setBrush(QColor(accent_hex))
        p.drawEllipse(QPointF(cx, cy + 11 * u), 7.5 * u, 10 * u)

    elif species == "robot":
        pen = p.pen()
        pen.setColor(QColor(secondary_hex))
        pen.setWidthF(max(1.5, 4 * u))
        p.setPen(pen)
        p.drawLine(QPointF(cx, cy - 18 * u), QPointF(cx, cy - 32 * u))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#f43f5e"))
        p.drawEllipse(QPointF(cx, cy - 34 * u), 6 * u, 6 * u)
        p.setBrush(QColor(secondary_hex))
        p.drawRoundedRect(QRectF(cx - 38 * u, cy - 2 * u, 10 * u, 20 * u), 4 * u, 4 * u)
        p.drawRoundedRect(QRectF(cx + 28 * u, cy - 2 * u, 10 * u, 20 * u), 4 * u, 4 * u)
        p.setBrush(QColor(primary_hex))
        p.drawRoundedRect(QRectF(cx - 30 * u, cy - 18 * u, 60 * u, 50 * u), 12 * u, 12 * u)
        p.setBrush(QColor("#0f172a"))
        p.drawRoundedRect(QRectF(cx - 22 * u, cy - 8 * u, 44 * u, 20 * u), 8 * u, 8 * u)
        eye_y = cy + 2 * u
        eye_spread = 11 * u
        _draw_eyes(p, cx, eye_y, eye_spread, 5 * u, color=accent_hex, shine=False, wink=wink)
        _draw_smile(p, cx, cy + 17 * u, 18 * u, 9 * u, "#ecfeff")

    # Cute accessory layer (bow, glasses, crown, or sprout)
    _draw_accessory(p, acc, cx, cy, u, color_idx, eye_y, eye_spread)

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
        self._avatar_id = avatar_id if is_valid_avatar(avatar_id) else "cat"
        self.setFixedSize(size, size)

    def set_avatar(self, avatar_id: str) -> None:
        resolved = avatar_id if is_valid_avatar(avatar_id) else "cat"
        if resolved != self._avatar_id:
            self._avatar_id = resolved
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        draw_avatar(painter, self.rect().toRectF(), self._avatar_id)
