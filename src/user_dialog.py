"""Playful classroom student-entry page (name only) and progress report dialogs."""

from __future__ import annotations

import csv
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.avatars import draw_avatar, fallback_avatar_for_name
from src.leaderboard import build_leaderboard
from src.leaderboard_dialog import InlineLeaderboardPanel, LeaderboardDialog, clamp_dialog_size
from src.lessons import get_lessons
from src.paths import ASSETS_DIR
from src.progress_store import ProgressStore
from src.user_store import StudentProfile, UserStore

KHMER_FONT = "Khmer OS Battambang"
_MAX_WELCOME_CARDS = 24

_CARD_ACCENTS = (
    ("#fff7ed", "#fdba74", "#f97316"),  # warm peach
    ("#eff6ff", "#93c5fd", "#2563eb"),  # sky blue
    ("#f0fdf4", "#86efac", "#16a34a"),  # mint green
    ("#fdf2f8", "#f9a8d4", "#db2777"),  # rosy pink
    ("#fefce8", "#fde047", "#ca8a04"),  # sunny yellow
    ("#eef2ff", "#a5b4fc", "#4f46e5"),  # soft indigo
)


def _stars_text(count: int) -> str:
    count = max(0, min(3, count))
    return ("★" * count) + ("☆" * (3 - count))


def _summarize_student_progress(
    store: ProgressStore,
) -> tuple[int, int, int, int, float, int]:
    """Return (kh_done, kh_total, en_done, en_total, best_wpm, total_stars)."""
    kh_lessons = get_lessons("kh")
    en_lessons = get_lessons("en")
    kh_done = 0
    en_done = 0
    best_wpm = 0.0
    total_stars = 0

    for lesson in kh_lessons:
        stats = store.lesson_stats(lesson.lesson_id)
        if stats:
            kh_done += 1
            best_wpm = max(best_wpm, float(stats.get("best_wpm", 0.0)))
            total_stars += int(stats.get("stars", 0))
    for lesson in en_lessons:
        stats = store.lesson_stats(lesson.lesson_id)
        if stats:
            en_done += 1
            best_wpm = max(best_wpm, float(stats.get("best_wpm", 0.0)))
            total_stars += int(stats.get("stars", 0))

    return kh_done, len(kh_lessons), en_done, len(en_lessons), best_wpm, total_stars


class _BrandBadge(QWidget):
    """Cute TypingKhmer app icon badge (falls back to a QPainter 4-keycap tile)."""

    def __init__(self, size: int = 62, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        from PySide6.QtGui import QPixmap

        icon_path = ASSETS_DIR / "app_icon.png"
        self._pixmap = QPixmap(str(icon_path)) if icon_path.is_file() else QPixmap()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w = self.width()

        if not self._pixmap.isNull():
            p.drawPixmap(QRectF(0, 0, w, w).toRect(), self._pixmap)
            return

        s = w / 58.0

        # Warm rounded base tile
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#f97316"))
        p.drawRoundedRect(QRectF(0, 2 * s, w, w - 2 * s), 14 * s, 14 * s)
        p.setBrush(QColor("#fffbeb"))
        p.drawRoundedRect(QRectF(0, 0, w, w - 4 * s), 14 * s, 14 * s)
        pen = QPen(QColor("#fdba74"), 2 * s)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(1 * s, 1 * s, w - 2 * s, w - 6 * s), 13 * s, 13 * s)

        keys = [
            (7, 7, "#fde047", "#713f12", "ក"),
            (31, 7, "#86efac", "#14532d", "A"),
            (7, 29, "#93c5fd", "#1e3a8a", "ខ"),
            (31, 29, "#f9a8d4", "#831843", "B"),
        ]
        p.setFont(QFont(KHMER_FONT, 10, QFont.Weight.Bold))
        for x, y, bg, fg, ch in keys:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(bg).darker(110))
            p.drawRoundedRect(QRectF(x * s, (y + 2) * s, 20 * s, 17 * s), 4 * s, 4 * s)
            p.setBrush(QColor(bg))
            p.drawRoundedRect(QRectF(x * s, y * s, 20 * s, 17 * s), 4 * s, 4 * s)
            p.setPen(QColor(fg))
            p.drawText(QRectF(x * s, y * s, 20 * s, 17 * s), Qt.AlignmentFlag.AlignCenter, ch)


class _ProgressAvatar(QWidget):
    """Cartoon avatar framed by a smooth circular lesson-progress ring."""

    def __init__(
        self,
        avatar_id: str,
        fraction: float,
        ring_color: str,
        size: int = 92,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._avatar_id = avatar_id
        self._fraction = max(0.0, min(1.0, fraction))
        self._ring_color = QColor(ring_color)
        self.setFixedSize(size, size)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        ring_w = 5.5
        ring_rect = QRectF(
            ring_w / 2 + 1,
            ring_w / 2 + 1,
            self.width() - ring_w - 2,
            self.height() - ring_w - 2,
        )

        # Track circle
        track_pen = QPen(QColor("#e5e7eb"), ring_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(track_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(ring_rect)

        # Active progress arc starting at 12 o'clock going clockwise
        if self._fraction > 0.0:
            arc_pen = QPen(self._ring_color, ring_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(arc_pen)
            span_angle = int(-self._fraction * 360 * 16)
            p.drawArc(ring_rect, 90 * 16, span_angle)

        # Inner avatar
        pad = 9
        avatar_rect = QRectF(pad, pad, self.width() - pad * 2, self.height() - pad * 2)
        draw_avatar(p, avatar_rect, self._avatar_id)


class _ClassroomStudentCard(QFrame):
    """Warm pastel student card with progress ring, avatar, name, and star badge."""

    clicked = Signal(object)  # StudentProfile
    removeRequested = Signal(object)  # StudentProfile

    def __init__(
        self,
        profile: StudentProfile,
        *,
        kh_done: int,
        kh_total: int,
        en_done: int,
        en_total: int,
        best_wpm: float,
        total_stars: int,
        rank: int = 0,
        accent_index: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.profile = profile
        bg_hex, border_hex, ring_hex = _CARD_ACCENTS[accent_index % len(_CARD_ACCENTS)]

        self.setObjectName("welcomeCard")
        self.setFixedSize(196, 208)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            f"QFrame#welcomeCard {{"
            f"  background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {bg_hex}, stop:0.46 #ffffff, stop:1 #ffffff);"
            f"  border: 2px solid {border_hex};"
            f"  border-radius: 18px;"
            f"}}"
            f"QFrame#welcomeCard:hover {{"
            f"  border: 2px solid {ring_hex};"
            f"  background-color: #ffffff;"
            f"}}"
        )

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(120, 53, 15, 22))
        self.setGraphicsEffect(shadow)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(4)

        # Top row: % pill + remove button
        total_all = max(1, kh_total + en_total)
        done_all = kh_done + en_done
        pct = int(round((done_all / total_all) * 100))

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        pill_text = f"#{rank:,} · {pct}%" if rank > 0 else f"{pct}%"
        pct_lbl = QLabel(pill_text)
        pct_lbl.setStyleSheet(
            f"background-color: {bg_hex}; color: {ring_hex}; "
            f"border: 1px solid {border_hex}; border-radius: 8px; "
            f"padding: 1px 7px; font-size: 10px; font-weight: 800;"
        )
        top_row.addWidget(pct_lbl)
        top_row.addStretch(1)

        rm_btn = QPushButton("×")
        rm_btn.setObjectName("welcomeRemoveBtn")
        rm_btn.setFixedSize(22, 22)
        rm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rm_btn.setToolTip(f"Remove {profile.name}")
        rm_btn.clicked.connect(lambda: self.removeRequested.emit(self.profile))
        top_row.addWidget(rm_btn)
        lay.addLayout(top_row)

        # Big friendly avatar with progress ring
        avatar_id = profile.avatar_id or fallback_avatar_for_name(profile.name)
        ring_avatar = _ProgressAvatar(avatar_id, done_all / total_all, ring_hex, 88, self)
        av_row = QHBoxLayout()
        av_row.addStretch(1)
        av_row.addWidget(ring_avatar)
        av_row.addStretch(1)
        lay.addLayout(av_row)

        # Student name
        name_lbl = QLabel(profile.name)
        name_lbl.setFont(QFont(KHMER_FONT, 12, QFont.Weight.Bold))
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setWordWrap(False)
        name_lbl.setStyleSheet("color: #1e1b4b; background: transparent;")
        name_lbl.setToolTip(profile.name)
        lay.addWidget(name_lbl)

        # Star badge + speed chip
        badge_row = QHBoxLayout()
        badge_row.setSpacing(6)
        badge_row.addStretch(1)
        star_lbl = QLabel(f"★ {total_stars}")
        star_lbl.setStyleSheet(
            "background-color: #fef3c7; color: #b45309; border: 1px solid #fcd34d; "
            "border-radius: 9px; padding: 1px 8px; font-size: 11px; font-weight: 800;"
        )
        badge_row.addWidget(star_lbl)
        if best_wpm > 0:
            wpm_lbl = QLabel(f"{best_wpm:.0f} WPM")
            wpm_lbl.setStyleSheet(
                "background-color: #e0f2fe; color: #0369a1; border: 1px solid #7dd3fc; "
                "border-radius: 9px; padding: 1px 8px; font-size: 11px; font-weight: 700;"
            )
            badge_row.addWidget(wpm_lbl)
        badge_row.addStretch(1)
        lay.addLayout(badge_row)

        # KH / EN compact progress line
        prog_lbl = QLabel(f"KH {kh_done}/{kh_total}  ·  EN {en_done}/{en_total}")
        prog_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prog_lbl.setStyleSheet("color: #64748b; font-size: 11px; background: transparent;")
        lay.addWidget(prog_lbl)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.profile)
        super().mouseReleaseEvent(event)


class _AddStudentCard(QFrame):
    """Friendly dashed card that focuses the name input bar."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("welcomeAddCard")
        self.setFixedSize(196, 208)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 34, 12, 20)
        lay.setSpacing(10)

        plus = QLabel("+")
        plus.setFixedSize(76, 76)
        plus.setAlignment(Qt.AlignmentFlag.AlignCenter)
        plus.setFont(QFont(KHMER_FONT, 30, QFont.Weight.Bold))
        plus.setStyleSheet(
            "background-color: #ffedd5; color: #ea580c; "
            "border: 2px dashed #fb923c; border-radius: 38px;"
        )
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(plus)
        row.addStretch(1)
        lay.addLayout(row)

        lbl = QLabel("New Student")
        lbl.setFont(QFont(KHMER_FONT, 12, QFont.Weight.Bold))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color: #c2410c; background: transparent;")
        lay.addWidget(lbl)

        sub = QLabel("Type your name above")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #9a3412; font-size: 11px; background: transparent;")
        lay.addWidget(sub)
        lay.addStretch(1)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class _StudentNameDialog(QDialog):
    """Minimal modal dialog asking for Student Name only."""

    def __init__(
        self,
        title: str,
        *,
        name: str = "",
        ok_label: str = "Save",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(360)

        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        lay.setContentsMargins(18, 16, 18, 16)

        lbl = QLabel("Student Name")
        lbl.setStyleSheet("font-weight: 700; color: #1e1b4b; font-size: 13px;")
        lay.addWidget(lbl)

        self.name_edit = QLineEdit(name)
        self.name_edit.setPlaceholderText("Enter name (e.g. Sok Dara or សុខ ដារ៉ា)")
        self.name_edit.setFont(QFont(KHMER_FONT, 12))
        self.name_edit.setMinimumHeight(40)
        lay.addWidget(self.name_edit)

        btns = QHBoxLayout()
        btns.addStretch(1)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(cancel_btn)

        save_btn = QPushButton(ok_label)
        save_btn.setObjectName("primaryBtn")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.accept)
        btns.addWidget(save_btn)
        lay.addLayout(btns)

    def value(self) -> str:
        return self.name_edit.text().strip()


class StudentProgressDialog(QDialog):
    """Detailed lesson history dialog for a single student with CSV export."""

    def __init__(
        self,
        student: StudentProfile,
        store: ProgressStore,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._student = student
        self._store = store

        self.setWindowTitle(f"Progress — {student.name}")
        clamp_dialog_size(self, 820, 560)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        kh_done, kh_total, en_done, en_total, best_wpm, total_stars = (
            _summarize_student_progress(store)
        )

        header = QHBoxLayout()
        title = QLabel(student.name)
        title.setFont(QFont(KHMER_FONT, 15, QFont.Weight.Bold))
        title.setStyleSheet("color: #1e1b4b;")
        header.addWidget(title)
        header.addStretch(1)

        summary = QLabel(
            f"★ {total_stars}  •  KH: {kh_done}/{kh_total}  •  "
            f"EN: {en_done}/{en_total}  •  Best: {best_wpm:.0f} WPM"
        )
        summary.setStyleSheet(
            "background-color: #fef3c7; color: #92400e; padding: 5px 12px; "
            "border-radius: 10px; border: 1px solid #fcd34d; "
            "font-weight: 700; font-size: 12px;"
        )
        header.addWidget(summary)
        lay.addLayout(header)

        self._table = QTableWidget(0, 7, self)
        self._table.setHorizontalHeaderLabels(
            ["Lang", "Lesson", "Status", "Stars", "Best WPM", "Best Acc", "Tries"]
        )
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.verticalHeader().setVisible(False)
        self._table.setFont(QFont(KHMER_FONT, 10))
        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col in (2, 3, 4, 5, 6):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self._populate_rows()
        lay.addWidget(self._table, stretch=1)

        footer = QHBoxLayout()
        export_btn = QPushButton("Export CSV")
        export_btn.clicked.connect(self._export_csv)
        footer.addWidget(export_btn)
        footer.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.setDefault(True)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        lay.addLayout(footer)

    def _populate_rows(self) -> None:
        all_lessons = [("KH", lesson) for lesson in get_lessons("kh")] + [
            ("EN", lesson) for lesson in get_lessons("en")
        ]
        self._table.setRowCount(len(all_lessons))
        for row, (lang_label, lesson) in enumerate(all_lessons):
            stats = self._store.lesson_stats(lesson.lesson_id)
            done = bool(stats)
            cells = [
                lang_label,
                f"{lesson.level} — {lesson.title}",
                "Done" if done else "Not yet",
                _stars_text(int(stats.get("stars", 0))) if done else "—",
                f"{stats.get('best_wpm', 0):.1f}" if done else "—",
                f"{stats.get('best_accuracy', 0):.1f}%" if done else "—",
                str(stats.get("attempts", 0)) if done else "0",
            ]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col in (0, 2, 3, 4, 5, 6):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 2:
                    item.setForeground(
                        Qt.GlobalColor.darkGreen if done else Qt.GlobalColor.gray
                    )
                self._table.setItem(row, col, item)

    def _export_csv(self) -> None:
        safe_name = "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "_"
            for ch in self._student.name
        ).strip("_") or "student"
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Export Student Progress CSV",
            str(Path.home() / f"{safe_name}_progress.csv"),
            "CSV files (*.csv);;All files (*)",
        )
        if not path_str:
            return
        try:
            with open(path_str, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow(
                    ["Student", "Language", "Lesson ID", "Lesson", "Status", "Stars", "Best WPM", "Best Accuracy %", "Attempts"]
                )
                for lang_label, lesson in [("KH", l) for l in get_lessons("kh")] + [
                    ("EN", l) for l in get_lessons("en")
                ]:
                    stats = self._store.lesson_stats(lesson.lesson_id)
                    writer.writerow(
                        [
                            self._student.name,
                            lang_label,
                            lesson.lesson_id,
                            f"{lesson.level} - {lesson.title}",
                            "Done" if stats else "Not yet",
                            stats.get("stars", 0) if stats else 0,
                            stats.get("best_wpm", 0) if stats else 0,
                            stats.get("best_accuracy", 0) if stats else 0,
                            stats.get("attempts", 0) if stats else 0,
                        ]
                    )
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", f"Could not save CSV:\n{exc}")
            return
        QMessageBox.information(self, "Export complete", f"Saved progress to:\n{path_str}")


class _ManageStudentsDialog(QDialog):
    """Teacher helper dialog to rename, inspect progress, or delete students."""

    def __init__(self, user_store: UserStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._user_store = user_store
        self._users: list[StudentProfile] = []

        self.setWindowTitle("Manage Students")
        clamp_dialog_size(self, 700, 440)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search student name…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setFont(QFont(KHMER_FONT, 11))
        self.search_edit.textChanged.connect(self._refresh)
        lay.addWidget(self.search_edit)

        self.table = QTableWidget(0, 6, self)
        self.table.setHorizontalHeaderLabels(
            ["Student Name", "Khmer", "English", "Stars", "Best WPM", "Last Active"]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setFont(QFont(KHMER_FONT, 10))
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2, 3, 4, 5):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemSelectionChanged.connect(self._sync_buttons)
        lay.addWidget(self.table, stretch=1)

        btns = QHBoxLayout()
        self.rename_btn = QPushButton("Rename")
        self.rename_btn.clicked.connect(self._rename_selected)
        btns.addWidget(self.rename_btn)

        self.progress_btn = QPushButton("View Progress")
        self.progress_btn.clicked.connect(self._view_progress)
        btns.addWidget(self.progress_btn)

        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setObjectName("dangerBtn")
        self.delete_btn.clicked.connect(self._delete_selected)
        btns.addWidget(self.delete_btn)

        btns.addStretch(1)
        close_btn = QPushButton("Done")
        close_btn.setDefault(True)
        close_btn.clicked.connect(self.accept)
        btns.addWidget(close_btn)
        lay.addLayout(btns)

        self._refresh()

    def _selected(self) -> StudentProfile | None:
        row = self.table.currentRow()
        if 0 <= row < len(self._users):
            return self._users[row]
        return None

    def _sync_buttons(self) -> None:
        has_sel = self._selected() is not None
        for b in (self.rename_btn, self.progress_btn, self.delete_btn):
            b.setEnabled(has_sel)

    def _refresh(self, _text: str = "") -> None:
        self._users = self._user_store.list_users(self.search_edit.text())
        self.table.setRowCount(len(self._users))
        for row, user in enumerate(self._users):
            store = self._user_store.progress_store_for(user.user_id)
            kh_done, kh_total, en_done, en_total, best_wpm, stars = (
                _summarize_student_progress(store)
            )
            cells = [
                user.name,
                f"{kh_done}/{kh_total}",
                f"{en_done}/{en_total}",
                f"★ {stars}",
                f"{best_wpm:.0f}" if best_wpm > 0 else "—",
                user.last_active or user.created_at or "—",
            ]
            for col, val in enumerate(cells):
                item = QTableWidgetItem(val)
                if col > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)
        if self._users and self.table.currentRow() < 0:
            self.table.selectRow(0)
        self._sync_buttons()

    def _rename_selected(self) -> None:
        user = self._selected()
        if user is None:
            return
        dlg = _StudentNameDialog("Rename Student", name=user.name, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self._user_store.update_user(user.user_id, dlg.value())
        except ValueError as exc:
            QMessageBox.warning(self, "Cannot rename", str(exc))
            return
        self._refresh()

    def _view_progress(self) -> None:
        user = self._selected()
        if user is None:
            return
        StudentProgressDialog(
            user, self._user_store.progress_store_for(user.user_id), parent=self
        ).exec()

    def _delete_selected(self) -> None:
        user = self._selected()
        if user is None:
            return
        reply = QMessageBox.question(
            self,
            "Delete Student",
            f"Delete '{user.name}' and all their typing history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._user_store.delete_user(user.user_id)
        self._refresh()


class UserLoginView(QWidget):
    """Playful classroom welcome screen with bilingual greeting, quick name entry, and pastel avatar cards."""

    userSelected = Signal(object)  # StudentProfile

    def __init__(self, user_store: UserStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("welcomeScreen")
        self._user_store = user_store
        self._displayed_users: list[StudentProfile] = []

        self._last_cols = 0
        self._cached_shown: list[StudentProfile] = []
        self._cached_rank_map: dict = {}
        self._build_ui()
        self.refresh_users()

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        w = self.width()
        # Scale hero heading gently so it stays single-line across 820px..1920px.
        if hasattr(self, "_hero_title"):
            pt = 21 if w >= 1120 else (16 if w >= 940 else 13)
            self._hero_title.setFont(QFont(KHMER_FONT, pt, QFont.Weight.Bold))
        if hasattr(self, "_sec_title"):
            self._sec_title.setText(
                "Our Class  ·  សិស្សទាំងអស់" if w >= 1040 else "Our Class"
            )
        if hasattr(self, "manage_btn"):
            self.manage_btn.setText("Manage Students" if w >= 960 else "Manage")
        # Adapt student card columns cleanly for 820px, 1024px, 1366px, 1920px+.
        cols = 4 if w >= 1340 else (3 if w >= 1060 else 2)
        if cols != self._last_cols:
            self._last_cols = cols
            self._rebuild_grid(cols)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Warm sunlit classroom gradient canvas
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0.0, QColor("#fffdf5"))
        grad.setColorAt(0.55, QColor("#fef3c7"))
        grad.setColorAt(1.0, QColor("#ffedd5"))
        p.fillRect(self.rect(), grad)

        # Soft decorative pastel bubbles in the background corners
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(186, 230, 253, 95))
        p.drawEllipse(QRectF(-70, -60, 240, 240))
        p.setBrush(QColor(254, 205, 211, 90))
        p.drawEllipse(QRectF(self.width() - 190, -50, 260, 260))
        p.setBrush(QColor(187, 247, 208, 85))
        p.drawEllipse(QRectF(-40, self.height() - 170, 220, 220))
        p.setBrush(QColor(221, 214, 254, 80))
        p.drawEllipse(QRectF(self.width() - 210, self.height() - 190, 280, 280))

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 16)
        root.setSpacing(12)

        # Centered bilingual hero greeting
        hero_row = QHBoxLayout()
        hero_row.addStretch(1)
        hero_row.addWidget(_BrandBadge(60, self))
        hero_row.addSpacing(14)

        hero_text = QVBoxLayout()
        hero_text.setSpacing(2)
        title = QLabel("សួស្តី! សូមស្វាគមន៍មកកាន់ TypingKhmer")
        title.setFont(QFont(KHMER_FONT, 21, QFont.Weight.Bold))
        title.setStyleSheet("color: #1e1b4b;")
        self._hero_title = title
        hero_text.addWidget(title)

        subtitle = QLabel(
            "Enter your name or click your card below to start typing Khmer & English."
        )
        subtitle.setFont(QFont(KHMER_FONT, 11))
        subtitle.setStyleSheet("color: #78350f;")
        subtitle.setWordWrap(True)
        hero_text.addWidget(subtitle)
        hero_row.addLayout(hero_text)
        hero_row.addStretch(1)
        root.addLayout(hero_row)

        # Centered warm floating name-entry pill
        entry_wrap = QHBoxLayout()
        entry_wrap.addStretch(1)

        entry_card = QFrame(self)
        entry_card.setObjectName("welcomeEntryCard")
        entry_card.setMaximumWidth(680)
        entry_card.setMinimumWidth(360)
        entry_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        shadow = QGraphicsDropShadowEffect(entry_card)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(180, 83, 9, 34))
        entry_card.setGraphicsEffect(shadow)

        entry_lay = QVBoxLayout(entry_card)
        entry_lay.setContentsMargins(14, 12, 14, 12)
        entry_lay.setSpacing(6)

        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.name_edit = QLineEdit()
        self.name_edit.setObjectName("welcomeNameInput")
        self.name_edit.setPlaceholderText("Enter your name  /  បញ្ចូលឈ្មោះរបស់អ្នក")
        self.name_edit.setMinimumHeight(48)
        self.name_edit.setFont(QFont(KHMER_FONT, 13))
        self.name_edit.returnPressed.connect(self.continue_with_name)
        self.name_edit.textChanged.connect(lambda: self._show_error(""))
        bar.addWidget(self.name_edit, stretch=1)

        self.start_btn = QPushButton("Start Typing →")
        self.start_btn.setObjectName("welcomeStartBtn")
        self.start_btn.setMinimumHeight(48)
        self.start_btn.setMinimumWidth(170)
        self.start_btn.setFont(QFont(KHMER_FONT, 13, QFont.Weight.Bold))
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self.continue_with_name)
        bar.addWidget(self.start_btn)
        entry_lay.addLayout(bar)

        self._error_label = QLabel("")
        self._error_label.setObjectName("fbErrorLabel")
        self._error_label.setWordWrap(True)
        self._error_label.setVisible(False)
        entry_lay.addWidget(self._error_label)

        entry_wrap.addWidget(entry_card, stretch=10)
        entry_wrap.addStretch(1)
        root.addLayout(entry_wrap)

        # Playful classroom summary chips
        chips_row = QHBoxLayout()
        chips_row.setSpacing(10)
        chips_row.addStretch(1)

        self._students_chip = QLabel("0 Students")
        self._students_chip.setStyleSheet(
            "background-color: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; "
            "border-radius: 13px; padding: 4px 14px; font-size: 12px; font-weight: 700;"
        )
        chips_row.addWidget(self._students_chip)

        lessons_chip = QLabel(
            f"{len(get_lessons('kh')) + len(get_lessons('en'))} Lessons  ·  "
            f"{len(get_lessons('kh'))} KH  ·  {len(get_lessons('en'))} EN"
        )
        lessons_chip.setStyleSheet(
            "background-color: #dcfce7; color: #166534; border: 1px solid #86efac; "
            "border-radius: 13px; padding: 4px 14px; font-size: 12px; font-weight: 700;"
        )
        chips_row.addWidget(lessons_chip)

        self._stars_chip = QLabel("★ 0 Stars Earned")
        self._stars_chip.setStyleSheet(
            "background-color: #fef3c7; color: #b45309; border: 1px solid #fcd34d; "
            "border-radius: 13px; padding: 4px 14px; font-size: 12px; font-weight: 700;"
        )
        chips_row.addWidget(self._stars_chip)

        chips_row.addStretch(1)
        root.addLayout(chips_row)

        # Main split: Left = Student cards grid, Right = Always-visible Top Ranking list
        split = QHBoxLayout()
        split.setContentsMargins(6, 4, 6, 0)
        split.setSpacing(16)

        left_col = QVBoxLayout()
        left_col.setSpacing(8)

        sec_bar = QHBoxLayout()
        sec_bar.setSpacing(8)
        sec_title = QLabel("Our Class  ·  សិស្សទាំងអស់")
        sec_title.setFont(QFont(KHMER_FONT, 13, QFont.Weight.Bold))
        sec_title.setStyleSheet("color: #1e1b4b;")
        self._sec_title = sec_title
        sec_bar.addWidget(sec_title)
        sec_bar.addStretch(1)

        self.search_edit = QLineEdit()
        self.search_edit.setObjectName("welcomeSearch")
        self.search_edit.setPlaceholderText("Find student…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMinimumWidth(110)
        self.search_edit.setMaximumWidth(180)
        self.search_edit.setFont(QFont(KHMER_FONT, 10))
        self.search_edit.textChanged.connect(self.refresh_users)
        sec_bar.addWidget(self.search_edit, stretch=1)

        self.manage_btn = QPushButton("Manage Students")
        self.manage_btn.setObjectName("welcomeManageBtn")
        self.manage_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.manage_btn.clicked.connect(self.open_manage_dialog)
        sec_bar.addWidget(self.manage_btn)
        left_col.addLayout(sec_bar)

        self._grid_note = QLabel("")
        self._grid_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._grid_note.setStyleSheet("color: #9a3412; font-size: 11px; font-weight: 600;")
        self._grid_note.setVisible(False)
        left_col.addWidget(self._grid_note)

        # Scrollable pastel card grid (3 cards/row alongside live leaderboard)
        scroll = QScrollArea(self)
        scroll.setObjectName("welcomeScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._grid_host = QWidget(scroll)
        self._grid_host.setObjectName("welcomeGridHost")
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(4, 4, 8, 12)
        self._grid.setHorizontalSpacing(14)
        self._grid.setVerticalSpacing(14)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self._grid_host)
        left_col.addWidget(scroll, stretch=1)

        split.addLayout(left_col, stretch=3)

        # Always-visible live Top 1..10,000+ ranking panel on the right
        self.ranking_panel = InlineLeaderboardPanel(
            self._user_store,
            on_full_view=self.open_leaderboard_dialog,
            on_activate_user=self._on_card_clicked,
            parent=self,
        )
        self.ranking_panel.setMinimumWidth(300)
        self.ranking_panel.setMaximumWidth(440)
        split.addWidget(self.ranking_panel, stretch=2)

        root.addLayout(split, stretch=1)

    def _show_error(self, message: str) -> None:
        self._error_label.setText(message)
        self._error_label.setVisible(bool(message))

    def _rebuild_grid(self, cols: int) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        for idx, user in enumerate(self._cached_shown):
            entry = self._cached_rank_map.get(user.user_id)
            card = _ClassroomStudentCard(
                user,
                kh_done=entry.kh_done if entry else 0,
                kh_total=entry.kh_total if entry else len(get_lessons("kh")),
                en_done=entry.en_done if entry else 0,
                en_total=entry.en_total if entry else len(get_lessons("en")),
                best_wpm=entry.best_wpm if entry else 0.0,
                total_stars=entry.stars if entry else 0,
                rank=entry.rank if entry else 0,
                accent_index=idx,
                parent=self._grid_host,
            )
            card.clicked.connect(self._on_card_clicked)
            card.removeRequested.connect(self._on_card_remove)
            self._grid.addWidget(card, idx // cols, idx % cols)

        add_idx = len(self._cached_shown)
        add_card = _AddStudentCard(self._grid_host)
        add_card.clicked.connect(self._focus_name_input)
        self._grid.addWidget(add_card, add_idx // cols, add_idx % cols)

    def refresh_users(self, _text: str = "") -> None:
        query = self.search_edit.text()
        self._displayed_users = self._user_store.list_users(query)

        all_users = self._user_store.list_users()
        sorted_ranks = build_leaderboard(self._user_store, scope="all")
        self._cached_rank_map = {e.user_id: e for e in sorted_ranks}
        total_stars_all = sum(e.stars for e in sorted_ranks)

        self._students_chip.setText(
            f"{len(all_users):,} Student"
            if len(all_users) == 1
            else f"{len(all_users):,} Students"
        )
        self._stars_chip.setText(f"★ {total_stars_all:,} Stars Earned")

        self._cached_shown = self._displayed_users[:_MAX_WELCOME_CARDS]
        if len(self._displayed_users) > _MAX_WELCOME_CARDS:
            self._grid_note.setText(
                f"Showing {_MAX_WELCOME_CARDS} of {len(self._displayed_users):,} students — "
                "use search or the ranking list on the right."
            )
            self._grid_note.setVisible(True)
        else:
            self._grid_note.setVisible(False)

        cols = self._last_cols or (4 if self.width() >= 1340 else (3 if self.width() >= 1060 else 2))
        self._rebuild_grid(cols)
        self.ranking_panel.reload(precomputed_all=sorted_ranks)

    def _focus_name_input(self) -> None:
        self.name_edit.setFocus()
        self.name_edit.selectAll()

    def _on_card_clicked(self, profile: StudentProfile) -> None:
        self._user_store.touch_user(profile.user_id)
        self.name_edit.clear()
        self._show_error("")
        self.userSelected.emit(profile)

    def _on_card_remove(self, profile: StudentProfile) -> None:
        reply = QMessageBox.question(
            self,
            "Remove Student",
            f"Delete '{profile.name}' and all their typing history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._user_store.delete_user(profile.user_id)
        self.refresh_users()

    def continue_with_name(self) -> None:
        """Open existing student if saved before, otherwise create and save automatically."""
        typed = self.name_edit.text().strip()
        if not typed:
            self._show_error("Please enter your name, or click a student card below.")
            self.name_edit.setFocus()
            return
        existing = self._user_store.find_by_name(typed)
        if existing is not None:
            self._on_card_clicked(existing)
            return
        try:
            profile = self._user_store.create_user(typed)
        except ValueError as exc:
            self._show_error(str(exc))
            return
        self.search_edit.clear()
        self.name_edit.clear()
        self._show_error("")
        self.refresh_users()
        self.userSelected.emit(profile)

    def open_leaderboard_dialog(self) -> None:
        LeaderboardDialog(self._user_store, parent=self).exec()

    def open_manage_dialog(self) -> None:
        _ManageStudentsDialog(self._user_store, parent=self).exec()
        self.refresh_users()
