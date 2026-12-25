"""Pure-Python typing tutor session state, metrics, and weak-key drills."""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass

from src.lessons import (
    KeyStep,
    LanguageCode,
    Lesson,
    en_key_output,
    tokenize_text,
)
from src.nida_layout import SPACE, map_key


@dataclass(frozen=True)
class AttemptResult:
    """Result of evaluating a single keypress during a lesson."""

    correct: bool
    completed: bool
    expected_step: KeyStep | None
    actual_output: str | None


@dataclass(frozen=True)
class SessionSummary:
    """Final stats shown when a student finishes a lesson."""

    lesson_id: str
    language: LanguageCode
    elapsed_seconds: float
    wpm: float
    cpm: float
    accuracy: float
    errors: int
    total_steps: int
    stars: int
    weak_keys: tuple[tuple[str, int], ...]


class TypingSession:
    """Guided typing session (waits on wrong key so Khmer clusters stay synced)."""

    def __init__(
        self,
        lesson: Lesson,
        *,
        zwsp_on_space: bool = True,
        time_limit_seconds: float | None = None,
        clock=time.monotonic,
    ) -> None:
        self.lesson = lesson
        self.language = lesson.language
        self.zwsp_on_space = zwsp_on_space
        self.time_limit_seconds = time_limit_seconds
        self._clock = clock

        self.steps: list[KeyStep] = tokenize_text(
            lesson.text, lesson.language, zwsp_on_space=zwsp_on_space
        )
        self.cursor = 0
        self.errors = 0
        self.keystrokes = 0
        self.errors_by_key: Counter[str] = Counter()
        self.started_at: float | None = None
        self.finished_at: float | None = None
        self.last_error_key: str | None = None
        self._typed_chars: list[str] = []

    @property
    def is_started(self) -> bool:
        return self.started_at is not None

    @property
    def is_complete(self) -> bool:
        return self.finished_at is not None or self.cursor >= len(self.steps)

    @property
    def current_step(self) -> KeyStep | None:
        if self.cursor >= len(self.steps) or self.finished_at is not None:
            return None
        return self.steps[self.cursor]

    @property
    def typed_text(self) -> str:
        return "".join(self._typed_chars)

    @property
    def remaining_text(self) -> str:
        return "".join(step.output for step in self.steps[self.cursor :])

    @property
    def progress_fraction(self) -> float:
        if not self.steps:
            return 1.0
        return min(1.0, self.cursor / len(self.steps))

    def elapsed_seconds(self) -> float:
        if self.started_at is None:
            return 0.0
        end = self.finished_at if self.finished_at is not None else self._clock()
        return max(0.0, end - self.started_at)

    def remaining_seconds(self) -> float | None:
        if self.time_limit_seconds is None:
            return None
        return max(0.0, self.time_limit_seconds - self.elapsed_seconds())

    def check_timeout(self) -> bool:
        if (
            self.time_limit_seconds is not None
            and self.started_at is not None
            and self.finished_at is None
            and self.elapsed_seconds() >= self.time_limit_seconds
        ):
            self.finished_at = self.started_at + self.time_limit_seconds
            return True
        return False

    def cpm(self) -> float:
        elapsed = self.elapsed_seconds()
        if elapsed <= 0.0:
            return 0.0
        # Count Unicode characters typed so compound NiDA keys reward fast typing.
        char_count = sum(len(chunk) for chunk in self._typed_chars)
        return (char_count / elapsed) * 60.0

    def wpm(self) -> float:
        # Standard typing metric: 5 characters (including spaces) = 1 word.
        return self.cpm() / 5.0

    def accuracy(self) -> float:
        if self.keystrokes == 0:
            return 100.0
        correct = max(0, self.keystrokes - self.errors)
        return (correct / self.keystrokes) * 100.0

    def stars(self) -> int:
        acc = self.accuracy()
        wpm = self.wpm()
        if acc >= 96.0 and wpm >= self.lesson.target_wpm:
            return 3
        if acc >= 90.0:
            return 2
        return 1

    def submit_key(self, key_id: str, layer: str) -> AttemptResult:
        """Evaluate a physical key press `(key_id, layer)` against the current step."""
        if self.is_complete:
            return AttemptResult(False, True, None, None)

        self.check_timeout()
        if self.finished_at is not None:
            return AttemptResult(False, True, None, None)

        expected = self.steps[self.cursor]
        now = self._clock()
        if self.started_at is None:
            self.started_at = now

        if self.language == "en":
            actual_output = en_key_output(key_id, layer)  # type: ignore[arg-type]
        else:
            actual_output = map_key(
                key_id,
                layer,  # type: ignore[arg-type]
                zwsp_on_space=self.zwsp_on_space,
            )

        self.keystrokes += 1

        # Match by output string (also accepts Shift+Space or Space when equivalent).
        is_match = (actual_output == expected.output) or (
            key_id == expected.key_id and layer == expected.layer
        )
        if is_match:
            self._typed_chars.append(expected.output)
            self.cursor += 1
            self.last_error_key = None
            if self.cursor >= len(self.steps):
                self.finished_at = now
                return AttemptResult(True, True, expected, actual_output)
            return AttemptResult(True, False, expected, actual_output)

        self.errors += 1
        self.errors_by_key[expected.key_id] += 1
        self.last_error_key = key_id
        return AttemptResult(False, False, expected, actual_output)

    def summary(self) -> SessionSummary:
        return SessionSummary(
            lesson_id=self.lesson.lesson_id,
            language=self.language,
            elapsed_seconds=self.elapsed_seconds(),
            wpm=self.wpm(),
            cpm=self.cpm(),
            accuracy=self.accuracy(),
            errors=self.errors,
            total_steps=len(self.steps),
            stars=self.stars(),
            weak_keys=tuple(self.errors_by_key.most_common(5)),
        )


def build_weak_key_drill(
    language: LanguageCode,
    weak_key_ids: list[str],
    *,
    zwsp_on_space: bool = True,
) -> Lesson | None:
    """Create a short targeted drill focusing on the student's most-missed keys."""
    tokens: list[str] = []
    for key_id in weak_key_ids[:6]:
        if language == "en":
            out = en_key_output(key_id, "normal")
        else:
            out = map_key(key_id, "normal", zwsp_on_space=zwsp_on_space)
        if not out or out in (SPACE, "\u200b"):
            continue
        if language == "en":
            tokens.append(out * 3)
        else:
            # Pair combining Khmer vowels/marks with ក so they are readable & natural.
            first = ord(out[0])
            if 0x17B6 <= first <= 0x17D3:
                tokens.append(f"\u1780{out} \u1780{out}")
            else:
                tokens.append(f"{out}{out} {out}\u17b6")
    if not tokens:
        return None
    text = " ".join(tokens * 2)
    return Lesson(
        lesson_id=f"{language}-weak-drill",
        language=language,
        level="Custom",
        title="Weak Keys Practice",
        description="Targeted drill built from the keys you missed most often.",
        text=text,
        target_wpm=20 if language == "kh" else 30,
    )
