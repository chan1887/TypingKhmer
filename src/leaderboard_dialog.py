"""Virtualized Top 1..10,000+ leaderboard dialog with Top 3 podium and CSV export."""

from __future__ import annotations

import csv
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from src.avatars import AvatarWidget, fallback_avatar_for_name
from src.leaderboard import (
    RankEntry,
    RankScope,
    build_leaderboard,
    filter_entries,
    format_rank,
    rank_of_user,
)
from src.user_store import StudentProfile, UserStore

KHMER_FONT = "Khmer OS Battambang"


def clamp_dialog_size(dialog: QDialog, pref_w: int, pref_h: int) -> None:
    """Resize a dialog to fit cleanly inside the active monitor's usable area."""
    parent = dialog.parentWidget()
    screen = (parent.screen() if parent is not None else None) or QApplication.primaryScreen()
    if screen is not None:
        avail = screen.availableGeometry()
        w = min(pref_w, max(360, avail.width() - 40))
        h = min(pref_h, max(300, avail.height() - 40))
        dialog.resize(w, h)
    else:
        dialog.resize(pref_w, pref_h)

_COLUMNS = ("Rank", "Student", "Stars", "Lessons", "Best WPM", "Avg Acc")
_COMPACT_COLUMNS = ("Rank", "Student", "Stars", "WPM")

_PODIUM_STYLES = {
    1: ("#fef3c7", "#f59e0b", "#92400e", "Top 1"),
    2: ("#f1f5f9", "#94a3b8", "#334155", "Top 2"),
    3: ("#ffedd5", "#fb923c", "#9a3412", "Top 3"),
}


class LeaderboardTableModel(QAbstractTableModel):
    """Lightweight model that smoothly displays 10,000+ ranked rows."""

    def __init__(
        self,
        entries: list[RankEntry] | None = None,
        *,
        active_user_id: str | None = None,
        compact: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._entries: list[RankEntry] = entries or []
        self._active_user_id = active_user_id
        self._compact = compact
        self._columns = _COMPACT_COLUMNS if compact else _COLUMNS

    def set_entries(self, entries: list[RankEntry]) -> None:
        self.beginResetModel()
        self._entries = entries
        self.endResetModel()

    def entry_at(self, row: int) -> RankEntry | None:
        if 0 <= row < len(self._entries):
            return self._entries[row]
        return None

    def row_of_user(self, user_id: str | None) -> int:
        if not user_id:
            return -1
        for idx, entry in enumerate(self._entries):
            if entry.user_id == user_id:
                return idx
        return -1

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._entries)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._columns)

    def headerData(  # noqa: N802
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self._columns[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        entry = self._entries[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return format_rank(entry.rank)
            if col == 1:
                return entry.name
            if col == 2:
                return f"★ {entry.stars:,}"
            if self._compact:
                if col == 3:
                    return f"{entry.best_wpm:.0f}" if entry.best_wpm > 0 else "—"
            else:
                if col == 3:
                    return f"{entry.lessons_done}/{entry.lessons_total}"
                if col == 4:
                    return f"{entry.best_wpm:.1f}" if entry.best_wpm > 0 else "—"
                if col == 5:
                    return f"{entry.avg_accuracy:.1f}%" if entry.lessons_done > 0 else "—"

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 1:
                return int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
            return int(Qt.AlignmentFlag.AlignCenter)

        if role == Qt.ItemDataRole.FontRole:
            if col == 0 or entry.rank <= 3 or entry.user_id == self._active_user_id:
                return QFont(KHMER_FONT, 10, QFont.Weight.Bold)
            return QFont(KHMER_FONT, 10)

        if role == Qt.ItemDataRole.BackgroundRole:
            if entry.user_id == self._active_user_id:
                return QBrush(QColor("#e0e7ff"))
            if entry.rank in _PODIUM_STYLES:
                return QBrush(QColor(_PODIUM_STYLES[entry.rank][0]))
            return None

        if role == Qt.ItemDataRole.ForegroundRole:
            if col == 0 and entry.rank in _PODIUM_STYLES:
                return QBrush(QColor(_PODIUM_STYLES[entry.rank][2]))
            if col == 2:
                return QBrush(QColor("#b45309"))
            return None

        return None


class _PodiumCard(QFrame):
    """Compact Top 1 / Top 2 / Top 3 highlight card above the table."""

    def __init__(self, entry: RankEntry, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        bg, border, text_color, badge_text = _PODIUM_STYLES.get(
            entry.rank, ("#ffffff", "#cbd5e1", "#334155", format_rank(entry.rank))
        )
        self.setStyleSheet(
            f"QFrame {{ background-color: {bg}; border: 2px solid {border}; border-radius: 14px; }}"
        )
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(10)

        avatar_id = entry.avatar_id or fallback_avatar_for_name(entry.name)
        lay.addWidget(AvatarWidget(avatar_id, 46, self))

        info = QVBoxLayout()
        info.setSpacing(1)
        rank_lbl = QLabel(badge_text)
        rank_lbl.setStyleSheet(
            f"color: {text_color}; font-size: 11px; font-weight: 800; border: none; background: transparent;"
        )
        info.addWidget(rank_lbl)

        name_lbl = QLabel(entry.name)
        name_lbl.setFont(QFont(KHMER_FONT, 11, QFont.Weight.Bold))
        name_lbl.setStyleSheet(
            "color: #1e1b4b; border: none; background: transparent;"
        )
        name_lbl.setWordWrap(False)
        name_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        name_lbl.setToolTip(entry.name)
        info.addWidget(name_lbl)

        meta = QLabel(f"★ {entry.stars:,}  ·  {entry.best_wpm:.0f} WPM  ·  {entry.lessons_done}/{entry.lessons_total}")
        meta.setStyleSheet(
            "color: #475569; font-size: 11px; border: none; background: transparent;"
        )
        meta.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        info.addWidget(meta)
        lay.addLayout(info, stretch=1)


class LeaderboardDialog(QDialog):
    """Ranked student leaderboard supporting Top 1 through Top 10,000+."""

    def __init__(
        self,
        user_store: UserStore,
        *,
        active_user: StudentProfile | None = None,
        precomputed_entries: list[RankEntry] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._user_store = user_store
        self._active_user = active_user
        self._scope: RankScope = "all"
        self._all_entries: list[RankEntry] = []
        self._visible_entries: list[RankEntry] = []
        self._precomputed = precomputed_entries

        self.setWindowTitle("Leaderboard — Top 1 to Top 10,000+")
        clamp_dialog_size(self, 860, 620)

        self._build_ui()
        self._reload_entries()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # Header row
        header = QHBoxLayout()
        title = QLabel("Top Ranking  ·  ចំណាត់ថ្នាក់សិស្ស")
        title.setFont(QFont(KHMER_FONT, 15, QFont.Weight.Bold))
        title.setStyleSheet("color: #1e1b4b;")
        header.addWidget(title)
        header.addStretch(1)

        self._my_rank_pill = QLabel("")
        self._my_rank_pill.setStyleSheet(
            "background-color: #e0e7ff; color: #312e81; border: 1px solid #a5b4fc; "
            "border-radius: 11px; padding: 4px 12px; font-size: 12px; font-weight: 700;"
        )
        self._my_rank_pill.setVisible(False)
        header.addWidget(self._my_rank_pill)

        self.jump_me_btn = QPushButton("Jump to Me")
        self.jump_me_btn.setVisible(self._active_user is not None)
        self.jump_me_btn.clicked.connect(self._jump_to_active_user)
        header.addWidget(self.jump_me_btn)
        root.addLayout(header)

        # Controls row: scope buttons + Top N limit + search/jump
        controls = QHBoxLayout()
        controls.setSpacing(6)

        self._scope_btns: dict[RankScope, QPushButton] = {}
        for code, label in (("all", "All"), ("kh", "Khmer"), ("en", "English")):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(code == "all")
            btn.setObjectName("langTabBtn")
            btn.setMinimumWidth(62)
            btn.clicked.connect(lambda _c=False, s=code: self._set_scope(s))
            self._scope_btns[code] = btn  # type: ignore[index]
            controls.addWidget(btn)

        controls.addSpacing(8)
        show_lbl = QLabel("Show:")
        show_lbl.setStyleSheet("color: #475569; font-weight: 600;")
        controls.addWidget(show_lbl)

        self.limit_combo = QComboBox()
        self.limit_combo.addItem("All", None)
        self.limit_combo.addItem("Top 10", 10)
        self.limit_combo.addItem("Top 50", 50)
        self.limit_combo.addItem("Top 100", 100)
        self.limit_combo.addItem("Top 1,000", 1000)
        self.limit_combo.addItem("Top 10,000", 10000)
        self.limit_combo.currentIndexChanged.connect(self._apply_filters)
        controls.addWidget(self.limit_combo)

        controls.addStretch(1)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Find name or #rank (e.g. 500)…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMinimumWidth(220)
        self.search_edit.setMaximumWidth(280)
        self.search_edit.setFont(QFont(KHMER_FONT, 10))
        self.search_edit.textChanged.connect(self._apply_filters)
        controls.addWidget(self.search_edit)
        root.addLayout(controls)

        # Top 3 podium row
        self._podium_wrap = QWidget(self)
        self._podium_layout = QHBoxLayout(self._podium_wrap)
        self._podium_layout.setContentsMargins(0, 0, 0, 0)
        self._podium_layout.setSpacing(10)
        root.addWidget(self._podium_wrap)

        # Virtualized QTableView for smooth 10,000+ row scrolling
        self.model = LeaderboardTableModel(
            active_user_id=self._active_user.user_id if self._active_user else None,
            parent=self,
        )
        self.table = QTableView(self)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.setStyleSheet(
            "QTableView { background-color: #ffffff; alternate-background-color: #f8fafc; "
            "border: 1px solid #e2e8f0; border-radius: 6px; gridline-color: #e2e8f0; }"
        )
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col in (2, 3, 4, 5):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self.table, stretch=1)

        # Footer
        footer = QHBoxLayout()
        export_btn = QPushButton("Export CSV")
        export_btn.clicked.connect(self._export_csv)
        footer.addWidget(export_btn)

        footer.addSpacing(8)
        self._count_label = QLabel("0 ranked")
        self._count_label.setStyleSheet("color: #64748b; font-size: 12px;")
        footer.addWidget(self._count_label)

        footer.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.setDefault(True)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)

    def _set_scope(self, scope: RankScope) -> None:
        self._scope = scope
        for code, btn in self._scope_btns.items():
            btn.setChecked(code == scope)
        self._precomputed = None
        self._reload_entries()

    def _reload_entries(self) -> None:
        if self._precomputed is not None and self._scope == "all":
            self._all_entries = self._precomputed
        else:
            self._all_entries = build_leaderboard(self._user_store, scope=self._scope)

        me = (
            rank_of_user(self._all_entries, self._active_user.user_id)
            if self._active_user
            else None
        )
        if me is not None:
            self._my_rank_pill.setText(
                f"Your Rank: {format_rank(me.rank)} of {len(self._all_entries):,}  ·  ★ {me.stars:,}"
            )
            self._my_rank_pill.setVisible(True)
        else:
            self._my_rank_pill.setVisible(False)

        self._rebuild_podium()
        self._apply_filters()

    def _rebuild_podium(self) -> None:
        while self._podium_layout.count():
            item = self._podium_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        top3 = self._all_entries[:3]
        self._podium_wrap.setVisible(bool(top3))
        for entry in top3:
            self._podium_layout.addWidget(_PodiumCard(entry, self._podium_wrap), stretch=1)

    def _apply_filters(self, _value=None) -> None:
        limit = self.limit_combo.currentData()
        query = self.search_edit.text().strip()

        base = self._all_entries[:limit] if (limit and not query) else self._all_entries
        filtered = filter_entries(base, query)
        if limit and query:
            filtered = filtered[:limit]

        self._visible_entries = filtered
        self.model.set_entries(filtered)
        self._count_label.setText(
            f"Showing {len(filtered):,} of {len(self._all_entries):,} students"
        )

    def _jump_to_active_user(self) -> None:
        if self._active_user is None:
            return
        self.search_edit.clear()
        self.limit_combo.setCurrentIndex(0)  # Show All
        row = self.model.row_of_user(self._active_user.user_id)
        if row >= 0:
            self.table.selectRow(row)
            idx = self.model.index(row, 0)
            self.table.scrollTo(idx, QAbstractItemView.ScrollHint.PositionAtCenter)

    def _export_csv(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Export Leaderboard CSV",
            str(Path.home() / f"typingkhmer_top_{self._scope}.csv"),
            "CSV files (*.csv);;All files (*)",
        )
        if not path_str:
            return
        try:
            with open(path_str, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow(
                    ["Rank", "Student", "Stars", "Lessons Done", "KH Done", "EN Done", "Best WPM", "Avg Accuracy %"]
                )
                for entry in self._visible_entries:
                    writer.writerow(
                        [
                            format_rank(entry.rank),
                            entry.name,
                            entry.stars,
                            f"{entry.lessons_done}/{entry.lessons_total}",
                            entry.kh_done,
                            entry.en_done,
                            round(entry.best_wpm, 1),
                            round(entry.avg_accuracy, 1),
                        ]
                    )
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", f"Could not save CSV:\n{exc}")
            return
        QMessageBox.information(self, "Export complete", f"Saved ranking to:\n{path_str}")


class InlineLeaderboardPanel(QFrame):
    """Always-visible compact Top 1..10,000+ ranking list for the welcome screen."""

    def __init__(
        self,
        user_store: UserStore,
        *,
        on_full_view=None,
        on_activate_user=None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._user_store = user_store
        self._on_full_view = on_full_view
        self._on_activate_user = on_activate_user
        self._scope: RankScope = "all"
        self._all_entries: list[RankEntry] = []

        self.setObjectName("inlineRankingPanel")
        self.setStyleSheet(
            "QFrame#inlineRankingPanel {"
            "  background-color: #ffffff;"
            "  border: 2px solid #fde68a;"
            "  border-radius: 16px;"
            "}"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)

        # Title + scope pills
        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        title = QLabel("★ Top Ranking")
        title.setFont(QFont(KHMER_FONT, 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #92400e; background: transparent; border: none;")
        hdr.addWidget(title)
        hdr.addStretch(1)

        self._scope_btns: dict[RankScope, QPushButton] = {}
        for code, label in (("all", "All"), ("kh", "KH"), ("en", "EN")):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(code == "all")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                "QPushButton { padding: 3px 8px; font-size: 11px; border-radius: 8px; }"
                "QPushButton:checked { background-color: #f97316; color: #ffffff; "
                "border-color: #ea580c; font-weight: 700; }"
            )
            btn.clicked.connect(lambda _c=False, s=code: self._set_scope(s))
            self._scope_btns[code] = btn  # type: ignore[index]
            hdr.addWidget(btn)
        lay.addLayout(hdr)

        # Search / jump + Top N limit
        filt = QHBoxLayout()
        filt.setSpacing(6)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Find name or #rank…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setFont(QFont(KHMER_FONT, 10))
        self.search_edit.setStyleSheet(
            "QLineEdit { background-color: #fffdf5; border: 1px solid #fdba74; "
            "border-radius: 10px; padding: 3px 10px; font-size: 11px; }"
        )
        self.search_edit.textChanged.connect(self._apply_filter)
        filt.addWidget(self.search_edit, stretch=1)

        self.limit_combo = QComboBox()
        self.limit_combo.addItem("All", None)
        self.limit_combo.addItem("Top 10", 10)
        self.limit_combo.addItem("Top 100", 100)
        self.limit_combo.addItem("Top 1,000", 1000)
        self.limit_combo.addItem("Top 10,000", 10000)
        self.limit_combo.currentIndexChanged.connect(self._apply_filter)
        filt.addWidget(self.limit_combo)
        lay.addLayout(filt)

        # Virtualized table (handles 10,000+ rows smoothly)
        self.model = LeaderboardTableModel(compact=True, parent=self)
        self.table = QTableView(self)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.setToolTip("Double-click a student to start typing")
        self.table.setStyleSheet(
            "QTableView { background-color: #ffffff; alternate-background-color: #fffbeb; "
            "border: 1px solid #fde68a; border-radius: 8px; gridline-color: #fef3c7; }"
        )
        th = self.table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        th.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        th.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.doubleClicked.connect(self._on_row_double_clicked)
        lay.addWidget(self.table, stretch=1)

        # Footer
        foot = QHBoxLayout()
        self._count_lbl = QLabel("0 ranked")
        self._count_lbl.setStyleSheet("color: #78350f; font-size: 11px; border: none; background: transparent;")
        foot.addWidget(self._count_lbl)
        foot.addStretch(1)

        full_btn = QPushButton("Full View / Export")
        full_btn.setObjectName("welcomeManageBtn")
        full_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        if self._on_full_view is not None:
            full_btn.clicked.connect(self._on_full_view)
        foot.addWidget(full_btn)
        lay.addLayout(foot)

    def _set_scope(self, scope: RankScope) -> None:
        self._scope = scope
        for code, btn in self._scope_btns.items():
            btn.setChecked(code == scope)
        self.reload()

    def reload(self, precomputed_all: list[RankEntry] | None = None) -> None:
        if precomputed_all is not None and self._scope == "all":
            self._all_entries = precomputed_all
        else:
            self._all_entries = build_leaderboard(self._user_store, scope=self._scope)
        self._apply_filter()

    def _apply_filter(self, _value=None) -> None:
        limit = self.limit_combo.currentData()
        query = self.search_edit.text().strip()
        base = self._all_entries[:limit] if (limit and not query) else self._all_entries
        filtered = filter_entries(base, query)
        if limit and query:
            filtered = filtered[:limit]
        self.model.set_entries(filtered)
        self._count_lbl.setText(
            f"{len(filtered):,} of {len(self._all_entries):,} students"
        )

    def _on_row_double_clicked(self, index: QModelIndex) -> None:
        if self._on_activate_user is None:
            return
        entry = self.model.entry_at(index.row())
        if entry is None:
            return
        profile = self._user_store.get_user(entry.user_id)
        if profile is not None:
            self._on_activate_user(profile)
