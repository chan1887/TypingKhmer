"""Shared physical-keyboard modifier and fallback helpers for Qt key events."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent

from src.nida_layout import LayerName, get_layer_name

_VK_RMENU = 0xA5
_PRIMARY_LANG_KHMER = 0x53
_PRIMARY_LANG_ENGLISH = 0x09


def get_active_keyboard_langid() -> int | None:
    """Return the active Windows LANGID for the current thread, or None off Windows."""
    if sys.platform != "win32":
        return None
    try:
        user32 = ctypes.windll.user32
        user32.GetKeyboardLayout.restype = ctypes.c_void_p
        hkl = user32.GetKeyboardLayout(0)
        if not hkl:
            return None
        return int(hkl) & 0xFFFF
    except Exception:
        return None


def get_active_keyboard_language() -> str | None:
    """Return 'kh' for Khmer, 'en' for English, 'other' otherwise, or None off Windows."""
    langid = get_active_keyboard_langid()
    if langid is None:
        return None
    primary = langid & 0x03FF
    if primary == _PRIMARY_LANG_KHMER:
        return "kh"
    if primary == _PRIMARY_LANG_ENGLISH:
        return "en"
    return "other"


def describe_os_keyboard(lang_code: str | None = None) -> str:
    """Short human-readable label for the active OS keyboard layout."""
    code = get_active_keyboard_language() if lang_code is None else lang_code
    if code == "kh":
        return "Khmer (KH)"
    if code == "en":
        return "English (EN)"
    if code == "other":
        langid = get_active_keyboard_langid()
        return f"Other (0x{langid:04X})" if langid is not None else "Other"
    return "Unknown"


def is_windows_right_alt_down() -> bool:
    """Return True if the physical Right Alt (AltGr) key is held on Windows."""
    if sys.platform != "win32":
        return False
    try:
        state = ctypes.windll.user32.GetKeyState(_VK_RMENU)
        return bool(state & 0x8000)
    except Exception:
        return False


def layer_from_event(
    event: QKeyEvent,
    *,
    latched_layer: LayerName | None = None,
) -> LayerName:
    """Resolve active NiDA shift layer from event modifiers and optional latch."""
    mods = event.modifiers()
    shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
    ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
    alt = bool(mods & Qt.KeyboardModifier.AltModifier)
    group_switch = bool(mods & Qt.KeyboardModifier.GroupSwitchModifier)
    meta = bool(mods & Qt.KeyboardModifier.MetaModifier)

    right_alt = is_windows_right_alt_down() and not meta
    altgr = group_switch or (ctrl and alt and not meta) or right_alt

    physical_layer = get_layer_name(shift=shift, altgr=altgr)
    if physical_layer != "normal":
        return physical_layer
    return latched_layer or "normal"


def is_shortcut_chord(event: QKeyEvent) -> bool:
    """Return True for non-AltGr Ctrl/Meta/Left-Alt shortcuts that pass through."""
    mods = event.modifiers()
    ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
    alt = bool(mods & Qt.KeyboardModifier.AltModifier)
    meta = bool(mods & Qt.KeyboardModifier.MetaModifier)
    group_switch = bool(mods & Qt.KeyboardModifier.GroupSwitchModifier)

    if meta:
        return True
    if ctrl and not alt and not group_switch:
        return True
    if alt and not ctrl and not group_switch and not is_windows_right_alt_down():
        return True
    return False


def event_fallback_char(event: QKeyEvent) -> str:
    """Extract an ASCII fallback character from QKeyEvent.key()."""
    key = event.key()
    if 0x20 <= key <= 0x7E:
        return chr(key)
    return ""
