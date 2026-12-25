"""Realistic ANSI 104-key main-block on-screen keyboard for Khmer (NiDA) & English.

Every row sums to exactly 60 stretch units (15 standard 1u keys) so key widths
and left/right edges align like a real physical US ANSI keyboard.
"""

from __future__ import annotations

from src.paths import ASSETS_DIR

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.lessons import (
    FINGER_BY_KEY_ID,
    FINGER_COLORS,
    FINGER_NAMES,
    FINGER_ORDER,
    LanguageCode,
    en_key_output,
)
from src.nida_layout import (
    ALL_KEYS,
    BY_KEY_ID,
    KeyMapping,
    LayerName,
    NIDA_ROWS,
    describe_key,
    format_key_label,
    map_key,
)

_LEFT_HAND_FINGERS = {"LP", "LR", "LM", "LI"}
_RIGHT_HAND_FINGERS = {"RI", "RM", "RR", "RP"}
_MIN_KEY_HEIGHT = 32
_MAX_KEY_HEIGHT = 180
_MIN_BOTTOM_HEIGHT = 28
_MAX_BOTTOM_HEIGHT = 144
_ASSETS_DIR = ASSETS_DIR


class _KeyButton(QPushButton):
    """Keycap rendering active glyph, QWERTY hint, shift preview, and finger zone."""

    def __init__(self, mapping: KeyMapping, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.mapping = mapping
        self._language: LanguageCode = "kh"
        self._layer: LayerName = "normal"
        self._primary_text = ""
        self._secondary_text = ""
        self._khmer_font_family = "Khmer OS Battambang"
        self._flashing = False
        self._flash_color = "#4f46e5"
        self._is_target = False
        self._finger_enabled = True
        self._is_empty = False
        self._face_cache: dict[tuple, QPixmap] = {}
        self._face_context: tuple | None = None

        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setMinimumHeight(_MIN_KEY_HEIGHT)
        self.setMaximumHeight(_MAX_KEY_HEIGHT)
        self.setMinimumWidth(30)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.setProperty("keyCap", True)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (guide-only)
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (guide-only)
        event.accept()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (guide-only)
        event.accept()

    def set_khmer_font_family(self, family: str) -> None:
        self._khmer_font_family = family
        self.update()

    def set_finger_enabled(self, enabled: bool) -> None:
        if self._finger_enabled != enabled:
            self._finger_enabled = enabled
            self.update()

    def set_target(self, is_target: bool) -> None:
        if self._is_target != is_target:
            self._is_target = is_target
            self.update()

    def set_flashing(self, active: bool, *, color: str = "#4f46e5") -> None:
        if self._flashing != active or self._flash_color != color:
            self._flashing = active
            self._flash_color = color
            self.update()

    def update_state(
        self,
        *,
        language: LanguageCode,
        layer: LayerName,
        zwsp_on_space: bool,
    ) -> None:
        self._language = language
        self._layer = layer

        if language == "en":
            out = en_key_output(self.mapping.key_id, layer)
            if self.mapping.key_id == "space":
                self._primary_text = "Space"
                self._secondary_text = ""
            else:
                self._primary_text = out or ""
                self._secondary_text = (
                    (en_key_output(self.mapping.key_id, "shift") or "")
                    if layer == "normal" and not self.mapping.key_id.isalpha()
                    else ""
                )
        else:
            out = map_key(self.mapping.key_id, layer, zwsp_on_space=zwsp_on_space)
            self._primary_text = format_key_label(out)
            if layer == "normal" and self.mapping.key_id != "space":
                shift_out = map_key(
                    self.mapping.key_id, "shift", zwsp_on_space=zwsp_on_space
                )
                self._secondary_text = format_key_label(shift_out)
            else:
                self._secondary_text = ""

        self._is_empty = out is None
        finger = FINGER_NAMES.get(FINGER_BY_KEY_ID.get(self.mapping.key_id, ""), "")
        if out is None:
            self.setToolTip(f"{self.mapping.qwerty_label} ({layer}): unmapped")
        else:
            desc = f"{out}" if language == "en" else describe_key(out)
            self.setToolTip(f"{self.mapping.qwerty_label} ({layer}): {desc} — {finger}")
        self.update()

    def _background_color(self) -> tuple[QColor, QColor, QColor]:
        if self._flashing:
            c = QColor(self._flash_color)
            return c, c.darker(115), QColor("#ffffff")
        if self._is_target:
            return QColor("#10b981"), QColor("#047857"), QColor("#ffffff")
        if self._is_empty:
            return QColor("#f1f5f9"), QColor("#d8dee8"), QColor("#94a3b8")
        if self._finger_enabled:
            zone = FINGER_BY_KEY_ID.get(self.mapping.key_id, "")
            fill = QColor(FINGER_COLORS.get(zone, "#ffffff"))
            return fill, fill.darker(118), QColor("#111827")
        return QColor("#ffffff"), QColor("#c5cdd9"), QColor("#111827")

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        dpr = self.devicePixelRatioF()
        context = (
            self.width(),
            self.height(),
            dpr,
            self._language,
            self._khmer_font_family,
            self._finger_enabled,
        )
        if context != self._face_context:
            self._face_cache.clear()
            self._face_context = context

        cache_key = (
            self._layer,
            self._primary_text,
            self._secondary_text,
            self._flashing,
            self._flash_color,
            self._is_target,
            self._is_empty,
        )
        pix = self._face_cache.get(cache_key)
        if pix is None:
            if len(self._face_cache) > 12:
                self._face_cache.clear()
            pix = self._render_face(dpr)
            self._face_cache[cache_key] = pix

        painter = QPainter(self)
        painter.drawPixmap(0, 0, pix)

    def _render_face(self, dpr: float) -> QPixmap:
        pix = QPixmap(max(1, round(self.width() * dpr)), max(1, round(self.height() * dpr)))
        pix.setDevicePixelRatio(dpr)
        pix.fill(Qt.GlobalColor.transparent)

        fill, border, text_color = self._background_color()
        bottom_border = border.darker(112)

        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        outer = self.rect().adjusted(1, 1, -1, -2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bottom_border)
        painter.drawRoundedRect(outer.adjusted(0, 2, 0, 2), 6, 6)

        painter.setPen(border)
        painter.setBrush(fill)
        painter.drawRoundedRect(outer, 6, 6)

        if self._is_target and not self._flashing:
            ring_pen = painter.pen()
            ring_pen.setColor(QColor("#065f46"))
            ring_pen.setWidth(2)
            painter.setPen(ring_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(outer.adjusted(1, 1, -1, -1), 5, 5)

        rect = outer.adjusted(5, 3, -5, -3)
        sub_color = (
            QColor("#ecfdf5")
            if (self._is_target or self._flashing)
            else QColor("#64748b")
        )

        # Scale keycap typography dynamically across 32px..180px key heights.
        h = max(_MIN_KEY_HEIGHT, outer.height())
        w = max(28, outer.width())
        scale = min(h / 64.0, w / 52.0)

        if self._language == "kh" or self.mapping.key_id == "space":
            hint_font = QFont(self.font())
            hint_font.setPointSize(max(7, min(12, round(9 * scale))))
            hint_font.setBold(True)
            painter.setFont(hint_font)
            painter.setPen(sub_color)
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
                self.mapping.qwerty_label,
            )

        if self._secondary_text:
            sec_font = QFont(
                self.font().family()
                if self._language == "en"
                else (self._khmer_font_family or self.font().family())
            )
            sec_font.setPointSize(max(7, min(14, round(10.5 * scale))))
            painter.setFont(sec_font)
            painter.setPen(sub_color)
            painter.drawText(
                rect.adjusted(max(9, round(14 * scale)), -2, 0, 0),
                Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
                self._secondary_text,
            )

        if self._primary_text:
            is_tag = self._primary_text in ("ZWSP", "ZWNJ", "ZWJ", "NBSP", "Space")
            main_font = QFont(
                self.font().family()
                if (is_tag or self._language == "en")
                else (self._khmer_font_family or self.font().family())
            )
            if is_tag:
                base = 13 if self.mapping.key_id == "space" else 9
                main_font.setPointSize(max(7, min(18, round(base * scale))))
                main_font.setBold(True)
            else:
                base = 18 if self._language == "kh" else 16
                min_pt = 9 if h < 42 else 11
                main_font.setPointSize(max(min_pt, min(28, round(base * scale))))
                main_font.setBold(self._language == "en" or self._is_target)
            painter.setFont(main_font)
            painter.setPen(text_color)

            if self.mapping.key_id == "space":
                main_rect = rect
            elif self._language == "en" and not self._secondary_text:
                main_rect = rect
            else:
                top_pad = 6 if h < 42 else max(11, round(16 * (h / 64.0)))
                main_rect = rect.adjusted(0, top_pad, 0, -1)
            painter.drawText(main_rect, Qt.AlignmentFlag.AlignCenter, self._primary_text)

        # Home-row tactile anchor bars on F and J.
        if self.mapping.key_id in ("f", "j"):
            bump_color = (
                QColor("#ffffff")
                if (self._is_target or self._flashing)
                else QColor("#475569")
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bump_color)
            cx = outer.center().x()
            painter.drawRoundedRect(cx - 7, outer.bottom() - 5, 14, 2, 1, 1)
        painter.end()
        return pix


class _GuideSpecialKey(QPushButton):
    """Non-clickable visual modifier/special keycap (keeps hover tooltips)."""

    def mousePressEvent(self, event) -> None:  # noqa: N802 (guide-only)
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (guide-only)
        event.accept()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (guide-only)
        event.accept()


def _make_special_key(
    label: str,
    *,
    bottom_row: bool = False,
    tooltip: str = "",
) -> QPushButton:
    btn = _GuideSpecialKey(label)
    btn.setCheckable(False)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
    btn.setMinimumHeight(_MIN_BOTTOM_HEIGHT if bottom_row else _MIN_KEY_HEIGHT)
    btn.setMaximumHeight(_MAX_BOTTOM_HEIGHT if bottom_row else _MAX_KEY_HEIGHT)
    btn.setMinimumWidth(26)
    btn.setProperty("modKey", True)
    btn.setCursor(Qt.CursorShape.ArrowCursor)
    if tooltip:
        btn.setToolTip(tooltip)
    return btn


# Slight perspective foreshortening + forearm crop so the FULL hand (all 5
# fingers, palm, and wrist) fits cleanly over the keyboard with exact key alignment.
_HAND_Y_SCALE = 0.70
_HAND_SRC_H_FRAC = 0.72

# Exact measured normalized (x, y) fingernail-center coordinates on
# assets/hand_left.png (602x900) and assets/hand_right.png (578x900).
_LEFT_TIPS: dict[str, tuple[float, float]] = {
    "LP": (0.355, 0.130),
    "LR": (0.575, 0.045),
    "LM": (0.735, 0.028),
    "LI": (0.875, 0.105),
    "TH": (0.955, 0.350),
}
_RIGHT_TIPS: dict[str, tuple[float, float]] = {
    "TH": (0.055, 0.350),
    "RI": (0.110, 0.105),
    "RM": (0.255, 0.030),
    "RR": (0.425, 0.048),
    "RP": (0.660, 0.132),
}


class _HandsOverlay(QWidget):
    """Mouse-transparent hands aligned pixel-accurately to every key."""

    def __init__(self, keyboard: "OnScreenKeyboardWidget") -> None:
        super().__init__(keyboard)
        self._keyboard = keyboard
        self._enabled = True
        self._opacity = 0.35
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        left_path = _ASSETS_DIR / "hand_left.png"
        right_path = _ASSETS_DIR / "hand_right.png"
        raw_left = QPixmap(str(left_path)) if left_path.is_file() else QPixmap()
        raw_right = QPixmap(str(right_path)) if right_path.is_file() else QPixmap()
        # Pre-crop excess lower forearm once at load time (never per-frame).
        self._left_orig_size = (raw_left.width(), raw_left.height())
        self._right_orig_size = (raw_right.width(), raw_right.height())
        self._left_pix = (
            raw_left.copy(0, 0, raw_left.width(), int(raw_left.height() * _HAND_SRC_H_FRAC))
            if not raw_left.isNull()
            else QPixmap()
        )
        self._right_pix = (
            raw_right.copy(0, 0, raw_right.width(), int(raw_right.height() * _HAND_SRC_H_FRAC))
            if not raw_right.isNull()
            else QPixmap()
        )
        self._scaled_left = QPixmap()
        self._scaled_right = QPixmap()
        self._scaled_left_size = (0, 0)
        self._scaled_right_size = (0, 0)
        self._home_geom_cache: tuple[QRectF, QRectF] | None = None

        # Current and target (dx, dy) offsets from resting home-row anchor.
        self._cur_left = QPointF(0.0, 0.0)
        self._tgt_left = QPointF(0.0, 0.0)
        self._cur_right = QPointF(0.0, 0.0)
        self._tgt_right = QPointF(0.0, 0.0)

        self._glide_timer = QTimer(self)
        self._glide_timer.setInterval(25)
        self._glide_timer.timeout.connect(self._step_glide)

    def set_enabled(self, enabled: bool) -> None:
        if self._enabled != enabled:
            self._enabled = enabled
            self.setVisible(enabled and self._opacity > 0.001)
            self.update()

    def set_opacity(self, percent: int) -> None:
        clamped = max(0, min(100, int(percent)))
        self._opacity = clamped / 100.0
        self.setVisible(self._enabled and self._opacity > 0.001)
        self.update()

    def has_assets(self) -> bool:
        return not self._left_pix.isNull() and not self._right_pix.isNull()

    def invalidate_cache(self) -> None:
        self._home_geom_cache = None

    def _compute_home_geometry(self) -> tuple[QRectF, QRectF] | None:
        if self._home_geom_cache is not None:
            return self._home_geom_cache
        btns = self._keyboard._buttons
        required = ("a", "f", "j", "semicolon", "space")
        if not all(k in btns for k in required):
            return None

        a_c = btns["a"].geometry().center()
        f_c = btns["f"].geometry().center()
        j_c = btns["j"].geometry().center()
        semi_c = btns["semicolon"].geometry().center()

        ow_l, oh_l = self._left_orig_size
        ow_r, oh_r = self._right_orig_size

        # Scale left hand so LP -> LI matches A -> F (3 key pitches exact).
        l_span_px = max(60.0, float(f_c.x() - a_c.x()))
        l_norm_span = _LEFT_TIPS["LI"][0] - _LEFT_TIPS["LP"][0]
        l_w = l_span_px / l_norm_span
        l_h = l_w * (oh_l / max(1, ow_l)) * _HAND_Y_SCALE
        l_x = float(a_c.x()) - _LEFT_TIPS["LP"][0] * l_w
        l_y = float(a_c.y()) - _LEFT_TIPS["LP"][1] * l_h

        # Scale right hand so RI -> RP matches J -> ; (3 key pitches exact).
        r_span_px = max(60.0, float(semi_c.x() - j_c.x()))
        r_norm_span = _RIGHT_TIPS["RP"][0] - _RIGHT_TIPS["RI"][0]
        r_w = r_span_px / r_norm_span
        r_h = r_w * (oh_r / max(1, ow_r)) * _HAND_Y_SCALE
        r_x = float(j_c.x()) - _RIGHT_TIPS["RI"][0] * r_w
        r_y = float(j_c.y()) - _RIGHT_TIPS["RI"][1] * r_h

        self._home_geom_cache = (QRectF(l_x, l_y, l_w, l_h), QRectF(r_x, r_y, r_w, r_h))
        return self._home_geom_cache

    def _ensure_scaled_pixmaps(self, left_draw: QRectF, right_draw: QRectF) -> None:
        ls = (max(1, round(left_draw.width())), max(1, round(left_draw.height())))
        if ls != self._scaled_left_size and not self._left_pix.isNull():
            self._scaled_left = self._left_pix.scaled(
                ls[0], ls[1],
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._scaled_left_size = ls
        rs = (max(1, round(right_draw.width())), max(1, round(right_draw.height())))
        if rs != self._scaled_right_size and not self._right_pix.isNull():
            self._scaled_right = self._right_pix.scaled(
                rs[0], rs[1],
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._scaled_right_size = rs

    def _target_offsets_for_key(
        self,
        key_id: str | None,
        left_home: QRectF,
        right_home: QRectF,
    ) -> tuple[QPointF, QPointF]:
        """Compute (left_offset, right_offset) placing the assigned fingertip dead-center on key_id."""
        zero = QPointF(0.0, 0.0)
        if not key_id or key_id not in self._keyboard._buttons:
            return zero, zero

        finger = FINGER_BY_KEY_ID.get(key_id, "")
        key_c = self._keyboard._buttons[key_id].geometry().center()
        kx, ky = float(key_c.x()), float(key_c.y())

        if finger in _LEFT_TIPS and finger != "TH":
            nx, ny = _LEFT_TIPS[finger]
            tip_home_x = left_home.left() + nx * left_home.width()
            tip_home_y = left_home.top() + ny * left_home.height()
            return QPointF(kx - tip_home_x, ky - tip_home_y), zero

        if finger in _RIGHT_TIPS and finger != "TH":
            nx, ny = _RIGHT_TIPS[finger]
            tip_home_x = right_home.left() + nx * right_home.width()
            tip_home_y = right_home.top() + ny * right_home.height()
            return zero, QPointF(kx - tip_home_x, ky - tip_home_y)

        if key_id == "space":
            # Both thumbs hover over the Spacebar symmetrically; slide gently so right thumb hits center-right.
            sp = self._keyboard._buttons["space"].geometry()
            rx, ry = _RIGHT_TIPS["TH"]
            rt_x = right_home.left() + rx * right_home.width()
            rt_y = right_home.top() + ry * right_home.height()
            lx, ly = _LEFT_TIPS["TH"]
            lt_x = left_home.left() + lx * left_home.width()
            lt_y = left_home.top() + ly * left_home.height()
            return (
                QPointF((sp.left() + sp.width() * 0.40) - lt_x, sp.center().y() - lt_y),
                QPointF((sp.left() + sp.width() * 0.60) - rt_x, sp.center().y() - rt_y),
            )

        return zero, zero

    def sync_target(self, key_id: str | None, *, immediate: bool = False) -> None:
        geom = self._compute_home_geometry()
        if geom is None:
            return
        left_home, right_home = geom
        self._tgt_left, self._tgt_right = self._target_offsets_for_key(
            key_id, left_home, right_home
        )
        if immediate:
            self._cur_left = QPointF(self._tgt_left)
            self._cur_right = QPointF(self._tgt_right)
            self._glide_timer.stop()
            self.update()
        else:
            if not self._glide_timer.isActive():
                self._glide_timer.start()

    def _step_glide(self) -> None:
        def lerp(cur: QPointF, tgt: QPointF) -> QPointF:
            return QPointF(
                cur.x() + (tgt.x() - cur.x()) * 0.36,
                cur.y() + (tgt.y() - cur.y()) * 0.36,
            )

        self._cur_left = lerp(self._cur_left, self._tgt_left)
        self._cur_right = lerp(self._cur_right, self._tgt_right)

        done_l = abs(self._cur_left.x() - self._tgt_left.x()) < 0.8 and abs(self._cur_left.y() - self._tgt_left.y()) < 0.8
        done_r = abs(self._cur_right.x() - self._tgt_right.x()) < 0.8 and abs(self._cur_right.y() - self._tgt_right.y()) < 0.8
        if done_l and done_r:
            self._cur_left = QPointF(self._tgt_left)
            self._cur_right = QPointF(self._tgt_right)
            self._glide_timer.stop()
        self.update()

    def active_fingertip_pos(self, key_id: str | None) -> QPointF | None:
        """Return the current painted center of the active finger for `key_id`."""
        geom = self._compute_home_geometry()
        if geom is None or not key_id:
            return None
        left_home, right_home = geom
        finger = FINGER_BY_KEY_ID.get(key_id, "")
        if finger in _LEFT_TIPS and finger != "TH":
            nx, ny = _LEFT_TIPS[finger]
            rect = left_home.translated(self._cur_left)
            return QPointF(rect.left() + nx * rect.width(), rect.top() + ny * rect.height())
        if finger in _RIGHT_TIPS and finger != "TH":
            nx, ny = _RIGHT_TIPS[finger]
            rect = right_home.translated(self._cur_right)
            return QPointF(rect.left() + nx * rect.width(), rect.top() + ny * rect.height())
        if key_id == "space":
            nx, ny = _RIGHT_TIPS["TH"]
            rect = right_home.translated(self._cur_right)
            return QPointF(rect.left() + nx * rect.width(), rect.top() + ny * rect.height())
        return None

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        if not self._enabled or self._opacity <= 0.001 or not self.has_assets():
            return
        btns = self._keyboard._buttons
        geom = self._compute_home_geometry()
        if geom is None:
            return
        left_home, right_home = geom
        left_rect = left_home.translated(self._cur_left)
        right_rect = right_home.translated(self._cur_right)

        # Draw the FULL hand (fingertips, palm, and wrist) down to the panel bottom edge.
        top_clip = btns["1"].geometry().top() if "1" in btns else 36
        bottom_clip = self.height() - 2
        if bottom_clip <= top_clip:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipRect(QRectF(2, top_clip, self.width() - 4, bottom_clip - top_clip))

        # Blit pre-scaled cached pixmaps (1:1 fast copy, zero per-frame resampling)
        left_draw = QRectF(
            left_rect.left(),
            left_rect.top(),
            left_rect.width(),
            left_rect.height() * _HAND_SRC_H_FRAC,
        )
        right_draw = QRectF(
            right_rect.left(),
            right_rect.top(),
            right_rect.width(),
            right_rect.height() * _HAND_SRC_H_FRAC,
        )
        self._ensure_scaled_pixmaps(left_draw, right_draw)
        p.setOpacity(self._opacity)
        p.drawPixmap(round(left_draw.left()), round(left_draw.top()), self._scaled_left)
        p.drawPixmap(round(right_draw.left()), round(right_draw.top()), self._scaled_right)

        # Subtle highlight ring on the exact active fingertip touching the target key.
        target_id = self._keyboard._target_key_id
        tip_pos = self.active_fingertip_pos(target_id)
        if tip_pos is not None:
            p.setOpacity(min(0.92, self._opacity + 0.45))
            r = max(7.0, min(14.0, btns["a"].height() * 0.17))
            p.setPen(QPen(QColor("#047857"), 2.2))
            p.setBrush(QColor(16, 185, 129, 95))
            p.drawEllipse(tip_pos, r, r)
            if target_id == "space":
                lx, ly = _LEFT_TIPS["TH"]
                lrect = left_home.translated(self._cur_left)
                lt_pos = QPointF(lrect.left() + lx * lrect.width(), lrect.top() + ly * lrect.height())
                p.drawEllipse(lt_pos, r, r)


class OnScreenKeyboardWidget(QWidget):
    """Visual-only US ANSI 104-key main block (students type on real keyboard)."""

    handsSettingsChanged = Signal(bool, int)  # visible, opacity_percent

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._language: LanguageCode = "kh"
        self._layer: LayerName = "normal"
        self._zwsp_on_space = True
        self._finger_enabled = True
        self._target_key_id: str | None = None
        self._target_layer: LayerName = "normal"
        self._buttons: dict[str, _KeyButton] = {}
        self._flash_timers: dict[str, QTimer] = {}
        self._hands_visible = True
        self._hands_opacity = 35

        self.setObjectName("keyboardPanel")
        self._build_ui()
        self._hands_overlay = _HandsOverlay(self)
        self._hands_overlay.set_opacity(self._hands_opacity)
        self._hands_overlay.set_enabled(self._hands_visible)
        self._hands_overlay.setGeometry(self.rect())
        self._hands_overlay.raise_()
        self.refresh_keys()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        w = self.width()
        if hasattr(self, "_hint_label"):
            self._hint_label.setVisible(w >= 1120)
        if hasattr(self, "_bksp_btn"):
            self._bksp_btn.setText("⌫ Backspace" if w >= 920 else "⌫ Bksp")
        if hasattr(self, "_hands_overlay"):
            self._hands_overlay.setGeometry(self.rect())
            self._hands_overlay.invalidate_cache()
            self._hands_overlay.sync_target(self._target_key_id, immediate=True)
            self._hands_overlay.raise_()
            self._hands_overlay.update()

    def _add_char_key(self, row_layout: QHBoxLayout, key_id: str, stretch: int = 4) -> None:
        btn = _KeyButton(BY_KEY_ID[key_id], self)
        self._buttons[key_id] = btn
        row_layout.addWidget(btn, stretch=stretch)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 6, 8, 6)
        root.setSpacing(4)

        # Header
        header = QHBoxLayout()
        header.setSpacing(8)
        self._title_label = QLabel("Khmer (NiDA) Keyboard")
        self._title_label.setObjectName("keyboardTitle")
        header.addWidget(self._title_label)

        self._layer_badge = QLabel("Layer: Normal")
        self._layer_badge.setObjectName("layerBadge")
        header.addWidget(self._layer_badge)

        header.addSpacing(8)
        self.hands_toggle_btn = QPushButton("Hands")
        self.hands_toggle_btn.setCheckable(True)
        self.hands_toggle_btn.setChecked(True)
        self.hands_toggle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.hands_toggle_btn.setToolTip("Show or hide the semi-transparent hands overlay")
        self.hands_toggle_btn.setStyleSheet("QPushButton { padding: 2px 10px; font-size: 12px; }")
        self.hands_toggle_btn.toggled.connect(self._on_hands_toggled)
        header.addWidget(self.hands_toggle_btn)

        self.hands_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.hands_opacity_slider.setRange(0, 100)
        self.hands_opacity_slider.setValue(self._hands_opacity)
        self.hands_opacity_slider.setFixedWidth(92)
        self.hands_opacity_slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.hands_opacity_slider.setToolTip("Adjust hands overlay opacity (0%–100%)")
        self.hands_opacity_slider.valueChanged.connect(self._on_hands_opacity_changed)
        header.addWidget(self.hands_opacity_slider)

        self.hands_opacity_label = QLabel(f"{self._hands_opacity}%")
        self.hands_opacity_label.setMinimumWidth(34)
        self.hands_opacity_label.setStyleSheet("color: #475569; font-size: 11px; font-weight: 600;")
        header.addWidget(self.hands_opacity_label)

        header.addStretch(1)

        self._hint_label = QLabel(
            "Guide only — type on your real keyboard • F & J have home-row bars"
        )
        self._hint_label.setObjectName("keyboardHint")
        header.addWidget(self._hint_label)
        root.addLayout(header)

        # Row 1: ` 1 2 3 4 5 6 7 8 9 0 - = Backspace  (total = 60)
        r1 = QHBoxLayout()
        r1.setSpacing(4)
        for m in NIDA_ROWS[0]:
            self._add_char_key(r1, m.key_id, stretch=4)
        self._bksp_btn = _make_special_key("⌫ Backspace", tooltip="Backspace")
        r1.addWidget(self._bksp_btn, stretch=8)
        root.addLayout(r1, stretch=5)

        # Row 2: Tab Q W E R T Y U I O P [ ] \  (total = 60)
        r2 = QHBoxLayout()
        r2.setSpacing(4)
        r2.addWidget(_make_special_key("Tab ⇥", tooltip="Tab"), stretch=6)
        for m in NIDA_ROWS[1]:
            self._add_char_key(r2, m.key_id, stretch=6 if m.key_id == "backslash" else 4)
        root.addLayout(r2, stretch=5)

        # Row 3: Caps Lock A S D F G H J K L ; ' Enter  (total = 60)
        r3 = QHBoxLayout()
        r3.setSpacing(4)
        r3.addWidget(_make_special_key("Caps", tooltip="Caps Lock"), stretch=7)
        for m in NIDA_ROWS[2]:
            self._add_char_key(r3, m.key_id, stretch=4)
        r3.addWidget(_make_special_key("Enter ↵", tooltip="Enter"), stretch=9)
        root.addLayout(r3, stretch=5)

        # Row 4: Shift(L) Z X C V B N M , . / Shift(R)  (total = 60)
        r4 = QHBoxLayout()
        r4.setSpacing(4)
        self._lshift_btn = _make_special_key("⇧ Shift", tooltip="Left Shift")
        r4.addWidget(self._lshift_btn, stretch=9)
        for m in NIDA_ROWS[3]:
            self._add_char_key(r4, m.key_id, stretch=4)
        self._rshift_btn = _make_special_key("⇧ Shift", tooltip="Right Shift")
        r4.addWidget(self._rshift_btn, stretch=11)
        root.addLayout(r4, stretch=5)

        # Row 5: Ctrl Win Alt [Space] AltGr Win Menu Ctrl  (total = 60)
        r5 = QHBoxLayout()
        r5.setSpacing(4)
        r5.addWidget(_make_special_key("Ctrl", bottom_row=True), stretch=5)
        r5.addWidget(_make_special_key("Win", bottom_row=True), stretch=5)
        r5.addWidget(_make_special_key("Alt", bottom_row=True), stretch=5)

        space_btn = _KeyButton(BY_KEY_ID["space"], self)
        space_btn.setMinimumHeight(_MIN_BOTTOM_HEIGHT)
        space_btn.setMaximumHeight(_MAX_BOTTOM_HEIGHT)
        self._buttons["space"] = space_btn
        r5.addWidget(space_btn, stretch=25)

        self._altgr_btn = _make_special_key(
            "AltGr",
            bottom_row=True,
            tooltip="Right Alt (AltGr) — Khmer rare vowels & symbols",
        )
        r5.addWidget(self._altgr_btn, stretch=5)

        r5.addWidget(_make_special_key("Win", bottom_row=True), stretch=5)
        r5.addWidget(_make_special_key("Menu", bottom_row=True), stretch=5)
        r5.addWidget(_make_special_key("Ctrl", bottom_row=True), stretch=5)
        root.addLayout(r5, stretch=4)

        # Compact finger-zone color legend.
        self._legend_row = QWidget(self)
        legend_layout = QHBoxLayout(self._legend_row)
        legend_layout.setContentsMargins(2, 2, 2, 0)
        legend_layout.setSpacing(8)
        legend_layout.addStretch(1)
        for code in FINGER_ORDER:
            swatch = QLabel()
            swatch.setFixedSize(12, 12)
            swatch.setStyleSheet(
                f"background-color: {FINGER_COLORS[code]}; "
                "border: 1px solid #94a3b8; border-radius: 3px;"
            )
            txt = QLabel(FINGER_NAMES[code])
            txt.setStyleSheet("color: #475569; font-size: 11px;")
            legend_layout.addWidget(swatch)
            legend_layout.addWidget(txt)
        legend_layout.addStretch(1)
        root.addWidget(self._legend_row)

    def _sync_mod_styles(self) -> None:
        # Highlight the opposite-hand Shift key (classic touch typing), or both for Space.
        lshift_target = False
        rshift_target = False
        if self._target_key_id is not None and self._target_layer == "shift":
            finger = FINGER_BY_KEY_ID.get(self._target_key_id, "")
            if finger in _LEFT_HAND_FINGERS:
                rshift_target = True
            elif finger in _RIGHT_HAND_FINGERS:
                lshift_target = True
            else:
                lshift_target = True
                rshift_target = True

        altgr_target = self._target_key_id is not None and self._target_layer == "altgr"

        for btn, active in (
            (self._lshift_btn, lshift_target),
            (self._rshift_btn, rshift_target),
            (self._altgr_btn, altgr_target),
        ):
            new_val = "true" if active else "false"
            if btn.property("targetMod") != new_val:
                btn.setProperty("targetMod", new_val)
                btn.style().unpolish(btn)
                btn.style().polish(btn)

    def set_language(self, language: LanguageCode) -> None:
        self._language = language
        self._title_label.setText(
            "English (QWERTY) Keyboard" if language == "en" else "Khmer (NiDA) Keyboard"
        )
        self._altgr_btn.setEnabled(language == "kh")
        self.refresh_keys()

    def hands_opacity(self) -> int:
        return self._hands_opacity

    def hands_visible(self) -> bool:
        return self._hands_visible

    def set_hands_visible(self, visible: bool, *, emit_signal: bool = True) -> None:
        self._hands_visible = bool(visible)
        self.hands_toggle_btn.blockSignals(True)
        self.hands_toggle_btn.setChecked(self._hands_visible)
        self.hands_toggle_btn.blockSignals(False)
        self.hands_opacity_slider.setEnabled(self._hands_visible)
        self.hands_opacity_label.setEnabled(self._hands_visible)
        self._hands_overlay.set_enabled(self._hands_visible)
        self._hands_overlay.raise_()
        if emit_signal:
            self.handsSettingsChanged.emit(self._hands_visible, self._hands_opacity)

    def set_hands_opacity(self, percent: int, *, emit_signal: bool = True) -> None:
        clamped = max(0, min(100, int(percent)))
        self._hands_opacity = clamped
        self.hands_opacity_slider.blockSignals(True)
        self.hands_opacity_slider.setValue(clamped)
        self.hands_opacity_slider.blockSignals(False)
        self.hands_opacity_label.setText(f"{clamped}%")
        self._hands_overlay.set_opacity(clamped)
        self._hands_overlay.raise_()
        if emit_signal:
            self.handsSettingsChanged.emit(self._hands_visible, self._hands_opacity)

    def _on_hands_toggled(self, checked: bool) -> None:
        self.set_hands_visible(checked)

    def _on_hands_opacity_changed(self, value: int) -> None:
        self.set_hands_opacity(value)

    def set_finger_guide_enabled(self, enabled: bool) -> None:
        self._finger_enabled = bool(enabled)
        self._legend_row.setVisible(self._finger_enabled)
        for btn in self._buttons.values():
            btn.set_finger_enabled(self._finger_enabled)
        self._hands_overlay.update()

    def set_khmer_font_family(self, family: str) -> None:
        for btn in self._buttons.values():
            btn.set_khmer_font_family(family)

    def set_zwsp_on_space(self, enabled: bool) -> None:
        self._zwsp_on_space = bool(enabled)
        self.refresh_keys()

    def set_layer(self, layer: LayerName) -> None:
        self._layer = layer
        self._sync_mod_styles()
        self.refresh_keys()

    def set_target_key(self, key_id: str | None, layer: LayerName = "normal") -> None:
        """Highlight the exact next key (and opposite-hand Shift / AltGr) for the tutor."""
        prev = self._target_key_id
        prev_layer = self._layer
        if prev and prev in self._buttons:
            self._buttons[prev].set_target(False)
        self._target_key_id = key_id
        self._target_layer = layer if key_id is not None else "normal"
        if key_id and key_id in self._buttons:
            self._buttons[key_id].set_target(True)
        self._layer = self._target_layer
        self._sync_mod_styles()
        if self._layer != prev_layer:
            self.refresh_keys()
        if hasattr(self, "_hands_overlay"):
            self._hands_overlay.sync_target(self._target_key_id)

    def refresh_keys(self) -> None:
        label_map = {"normal": "Normal", "shift": "Shift", "altgr": "AltGr"}
        self._layer_badge.setText(f"Layer: {label_map.get(self._layer, self._layer)}")
        for btn in self._buttons.values():
            btn.update_state(
                language=self._language,
                layer=self._layer,
                zwsp_on_space=self._zwsp_on_space,
            )

    def flash_key(
        self,
        key_id: str,
        duration_ms: int = 130,
        *,
        correct: bool = True,
    ) -> None:
        btn = self._buttons.get(key_id)
        if btn is None:
            return
        color = "#4f46e5" if correct else "#dc2626"
        btn.set_flashing(True, color=color)
        timer = self._flash_timers.get(key_id)
        if timer is None:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda kid=key_id: self._buttons[kid].set_flashing(False))
            self._flash_timers[key_id] = timer
        timer.start(duration_ms)

    def button_count(self) -> int:
        return len(self._buttons)

    def expected_key_count(self) -> int:
        return len(ALL_KEYS)
