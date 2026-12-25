"""Main application window hosting the student login gate and bilingual Typing Tutor."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from src.avatars import AvatarWidget, fallback_avatar_for_name
from src.key_input import describe_os_keyboard
from src.keyboard_widget import OnScreenKeyboardWidget
from src.leaderboard_dialog import LeaderboardDialog
from src.paths import ASSETS_DIR
from src.progress_store import ProgressStore
from src.tutor_widget import TutorWidget
from src.user_dialog import StudentProgressDialog, UserLoginView
from src.user_store import StudentProfile, UserStore

KHMER_FONT = "Khmer OS Battambang"


def load_app_icon() -> QIcon:
    """Load the cute bundled TypingKhmer icon (prefers multi-size ICO, falls back to PNG)."""
    for filename in ("app_icon.ico", "app_icon.png"):
        path = ASSETS_DIR / filename
        if path.is_file():
            icon = QIcon(str(path))
            if not icon.isNull():
                return icon
    return QIcon()

_APP_STYLE = """
QMainWindow {
    background-color: #f4f6f9;
}
QWidget#topBar {
    background-color: #ffffff;
    border-bottom: 1px solid #dfe3ea;
}
QLabel#appBrand {
    color: #1e1b4b;
    font-size: 16px;
    font-weight: 800;
}
QLabel#toolbarLabel {
    color: #334155;
    font-size: 13px;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cfd6e1;
    border-radius: 6px;
    padding: 5px 12px;
    color: #1f2937;
    font-size: 13px;
}
QPushButton:hover {
    background-color: #eef2f7;
    border-color: #b4bece;
}
QPushButton:pressed {
    background-color: #e2e8f0;
}
QPushButton:checked {
    background-color: #e0e7ff;
    border-color: #6366f1;
    color: #312e81;
    font-weight: 600;
}
QPushButton:disabled {
    color: #94a3b8;
    background-color: #f8fafc;
    border-color: #e2e8f0;
}
QPushButton#primaryBtn {
    background-color: #10b981;
    border-color: #059669;
    color: #ffffff;
    font-weight: 700;
}
QPushButton#primaryBtn:hover {
    background-color: #059669;
}
QPushButton#dangerBtn {
    color: #b91c1c;
    border-color: #fca5a5;
    background-color: #fef2f2;
}
QPushButton#dangerBtn:hover {
    background-color: #fee2e2;
    border-color: #f87171;
}
QPushButton#dangerBtn:disabled {
    color: #94a3b8;
    background-color: #f8fafc;
    border-color: #e2e8f0;
}
QLabel#userBadge {
    background-color: #eef2ff;
    color: #312e81;
    border: 1px solid #c7d2fe;
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 13px;
    font-weight: 700;
}
QLabel#donePill {
    background-color: #dcfce7;
    color: #166534;
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}
QScrollArea#welcomeScroll, QWidget#welcomeGridHost {
    background-color: transparent;
}
QFrame#welcomeEntryCard {
    background-color: #ffffff;
    border: 2px solid #fde68a;
    border-radius: 18px;
}
QLineEdit#welcomeNameInput {
    background-color: #fffdf5;
    border: 2px solid #fed7aa;
    border-radius: 12px;
    padding: 8px 16px;
    color: #1e1b4b;
}
QLineEdit#welcomeNameInput:focus {
    border: 2px solid #f97316;
    background-color: #ffffff;
}
QPushButton#welcomeStartBtn {
    background-color: #f97316;
    border: none;
    border-radius: 12px;
    color: #ffffff;
    padding: 8px 20px;
}
QPushButton#welcomeStartBtn:hover {
    background-color: #ea580c;
}
QPushButton#welcomeStartBtn:pressed {
    background-color: #c2410c;
}
QLineEdit#welcomeSearch {
    background-color: #ffffff;
    border: 1px solid #fdba74;
    border-radius: 14px;
    padding: 4px 12px;
    font-size: 12px;
}
QLineEdit#welcomeSearch:focus {
    border: 1px solid #f97316;
}
QPushButton#welcomeManageBtn {
    background-color: #ffffff;
    border: 1px solid #fdba74;
    border-radius: 12px;
    color: #9a3412;
    font-size: 12px;
    font-weight: 700;
    padding: 5px 14px;
}
QPushButton#welcomeManageBtn:hover {
    background-color: #ffedd5;
    border-color: #f97316;
}
QFrame#welcomeAddCard {
    background-color: rgba(255, 255, 255, 0.72);
    border: 2px dashed #fb923c;
    border-radius: 18px;
}
QFrame#welcomeAddCard:hover {
    background-color: #fff7ed;
    border: 2px dashed #ea580c;
}
QPushButton#welcomeRemoveBtn {
    background-color: rgba(120, 53, 15, 0.08);
    color: #78350f;
    border: none;
    border-radius: 11px;
    padding: 0;
    font-size: 14px;
    font-weight: 700;
}
QPushButton#welcomeRemoveBtn:hover {
    background-color: #fecaca;
    color: #b91c1c;
}
QLabel#fbErrorLabel {
    color: #dc2626;
    font-size: 12px;
    padding-left: 4px;
}
QLineEdit {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 10px;
    color: #111827;
    font-size: 13px;
}
QLineEdit:focus {
    border-color: #4f46e5;
}
QTableWidget {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    gridline-color: #e2e8f0;
    color: #1e293b;
}
QTableWidget::item:selected {
    background-color: #e0e7ff;
    color: #1e1b4b;
}
QHeaderView::section {
    background-color: #f1f5f9;
    color: #334155;
    font-weight: 700;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #cbd5e1;
}
QPushButton#langTabBtn {
    padding: 5px 10px;
    min-width: 80px;
}
QPushButton#langTabBtn:checked {
    background-color: #4f46e5;
    border-color: #4338ca;
    color: #ffffff;
    font-weight: 700;
}
QComboBox {
    background-color: #ffffff;
    border: 1px solid #cfd6e1;
    border-radius: 6px;
    padding: 3px 8px;
    color: #1f2937;
    font-size: 13px;
    min-height: 24px;
}
QSpinBox {
    font-size: 13px;
    min-height: 26px;
    min-width: 72px;
}
QFrame#statCard {
    background-color: #ffffff;
    border: 1px solid #dfe3ea;
    border-radius: 8px;
}
QLabel#statValue {
    color: #0f172a;
    font-size: 19px;
    font-weight: 800;
}
QLabel#statLabel {
    color: #64748b;
    font-size: 11px;
    font-weight: 600;
}
QFrame#promptCard {
    background-color: #ffffff;
    border: 1px solid #d7dde6;
    border-radius: 10px;
}
QLabel#lessonTitle {
    color: #1e293b;
    font-size: 14px;
    font-weight: 700;
}
QLabel#lessonGoal {
    color: #4f46e5;
    font-size: 12px;
    font-weight: 600;
}
QLabel#lessonDesc {
    color: #64748b;
}
QTextBrowser#promptView {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 4px 12px;
}
QProgressBar#lessonProgress {
    background-color: #e2e8f0;
    border: none;
    border-radius: 3px;
}
QProgressBar#lessonProgress::chunk {
    background-color: #10b981;
    border-radius: 3px;
}
QLabel#nextKeyBadge {
    background-color: #10b981;
    color: #ffffff;
    border-radius: 8px;
    padding: 2px 10px;
}
QLabel#guideLabel {
    color: #1f2937;
    font-size: 14px;
    font-weight: 700;
}
QLabel#typedPreview {
    color: #475569;
    font-size: 12px;
}
QFrame#resultCard {
    background-color: #ecfdf5;
    border: 1px solid #6ee7b7;
    border-radius: 10px;
}
QLabel#resultStars {
    color: #d97706;
    font-size: 20px;
    font-weight: 800;
}
QLabel#resultText {
    color: #064e3b;
    font-size: 13px;
}
QWidget#keyboardPanel {
    background-color: #e9edf3;
    border: 1px solid #d3dae4;
    border-radius: 10px;
}
QLabel#keyboardTitle {
    color: #1f2937;
    font-weight: 700;
    font-size: 13px;
}
QLabel#layerBadge {
    background-color: #e0e7ff;
    color: #3730a3;
    border-radius: 10px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 600;
}
QLabel#keyboardHint {
    color: #64748b;
    font-size: 12px;
}
QPushButton[modKey="true"] {
    background-color: #dde3ec;
    border: 1px solid #bcc6d4;
    border-bottom: 2px solid #a6b2c2;
    font-weight: 600;
}
QPushButton[modKey="true"]:checked {
    background-color: #4f46e5;
    border-color: #4338ca;
    color: #ffffff;
}
QPushButton[modKey="true"][targetMod="true"] {
    background-color: #10b981;
    border: 2px solid #065f46;
    color: #ffffff;
    font-weight: 800;
}
QStatusBar {
    background-color: #ffffff;
    border-top: 1px solid #dfe3ea;
    color: #334155;
    font-size: 12px;
    min-height: 28px;
}
QStatusBar::item {
    border: none;
}
QStatusBar QLabel {
    color: #334155;
    font-size: 12px;
    padding: 3px 10px;
}
"""


class MainWindow(QMainWindow):
    """Main desktop window gated by student profiles for the bilingual Typing Tutor."""

    def __init__(
        self,
        *,
        user_store: UserStore | None = None,
        progress_store: ProgressStore | None = None,
        active_user: StudentProfile | None = None,
    ) -> None:
        super().__init__()
        self._user_store = user_store or UserStore()
        self._active_user: StudentProfile | None = None
        self._progress = progress_store or ProgressStore()
        self._pending_ui_settings: tuple[bool, int] | None = None
        self._save_settings_timer = QTimer(self)
        self._save_settings_timer.setSingleShot(True)
        self._save_settings_timer.setInterval(250)
        self._save_settings_timer.timeout.connect(self._flush_ui_settings)

        self.setWindowTitle("TypingKhmer — Khmer & English Typing Tutor")
        icon = load_app_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)
        # Allow shrinking cleanly onto 1024x700 / 1366x768 laptops and 125-150% DPI screens.
        self.setMinimumSize(840, 600)
        self._apply_screen_aware_size()
        self.setStyleSheet(_APP_STYLE)

        self._build_ui()
        self._load_ui_settings()
        self._os_keyboard_desc = describe_os_keyboard()
        self._connect_signals()
        self._apply_font()

        if active_user is not None:
            self.select_user(active_user, progress_store=progress_store)
        else:
            self.show_login_screen()

    @property
    def active_user(self) -> StudentProfile | None:
        return self._active_user

    def _apply_screen_aware_size(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = max(min(840, avail.width()), min(1180, avail.width() - 40))
            h = max(min(600, avail.height()), min(920, avail.height() - 40))
            self.resize(w, h)
            x = avail.x() + (avail.width() - w) // 2
            y = avail.y() + (avail.height() - h) // 2
            self.move(x, y)
        else:
            self.resize(1140, 820)

    def _build_ui(self) -> None:
        self._stack = QStackedWidget(self)
        self.setCentralWidget(self._stack)

        # Page 0: Student name entry / recent profiles gate
        self.login_view = UserLoginView(self._user_store, self)
        self._stack.addWidget(self.login_view)

        # Page 1: Typing Tutor workspace
        workspace = QWidget(self)
        outer = QVBoxLayout(workspace)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Shared header bar
        top_bar = QWidget(self)
        top_bar.setObjectName("topBar")
        tb = QHBoxLayout(top_bar)
        tb.setContentsMargins(12, 6, 12, 6)
        tb.setSpacing(6)

        brand_icon = QLabel()
        app_png = ASSETS_DIR / "app_icon.png"
        if app_png.is_file():
            from PySide6.QtGui import QPixmap

            pix = QPixmap(str(app_png)).scaled(
                28,
                28,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            brand_icon.setPixmap(pix)
            brand_icon.setFixedSize(28, 28)
            tb.addWidget(brand_icon)

        brand = QLabel("TypingKhmer")
        brand.setObjectName("appBrand")
        tb.addWidget(brand)
        tb.addSpacing(4)

        self.user_avatar = AvatarWidget("cat", 30, self)
        tb.addWidget(self.user_avatar)

        self.user_badge = QLabel("—")
        self.user_badge.setObjectName("userBadge")
        self.user_badge.setMaximumWidth(230)
        self.user_badge.setFont(QFont(KHMER_FONT, 10, QFont.Weight.Bold))
        tb.addWidget(self.user_badge)

        self.my_progress_btn = QPushButton("My Progress")
        self.my_progress_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.my_progress_btn.setToolTip("View all completed lessons, stars, and export CSV")
        tb.addWidget(self.my_progress_btn)

        self.ranking_btn = QPushButton("★ Top Ranking")
        self.ranking_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.ranking_btn.setToolTip("Open Top 1 to Top 10,000+ leaderboard")
        tb.addWidget(self.ranking_btn)

        self.switch_user_btn = QPushButton("Switch User")
        self.switch_user_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.switch_user_btn.setToolTip("Return to student selection screen")
        tb.addWidget(self.switch_user_btn)

        tb.addStretch(1)

        font_label = QLabel(KHMER_FONT)
        font_label.setObjectName("toolbarLabel")
        self._font_label = font_label
        tb.addWidget(font_label)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(14, 54)
        self.size_spin.setValue(28)
        self.size_spin.setSuffix(" pt")
        self.size_spin.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.size_spin.setToolTip("Text size for tutor prompt")
        tb.addWidget(self.size_spin)

        self.finger_toggle_btn = QPushButton("Finger Guide")
        self.finger_toggle_btn.setCheckable(True)
        self.finger_toggle_btn.setChecked(True)
        self.finger_toggle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.finger_toggle_btn.setToolTip("Show or hide finger-zone colors and legend")
        tb.addWidget(self.finger_toggle_btn)

        self.keyboard_toggle_btn = QPushButton("Keyboard")
        self.keyboard_toggle_btn.setCheckable(True)
        self.keyboard_toggle_btn.setChecked(True)
        self.keyboard_toggle_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.keyboard_toggle_btn.setToolTip("Show or hide the on-screen keyboard")
        tb.addWidget(self.keyboard_toggle_btn)

        outer.addWidget(top_bar)

        body = QVBoxLayout()
        body.setContentsMargins(10, 6, 10, 6)
        body.setSpacing(6)

        self.tutor = TutorWidget(progress_store=self._progress, parent=self)
        body.addWidget(self.tutor, stretch=3)

        self.keyboard = OnScreenKeyboardWidget(self)
        body.addWidget(self.keyboard, stretch=7)

        outer.addLayout(body, stretch=1)
        self._stack.addWidget(workspace)

        # Status bar
        status = QStatusBar(self)
        status.setSizeGripEnabled(False)
        status.setMinimumHeight(30)
        self.setStatusBar(status)
        self._last_key_label = QLabel("Enter your name or click a student card to begin")
        self._stats_label = QLabel("Select student")
        status.addWidget(self._last_key_label, stretch=1)
        status.addPermanentWidget(self._stats_label)

    def _connect_signals(self) -> None:
        self.login_view.userSelected.connect(self.select_user)
        self.my_progress_btn.clicked.connect(self.open_my_progress)
        self.ranking_btn.clicked.connect(self.open_leaderboard)
        self.switch_user_btn.clicked.connect(self.switch_user)

        self.size_spin.valueChanged.connect(self._apply_font)
        self.finger_toggle_btn.toggled.connect(self._on_finger_guide_toggled)
        self.keyboard_toggle_btn.toggled.connect(self.keyboard.setVisible)
        self.keyboard.handsSettingsChanged.connect(self._save_ui_settings)

        self.tutor.languageChanged.connect(self._on_tutor_language_changed)
        self.tutor.targetChanged.connect(self._on_tutor_target_changed)
        self.tutor.keyAttempted.connect(self._on_tutor_key_attempted)
        self.tutor.statusMessage.connect(self._last_key_label.setText)
        self.tutor.lessonCompleted.connect(self._on_lesson_completed)
        self.tutor.osLayoutChanged.connect(self._on_os_layout_changed)

    def show_login_screen(self) -> None:
        """Display the student name-entry screen before typing access."""
        self.login_view.refresh_users()
        self._stack.setCurrentIndex(0)
        self._last_key_label.setText("Enter your name or click a student card to begin")
        self._stats_label.setText("Select student")
        self.setWindowTitle("TypingKhmer — Select Student")

    def select_user(
        self,
        profile: StudentProfile,
        *,
        progress_store: ProgressStore | None = None,
    ) -> None:
        """Activate a student profile and load their isolated progress history."""
        self._active_user = profile
        self._user_store.touch_user(profile.user_id)
        self._progress = progress_store or self._user_store.progress_store_for(
            profile.user_id
        )

        self.user_avatar.set_avatar(
            profile.avatar_id or fallback_avatar_for_name(profile.name)
        )
        self.user_badge.setText(profile.name)
        self.user_badge.setToolTip(f"Active student: {profile.name}")
        self.tutor.set_progress_store(self._progress)

        self._stack.setCurrentIndex(1)
        self.keyboard.set_language(self.tutor.language)
        self.keyboard.set_zwsp_on_space(self.tutor.language == "kh")
        self.tutor.refresh_target()
        self._update_status_mode()
        self._last_key_label.setText("Type the green highlighted key — Esc restarts lesson")
        self.setWindowTitle(f"TypingKhmer [{profile.name}] — Khmer & English Typing Tutor")
        self.tutor.setFocus()

    def switch_user(self) -> None:
        self._active_user = None
        self.show_login_screen()

    def open_my_progress(self) -> None:
        if self._active_user is None:
            return
        StudentProgressDialog(self._active_user, self._progress, parent=self).exec()
        self.tutor.setFocus()

    def open_leaderboard(self) -> None:
        LeaderboardDialog(
            self._user_store,
            active_user=self._active_user,
            parent=self,
        ).exec()
        self.tutor.setFocus()

    def _on_lesson_completed(self) -> None:
        if self._active_user is not None:
            self._user_store.touch_user(self._active_user.user_id)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        w = self.width()
        # Keep the top bar clean and non-crowding on narrow 820..980px windows.
        if hasattr(self, "_font_label"):
            self._font_label.setVisible(w >= 1080)
        if hasattr(self, "my_progress_btn"):
            compact = w < 980
            self.my_progress_btn.setText("Progress" if compact else "My Progress")
            self.ranking_btn.setText("★ Rank" if compact else "★ Top Ranking")
            self.switch_user_btn.setText("Switch" if compact else "Switch User")
            self.finger_toggle_btn.setText("Fingers" if compact else "Finger Guide")
            self.keyboard_toggle_btn.setText("Keys" if compact else "Keyboard")
            self.user_badge.setMaximumWidth(120 if compact else 230)

    def _ui_settings_path(self) -> Path:
        return self._user_store.data_dir / "ui_settings.json"

    def _load_ui_settings(self) -> None:
        path = self._ui_settings_path()
        if not path.is_file():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValueError):
            return
        if isinstance(data, dict):
            visible = data.get("hands_visible", True)
            opacity = data.get("hands_opacity", 35)
            if isinstance(visible, bool):
                self.keyboard.set_hands_visible(visible, emit_signal=False)
            if isinstance(opacity, (int, float)):
                self.keyboard.set_hands_opacity(int(opacity), emit_signal=False)

    def _save_ui_settings(self, visible: bool, opacity: int) -> None:
        self._pending_ui_settings = (bool(visible), int(opacity))
        self._save_settings_timer.start()

    def _flush_ui_settings(self) -> None:
        if self._pending_ui_settings is None:
            return
        visible, opacity = self._pending_ui_settings
        self._pending_ui_settings = None
        path = self._ui_settings_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(
                    {"hands_visible": visible, "hands_opacity": opacity},
                    indent=2,
                ),
                encoding="utf-8",
            )
        except OSError:
            pass

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self._save_settings_timer.stop()
        self._flush_ui_settings()
        super().closeEvent(event)

    def _apply_font(self) -> None:
        size = self.size_spin.value()
        self.keyboard.set_khmer_font_family(KHMER_FONT)
        self.tutor.set_fonts(
            editor_font_family=KHMER_FONT,
            keycap_font_family=KHMER_FONT,
            font_size=size + 2,
        )

    def _on_finger_guide_toggled(self, checked: bool) -> None:
        self.keyboard.set_finger_guide_enabled(checked)
        self.tutor.setFocus()

    def _update_status_mode(self) -> None:
        label = "Khmer (NiDA)" if self.tutor.language == "kh" else "English (QWERTY)"
        os_desc = getattr(self, "_os_keyboard_desc", "")
        suffix = f"  |  OS: {os_desc}" if os_desc else ""
        self._stats_label.setText(f"Tutor · {label}{suffix}")

    def _on_os_layout_changed(self, desc: str) -> None:
        self._os_keyboard_desc = desc
        if self._stack.currentIndex() == 1:
            self._update_status_mode()

    def _on_tutor_language_changed(self, language: str) -> None:
        if self._stack.currentIndex() == 1:
            self.keyboard.set_language(language)  # type: ignore[arg-type]
            self.keyboard.set_zwsp_on_space(language == "kh")
            self._update_status_mode()

    def _on_tutor_target_changed(self, key_id: object, layer: str) -> None:
        if self._stack.currentIndex() == 1:
            self.keyboard.set_target_key(key_id, layer)  # type: ignore[arg-type]

    def _on_tutor_key_attempted(self, key_id: str, correct: bool) -> None:
        self.keyboard.flash_key(key_id, duration_ms=160, correct=correct)
