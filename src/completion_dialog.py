"""Animated celebration popup shown when a student finishes a typing lesson."""

from __future__ import annotations

import math
import random

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPaintEvent,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.leaderboard_dialog import clamp_dialog_size
from src.nida_layout import BY_KEY_ID
from src.typing_engine import SessionSummary

KHMER_FONT = "Khmer OS Battambang"

_CONFETTI_COLORS = (
    QColor("#f59e0b"),  # amber
    QColor("#10b981"),  # emerald
    QColor("#3b82f6"),  # sky blue
    QColor("#ec4899"),  # pink
    QColor("#8b5cf6"),  # violet
    QColor("#f97316"),  # orange
)


def _format_duration(seconds: float) -> str:
    whole = int(max(0.0, seconds))
    mins, secs = divmod(whole, 60)
    return f"{mins}:{secs:02d}"


def _star_polygon(cx: float, cy: float, outer_r: float, inner_r: float) -> QPolygonF:
    pts: list[QPointF] = []
    for i in range(10):
        angle = math.radians(-90 + i * 36)
        r = outer_r if i % 2 == 0 else inner_r
        pts.append(QPointF(cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    return QPolygonF(pts)


class _AnimatedStarsWidget(QWidget):
    """Draws 3 stars that pop in sequentially with a bouncy OutBack animation."""

    def __init__(self, earned_stars: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._earned = max(0, min(3, earned_stars))
        self._progress = [0.0, 0.0, 0.0]
        self._elapsed_ms = 0
        self.setFixedHeight(78)

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._step)

    def start(self) -> None:
        self._elapsed_ms = 0
        self._progress = [0.0, 0.0, 0.0]
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _out_back(self, t: float) -> float:
        t = max(0.0, min(1.0, t))
        c1 = 1.70158
        c3 = c1 + 1.0
        return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)

    def _step(self) -> None:
        self._elapsed_ms += 16
        all_done = True
        for i in range(3):
            delay = 80 + i * 160
            local_t = (self._elapsed_ms - delay) / 360.0
            if local_t < 1.0:
                all_done = False
            self._progress[i] = max(0.0, min(1.0, local_t))
        self.update()
        if all_done:
            self._timer.stop()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = self.width() / 2.0
        cy = self.height() / 2.0 + 2
        spacing = 68.0

        for i in range(3):
            x = cx + (i - 1) * spacing
            y = cy - (6 if i == 1 else 0)
            is_earned = i < self._earned
            t = self._progress[i]
            if is_earned and t > 0:
                scale = self._out_back(t)
            else:
                scale = 0.85 if not is_earned else 0.25

            outer_r = (26.0 if i == 1 else 22.0) * scale
            inner_r = outer_r * 0.46

            if is_earned and t > 0:
                # Soft warm glow halo behind earned star
                halo_alpha = int(70 * min(1.0, t))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(251, 191, 36, halo_alpha))
                p.drawEllipse(QPointF(x, y), outer_r * 1.28, outer_r * 1.28)

                fill = QColor("#fbbf24")
                edge = QColor("#d97706")
            else:
                fill = QColor("#e2e8f0")
                edge = QColor("#cbd5e1")

            p.setPen(QPen(edge, 2.0))
            p.setBrush(fill)
            p.drawPolygon(_star_polygon(x, y, max(2.0, outer_r), max(1.0, inner_r)))


class _ConfettiOverlay(QWidget):
    """Lightweight falling confetti painted purely with QPainter (zero assets)."""

    def __init__(self, parent: QWidget | None = None, *, active: bool = True) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._rng = random.Random()
        self._particles: list[dict] = []
        self._active = active
        self._elapsed_ms = 0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        if not self._active:
            return
        self._elapsed_ms = 0
        w = max(320, self.width())
        self._particles = []
        for _ in range(42):
            self._particles.append(
                {
                    "x": self._rng.uniform(0.05 * w, 0.95 * w),
                    "y": self._rng.uniform(-60, 40),
                    "vx": self._rng.uniform(-1.3, 1.3),
                    "vy": self._rng.uniform(1.8, 3.8),
                    "w": self._rng.uniform(6, 11),
                    "h": self._rng.uniform(4, 7),
                    "rot": self._rng.uniform(0, 360),
                    "vrot": self._rng.uniform(-8, 8),
                    "color": self._rng.choice(_CONFETTI_COLORS),
                }
            )
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _tick(self) -> None:
        self._elapsed_ms += 16
        h = max(200, self.height())
        alive = False
        for pt in self._particles:
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["vy"] += 0.03
            pt["rot"] += pt["vrot"]
            if pt["y"] < h + 20:
                alive = True
        self.update()
        if not alive or self._elapsed_ms >= 3200:
            self._timer.stop()
            self._particles.clear()
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        if not self._particles:
            return
        fade = max(0.0, 1.0 - max(0.0, (self._elapsed_ms - 2200) / 1000.0))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        for pt in self._particles:
            c = QColor(pt["color"])
            c.setAlphaF(0.88 * fade)
            p.save()
            p.translate(pt["x"], pt["y"])
            p.rotate(pt["rot"])
            p.setBrush(c)
            p.drawRoundedRect(
                QRectF(-pt["w"] / 2, -pt["h"] / 2, pt["w"], pt["h"]),
                1.5,
                1.5,
            )
            p.restore()


class _MetricTile(QFrame):
    def __init__(self, label: str, accent_bg: str, accent_fg: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            f"QFrame {{ background-color: {accent_bg}; border-radius: 12px; border: none; }}"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(1)

        self.value_lbl = QLabel("0")
        self.value_lbl.setFont(QFont(KHMER_FONT, 16, QFont.Weight.Bold))
        self.value_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_lbl.setStyleSheet(f"color: {accent_fg}; background: transparent;")
        lay.addWidget(self.value_lbl)

        title_lbl = QLabel(label)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet(f"color: {accent_fg}; font-size: 11px; font-weight: 700; background: transparent;")
        lay.addWidget(title_lbl)


class LessonCompleteDialog(QDialog):
    """Animated celebration dialog asking the student to Try Again or go Next Lesson."""

    tryAgainRequested = Signal()
    nextLessonRequested = Signal()

    def __init__(
        self,
        summary: SessionSummary,
        *,
        lesson_title: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._summary = summary
        self._lesson_title = lesson_title
        self.action: str | None = None

        self.setWindowTitle("Lesson Complete!")
        self.setModal(True)
        clamp_dialog_size(self, 470, 390)

        self._count_elapsed = 0
        self._count_timer = QTimer(self)
        self._count_timer.setInterval(16)
        self._count_timer.timeout.connect(self._tick_counters)

        self._fade_anim: QPropertyAnimation | None = None
        self._build_ui()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0.0, QColor("#fffdf5"))
        grad.setColorAt(0.6, QColor("#fefce8"))
        grad.setColorAt(1.0, QColor("#ecfdf5"))
        p.fillRect(self.rect(), grad)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(10)

        # Card surface
        card = QFrame(self)
        card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 2px solid #fde68a; border-radius: 18px; }"
        )
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(15, 23, 42, 28))
        card.setGraphicsEffect(shadow)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 16, 20, 18)
        lay.setSpacing(10)

        # Sequential animated stars
        self._stars = _AnimatedStarsWidget(self._summary.stars, card)
        lay.addWidget(self._stars)

        # Bilingual celebration headline
        if self._summary.stars >= 3:
            heading = "អស្ចារ្យណាស់!  Awesome!"
            sub_color = "#15803d"
        elif self._summary.stars == 2:
            heading = "ល្អណាស់!  Great Job!"
            sub_color = "#0369a1"
        else:
            heading = "ខិតខំបន្ត!  Good Try!"
            sub_color = "#b45309"

        self._heading_lbl = QLabel(heading)
        self._heading_lbl.setFont(QFont(KHMER_FONT, 17, QFont.Weight.Bold))
        self._heading_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._heading_lbl.setStyleSheet(f"color: {sub_color}; border: none; background: transparent;")
        lay.addWidget(self._heading_lbl)

        if self._lesson_title:
            lesson_lbl = QLabel(self._lesson_title)
            lesson_lbl.setFont(QFont(KHMER_FONT, 10))
            lesson_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lesson_lbl.setWordWrap(True)
            lesson_lbl.setStyleSheet("color: #64748b; border: none; background: transparent;")
            lay.addWidget(lesson_lbl)

        # Metric tiles (WPM & Accuracy animate up!)
        grid = QHBoxLayout()
        grid.setSpacing(8)
        self._wpm_tile = _MetricTile("WPM", "#e0f2fe", "#0369a1", card)
        self._acc_tile = _MetricTile("Accuracy", "#dcfce7", "#15803d", card)
        self._time_tile = _MetricTile("Time", "#fef3c7", "#b45309", card)
        self._err_tile = _MetricTile("Errors", "#fee2e2" if self._summary.errors else "#f1f5f9", "#b91c1c" if self._summary.errors else "#475569", card)
        self._time_tile.value_lbl.setText(_format_duration(self._summary.elapsed_seconds))
        self._err_tile.value_lbl.setText(str(self._summary.errors))
        for tile in (self._wpm_tile, self._acc_tile, self._time_tile, self._err_tile):
            grid.addWidget(tile, stretch=1)
        lay.addLayout(grid)

        # Weak keys note or clean run badge
        weak_names = ", ".join(
            BY_KEY_ID[k].qwerty_label if k in BY_KEY_ID else k
            for k, _ in self._summary.weak_keys[:4]
        )
        note_text = f"Missed keys: {weak_names}" if weak_names else "Clean run — zero mistakes!"
        note = QLabel(note_text)
        note.setFont(QFont(KHMER_FONT, 10))
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setStyleSheet("color: #475569; border: none; background: transparent;")
        lay.addWidget(note)

        # Action buttons
        btns = QHBoxLayout()
        btns.setSpacing(10)

        self.try_again_btn = QPushButton("Try Again")
        self.try_again_btn.setFont(QFont(KHMER_FONT, 12, QFont.Weight.Bold))
        self.try_again_btn.setMinimumHeight(44)
        self.try_again_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.try_again_btn.setStyleSheet(
            "QPushButton { background-color: #fff7ed; color: #c2410c; "
            "border: 2px solid #fdba74; border-radius: 12px; padding: 6px 16px; }"
            "QPushButton:hover { background-color: #ffedd5; border-color: #f97316; }"
        )
        self.try_again_btn.clicked.connect(self._on_try_again)
        btns.addWidget(self.try_again_btn, stretch=1)

        self.next_lesson_btn = QPushButton("Next Lesson →")
        self.next_lesson_btn.setFont(QFont(KHMER_FONT, 12, QFont.Weight.Bold))
        self.next_lesson_btn.setMinimumHeight(44)
        self.next_lesson_btn.setDefault(True)
        self.next_lesson_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_lesson_btn.setStyleSheet(
            "QPushButton { background-color: #10b981; color: #ffffff; "
            "border: 2px solid #059669; border-radius: 12px; padding: 6px 16px; }"
            "QPushButton:hover { background-color: #059669; }"
        )
        self.next_lesson_btn.clicked.connect(self._on_next_lesson)
        btns.addWidget(self.next_lesson_btn, stretch=1)

        lay.addLayout(btns)
        root.addWidget(card)

        # Confetti overlay spans the full dialog without blocking clicks
        self._confetti = _ConfettiOverlay(self, active=(self._summary.stars >= 2))
        self._confetti.setGeometry(self.rect())
        self._confetti.raise_()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        if hasattr(self, "_confetti"):
            self._confetti.setGeometry(self.rect())

    def showEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().showEvent(event)
        self._confetti.setGeometry(self.rect())
        self._confetti.raise_()

        # Soft fade-in animation
        self.setWindowOpacity(0.0)
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(260)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.start()

        # Sequential stars + confetti + animated WPM/Accuracy count-up
        self._stars.start()
        self._confetti.start()
        self._count_elapsed = 0
        self._count_timer.start()

    def _tick_counters(self) -> None:
        self._count_elapsed += 16
        t = min(1.0, self._count_elapsed / 520.0)
        eased = 1.0 - (1.0 - t) ** 3
        self._wpm_tile.value_lbl.setText(f"{self._summary.wpm * eased:.1f}")
        self._acc_tile.value_lbl.setText(f"{self._summary.accuracy * eased:.0f}%")
        if t >= 1.0:
            self._wpm_tile.value_lbl.setText(f"{self._summary.wpm:.1f}")
            self._acc_tile.value_lbl.setText(f"{self._summary.accuracy:.1f}%")
            self._count_timer.stop()

    def _stop_animations(self) -> None:
        self._stars.stop()
        self._confetti.stop()
        self._count_timer.stop()
        if self._fade_anim is not None:
            self._fade_anim.stop()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self._stop_animations()
        super().closeEvent(event)

    def _on_try_again(self) -> None:
        self._stop_animations()
        self.action = "retry"
        self.tryAgainRequested.emit()
        self.accept()

    def _on_next_lesson(self) -> None:
        self._stop_animations()
        self.action = "next"
        self.nextLessonRequested.emit()
        self.accept()
