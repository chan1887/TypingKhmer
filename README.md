# TypingKhmer

Beginner-to-fast offline desktop typing tutor for **Khmer (NiDA)** and **English (QWERTY)**, built with Python and **PySide6-Essentials** (Qt 6 + HarfBuzz complex script shaping), using **`Khmer OS Battambang`** and multi-student profiles for shared classroom PCs.

## Features

### Student Profiles (Shared PC)
- **Playful classroom welcome screen**: bilingual Khmer/English greeting, warm pastel student cards with **progress rings**, **star badges**, and **random cartoon avatars**. Enter your **name only** and click **`Start Typing →`** (new names are saved automatically; existing names resume progress).
- **Isolated progress** per student (`data/users.json` and `data/students/<id>.json`) — each student keeps their own completed lessons, stars, best WPM/accuracy, and weak keys.
- **Auto-resume** on login: opens directly to the student's first unfinished lesson, with a live `Done: X/12` pill and `My Progress` checklist (plus **Export CSV** for teachers).
- **Manage students**: search by name, rename, view progress, delete (with confirmation), and `Switch User` inside the header bar.

### Typing Tutor (KH & EN)
- **Khmer (NiDA) — 12 lessons**: Home row left/right, top & bottom rows, core vowels, Shift consonants, Khmer digits (`១–០`), Coeng subscripts (`ជើង`), single-key compound vowels (`ាំ`, `េះ`, `ោះ`, `ុំ`, `ុះ`, `ៀ`, `ឿ`), everyday words, sentences, and speed passage. Requires **`Shift + Space`** for visible spaces (plain `Space` = `ZWSP` `U+200B`), matching Windows Khmer (NiDA).
- **English (QWERTY) — 10 lessons**: Home row anchor (`f j d k`), full home/top/bottom rows, Shift & punctuation, numbers/symbols, high-frequency words, balanced sentences, pangram flow, and fast sprint.
- **Single-line sliding prompt** with whole-word Khmer highlighting (preserves HarfBuzz shaping), green next-key (and opposite-hand `Shift` / `AltGr`) highlighting on a realistic ANSI 104-key main-block keyboard, toggleable finger-zone colors, home-row anchor bars (`F` / `J`), `1-Min` / `2-Min` sprints, and `Weak Keys` drills.

## Setup & Run

```powershell
# First-time setup (if .venv does not exist yet)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Launch the app
.\.venv\Scripts\python.exe main.py
```

## Offline-Only Operation

TypingKhmer makes **zero network requests** at runtime:
- All lessons, NiDA key mappings, and cartoon avatars are built into `src/`.
- All student profiles and progress are stored locally under `data/` (`data/users.json` and `data/students/<id>.json`).
- **Installing on offline classroom PCs:**
  1. On a PC with internet, download wheels once: `python -m pip download -r requirements.txt -d wheels`
  2. Copy the project folder + `wheels/` to the offline PC and install: `.\.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt`
  3. Make sure **`Khmer OS Battambang`** (`KhmerOSbattambang.ttf`) is installed in Windows Fonts on each offline PC.

## Shortcuts
- `Esc` — Restart current lesson
- `Right Alt` or `Ctrl+Alt` — `AltGr` layer

## Run Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
