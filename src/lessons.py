"""Bilingual beginner-to-fast typing curriculum (Khmer NiDA & English QWERTY).

Pure Python (no Qt dependency) so lessons, finger zones, and step tokenization
are straightforward to test.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

LanguageCode = Literal["kh", "en"]

from src.nida_layout import (
    ALL_KEYS,
    BY_KEY_ID,
    LayerName,
    SPACE,
    ZWSP,
    format_key_label,
)

# Touch-typing finger assignments for standard ANSI 101/104-key layout.
FINGER_NAMES: dict[str, str] = {
    "LP": "Left Pinky",
    "LR": "Left Ring",
    "LM": "Left Middle",
    "LI": "Left Index",
    "TH": "Thumb",
    "RI": "Right Index",
    "RM": "Right Middle",
    "RR": "Right Ring",
    "RP": "Right Pinky",
}

# Soft pastel fills for finger-zone guidance on the on-screen keyboard.
FINGER_COLORS: dict[str, str] = {
    "LP": "#fde2e4",
    "LR": "#ffedd5",
    "LM": "#fef9c3",
    "LI": "#dcfce7",
    "TH": "#e2e8f0",
    "RI": "#dbeafe",
    "RM": "#e0e7ff",
    "RR": "#f3e8ff",
    "RP": "#fce7f3",
}

FINGER_ORDER: tuple[str, ...] = ("LP", "LR", "LM", "LI", "TH", "RI", "RM", "RR", "RP")

FINGER_BY_KEY_ID: dict[str, str] = {
    # Number row
    "grave": "LP",
    "1": "LP",
    "2": "LR",
    "3": "LM",
    "4": "LI",
    "5": "LI",
    "6": "RI",
    "7": "RI",
    "8": "RM",
    "9": "RR",
    "0": "RP",
    "minus": "RP",
    "equal": "RP",
    # Top row
    "q": "LP",
    "w": "LR",
    "e": "LM",
    "r": "LI",
    "t": "LI",
    "y": "RI",
    "u": "RI",
    "i": "RM",
    "o": "RR",
    "p": "RP",
    "lbracket": "RP",
    "rbracket": "RP",
    "backslash": "RP",
    # Home row
    "a": "LP",
    "s": "LR",
    "d": "LM",
    "f": "LI",
    "g": "LI",
    "h": "RI",
    "j": "RI",
    "k": "RM",
    "l": "RR",
    "semicolon": "RP",
    "apostrophe": "RP",
    # Bottom row
    "z": "LP",
    "x": "LR",
    "c": "LM",
    "v": "LI",
    "b": "LI",
    "n": "RI",
    "m": "RI",
    "comma": "RM",
    "period": "RR",
    "slash": "RP",
    # Space
    "space": "TH",
}

# Standard US QWERTY shifted symbols for English mode.
EN_SHIFT_CHAR: dict[str, str] = {
    "grave": "~",
    "1": "!",
    "2": "@",
    "3": "#",
    "4": "$",
    "5": "%",
    "6": "^",
    "7": "&",
    "8": "*",
    "9": "(",
    "0": ")",
    "minus": "_",
    "equal": "+",
    "lbracket": "{",
    "rbracket": "}",
    "backslash": "|",
    "semicolon": ":",
    "apostrophe": '"',
    "comma": "<",
    "period": ">",
    "slash": "?",
    "space": " ",
}

EN_NORMAL_CHAR: dict[str, str] = {
    "grave": "`",
    "minus": "-",
    "equal": "=",
    "lbracket": "[",
    "rbracket": "]",
    "backslash": "\\",
    "semicolon": ";",
    "apostrophe": "'",
    "comma": ",",
    "period": ".",
    "slash": "/",
    "space": " ",
}


def en_key_output(key_id: str, layer: LayerName) -> str | None:
    """Return the US QWERTY character for `key_id` on `layer`."""
    mapping = BY_KEY_ID.get(key_id)
    if mapping is None or layer == "altgr":
        return None
    if len(key_id) == 1 and key_id.isalpha():
        return key_id.upper() if layer == "shift" else key_id
    if len(key_id) == 1 and key_id.isdigit():
        return EN_SHIFT_CHAR[key_id] if layer == "shift" else key_id
    if layer == "shift":
        return EN_SHIFT_CHAR.get(key_id)
    return EN_NORMAL_CHAR.get(key_id)


@dataclass(frozen=True)
class KeyStep:
    """One physical keypress required to type part of a lesson."""

    output: str
    key_id: str
    layer: LayerName
    finger_code: str

    @property
    def finger_name(self) -> str:
        return FINGER_NAMES.get(self.finger_code, "")

    def shortcut_hint(self) -> str:
        mapping = BY_KEY_ID.get(self.key_id)
        base = mapping.qwerty_label if mapping else self.key_id.upper()
        if self.layer == "shift":
            return f"Shift + {base}"
        if self.layer == "altgr":
            return f"AltGr + {base}"
        return base

    def display_output(self) -> str:
        if self.output == SPACE:
            return "Space"
        if self.output == ZWSP:
            return "ZWSP"
        return format_key_label(self.output)


@dataclass(frozen=True)
class Lesson:
    """A single typing exercise inside a language track."""

    lesson_id: str
    language: LanguageCode
    level: str
    title: str
    description: str
    text: str
    target_wpm: int


def _build_kh_reverse_map() -> tuple[dict[str, tuple[str, LayerName]], int]:
    """Map NiDA Unicode output strings to (key_id, layer), preferring simpler layers."""
    reverse: dict[str, tuple[str, LayerName]] = {}
    for layer in ("normal", "shift", "altgr"):
        for mapping in ALL_KEYS:
            out = mapping.output_for(layer)  # type: ignore[arg-type]
            if out and out not in reverse:
                reverse[out] = (mapping.key_id, layer)  # type: ignore[assignment]
    # In beginner lessons, let visible space map directly to Shift+Space (or Space
    # when ZWSP mode is off); we adjust dynamically in tokenize_text().
    max_len = max(len(k) for k in reverse)
    return reverse, max_len


def _build_en_reverse_map() -> dict[str, tuple[str, LayerName]]:
    reverse: dict[str, tuple[str, LayerName]] = {}
    for mapping in ALL_KEYS:
        for layer in ("normal", "shift"):
            out = en_key_output(mapping.key_id, layer)  # type: ignore[arg-type]
            if out and out not in reverse:
                reverse[out] = (mapping.key_id, layer)  # type: ignore[assignment]
    return reverse


_KH_REVERSE, _KH_MAX_LEN = _build_kh_reverse_map()
_EN_REVERSE = _build_en_reverse_map()


def tokenize_text(
    text: str,
    language: LanguageCode,
    *,
    zwsp_on_space: bool = True,
) -> list[KeyStep]:
    """Convert lesson text into ordered KeyStep objects using greedy matching.

    For Khmer (NiDA), 2-codepoint keys like `ាំ`, `េះ`, `ោះ`, `ុំ`, and `ុះ`
    are matched as a single step so beginners get the exact NiDA shortcut hint.
    """
    steps: list[KeyStep] = []
    i = 0
    n = len(text)

    if language == "en":
        while i < n:
            ch = text[i]
            hit = _EN_REVERSE.get(ch)
            if hit is not None:
                key_id, layer = hit
                steps.append(KeyStep(ch, key_id, layer, FINGER_BY_KEY_ID[key_id]))
            i += 1
        return steps

    # Khmer (NiDA)
    while i < n:
        matched = False
        for length in range(min(_KH_MAX_LEN, n - i), 0, -1):
            chunk = text[i : i + length]
            if chunk == SPACE:
                layer: LayerName = "shift" if zwsp_on_space else "normal"
                steps.append(KeyStep(SPACE, "space", layer, "TH"))
                i += 1
                matched = True
                break
            if chunk == ZWSP:
                layer = "normal" if zwsp_on_space else "shift"
                steps.append(KeyStep(ZWSP, "space", layer, "TH"))
                i += 1
                matched = True
                break
            hit = _KH_REVERSE.get(chunk)
            if hit is not None:
                key_id, layer = hit
                steps.append(KeyStep(chunk, key_id, layer, FINGER_BY_KEY_ID[key_id]))
                i += length
                matched = True
                break
        if not matched:
            # Skip unsupported characters cleanly rather than stalling the student.
            i += 1
    return steps


def find_key_for_output(output: str, language: LanguageCode) -> tuple[str, LayerName] | None:
    if language == "en":
        return _EN_REVERSE.get(output)
    return _KH_REVERSE.get(output)


def _kh_lessons() -> tuple[Lesson, ...]:
    return (
        Lesson(
            "kh-01",
            "kh",
            "1 · Beginner",
            "Home Row Left (ស ដ ថ ង)",
            "Keep left fingers on A S D F G (ា ស ដ ថ ង). Use Shift + Space for visible spaces.",
            "សស ដដ ថថ ងង សដ ថង ដស ងថ សដថង ងថដស សដ ថង",
            10,
        ),
        Lesson(
            "kh-02",
            "kh",
            "1 · Beginner",
            "Home Row Right (ហ ក ល)",
            "Use your right fingers on H K L (ហ ក ល) and A (ា) on left pinky.",
            "កក លល ហហ កា លា ហា សា ដា ថា ងា កាល ហាល សាល ដាក",
            12,
        ),
        Lesson(
            "kh-03",
            "kh",
            "1 · Beginner",
            "Top Row Consonants (ឆ រ ត យ ផ)",
            "Reach up smoothly from the home row and return after each press.",
            "ឆឆ ររ តត យយ ផផ តា រា យា ឆា ផា តារា យាយ រក ផល ឆក",
            14,
        ),
        Lesson(
            "kh-04",
            "kh",
            "1 · Beginner",
            "Bottom Row Consonants (ឋ ខ ច វ ប ន ម)",
            "Learn the lower row consonants and build simple Khmer syllables.",
            "ខខ ចច វវ បប នន មម ឋឋ ខា ចា វា បា នា មា ចាន បាន មាន កាម",
            16,
        ),
        Lesson(
            "kh-05",
            "kh",
            "2 · Vowels & Signs",
            "Core Dependent Vowels (ិ ី ឹ ឺ ុ ូ េ ោ ើ)",
            "Practice placing vowels after consonants in logical Unicode order.",
            "កិ កី គឺ កុ កូ កេ កោ កើ ទី គី សុ មូ រេ លោ ហើ តើ",
            18,
        ),
        Lesson(
            "kh-06",
            "kh",
            "2 · Vowels & Signs",
            "Shift Consonants (ឈ ទ ភ គ ឡ ញ ជ ឃ ព ណ)",
            "Hold Shift with the opposite hand for second-series consonants.",
            "ឈា ទា ភា គា ឡា ញា ជា ឃា ពា ណា ធា ឌា ឍា គិត ជិត ញាតិ ភាព",
            20,
        ),
        Lesson(
            "kh-07",
            "kh",
            "2 · Vowels & Signs",
            "Khmer Digits (១–០)",
            "Type numbers cleanly using the top row with relaxed wrists.",
            "១២៣ ៤៥៦ ៧៨៩ ០ ១២៣៤៥ ៦៧៨៩០ ២០២៦ ១០០ ៥០ ៩៨",
            20,
        ),
        Lesson(
            "kh-08",
            "kh",
            "3 · Subscripts & Combos",
            "Coeng Subscripts (្ ជើង)",
            "Press J (្) between consonants to stack subscripts like ខ្ម, ភ្ន, ក្រ.",
            "ខ្ម ភ្ន ក្រ ប្រ ត្រ ស្ត ខ្ល ម្ហ ឆ្ង ខ្មែរ ភ្នំ ក្រុង ប្រទេស",
            22,
        ),
        Lesson(
            "kh-09",
            "kh",
            "3 · Subscripts & Combos",
            "Compound Vowels (ាំ េះ ោះ ុំ ុះ ៀ ឿ ែ ៃ ៅ)",
            "Use single NiDA combo keys for fast typing (Shift+A, Shift+V, Shift+;).",
            "កាំ នាំ នេះ ចេះ នោះ ចោះ សុំ ធំ ចុះ រៀន លឿន ខ្មែរ ថ្ងៃ ទៅ",
            24,
        ),
        Lesson(
            "kh-10",
            "kh",
            "4 · Words & Speed",
            "Everyday Khmer Words",
            "Type real words in steady rhythm without looking at the keyboard.",
            "សួស្តី អរគុណ សូមទោស កម្ពុជា ភ្នំពេញ សាលារៀន គ្រូបង្រៀន សិស្ស គ្រួសារ មិត្តភក្តិ",
            28,
        ),
        Lesson(
            "kh-11",
            "kh",
            "4 · Words & Speed",
            "Short Khmer Sentences",
            "Focus on 95%+ accuracy first; speed comes naturally with muscle memory.",
            "សួស្តីបងប្អូនទាំងអស់គ្នា។ ខ្ញុំកំពុងរៀនវាយអក្សរខ្មែរ។ ការហាត់រៀនរាល់ថ្ងៃធ្វើឲ្យខ្ញុំវាយបានលឿន។",
            32,
        ),
        Lesson(
            "kh-12",
            "kh",
            "5 · Speed Drill",
            "Khmer Speed Passage",
            "Maintain an even pace and keep your eyes on the prompt line.",
            "ភាសាខ្មែរជាភាសាជាតិរបស់ប្រទេសកម្ពុជា។ សិស្សល្អត្រូវហាត់វាយអក្សរដោយប្រើម្រាមដៃទាំងដប់។ ភាពត្រឹមត្រូវនាំមកនូវល្បឿនលឿន។",
            38,
        ),
    )


def _en_lessons() -> tuple[Lesson, ...]:
    return (
        Lesson(
            "en-01",
            "en",
            "1 · Beginner",
            "Home Row Index (f j d k)",
            "Rest index fingers on F and J bumps. Keep eyes on the screen.",
            "fff jjj fff jjj fdf jkj fjdk dfkj fff jjj fjfj dkdk",
            18,
        ),
        Lesson(
            "en-02",
            "en",
            "1 · Beginner",
            "Full Home Row (a s d f g h j k l ;)",
            "Add ring, pinky, and inner index reaches while staying anchored.",
            "aaa sss lll ;;; asdf jkl; dad sad lad ask fall flask glass half",
            22,
        ),
        Lesson(
            "en-03",
            "en",
            "1 · Beginner",
            "Top Row Left & Right (e r t y u i o p q w)",
            "Lift one finger up and drop straight back to the home row.",
            "red top you tie put quit were trip port write power quiet try",
            26,
        ),
        Lesson(
            "en-04",
            "en",
            "1 · Beginner",
            "Bottom Row (z x c v b n m)",
            "Keep wrists hovering lightly when curling down to the bottom row.",
            "van man can ban win mix box zoom name calm move brave next",
            28,
        ),
        Lesson(
            "en-05",
            "en",
            "2 · Shift & Numbers",
            "Capital Letters & Punctuation",
            "Use the opposite hand pinky for Shift. Type clean periods and commas.",
            "Hello, Cambodia! My name is Sok. I type fast, calm, and clear.",
            32,
        ),
        Lesson(
            "en-06",
            "en",
            "2 · Shift & Numbers",
            "Numbers & Everyday Symbols",
            "Build confidence reaching to the top number row without looking.",
            "123 456 789 0 2026 100% 5 + 5 = 10 Room 4B, Page 25.",
            30,
        ),
        Lesson(
            "en-07",
            "en",
            "3 · Words & Rhythm",
            "High-Frequency English Words",
            "Most English speed comes from automating these short common words.",
            "the and that have with this from they will would there their what about which",
            40,
        ),
        Lesson(
            "en-08",
            "en",
            "3 · Words & Rhythm",
            "Balanced Sentences",
            "Type in steady beats and avoid rushing past mistakes.",
            "Good typists look ahead at the next word. Accuracy always builds speed faster than rushing.",
            45,
        ),
        Lesson(
            "en-09",
            "en",
            "4 · Speed Drills",
            "Pangram Flow (All 26 Letters)",
            "Every letter of the alphabet in smooth, repeatable bursts.",
            "The quick brown fox jumps over the lazy dog. Pack my box with five dozen liquor jugs.",
            50,
        ),
        Lesson(
            "en-10",
            "en",
            "4 · Speed Drills",
            "Fast Typing Sprint",
            "Relax your shoulders, breathe evenly, and aim for 97%+ accuracy.",
            "Learning to type quickly opens doors in school and work. Practice ten minutes every day, trust your fingers on the home row, and watch your speed climb steadily.",
            55,
        ),
    )


LESSONS: dict[LanguageCode, tuple[Lesson, ...]] = {
    "kh": _kh_lessons(),
    "en": _en_lessons(),
}


def get_lessons(language: LanguageCode) -> tuple[Lesson, ...]:
    return LESSONS[language]


def get_lesson_by_id(lesson_id: str) -> Lesson | None:
    for group in LESSONS.values():
        for lesson in group:
            if lesson.lesson_id == lesson_id:
                return lesson
    return None
