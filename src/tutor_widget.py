"""Student-focused bilingual Typing Tutor widget (Khmer NiDA & English QWERTY)."""

from __future__ import annotations

import html

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from src.key_input import event_fallback_char, is_shortcut_chord, layer_from_event
from src.lessons import (
    FINGER_COLORS,
    LanguageCode,
    Lesson,
    get_lessons,
)
from src.nida_layout import BY_KEY_ID, LayerName, resolve_key_id
from src.progress_store import ProgressStore
from src.typing_engine import (
    SessionSummary,
    TypingSession,
    build_weak_key_drill,
)


def _format_stars(count: int) -> str:
    count = max(0, min(3, count))
    return ("★" * count) + ("☆" * (3 - count))


def _format_duration(seconds: float) -> str:
    whole = int(max(0.0, seconds))
    mins, secs = divmod(whole, 60)
    return f"{mins}:{secs:02d}"


def _build_word_spans_html(
    session: TypingSession,
    *,
    font_family: str,
    font_size: int,
) -> str:
    """Render a single horizontal line of whole space-separated words.

    Grouping by whole words prevents splitting a Khmer syllable mid-cluster
    across HTML tags (preserving HarfBuzz subscript/vowel shaping). Keeping
    output to one non-wrapping line lets the line slide forward cleanly as
    the student advances through longer passages.
    """
    steps = session.steps
    if not steps:
        return ""

    # Partition steps into (start_idx, end_idx, text, is_space) tokens.
    tokens: list[tuple[int, int, str, bool]] = []
    i = 0
    while i < len(steps):
        if steps[i].key_id == "space":
            tokens.append((i, i + 1, " ", True))
            i += 1
        else:
            start = i
            buf: list[str] = []
            while i < len(steps) and steps[i].key_id != "space":
                buf.append(steps[i].output)
                i += 1
            tokens.append((start, i, "".join(buf), False))

    cursor = session.cursor
    total_chars = sum(len(text) for _, _, text, _ in tokens)

    # Choose which token starts the visible single line.
    if session.is_complete:
        # Show the tail end (or full text if short) when finished.
        if total_chars <= 48:
            visible_tokens = tokens
        else:
            acc = 0
            start_idx = len(tokens)
            for idx in range(len(tokens) - 1, -1, -1):
                acc += len(tokens[idx][2])
                start_idx = idx
                if acc >= 42 and not tokens[idx][3]:
                    break
            visible_tokens = tokens[start_idx:]
    else:
        active_idx = 0
        for idx, (start, end, _text, _is_space) in enumerate(tokens):
            if start <= cursor < end:
                active_idx = idx
                break
        # Keep 1 previous completed word visible for rhythm when possible.
        non_space_before = [
            idx for idx in range(active_idx) if not tokens[idx][3]
        ]
        start_idx = non_space_before[-1] if non_space_before else 0
        visible_tokens = tokens[start_idx:]

    parts: list[str] = []
    for start, end, text, is_space in visible_tokens:
        escaped = html.escape(text)
        if is_space:
            if end <= cursor:
                parts.append("&nbsp;")
            elif start <= cursor < end:
                parts.append(
                    "<span style='background-color:#d1fae5; color:#065f46; "
                    "border-radius:4px;'>&nbsp;␣&nbsp;</span>"
                )
            else:
                parts.append("&nbsp;")
            continue

        if end <= cursor:
            parts.append(f"<span style='color:#15803d;'>{escaped}</span>")
        elif start <= cursor < end:
            parts.append(
                "<span style='background-color:#e0e7ff; color:#111827; "
                f"font-weight:700;'>{escaped}</span>"
            )
        else:
            parts.append(f"<span style='color:#64748b;'>{escaped}</span>")

    return (
        f"<div style=\"margin:0; padding:0; white-space:nowrap; "
        f"font-family:'{html.escape(font_family)}'; "
        f"font-size:{font_size}pt; letter-spacing:0.3px;\">"
        + "".join(parts)
        + "</div>"
    )


class _StatCard(QFrame):
    def __init__(self, label: str, initial: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("statCard")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 6, 12, 6)
        lay.setSpacing(1)
        self._value = QLabel(initial)
        self._value.setObjectName("statValue")
        self._value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel(label)
        title.setObjectName("statLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._value)
        lay.addWidget(title)

    def set_value(self, text: str) -> None:
        self._value.setText(text)


class TutorWidget(QWidget):
    """Guided beginner-to-fast typing tutor for Khmer (NiDA) and English."""

    languageChanged = Signal(str)
    targetChanged = Signal(object, str)  # key_id | None, required_layer
    keyAttempted = Signal(str, bool)  # key_id, correct
    statusMessage = Signal(str)
    lessonCompleted = Signal()

    def __init__(
        self,
        progress_store: ProgressStore | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._progress = progress_store or ProgressStore()
        self._language: LanguageCode = "kh"
        self._khmer_font_family = "Khmer OS Battambang"
        self._keycap_font_family = "Khmer OS Battambang"
        self._font_size = 24
        self._time_limit_seconds: float | None = None
        self._custom_lesson: Lesson | None = None
        self._session: TypingSession | None = None
        self._last_summary: SessionSummary | None = None

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(150)
        self._tick_timer.timeout.connect(self._on_tick)

        self._build_ui()
        self._populate_lessons()
        self._load_selected_lesson()

    @property
    def language(self) -> LanguageCode:
        return self._language

    @property
    def session(self) -> TypingSession | None:
        return self._session

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        # Top control strip
        controls = QHBoxLayout()
        controls.setSpacing(8)

        self.kh_lang_btn = QPushButton("KH · NiDA")
        self.kh_lang_btn.setCheckable(True)
        self.kh_lang_btn.setChecked(True)
        self.kh_lang_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.kh_lang_btn.setObjectName("langTabBtn")
        self.kh_lang_btn.clicked.connect(lambda: self.set_language("kh"))
        controls.addWidget(self.kh_lang_btn)

        self.en_lang_btn = QPushButton("EN · English")
        self.en_lang_btn.setCheckable(True)
        self.en_lang_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.en_lang_btn.setObjectName("langTabBtn")
        self.en_lang_btn.clicked.connect(lambda: self.set_language("en"))
        controls.addWidget(self.en_lang_btn)

        self.lesson_combo = QComboBox()
        self.lesson_combo.setMinimumWidth(290)
        self.lesson_combo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.lesson_combo.currentIndexChanged.connect(self._on_lesson_index_changed)
        controls.addWidget(self.lesson_combo, stretch=1)

        self.mode_combo = QComboBox()
        self.mode_combo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.mode_combo.addItem("Full Lesson", None)
        self.mode_combo.addItem("1-Min Sprint", 60.0)
        self.mode_combo.addItem("2-Min Sprint", 120.0)
        self.mode_combo.currentIndexChanged.connect(self._on_timer_mode_changed)
        controls.addWidget(self.mode_combo)

        self.weak_btn = QPushButton("Weak Keys")
        self.weak_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.weak_btn.setToolTip("Practice the keys you missed most often")
        self.weak_btn.clicked.connect(self.start_weak_keys_drill)
        controls.addWidget(self.weak_btn)

        self.restart_btn = QPushButton("Restart")
        self.restart_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.restart_btn.setToolTip("Restart lesson (Esc)")
        self.restart_btn.clicked.connect(self.restart_lesson)
        controls.addWidget(self.restart_btn)

        root.addLayout(controls)

        # Stats row
        stats = QHBoxLayout()
        stats.setSpacing(8)
        self._wpm_card = _StatCard("WPM", "0")
        self._cpm_card = _StatCard("CPM", "0")
        self._acc_card = _StatCard("Accuracy", "100%")
        self._time_card = _StatCard("Time", "0:00")
        self._err_card = _StatCard("Errors", "0")
        self._best_card = _StatCard("Best", "—")
        for card in (
            self._wpm_card,
            self._cpm_card,
            self._acc_card,
            self._time_card,
            self._err_card,
            self._best_card,
        ):
            stats.addWidget(card, stretch=1)
        root.addLayout(stats)

        # Lesson prompt card (compact single-line prompt strip)
        prompt_card = QFrame(self)
        prompt_card.setObjectName("promptCard")
        prompt_card.setMinimumHeight(184)
        prompt_layout = QVBoxLayout(prompt_card)
        prompt_layout.setContentsMargins(16, 8, 16, 8)
        prompt_layout.setSpacing(5)

        desc_row = QHBoxLayout()
        self._lesson_title_label = QLabel()
        self._lesson_title_label.setObjectName("lessonTitle")
        self._lesson_title_label.setWordWrap(False)
        desc_row.addWidget(self._lesson_title_label)
        desc_row.addStretch(1)
        self._done_pill = QLabel("Done: 0/12")
        self._done_pill.setObjectName("donePill")
        desc_row.addWidget(self._done_pill)
        desc_row.addSpacing(8)
        self._goal_label = QLabel()
        self._goal_label.setObjectName("lessonGoal")
        self._goal_label.setWordWrap(False)
        desc_row.addWidget(self._goal_label)
        prompt_layout.addLayout(desc_row)

        self._lesson_desc_label = QLabel()
        self._lesson_desc_label.setObjectName("lessonDesc")
        self._lesson_desc_label.setWordWrap(False)
        prompt_layout.addWidget(self._lesson_desc_label)

        self._prompt_view = QTextBrowser()
        self._prompt_view.setObjectName("promptView")
        self._prompt_view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._prompt_view.setOpenLinks(False)
        self._prompt_view.setFrameShape(QFrame.Shape.NoFrame)
        self._prompt_view.setLineWrapMode(QTextBrowser.LineWrapMode.NoWrap)
        self._prompt_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._prompt_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._prompt_view.document().setDocumentMargin(4)
        self._prompt_view.setFixedHeight(68)
        prompt_layout.addWidget(self._prompt_view)

        # Progress bar
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 1000)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setFixedHeight(6)
        self._progress_bar.setObjectName("lessonProgress")
        prompt_layout.addWidget(self._progress_bar)

        # Live next-key + finger guide strip
        guide_row = QHBoxLayout()
        guide_row.setSpacing(10)

        self._next_badge = QLabel()
        self._next_badge.setObjectName("nextKeyBadge")
        self._next_badge.setMinimumWidth(68)
        self._next_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        guide_row.addWidget(self._next_badge)

        self._guide_label = QLabel()
        self._guide_label.setObjectName("guideLabel")
        guide_row.addWidget(self._guide_label)

        self._finger_pill = QLabel()
        self._finger_pill.setObjectName("fingerPill")
        guide_row.addWidget(self._finger_pill)

        guide_row.addStretch(1)

        self._typed_preview = QLabel()
        self._typed_preview.setObjectName("typedPreview")
        self._typed_preview.setWordWrap(False)
        guide_row.addWidget(self._typed_preview)

        prompt_layout.addLayout(guide_row)
        root.addWidget(prompt_card, stretch=0)

        # Completion result banner (hidden until lesson ends)
        self._result_card = QFrame(self)
        self._result_card.setObjectName("resultCard")
        res_lay = QHBoxLayout(self._result_card)
        res_lay.setContentsMargins(16, 10, 16, 10)
        res_lay.setSpacing(12)

        self._result_stars = QLabel("★★★")
        self._result_stars.setObjectName("resultStars")
        res_lay.addWidget(self._result_stars)

        self._result_text = QLabel()
        self._result_text.setObjectName("resultText")
        self._result_text.setWordWrap(False)
        res_lay.addWidget(self._result_text, stretch=1)

        self._retry_btn = QPushButton("Try Again")
        self._retry_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._retry_btn.clicked.connect(self.restart_lesson)
        res_lay.addWidget(self._retry_btn)

        self._next_lesson_btn = QPushButton("Next Lesson →")
        self._next_lesson_btn.setObjectName("primaryBtn")
        self._next_lesson_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._next_lesson_btn.clicked.connect(self.next_lesson)
        res_lay.addWidget(self._next_lesson_btn)

        self._result_card.setVisible(False)
        root.addWidget(self._result_card)

    def set_fonts(self, *, editor_font_family: str, keycap_font_family: str, font_size: int) -> None:
        self._khmer_font_family = editor_font_family
        self._keycap_font_family = keycap_font_family
        self._font_size = max(16, min(40, font_size))
        badge_font = QFont(self._keycap_font_family, 17, QFont.Weight.Bold)
        self._next_badge.setFont(badge_font)
        preview_font = QFont(self._khmer_font_family, 12)
        self._typed_preview.setFont(preview_font)
        ui_kh_font = QFont(self._keycap_font_family, 10)
        self.lesson_combo.setFont(ui_kh_font)
        title_kh_font = QFont(self._keycap_font_family, 11, QFont.Weight.Bold)
        self._lesson_title_label.setFont(title_kh_font)
        self._render_prompt()

    def set_language(self, language: LanguageCode) -> None:
        if self._language == language and self._custom_lesson is None:
            self.setFocus()
            return
        self._language = language
        self._custom_lesson = None
        self.kh_lang_btn.setChecked(language == "kh")
        self.en_lang_btn.setChecked(language == "en")
        self._populate_lessons()
        self._load_selected_lesson()
        self.languageChanged.emit(language)
        self.setFocus()

    def set_progress_store(self, store: ProgressStore) -> None:
        """Swap active student progress and jump to their first unfinished lesson."""
        self._progress = store
        self._custom_lesson = None
        self._populate_lessons()
        self._select_first_unfinished_lesson()
        self._load_selected_lesson()

    def _select_first_unfinished_lesson(self) -> None:
        lessons = get_lessons(self._language)
        target_idx = 0
        for idx, lesson in enumerate(lessons):
            if not self._progress.lesson_stats(lesson.lesson_id):
                target_idx = idx
                break
        self.lesson_combo.blockSignals(True)
        self.lesson_combo.setCurrentIndex(target_idx)
        self.lesson_combo.blockSignals(False)

    def _update_done_pill(self) -> None:
        lessons = get_lessons(self._language)
        done = sum(
            1 for lesson in lessons if self._progress.lesson_stats(lesson.lesson_id)
        )
        self._done_pill.setText(f"Done: {done}/{len(lessons)}")

    def _populate_lessons(self) -> None:
        self.lesson_combo.blockSignals(True)
        self.lesson_combo.clear()
        for lesson in get_lessons(self._language):
            stats = self._progress.lesson_stats(lesson.lesson_id)
            stars = _format_stars(int(stats.get("stars", 0))) if stats else "   "
            label = f"{stars}  {lesson.level} — {lesson.title}"
            self.lesson_combo.addItem(label, lesson.lesson_id)
        self.lesson_combo.blockSignals(False)
        self._update_done_pill()

    def _selected_lesson(self) -> Lesson:
        if self._custom_lesson is not None:
            return self._custom_lesson
        lessons = get_lessons(self._language)
        idx = max(0, min(self.lesson_combo.currentIndex(), len(lessons) - 1))
        return lessons[idx]

    def _on_lesson_index_changed(self, _index: int) -> None:
        self._custom_lesson = None
        self._load_selected_lesson()
        self.setFocus()

    def _on_timer_mode_changed(self, _index: int) -> None:
        self._time_limit_seconds = self.mode_combo.currentData()
        self._load_selected_lesson()
        self.setFocus()

    def _load_selected_lesson(self) -> None:
        lesson = self._selected_lesson()
        # Match real Windows Khmer (NiDA): Space = ZWSP, Shift+Space = visible Space.
        self._session = TypingSession(
            lesson,
            zwsp_on_space=(self._language == "kh"),
            time_limit_seconds=self._time_limit_seconds,
        )
        self._last_summary = None
        self._tick_timer.stop()
        self._result_card.setVisible(False)

        self._lesson_title_label.setText(f"{lesson.level} — {lesson.title}")
        self._lesson_desc_label.setText(lesson.description)
        self._goal_label.setText(f"Goal: {lesson.target_wpm} WPM · 96%+ acc for ★★★")

        stats = self._progress.lesson_stats(lesson.lesson_id)
        if stats:
            self._best_card.set_value(
                f"{stats.get('best_wpm', 0):.0f} {_format_stars(int(stats.get('stars', 0)))}"
            )
        else:
            self._best_card.set_value("—")

        weak_available = bool(self._progress.top_weak_keys(self._language))
        self.weak_btn.setEnabled(weak_available)

        self._render_prompt()
        self._update_metrics()
        self._emit_current_target()

    def restart_lesson(self) -> None:
        self._load_selected_lesson()
        self.statusMessage.emit("Lesson restarted — type the highlighted green key to begin.")
        self.setFocus()

    def next_lesson(self) -> None:
        if self._custom_lesson is not None:
            self._custom_lesson = None
            self._load_selected_lesson()
            self.setFocus()
            return
        idx = self.lesson_combo.currentIndex()
        if idx + 1 < self.lesson_combo.count():
            self.lesson_combo.setCurrentIndex(idx + 1)
        else:
            self.lesson_combo.setCurrentIndex(0)
        self.setFocus()

    def start_weak_keys_drill(self) -> None:
        weak = self._progress.top_weak_keys(self._language, limit=6)
        drill = build_weak_key_drill(
            self._language,
            weak,
            zwsp_on_space=(self._language == "kh"),
        )
        if drill is None:
            self.statusMessage.emit("No weak keys recorded yet — complete a lesson first!")
            return
        self._custom_lesson = drill
        self._load_selected_lesson()
        self.statusMessage.emit("Weak Keys drill ready — focus on accuracy!")
        self.setFocus()

    def refresh_target(self) -> None:
        """Re-emit the current target key and layer (e.g., when switching tabs)."""
        self._emit_current_target()

    def _emit_current_target(self) -> None:
        if self._session is None or self._session.is_complete:
            self.targetChanged.emit(None, "normal")
            self._next_badge.setText("✓")
            self._guide_label.setText("Done!")
            self._finger_pill.setText("")
            self._finger_pill.setVisible(False)
            return

        step = self._session.current_step
        assert step is not None
        self.targetChanged.emit(step.key_id, step.layer)
        self._next_badge.setText(step.display_output())
        self._guide_label.setText(f"Press  {step.shortcut_hint()}")
        self._finger_pill.setText(step.finger_name)
        bg = FINGER_COLORS.get(step.finger_code, "#e2e8f0")
        self._finger_pill.setStyleSheet(
            f"background-color: {bg}; color: #1f2937; border: 1px solid #cbd5e1; "
            "border-radius: 10px; padding: 3px 10px; font-weight: 600; font-size: 12px;"
        )
        self._finger_pill.setVisible(True)

    def _render_prompt(self) -> None:
        if self._session is None:
            return
        family = self._khmer_font_family
        self._prompt_view.setHtml(
            _build_word_spans_html(
                self._session,
                font_family=family,
                font_size=self._font_size,
            )
        )
        self._progress_bar.setValue(int(self._session.progress_fraction * 1000))
        # Show the last ~20 chars typed to help beginners confirm vowel order.
        tail = self._session.typed_text[-20:].replace(" ", "·")
        self._typed_preview.setText(f"Typed: {tail}" if tail else "")

    def _update_metrics(self) -> None:
        if self._session is None:
            return
        self._wpm_card.set_value(f"{self._session.wpm():.0f}")
        self._cpm_card.set_value(f"{self._session.cpm():.0f}")
        self._acc_card.set_value(f"{self._session.accuracy():.0f}%")
        remaining = self._session.remaining_seconds()
        display_time = remaining if remaining is not None else self._session.elapsed_seconds()
        self._time_card.set_value(_format_duration(display_time))
        self._err_card.set_value(str(self._session.errors))

    def _on_tick(self) -> None:
        if self._session is None:
            return
        if self._session.check_timeout():
            self._complete_session()
            return
        self._update_metrics()

    def _complete_session(self) -> None:
        if self._session is None or self._last_summary is not None:
            return
        self._tick_timer.stop()
        summary = self._session.summary()
        self._last_summary = summary
        saved = self._progress.record_summary(summary)
        self._populate_lessons()
        # Re-select current lesson in refreshed dropdown without restarting.
        if self._custom_lesson is None:
            self.lesson_combo.blockSignals(True)
            idx = self.lesson_combo.findData(summary.lesson_id)
            if idx >= 0:
                self.lesson_combo.setCurrentIndex(idx)
            self.lesson_combo.blockSignals(False)

        self._best_card.set_value(
            f"{saved['best_wpm']:.0f} {_format_stars(int(saved['stars']))}"
        )
        self.weak_btn.setEnabled(bool(self._progress.top_weak_keys(self._language)))

        weak_names = ", ".join(
            BY_KEY_ID[k].qwerty_label if k in BY_KEY_ID else k
            for k, _ in summary.weak_keys[:3]
        )
        weak_note = f"  •  Missed: {weak_names}" if weak_names else "  •  Clean run!"
        self._result_stars.setText(_format_stars(summary.stars))
        self._result_text.setText(
            f"<b>{summary.wpm:.1f} WPM</b> ({summary.cpm:.0f} CPM)  •  "
            f"Accuracy <b>{summary.accuracy:.1f}%</b>  •  "
            f"Time {_format_duration(summary.elapsed_seconds)}{weak_note}"
        )
        self._result_card.setVisible(True)
        self._update_metrics()
        self._emit_current_target()
        self.lessonCompleted.emit()
        self.statusMessage.emit(
            f"Finished! {summary.wpm:.1f} WPM, {summary.accuracy:.1f}% accuracy — {_format_stars(summary.stars)}"
        )

    def handle_virtual_key(self, key_id: str, layer: LayerName | None = None) -> None:
        if self._session is None or self._session.is_complete:
            return
        step = self._session.current_step
        effective_layer: LayerName = layer if layer is not None else (step.layer if step else "normal")
        self._submit_attempt(key_id, effective_layer)

    def _submit_attempt(self, key_id: str, layer: LayerName) -> None:
        if self._session is None or self._session.is_complete:
            return
        was_started = self._session.is_started
        result = self._session.submit_key(key_id, layer)
        if not was_started and self._session.is_started and not result.completed:
            self._tick_timer.start()

        self.keyAttempted.emit(key_id, result.correct)

        if result.correct:
            self._render_prompt()
            self._update_metrics()
            if result.completed:
                self._complete_session()
            else:
                self._emit_current_target()
        else:
            self._update_metrics()
            expected = result.expected_step
            if expected is not None:
                self.statusMessage.emit(
                    f"Try {expected.shortcut_hint()} ({expected.display_output()}) with your {expected.finger_name}"
                )

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.restart_lesson()
            event.accept()
            return

        if key in (Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_AltGr, Qt.Key.Key_Control):
            super().keyPressEvent(event)
            return

        if is_shortcut_chord(event):
            super().keyPressEvent(event)
            return

        key_id = resolve_key_id(
            scan_code=int(event.nativeScanCode() or 0),
            virtual_key=int(event.nativeVirtualKey() or 0),
            key_char=event_fallback_char(event),
        )
        if key_id is None:
            super().keyPressEvent(event)
            return

        layer = layer_from_event(event)
        self._submit_attempt(key_id, layer)
        event.accept()
