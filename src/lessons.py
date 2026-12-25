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
            "1 · Home Row",
            "មេរៀនទី ១៖ ដៃឆ្វេងជួរកណ្ដាល (A S D F G)",
            "គ្រាប់ចុច៖ ា ស ដ ថ ង — ចុច Shift + Space សម្រាប់ដកឃ្លា។",
            "ាសដថ ថដសា ាសដថង ងថដសា សា ដា ថា ងា សដ ថង ដសា ថាដ សាដថ ងថដស ាសា ដាដា ថាថា ងាងា សដថង ដថងស ថងសដ ាសដថង ថដសា ងថដសា។",
            10,
        ),
        Lesson(
            "kh-02",
            "kh",
            "1 · Home Row",
            "មេរៀនទី ២៖ ដៃស្ដាំជួរកណ្ដាល (H J K L ;)",
            "គ្រាប់ចុច៖ ហ ្ ក ល ើ — ចុច J (្) សម្រាប់ជើងអក្សរ។",
            "ហ្កល លកហ្ ហកលើ ើលកហ កល ហក លើ ហើ កហ លក កហល លកហ ហើលើ កើហើ ល្ក ហ្ក ក្ល ហ្ល ក្ក ល្ល ហហ កក លល ហ្កលើ ើលកហ។",
            12,
        ),
        Lesson(
            "kh-03",
            "kh",
            "1 · Home Row",
            "មេរៀនទី ៣៖ ផ្សំជួរកណ្ដាលទាំងសងខាង (អត់ Shift)",
            "ផ្សំដៃឆ្វេង និងដៃស្ដាំលើជួរកណ្ដាលឱ្យរលូន។",
            "កា សា ដា ថា ងា ហា លា កើ លើ សើ ដើ ថើ កាល សាល ដាល ថាល ហាល ក្ដ ស្ក ថ្ល ហ្ក កាស ដាស ថាស លាស ហាស ងាស ស្លា ក្លា ដ្លា ហាដ កាសល។",
            13,
        ),
        Lesson(
            "kh-04",
            "kh",
            "1 · Home Row",
            "មេរៀនទី ៤៖ ដៃឆ្វេងជួរកណ្ដាល + Shift",
            "គ្រាប់ចុច៖ ាំ ៃ ឌ ធ អ — ចុច Shift ដោយដៃម្ខាងទៀត។",
            "ាំៃឌធ ធឌៃាំ អធឌៃាំ កាំ សាំ ដាំ ថាំ ហាំ ងាំ អាំ ធាំ ឌាំ កៃ សៃ ដៃ ថៃ ហៃ លៃ អា ធា ឌា ដៃស អាហា ធាំកាំ ឌាំស្ល អាសា ថៃហា។",
            14,
        ),
        Lesson(
            "kh-05",
            "kh",
            "1 · Home Row",
            "មេរៀនទី ៥៖ ដៃស្ដាំជួរកណ្ដាល + Shift",
            "គ្រាប់ចុច៖ ះ ញ គ ឡ (និង ៖ ដោយ AltGr + ;)។",
            "ះញគឡ ឡគញះ ញគឡ៖ កះ សះ ដះ ថះ ហះ គះ ធះ អះ ញះ ឡា គា គឡ ញា កឡ គាហ ឡាស ដាស់ កាស់ ថាស់ ហាស់ ងាស់ សះកះ ញះគះ។",
            14,
        ),
        Lesson(
            "kh-06",
            "kh",
            "2 · Top Row",
            "មេរៀនទី ៦៖ ដៃឆ្វេងជួរលើ (Q W E R T)",
            "គ្រាប់ចុច៖ ឆ ឹ េ រ ត — លើកម្រាមដៃឡើងជួរលើ រួចត្រឡប់មកជួរកណ្ដាល។",
            "ឆឹេរត តរេឹឆ ឆេ រេ តេ សេ ដេ ថេ តា រា ឆា ដឹ សឹ ថឹ តឹ រឹ តរ ថេរ ឆាត កេរ ដេរ តេរ សេរ រេរ ឆេរ ថេរ តាដ រាស។",
            15,
        ),
        Lesson(
            "kh-07",
            "kh",
            "2 · Top Row",
            "មេរៀនទី ៧៖ ដៃស្ដាំជួរលើ (Y U I O P)",
            "គ្រាប់ចុច៖ យ ុ ិ ោ ផ — វាយស្រៈក្រោយព្យញ្ជនៈតាមលំដាប់យូនីកូដ។",
            "យុិោផ ផោិុយ យុ ផុ កុ សុ ដុ យិ ផិ កិ សិ យោ ផោ កោ សោ ផលិត កុសល យល់ ផល កោស ដោស ថោស ហោស លោស កុដិ យស។",
            15,
        ),
        Lesson(
            "kh-08",
            "kh",
            "2 · Top Row",
            "មេរៀនទី ៨៖ ផ្សំជួរលើ និងជួរកណ្ដាល",
            "ផ្សំពាក្យដោយប្រើជួរលើ និងជួរកណ្ដាលរួមគ្នា។",
            "សរសេរ ករ តរា ដេរ យល់ ផ្លែ រលក ហូរ ដោះស្រាយ ឆាឆៅ លាត ផលិតផល ករិយា តុលាការ ថតរូប យោធា រដ្ឋាភិបាល សេរីភាព ឆ្លើយតប។",
            16,
        ),
        Lesson(
            "kh-09",
            "kh",
            "2 · Top Row",
            "មេរៀនទី ៩៖ ដៃឆ្វេងជួរលើ + Shift",
            "គ្រាប់ចុច៖ ឈ ឺ ែ ឬ ទ — ចុច Shift ដោយដៃស្ដាំ។",
            "ឈឺែឬទ ទឬែឺឈ ឈែ ទែ កែ សែ ដែ ថែ គែ ទា ឈា ដឺ កឺ ឈឺ ឬទេ តែ ដែក ទឹក ឈើ កែវ ទែន សែន ឈឺចាប់ ទទួល ទាហាន ឬមួយ។",
            16,
        ),
        Lesson(
            "kh-10",
            "kh",
            "2 · Top Row",
            "មេរៀនទី ១០៖ ដៃស្ដាំជួរលើ + Shift",
            "គ្រាប់ចុច៖ ួ ូ ី ៅ ភ — ចុច Shift ដោយដៃឆ្វេង។",
            "ួូីៅភ ភៅីូួ កូ សូ ដូ កី សី ដី កៅ សៅ ដៅ ភា ភូ ភី ទូ ទា ទី ឈូ ឈី ភូមិ កីឡា ភាសា ទូក ឈូក កៅអី សៅហ្មង ភារកិច្ច។",
            16,
        ),
        Lesson(
            "kh-11",
            "kh",
            "3 · Bottom Row",
            "មេរៀនទី ១១៖ ដៃឆ្វេងជួរក្រោម (Z X C V B)",
            "គ្រាប់ចុច៖ ឋ ខ ច វ ប — រក្សាកដៃឱ្យស្រាលពេលចុចជួរក្រោម។",
            "ឋខចវប បវចខឋ ខា ចា វា បា ឋា ខេ ចេ វេ បេ ចប បាត ខាត វាល ចោល បាយ ចិត្ត ខុស វែង បង ឋានៈ ខោអាវ ចបកាប់។",
            16,
        ),
        Lesson(
            "kh-12",
            "kh",
            "3 · Bottom Row",
            "មេរៀនទី ១២៖ ដៃស្ដាំជួរក្រោម (N M , .)",
            "គ្រាប់ចុច៖ ន ម ។ (និង , ដោយ AltGr + ,)។",
            "នម,។ ។,មន នា មា នេ មេ បាន មាន ចាន មក បង នាំ មិត្ត ខាន ណាស់ នារី មនុស្ស មានសំណាង មេឃ នំ។",
            17,
        ),
        Lesson(
            "kh-13",
            "kh",
            "3 · Bottom Row",
            "មេរៀនទី ១៣៖ ផ្សំជួរក្រោម + Shift",
            "គ្រាប់ចុច៖ ឍ ឃ ជ ័ ព ណ ំ។",
            "ឍឃជ័ព ណំ ឃា ជា ពា ណា ជ័យ ពណ៌ នំ ធំ គំ ជំ ឃុំ ពុំ ណាំ ចំណាំ ជំនាញ ឃ្លាំង ព្យាយាម ណែនាំ ជ័យជម្នះ ធម្មជាតិ។",
            17,
        ),
        Lesson(
            "kh-14",
            "kh",
            "4 · Subscripts & Numbers",
            "មេរៀនទី ១៤៖ ការវាយជើងអក្សរ (J) ២ តួ",
            "ចុច J (្) រវាងព្យញ្ជនៈដើម្បីដាក់ជើងអក្សរ ២ តួ។",
            "ខ្មែរ ស្រុក គ្រូ ស្អាត ខ្លា ផ្កា ភ្លៀង ឆ្លាត ថ្លៃ ស្គរ ក្ដារ ម្ហូប ប្រជាជន ក្មេង ស្នេហា ផ្ទះ ស្វា ថ្នាំ។",
            18,
        ),
        Lesson(
            "kh-15",
            "kh",
            "4 · Subscripts & Numbers",
            "មេរៀនទី ១៥៖ ការវាយជើងអក្សរ ៣ តួ និងព្យញ្ជនៈផ្ញើជើង",
            "ហាត់វាយពាក្យមានជើងអក្សរ ៣ តួ ដោយផ្ដោតលើភាពត្រឹមត្រូវ។",
            "ស្ត្រី កន្ទ្រាញ សង្គ្រាម អង្គរ ប្រាសាទ កសិកម្ម សុវត្ថិភាព ប្រពៃណី វប្បធម៌ សម្បត្តិ សាស្ត្រាចារ្យ ឧស្សាហកម្ម។",
            18,
        ),
        Lesson(
            "kh-16",
            "kh",
            "4 · Subscripts & Numbers",
            "មេរៀនទី ១៦៖ វណ្ណយុត្តិ និងសញ្ញាពិសេស",
            "គ្រាប់ចុច៖ ់ ('), ៉ (Shift+'), ៊ (/), ័ (7/Shift), ៍ (6/Shift), ៌ (Shift+-)។",
            "ប៉ា ម៉ាក់ កាត់ បត់ កុម្ភៈ ប្រសើរ ពណ៌ សម្បត្តិ ប៉ុន្តែ ហ៊ាន ញ៉ាំ ផ្ទះ ប៉ូលិស ម៉ូតូ ហ៊ុន ប៉ុន្នាន សប្បាយ។",
            18,
        ),
        Lesson(
            "kh-17",
            "kh",
            "4 · Subscripts & Numbers",
            "មេរៀនទី ១៧៖ លេខខ្មែរ និងសញ្ញាក្បៀស (1–0)",
            "គ្រាប់ចុច៖ ១ ២ ៣ ៤ ៥ ៦ ៧ ៨ ៩ ០ និងសញ្ញា %, ៛។",
            "១២៣៤៥ ៦៧៨៩០ ២០២៦ ១៥០០ ៥០% ១២,០០០៛ ថ្ងៃទី ២៥ ខែ ១២ ឆ្នាំ ២០២៦ លេខទូរស័ព្ទ ០១២ ៣៤៥ ៦៧៨។",
            18,
        ),
        Lesson(
            "kh-18",
            "kh",
            "5 · Speed & Tests",
            "មេរៀនទី ១៨៖ ប្រយោគខ្លីៗប្រចាំថ្ងៃ",
            "វាយប្រយោគខ្លីៗប្រចាំថ្ងៃឱ្យបានត្រឹមត្រូវ ៩៥% ឡើងទៅ។",
            "ខ្ញុំស្រឡាញ់ប្រទេសកម្ពុជា និងអក្សរសាស្ត្រខ្មែរ។ ថ្ងៃនេះខ្ញុំមករៀនវាយអក្សរខ្មែរឱ្យបានលឿន និងត្រឹមត្រូវ។ ការហាត់រៀនរាល់ថ្ងៃធ្វើឱ្យយើងចាំទីតាំងម្រាមដៃបានល្អ។",
            18,
        ),
        Lesson(
            "kh-19",
            "kh",
            "5 · Speed & Tests",
            "មេរៀនទី ១៩៖ ការវាយអត្ថបទខ្លី",
            "ហាត់វាយអត្ថបទខ្លីដោយរក្សាចង្វាក់ស្មើៗគ្នា មិនមើលក្តារចុច។",
            "ការរៀនវាយអក្សរខ្មែរតាមប្រព័ន្ធយូនីកូដ គឺជាជំនាញដ៏សំខាន់សម្រាប់ការងារការិយាល័យ និងការសិក្សា។ នៅពេលដែលយើងចេះប្រើម្រាមដៃទាំងដប់ដោយមិនបាច់មើលក្តារចុច យើងនឹងអាចបំពេញការងារបានរហ័សទាន់ចិត្ត និងកាត់បន្ថយកំហុសឆ្គង។",
            20,
        ),
        Lesson(
            "kh-20",
            "kh",
            "5 · Speed & Tests",
            "មេរៀនទី ២០៖ តេស្តវាស់ស្ទង់ល្បឿន (~១០០ ពាក្យ)",
            "កំណត់ ៥ នាទី (ជ្រើស 5-Min Test) · គោលដៅ ១៥–២៥ WPM · ភាពត្រឹមត្រូវ ≥ ៩០%។",
            "នៅក្នុងសតវត្សរ៍ទី ២១ នេះ ជំនាញប្រើប្រាស់កុំព្យូទ័រ និងការវាយអក្សរខ្មែរតាមប្រព័ន្ធយូនីកូដ គឺជាតម្រូវការចាំបាច់បំផុតសម្រាប់សិស្សានុសិស្ស និងបុគ្គលិកគ្រប់ស្ថាប័ន។ ការហ្វឹកហាត់វាយអត្ថបទដោយប្រើម្រាមដៃទាំងដប់ ឱ្យត្រូវតាមទីតាំងក្តារចុច មិនត្រឹមតែជួយសន្សំសំចៃពេលវេលាប៉ុណ្ណោះទេ ប៉ុន្តែថែមទាំងជួយបង្កើនប្រសិទ្ធភាព និងកាត់បន្ថយកំហុសឆ្គងក្នុងការបំពេញការងារប្រចាំថ្ងៃផងដែរ។ ដើម្បីទទួលបានជោគជ័យ សិស្សត្រូវមានភាពអត់ធ្មត់ ហាត់រៀនជារៀងរាល់ថ្ងៃយ៉ាងតិច ១៥ នាទី ដោយផ្ដោតលើភាពត្រឹមត្រូវជាមុនសិន សឹមបង្កើនល្បឿនតាមក្រោយ។ លើសពីនេះ ការចេះវាយអក្សរខ្មែរបានស្ទាត់ជំនាញ ក៏ជាការចូលរួមចំណែកថែរក្សា និងលើកស្ទួយអក្សរសាស្ត្រជាតិយើងឱ្យកាន់តែរីកចម្រើននៅលើប្រព័ន្ធឌីជីថល និងបច្ចេកវិទ្យាទំនើបនាពេលបច្ចុប្បន្ន។",
            20,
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
