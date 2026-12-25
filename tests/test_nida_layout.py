"""Unit tests for the pure-Python Khmer (NiDA) keyboard layout."""

from __future__ import annotations

import unittest

from src.nida_layout import (
    ALL_KEYS,
    BY_KEY_ID,
    BY_SCAN_CODE,
    COENG,
    NBSP,
    NIDA_ROWS,
    SPACE,
    ZWJ,
    ZWNJ,
    ZWSP,
    describe_key,
    format_key_label,
    get_layer_name,
    map_key,
    resolve_key_id,
)


def _type_sequence(keys: list[tuple[str, str]], *, zwsp_on_space: bool = True) -> str:
    parts: list[str] = []
    for key_id, layer in keys:
        out = map_key(key_id, layer, zwsp_on_space=zwsp_on_space)  # type: ignore[arg-type]
        if out is not None:
            parts.append(out)
    return "".join(parts)


class TestNidaLayoutStructure(unittest.TestCase):
    def test_unique_ids_and_scan_codes(self) -> None:
        ids = [k.key_id for k in ALL_KEYS]
        codes = [k.scan_code for k in ALL_KEYS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(NIDA_ROWS), 4)
        self.assertEqual(len(ALL_KEYS), 48)

    def test_all_rows_match_ansi_counts(self) -> None:
        self.assertEqual([len(row) for row in NIDA_ROWS], [13, 13, 11, 10])


class TestNidaWords(unittest.TestCase):
    def test_khmer_word(self) -> None:
        # ខ្មែរ = ខ + ្ + ម + ែ + រ
        text = _type_sequence([
            ("x", "normal"),
            ("j", "normal"),
            ("m", "normal"),
            ("e", "shift"),
            ("r", "normal"),
        ])
        self.assertEqual(text, "ខ្មែរ")

    def test_kampuchea(self) -> None:
        # កម្ពុជា = ក + ម + ្ + ព + ុ + ជ + ា
        text = _type_sequence([
            ("k", "normal"),
            ("m", "normal"),
            ("j", "normal"),
            ("b", "shift"),
            ("u", "normal"),
            ("c", "shift"),
            ("a", "normal"),
        ])
        self.assertEqual(text, "កម្ពុជា")

    def test_phnom_penh(self) -> None:
        # ភ្នំពេញ = ភ + ្ + ន + ំ + ព + េ + ញ
        text = _type_sequence([
            ("p", "shift"),
            ("j", "normal"),
            ("n", "normal"),
            ("m", "shift"),
            ("b", "shift"),
            ("e", "normal"),
            ("j", "shift"),
        ])
        self.assertEqual(text, "ភ្នំពេញ")

    def test_soursdey(self) -> None:
        # សួស្តី = ស + ួ + ស + ្ + ត + ី
        text = _type_sequence([
            ("s", "normal"),
            ("y", "shift"),
            ("s", "normal"),
            ("j", "normal"),
            ("t", "normal"),
            ("i", "shift"),
        ])
        self.assertEqual(text, "សួស្តី")

    def test_multi_codepoint_keys(self) -> None:
        self.assertEqual(map_key("a", "shift"), "\u17b6\u17c6")  # ាំ
        self.assertEqual(map_key("v", "shift"), "\u17c1\u17c7")  # េះ
        self.assertEqual(map_key("semicolon", "shift"), "\u17c4\u17c7")  # ោះ
        self.assertEqual(map_key("comma", "normal"), "\u17bb\u17c6")  # ុំ
        self.assertEqual(map_key("comma", "shift"), "\u17bb\u17c7")  # ុះ

    def test_khmer_digits(self) -> None:
        digits = "".join(map_key(str(d), "normal") or "" for d in range(1, 10))
        digits += map_key("0", "normal") or ""
        self.assertEqual(digits, "១២៣៤៥៦៧៨៩០")


class TestLayersAndSpecialKeys(unittest.TestCase):
    def test_layer_resolution(self) -> None:
        self.assertEqual(get_layer_name(shift=False, altgr=False), "normal")
        self.assertEqual(get_layer_name(shift=True, altgr=False), "shift")
        self.assertEqual(get_layer_name(shift=False, altgr=True), "altgr")
        self.assertEqual(get_layer_name(shift=True, altgr=True), "altgr")

    def test_space_behavior_toggle(self) -> None:
        self.assertEqual(map_key("space", "normal", zwsp_on_space=True), ZWSP)
        self.assertEqual(map_key("space", "shift", zwsp_on_space=True), SPACE)
        self.assertEqual(map_key("space", "altgr", zwsp_on_space=True), NBSP)

        self.assertEqual(map_key("space", "normal", zwsp_on_space=False), SPACE)
        self.assertEqual(map_key("space", "shift", zwsp_on_space=False), ZWSP)
        self.assertEqual(map_key("space", "altgr", zwsp_on_space=False), NBSP)

    def test_altgr_and_joiners(self) -> None:
        self.assertEqual(map_key("grave", "altgr"), ZWJ)
        self.assertEqual(map_key("1", "altgr"), ZWNJ)
        self.assertEqual(map_key("5", "altgr"), "€")
        self.assertEqual(map_key("o", "altgr"), "\u17b1")  # ឱ
        self.assertEqual(map_key("semicolon", "altgr"), "\u17d6")  # ៖
        self.assertEqual(map_key("k", "altgr"), None)

    def test_unknown_key_returns_none(self) -> None:
        self.assertIsNone(map_key("nonexistent", "normal"))
        self.assertIsNone(resolve_key_id(scan_code=9999, virtual_key=0xFF, key_char=""))

    def test_resolve_by_scan_code_vk_and_char(self) -> None:
        self.assertEqual(resolve_key_id(scan_code=0x25), "k")
        self.assertEqual(resolve_key_id(scan_code=0x27), "semicolon")
        self.assertEqual(resolve_key_id(scan_code=0x39), "space")
        self.assertEqual(resolve_key_id(scan_code=0, virtual_key=0xBA), "semicolon")
        self.assertEqual(resolve_key_id(scan_code=0, virtual_key=0x41), "a")
        self.assertEqual(resolve_key_id(scan_code=0, virtual_key=0, key_char=":"), "semicolon")
        self.assertEqual(resolve_key_id(scan_code=0, virtual_key=0, key_char="!"), "1")
        self.assertEqual(resolve_key_id(scan_code=0, virtual_key=0, key_char="K"), "k")

    def test_scan_code_lookup_matches_by_key_id(self) -> None:
        for scan_code, mapping in BY_SCAN_CODE.items():
            self.assertIs(BY_KEY_ID[mapping.key_id], mapping)
            self.assertGreater(scan_code, 0)


class TestDisplayHelpers(unittest.TestCase):
    def test_format_labels(self) -> None:
        self.assertEqual(format_key_label(ZWSP), "ZWSP")
        self.assertEqual(format_key_label(ZWNJ), "ZWNJ")
        self.assertEqual(format_key_label(ZWJ), "ZWJ")
        self.assertEqual(format_key_label(NBSP), "NBSP")
        self.assertEqual(format_key_label(SPACE), "Space")
        self.assertEqual(format_key_label(COENG), "\u25cc\u17d2")
        self.assertEqual(format_key_label("\u17b6"), "\u25cc\u17b6")
        self.assertEqual(format_key_label("\u1780"), "\u1780")
        self.assertEqual(format_key_label(None), "")

    def test_describe_key(self) -> None:
        self.assertIn("U+200B", describe_key(ZWSP))
        self.assertIn("U+17D2", describe_key(COENG))
        self.assertIn("U+17B6 U+17C6", describe_key("\u17b6\u17c6"))
        self.assertEqual(describe_key(None), "")


if __name__ == "__main__":
    unittest.main()
