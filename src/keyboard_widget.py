"""Realistic ANSI 104-key main-block on-screen keyboard for Khmer (NiDA) & English.

Every row sums to exactly 60 stretch units (15 standard 1u keys) so key widths
and left/right edges align like a real physical US ANSI keyboard.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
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

        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(62)
        self.setMinimumWidth(42)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setProperty("keyCap", True)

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
        fill, border, text_color = self._background_color()
        bottom_border = border.darker(112)

        painter = QPainter(self)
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

        if self._language == "kh" or self.mapping.key_id == "space":
            hint_font = QFont(self.font())
            hint_font.setPointSize(8)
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
            sec_font.setPointSize(9)
            painter.setFont(sec_font)
            painter.setPen(sub_color)
            painter.drawText(
                rect.adjusted(14, -2, 0, 0),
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
                main_font.setPointSize(11 if self.mapping.key_id == "space" else 8)
                main_font.setBold(True)
            else:
                main_font.setPointSize(15 if self._language == "kh" else 14)
                main_font.setBold(self._language == "en" or self._is_target)
            painter.setFont(main_font)
            painter.setPen(text_color)

            if self.mapping.key_id == "space":
                main_rect = rect
            elif self._language == "en" and not self._secondary_text:
                main_rect = rect
            else:
                main_rect = rect.adjusted(0, 14, 0, -1)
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


def _make_special_key(
    label: str,
    *,
    height: int = 62,
    checkable: bool = False,
    tooltip: str = "",
    clickable: bool = True,
) -> QPushButton:
    btn = QPushButton(label)
    btn.setCheckable(checkable)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    btn.setMinimumHeight(height)
    btn.setMinimumWidth(36)
    btn.setProperty("modKey", True)
    btn.setCursor(
        Qt.CursorShape.PointingHandCursor if clickable else Qt.CursorShape.ArrowCursor
    )
    if tooltip:
        btn.setToolTip(tooltip)
    return btn


class OnScreenKeyboardWidget(QWidget):
    """Realistic US ANSI 104-key main block synced with the Typing Tutor."""

    keyClicked = Signal(str)
    backspaceClicked = Signal()
    layerLatchRequested = Signal(object)  # "shift" | "altgr" | None

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._language: LanguageCode = "kh"
        self._layer: LayerName = "normal"
        self._latched_layer: LayerName | None = None
        self._zwsp_on_space = True
        self._finger_enabled = True
        self._target_key_id: str | None = None
        self._target_layer: LayerName = "normal"
        self._buttons: dict[str, _KeyButton] = {}
        self._flash_timers: dict[str, QTimer] = {}

        self.setObjectName("keyboardPanel")
        self._build_ui()
        self.refresh_keys()

    @property
    def latched_layer(self) -> LayerName | None:
        return self._latched_layer

    def _add_char_key(self, row_layout: QHBoxLayout, key_id: str, stretch: int = 4) -> None:
        btn = _KeyButton(BY_KEY_ID[key_id], self)
        btn.clicked.connect(lambda _checked=False, kid=key_id: self.keyClicked.emit(kid))
        self._buttons[key_id] = btn
        row_layout.addWidget(btn, stretch=stretch)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 10)
        root.setSpacing(5)

        # Header
        header = QHBoxLayout()
        header.setSpacing(8)
        self._title_label = QLabel("Khmer (NiDA) Keyboard")
        self._title_label.setObjectName("keyboardTitle")
        header.addWidget(self._title_label)

        self._layer_badge = QLabel("Layer: Normal")
        self._layer_badge.setObjectName("layerBadge")
        header.addWidget(self._layer_badge)

        header.addStretch(1)

        self._hint_label = QLabel(
            "Green key = next key to press • F & J have home-row bars"
        )
        self._hint_label.setObjectName("keyboardHint")
        header.addWidget(self._hint_label)
        root.addLayout(header)

        # Row 1: ` 1 2 3 4 5 6 7 8 9 0 - = Backspace  (total = 60)
        r1 = QHBoxLayout()
        r1.setSpacing(4)
        for m in NIDA_ROWS[0]:
            self._add_char_key(r1, m.key_id, stretch=4)
        bksp = _make_special_key("⌫ Backspace", height=62, tooltip="Backspace (delete 1 code point)")
        bksp.clicked.connect(self.backspaceClicked.emit)
        r1.addWidget(bksp, stretch=8)
        root.addLayout(r1)

        # Row 2: Tab Q W E R T Y U I O P [ ] \  (total = 60)
        r2 = QHBoxLayout()
        r2.setSpacing(4)
        tab_btn = _make_special_key("Tab ⇥", height=62, tooltip="Tab", clickable=False)
        r2.addWidget(tab_btn, stretch=6)
        for m in NIDA_ROWS[1]:
            self._add_char_key(r2, m.key_id, stretch=6 if m.key_id == "backslash" else 4)
        root.addLayout(r2)

        # Row 3: Caps Lock A S D F G H J K L ; ' Enter  (total = 60)
        r3 = QHBoxLayout()
        r3.setSpacing(4)
        caps_btn = _make_special_key("Caps", height=62, tooltip="Caps Lock", clickable=False)
        r3.addWidget(caps_btn, stretch=7)
        for m in NIDA_ROWS[2]:
            self._add_char_key(r3, m.key_id, stretch=4)
        enter_btn = _make_special_key("Enter ↵", height=62, tooltip="Enter", clickable=False)
        r3.addWidget(enter_btn, stretch=9)
        root.addLayout(r3)

        # Row 4: Shift(L) Z X C V B N M , . / Shift(R)  (total = 60)
        r4 = QHBoxLayout()
        r4.setSpacing(4)
        self._lshift_btn = _make_special_key(
            "⇧ Shift", height=62, checkable=True, tooltip="Left Shift"
        )
        self._lshift_btn.clicked.connect(lambda: self._on_latch_clicked("shift"))
        r4.addWidget(self._lshift_btn, stretch=9)
        for m in NIDA_ROWS[3]:
            self._add_char_key(r4, m.key_id, stretch=4)
        self._rshift_btn = _make_special_key(
            "⇧ Shift", height=62, checkable=True, tooltip="Right Shift"
        )
        self._rshift_btn.clicked.connect(lambda: self._on_latch_clicked("shift"))
        r4.addWidget(self._rshift_btn, stretch=11)
        root.addLayout(r4)

        # Row 5: Ctrl Win Alt [Space] AltGr Win Menu Ctrl  (total = 60)
        r5 = QHBoxLayout()
        r5.setSpacing(4)
        r5.addWidget(_make_special_key("Ctrl", height=52, clickable=False), stretch=5)
        r5.addWidget(_make_special_key("Win", height=52, clickable=False), stretch=5)
        r5.addWidget(_make_special_key("Alt", height=52, clickable=False), stretch=5)

        space_btn = _KeyButton(BY_KEY_ID["space"], self)
        space_btn.setMinimumHeight(52)
        space_btn.clicked.connect(lambda _checked=False: self.keyClicked.emit("space"))
        self._buttons["space"] = space_btn
        r5.addWidget(space_btn, stretch=25)

        self._altgr_btn = _make_special_key(
            "AltGr",
            height=52,
            checkable=True,
            tooltip="Right Alt (AltGr) — Khmer rare vowels & symbols",
        )
        self._altgr_btn.clicked.connect(lambda: self._on_latch_clicked("altgr"))
        r5.addWidget(self._altgr_btn, stretch=5)

        r5.addWidget(_make_special_key("Win", height=52, clickable=False), stretch=5)
        r5.addWidget(_make_special_key("Menu", height=52, clickable=False), stretch=5)
        r5.addWidget(_make_special_key("Ctrl", height=52, clickable=False), stretch=5)
        root.addLayout(r5)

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

    def _on_latch_clicked(self, target: LayerName) -> None:
        if self._latched_layer == target:
            self._latched_layer = None
        else:
            self._latched_layer = target
        self._sync_mod_styles()
        self.layerLatchRequested.emit(self._latched_layer)

    def _sync_mod_styles(self) -> None:
        shift_latched = self._latched_layer == "shift"
        self._lshift_btn.setChecked(shift_latched)
        self._rshift_btn.setChecked(shift_latched)
        self._altgr_btn.setChecked(self._latched_layer == "altgr")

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

        self._lshift_btn.setProperty("targetMod", "true" if lshift_target else "false")
        self._rshift_btn.setProperty("targetMod", "true" if rshift_target else "false")
        self._altgr_btn.setProperty("targetMod", "true" if altgr_target else "false")
        for btn in (self._lshift_btn, self._rshift_btn, self._altgr_btn):
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def set_language(self, language: LanguageCode) -> None:
        self._language = language
        self._title_label.setText(
            "English (QWERTY) Keyboard" if language == "en" else "Khmer (NiDA) Keyboard"
        )
        self._altgr_btn.setEnabled(language == "kh")
        self.refresh_keys()

    def set_finger_guide_enabled(self, enabled: bool) -> None:
        self._finger_enabled = bool(enabled)
        self._legend_row.setVisible(self._finger_enabled)
        for btn in self._buttons.values():
            btn.set_finger_enabled(self._finger_enabled)

    def set_khmer_font_family(self, family: str) -> None:
        for btn in self._buttons.values():
            btn.set_khmer_font_family(family)

    def set_zwsp_on_space(self, enabled: bool) -> None:
        self._zwsp_on_space = bool(enabled)
        self.refresh_keys()

    def set_layer(self, layer: LayerName, *, latched_layer: LayerName | None = None) -> None:
        self._layer = layer
        if latched_layer is not None or layer == "normal":
            self._latched_layer = latched_layer
        self._sync_mod_styles()
        self.refresh_keys()

    def set_target_key(self, key_id: str | None, layer: LayerName = "normal") -> None:
        """Highlight the exact next key (and opposite-hand Shift / AltGr) for the tutor."""
        prev = self._target_key_id
        if prev and prev in self._buttons:
            self._buttons[prev].set_target(False)
        self._target_key_id = key_id
        self._target_layer = layer if key_id is not None else "normal"
        self._latched_layer = None
        if key_id and key_id in self._buttons:
            self._buttons[key_id].set_target(True)
        self._layer = self._target_layer
        self._sync_mod_styles()
        self.refresh_keys()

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
