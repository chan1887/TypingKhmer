"""Main application window hosting the student login gate and bilingual Typing Tutor."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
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
from src.keyboard_widget import OnScreenKeyboardWidget
from src.progress_store import ProgressStore
from src.tutor_widget import TutorWidget
from src.user_dialog import StudentProgressDialog, UserLoginView
from src.user_store import StudentProfile, UserStore

KHMER_FONT = "Khmer OS Battambang"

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
    padding: 5px 12px;
    min-width: 96px;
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
    font-size: 12px;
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
    padding: 4px 12px;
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

        self.setWindowTitle("TypingKhmer — Khmer & English Typing Tutor")
        self.resize(1140, 860)
        self.setMinimumSize(940, 740)
        self.setStyleSheet(_APP_STYLE)

        self._build_ui()
        self._connect_signals()
        self._apply_font()

        if active_user is not None:
            self.select_user(active_user, progress_store=progress_store)
        else:
            self.show_login_screen()

    @property
    def active_user(self) -> StudentProfile | None:
        return self._active_user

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
        tb.setContentsMargins(14, 8, 14, 8)
        tb.setSpacing(8)

        brand = QLabel("TypingKhmer")
        brand.setObjectName("appBrand")
        tb.addWidget(brand)
        tb.addSpacing(10)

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

        self.switch_user_btn = QPushButton("Switch User")
        self.switch_user_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.switch_user_btn.setToolTip("Return to student selection screen")
        tb.addWidget(self.switch_user_btn)

        tb.addStretch(1)

        font_label = QLabel(KHMER_FONT)
        font_label.setObjectName("toolbarLabel")
        tb.addWidget(font_label)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(14, 42)
        self.size_spin.setValue(22)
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
        body.setContentsMargins(14, 12, 14, 12)
        body.setSpacing(10)

        self.tutor = TutorWidget(progress_store=self._progress, parent=self)
        body.addWidget(self.tutor, stretch=1)

        self.keyboard = OnScreenKeyboardWidget(self)
        body.addWidget(self.keyboard, stretch=0)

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
        self.switch_user_btn.clicked.connect(self.switch_user)

        self.size_spin.valueChanged.connect(self._apply_font)
        self.finger_toggle_btn.toggled.connect(self._on_finger_guide_toggled)
        self.keyboard_toggle_btn.toggled.connect(self.keyboard.setVisible)

        self.tutor.languageChanged.connect(self._on_tutor_language_changed)
        self.tutor.targetChanged.connect(self._on_tutor_target_changed)
        self.tutor.keyAttempted.connect(self._on_tutor_key_attempted)
        self.tutor.statusMessage.connect(self._last_key_label.setText)
        self.tutor.lessonCompleted.connect(self._on_lesson_completed)

        self.keyboard.keyClicked.connect(self._on_virtual_key_clicked)
        self.keyboard.backspaceClicked.connect(lambda: self.tutor.setFocus())
        self.keyboard.layerLatchRequested.connect(lambda _l: self.tutor.setFocus())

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

    def _on_lesson_completed(self) -> None:
        if self._active_user is not None:
            self._user_store.touch_user(self._active_user.user_id)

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
        self._stats_label.setText(f"Tutor · {label}")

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

    def _on_virtual_key_clicked(self, key_id: str) -> None:
        if self._stack.currentIndex() == 1:
            self.tutor.handle_virtual_key(key_id, layer=self.keyboard.latched_layer)
            self.tutor.setFocus()
