"""Pure-Python Khmer (NiDA / Windows KBDKNI.DLL) keyboard layout mapping.

Mapping source: official Windows Khmer (NIDA) layout (`KBDKNI.DLL`,
KLID `00010453`) as mirrored by SIL Global's `basic_kbdkni.kmn`.
This module intentionally has zero Qt dependency so it is fast and
straightforward to unit-test.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

LayerName = Literal["normal", "shift", "altgr"]

ZWSP = "\u200b"
ZWNJ = "\u200c"
ZWJ = "\u200d"
NBSP = "\u00a0"
SPACE = " "
COENG = "\u17d2"
DOTTED_CIRCLE = "\u25cc"


@dataclass(frozen=True)
class KeyMapping:
    """Character output for a physical ANSI key across NiDA shift layers."""

    key_id: str
    qwerty_label: str
    scan_code: int
    normal: str | None = None
    shift: str | None = None
    altgr: str | None = None

    def output_for(self, layer: LayerName) -> str | None:
        return getattr(self, layer)


# Rows follow a standard US 101/104-key ANSI keyboard.
# Scan codes are Windows Set 1 make codes (reported by Qt nativeScanCode()).
NIDA_ROWS: tuple[tuple[KeyMapping, ...], ...] = (
    # Number row
    (
        KeyMapping("grave", "`", 0x29, "\u00ab", "\u00bb", ZWJ),
        KeyMapping("1", "1", 0x02, "\u17e1", "\u0021", ZWNJ),
        KeyMapping("2", "2", 0x03, "\u17e2", "\u17d7", "\u0040"),
        KeyMapping("3", "3", 0x04, "\u17e3", "\u0022", "\u17d1"),
        KeyMapping("4", "4", 0x05, "\u17e4", "\u17db", "\u0024"),
        KeyMapping("5", "5", 0x06, "\u17e5", "\u0025", "\u20ac"),
        KeyMapping("6", "6", 0x07, "\u17e6", "\u17cd", "\u17d9"),
        KeyMapping("7", "7", 0x08, "\u17e7", "\u17d0", "\u17da"),
        KeyMapping("8", "8", 0x09, "\u17e8", "\u17cf", "\u002a"),
        KeyMapping("9", "9", 0x0A, "\u17e9", "\u0028", "\u007b"),
        KeyMapping("0", "0", 0x0B, "\u17e0", "\u0029", "\u007d"),
        KeyMapping("minus", "-", 0x0C, "\u17a5", "\u17cc", "\u00d7"),
        KeyMapping("equal", "=", 0x0D, "\u17b2", "\u003d", "\u17ce"),
    ),
    # Top letter row
    (
        KeyMapping("q", "Q", 0x10, "\u1786", "\u1788", None),
        KeyMapping("w", "W", 0x11, "\u17b9", "\u17ba", None),
        KeyMapping("e", "E", 0x12, "\u17c1", "\u17c2", "\u17af"),
        KeyMapping("r", "R", 0x13, "\u179a", "\u17ac", "\u17ab"),
        KeyMapping("t", "T", 0x14, "\u178f", "\u1791", None),
        KeyMapping("y", "Y", 0x15, "\u1799", "\u17bd", None),
        KeyMapping("u", "U", 0x16, "\u17bb", "\u17bc", None),
        KeyMapping("i", "I", 0x17, "\u17b7", "\u17b8", "\u17a6"),
        KeyMapping("o", "O", 0x18, "\u17c4", "\u17c5", "\u17b1"),
        KeyMapping("p", "P", 0x19, "\u1795", "\u1797", "\u17b0"),
        KeyMapping("lbracket", "[", 0x1A, "\u17c0", "\u17bf", "\u17a9"),
        KeyMapping("rbracket", "]", 0x1B, "\u17aa", "\u17a7", "\u17b3"),
        KeyMapping("backslash", "\\", 0x2B, "\u17ae", "\u17ad", "\u005c"),
    ),
    # Home row
    (
        KeyMapping("a", "A", 0x1E, "\u17b6", "\u17b6\u17c6", None),
        KeyMapping("s", "S", 0x1F, "\u179f", "\u17c3", None),
        KeyMapping("d", "D", 0x20, "\u178a", "\u178c", None),
        KeyMapping("f", "F", 0x21, "\u1790", "\u1792", None),
        KeyMapping("g", "G", 0x22, "\u1784", "\u17a2", None),
        KeyMapping("h", "H", 0x23, "\u17a0", "\u17c7", None),
        KeyMapping("j", "J", 0x24, COENG, "\u1789", None),
        KeyMapping("k", "K", 0x25, "\u1780", "\u1782", None),
        KeyMapping("l", "L", 0x26, "\u179b", "\u17a1", None),
        KeyMapping("semicolon", ";", 0x27, "\u17be", "\u17c4\u17c7", "\u17d6"),
        KeyMapping("apostrophe", "'", 0x28, "\u17cb", "\u17c9", "\u17c8"),
    ),
    # Bottom letter row
    (
        KeyMapping("z", "Z", 0x2C, "\u178b", "\u178d", None),
        KeyMapping("x", "X", 0x2D, "\u1781", "\u1783", None),
        KeyMapping("c", "C", 0x2E, "\u1785", "\u1787", None),
        KeyMapping("v", "V", 0x2F, "\u179c", "\u17c1\u17c7", None),
        KeyMapping("b", "B", 0x30, "\u1794", "\u1796", None),
        KeyMapping("n", "N", 0x31, "\u1793", "\u178e", None),
        KeyMapping("m", "M", 0x32, "\u1798", "\u17c6", None),
        KeyMapping("comma", ",", 0x33, "\u17bb\u17c6", "\u17bb\u17c7", "\u002c"),
        KeyMapping("period", ".", 0x34, "\u17d4", "\u17d5", "\u002e"),
        KeyMapping("slash", "/", 0x35, "\u17ca", "\u003f", "\u002f"),
    ),
)

SPACE_KEY = KeyMapping("space", "Space", 0x39, ZWSP, SPACE, NBSP)

ALL_KEYS: tuple[KeyMapping, ...] = tuple(
    key for row in NIDA_ROWS for key in row
) + (SPACE_KEY,)

BY_SCAN_CODE: dict[int, KeyMapping] = {k.scan_code: k for k in ALL_KEYS}
BY_KEY_ID: dict[str, KeyMapping] = {k.key_id: k for k in ALL_KEYS}

# Maps Windows VK codes (reported by Qt nativeVirtualKey()) to physical key_id.
# Used as fallback when scan codes differ on virtual/remote keyboards.
BY_WINDOWS_VK: dict[int, str] = {
    0xC0: "grave",
    **{ord(d): d for d in "0123456789"},
    0xBD: "minus",
    0xBB: "equal",
    **{ord(ch.upper()): ch for ch in "qwertyuiopasdfghjklzxcvbnm"},
    0xDB: "lbracket",
    0xDD: "rbracket",
    0xDC: "backslash",
    0xBA: "semicolon",
    0xDE: "apostrophe",
    0xBC: "comma",
    0xBE: "period",
    0xBF: "slash",
    0x20: "space",
}

# Maps ASCII / shifted US key symbols (from Qt key fallback) to physical key_id.
BY_CHAR_KEY: dict[str, str] = {
    "`": "grave", "~": "grave",
    "1": "1", "!": "1",
    "2": "2", "@": "2",
    "3": "3", "#": "3",
    "4": "4", "$": "4",
    "5": "5", "%": "5",
    "6": "6", "^": "6",
    "7": "7", "&": "7",
    "8": "8", "*": "8",
    "9": "9", "(": "9",
    "0": "0", ")": "0",
    "-": "minus", "_": "minus",
    "=": "equal", "+": "equal",
    "[": "lbracket", "{": "lbracket",
    "]": "rbracket", "}": "rbracket",
    "\\": "backslash", "|": "backslash",
    ";": "semicolon", ":": "semicolon",
    "'": "apostrophe", '"': "apostrophe",
    ",": "comma", "<": "comma",
    ".": "period", ">": "period",
    "/": "slash", "?": "slash",
    " ": "space",
    **{ch: ch for ch in "abcdefghijklmnopqrstuvwxyz"},
    **{ch.upper(): ch for ch in "abcdefghijklmnopqrstuvwxyz"},
}

# Dependent vowels and combining signs look clearer on keycaps with a dotted circle.
_SPECIAL_LABELS: dict[str, str] = {
    ZWSP: "ZWSP",
    ZWNJ: "ZWNJ",
    ZWJ: "ZWJ",
    NBSP: "NBSP",
    SPACE: "Space",
    COENG: "\u25cc\u17d2",
}

# Khmer dependent vowels (U+17B6..U+17C5) and combining signs (U+17C6..U+17D3).
def _needs_dotted_circle(text: str) -> bool:
    if not text:
        return False
    first = ord(text[0])
    return (0x17B6 <= first <= 0x17D3) or first == 0x17DD


def resolve_key_id(
    scan_code: int = 0,
    virtual_key: int = 0,
    key_char: str = "",
) -> str | None:
    """Resolve a physical ANSI key_id independent of OS input language."""
    if scan_code in BY_SCAN_CODE:
        return BY_SCAN_CODE[scan_code].key_id
    if virtual_key in BY_WINDOWS_VK:
        return BY_WINDOWS_VK[virtual_key]
    if key_char in BY_CHAR_KEY:
        return BY_CHAR_KEY[key_char]
    return None


def map_key(
    key_id: str,
    layer: LayerName = "normal",
    zwsp_on_space: bool = True,
) -> str | None:
    """Return the Unicode string to insert for `key_id` on `layer`.

    When `zwsp_on_space` is False, Space and Shift+Space swap so plain Space
    inserts a normal visible space (`U+0020`) and Shift+Space inserts ZWSP.
    """
    mapping = BY_KEY_ID.get(key_id)
    if mapping is None:
        return None
    if key_id == "space" and not zwsp_on_space:
        if layer == "normal":
            return SPACE
        if layer == "shift":
            return ZWSP
    return mapping.output_for(layer)


def format_key_label(text: str | None, *, use_dotted_circle: bool = True) -> str:
    """Format a key output string for display on an on-screen keyboard cap."""
    if text is None:
        return ""
    if text in _SPECIAL_LABELS:
        return _SPECIAL_LABELS[text]
    if use_dotted_circle and _needs_dotted_circle(text):
        return f"{DOTTED_CIRCLE}{text}"
    return text


def get_layer_name(*, shift: bool, altgr: bool) -> LayerName:
    """Determine the NiDA layer from modifier state (AltGr takes precedence)."""
    if altgr:
        return "altgr"
    if shift:
        return "shift"
    return "normal"


def describe_key(text: str | None) -> str:
    """Return a short human-readable description including Unicode code points."""
    if not text:
        return ""
    names = {
        ZWSP: "Zero-Width Space",
        ZWNJ: "Zero-Width Non-Joiner",
        ZWJ: "Zero-Width Joiner",
        NBSP: "Non-Breaking Space",
        SPACE: "Space",
        COENG: "Khmer Sign Coeng (subscript)",
    }
    codes = " ".join(f"U+{ord(ch):04X}" for ch in text)
    if text in names:
        return f"{names[text]} ({codes})"
    return f"{text} ({codes})"
