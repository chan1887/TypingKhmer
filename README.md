<div align="center">

# TypingKhmer

**Offline Khmer (NiDA) & English (QWERTY) Typing Tutor for Classrooms**

*កម្មវិធីហាត់វាយអក្សរខ្មែរ (NiDA) និងអង់គ្លេស សម្រាប់សិស្សថ្មីរហូតដល់វាយបានលឿន*

Python 3.10+ · PySide6-Essentials (Qt 6 + HarfBuzz) · 100% Offline · Windows Desktop

</div>

---

TypingKhmer is a desktop typing tutor built for students learning **Khmer (NiDA)** and **English (QWERTY)** from scratch on shared school PCs. It requires **no internet connection**, **no database**, and **no external images** — every lesson, keyboard rule, and cartoon avatar runs locally on disk.

## Highlights

| Area | What you get |
| --- | --- |
| **True Khmer (NiDA)** | Full 48-key mapping based on Windows `KBDKNI.DLL` (`00010453` / SIL `basic_kbdkni.kmn`), resolved by hardware scan code so it works regardless of your OS input language. |
| **Built for beginners → fast** | 22 structured lessons (**12 Khmer + 10 English**), guided wait-on-error mode, single-line sliding prompt, and `1-Min` / `2-Min` sprint timers. |
| **Real ANSI keyboard guide** | Authentic 5-row staggered 104-key main block (`Tab`, `Caps`, `Enter`, `Backspace`, left/right `Shift`, `Ctrl`, `Win`, `Alt`, `AltGr`, `Space`), finger-zone colors, `F`/`J` anchor bars, and **opposite-hand `Shift`** highlighting. |
| **Shared-PC classrooms** | Warm welcome screen with **name-only entry** (new names auto-save; returning names resume where they left off), 10 random vector cartoon avatars, circular progress rings, and isolated per-student JSON history. |
| **100% offline** | Zero network requests, zero CDN assets, zero telemetry. Ready for air-gapped school computer labs. |

## Features

### Welcome Screen & Student Profiles
- Bilingual greeting (`សួស្តី! សូមស្វាគមន៍មកកាន់ TypingKhmer`) with a warm pastel classroom theme and custom 4-keycap logo.
- **Name-only entry**: type your name and press `Enter` or click **Start Typing →** — no passwords, emails, or class forms.
  - Returning name (case/space-insensitive match) → resumes that student's saved progress.
  - New name → creates a profile automatically and assigns a random cartoon avatar (`cat`, `bear`, `bunny`, `frog`, `panda`, `fox`, `owl`, `chick`, `koala`, `robot`), drawn purely with Qt `QPainter`.
- Scrollable student cards with **circular progress rings**, **`%` completion**, **golden `★` star badges**, **best WPM**, **`KH X/12 · EN Y/10`**, search filter, and one-click remove (with confirmation).
- **Auto-resume**: clicking a card or entering a returning name jumps directly to that student's first unfinished lesson.
- **Teacher tools** (**My Progress** / **Manage Students & Progress**): rename or delete students, inspect a full 22-lesson checklist (`Done` / `Not yet`, stars, best WPM, best accuracy, attempts), and **Export CSV** (`utf-8-sig` so Microsoft Excel displays Khmer cleanly).
- **Leaderboard (`Top 1` to `Top 10,000+`)**: virtualized `QTableView` ranking all students overall, by **Khmer**, or by **English**, with a Top 3 podium, `Top 10 / 50 / 100 / 1,000 / 10,000 / All` filter, `#rank` jump/search, `Jump to Me`, and CSV export.

### Guided Typing Tutor
- **Whole-word Khmer highlighting**: groups styling by space-separated words so Qt/HarfBuzz never splits subscripts (`ជើង`) or stacked vowels mid-cluster.
- **Single-line sliding prompt**: keeps the student's eyes on one horizontal line with no scrolling clutter.
- **Next-key & finger callout**: shows the exact key to press, modifier chord (e.g., `Shift + A` for `◌ាំ`, `Shift + Space` for visible Khmer space), and finger badge (`Left Pinky` → `Thumb` → `Right Pinky`).
- **Live stats & scoring**: WPM (5 chars/word), CPM, Accuracy %, Elapsed / Sprint Time, Errors, `1–3 ★` rating (`96%+` accuracy and meeting target WPM earns `★★★`), and best score per lesson.
- **Weak Keys drill**: automatically generates targeted practice drills from the keys each student misses most often.
- **Consistent typography**: uses **`Khmer OS Battambang`** exclusively across prompts, badges, cards, and keycaps, with an adjustable prompt font size (`14–42 pt`).

## Khmer (NiDA) Key Rules

TypingKhmer follows real Windows Khmer (NiDA) conventions so students build transferable muscle memory:

- **`Shift + Space`** inserts a **visible space** (`U+0020`) — plain **`Space`** inserts `ZWSP` (`U+200B`), just like Windows `KBDKNI.DLL`.
- **`J`** inserts Coeng (`្`, `U+17D2`) for stacking subscripts (e.g., `X` + `J` + `M` + `Shift+E` + `R` → `ខ្មែរ`).
- **Compound vowel keys** match as **one step** in lessons:
  - `Shift + A` → `ាំ` · `Shift + V` → `េះ` · `Shift + ;` → `ោះ` · `,` → `ុំ` · `Shift + ,` → `ុះ`
- **`Right Alt`** or **`Ctrl + Alt`** activates the **`AltGr`** layer for rare Khmer vowels and symbols.
- **Opposite-hand `Shift`**: left-hand keys light up **Right `Shift`**, right-hand keys light up **Left `Shift`**, and `Shift + Space` lights up both.

## Curriculum (22 Lessons)

<details open>
<summary><strong>Khmer (NiDA) — 12 Lessons</strong></summary>

| ID | Level | Title | 3-Star Goal |
| --- | --- | --- | --- |
| `kh-01` | 1 · Beginner | Home Row Left (`ស ដ ថ ង`) | 10 WPM |
| `kh-02` | 1 · Beginner | Home Row Right (`ហ ក ល`) | 12 WPM |
| `kh-03` | 1 · Beginner | Top Row Consonants (`ឆ រ ត យ ផ`) | 14 WPM |
| `kh-04` | 1 · Beginner | Bottom Row Consonants (`ឋ ខ ច វ ប ន ម`) | 16 WPM |
| `kh-05` | 2 · Vowels & Signs | Core Dependent Vowels (`ិ ី ឹ ឺ ុ ូ េ ោ ើ`) | 18 WPM |
| `kh-06` | 2 · Vowels & Signs | Shift Consonants (`ឈ ទ ភ គ ឡ ញ ជ ឃ ព ណ`) | 20 WPM |
| `kh-07` | 2 · Vowels & Signs | Khmer Digits (`១–០`) | 20 WPM |
| `kh-08` | 3 · Subscripts & Combos | Coeng Subscripts (`្ ជើង`) | 22 WPM |
| `kh-09` | 3 · Subscripts & Combos | Compound Vowels (`ាំ េះ ោះ ុំ ុះ ៀ ឿ ែ ៃ ៅ`) | 24 WPM |
| `kh-10` | 4 · Words & Speed | Everyday Khmer Words | 28 WPM |
| `kh-11` | 4 · Words & Speed | Short Khmer Sentences | 32 WPM |
| `kh-12` | 5 · Speed Drill | Khmer Speed Passage | 38 WPM |

</details>

<details>
<summary><strong>English (QWERTY) — 10 Lessons</strong></summary>

| ID | Level | Title | 3-Star Goal |
| --- | --- | --- | --- |
| `en-01` | 1 · Beginner | Home Row Index (`f j d k`) | 18 WPM |
| `en-02` | 1 · Beginner | Full Home Row (`a s d f g h j k l ;`) | 22 WPM |
| `en-03` | 1 · Beginner | Top Row Left & Right (`e r t y u i o p q w`) | 26 WPM |
| `en-04` | 1 · Beginner | Bottom Row (`z x c v b n m`) | 28 WPM |
| `en-05` | 2 · Shift & Numbers | Capital Letters & Punctuation | 32 WPM |
| `en-06` | 2 · Shift & Numbers | Numbers & Everyday Symbols | 30 WPM |
| `en-07` | 3 · Words & Rhythm | High-Frequency English Words | 40 WPM |
| `en-08` | 3 · Words & Rhythm | Balanced Sentences | 45 WPM |
| `en-09` | 4 · Speed Drills | Pangram Flow (All 26 Letters) | 50 WPM |
| `en-10` | 4 · Speed Drills | Fast Typing Sprint | 55 WPM |

</details>

## Requirements

- **OS:** Windows 10 / 11 (hardware scan-code and `Right Alt` detection are tuned for Windows).
- **Python:** 3.10+ (tested on `Python 3.12.10`).
- **Dependency:** `PySide6-Essentials==6.12.1` (pinned in `requirements.txt`; no Qt WebEngine/3D bloat).
- **Font:** **`Khmer OS Battambang`** (`KhmerOSbattambang.ttf`) installed in Windows Fonts.

## Quick Start

```powershell
# 1. Create and populate the virtual environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Launch TypingKhmer
.\.venv\Scripts\python.exe main.py
```

## Offline Classroom Deployment

1. **On a PC with internet**, download the dependency wheels once:
   ```powershell
   python -m pip download -r requirements.txt -d wheels
   ```
2. **Copy** the repository folder and `wheels/` to each offline classroom PC.
3. **Install offline** (no internet needed):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt
   ```
4. **Verify font**: confirm **`Khmer OS Battambang`** (`KhmerOSbattambang.ttf`) is installed in Windows Fonts on each PC.
5. Run `.\.venv\Scripts\python.exe main.py`.

## Controls & Shortcuts

| Key / Control | Action |
| --- | --- |
| `Enter` (Welcome screen) | Start typing with entered name (auto-saves new names) |
| `Esc` (Tutor screen) | Restart current lesson |
| `Right Alt` / `Ctrl + Alt` | `AltGr` layer on Khmer (NiDA) |
| `Shift + Space` | Visible space between Khmer words |
| `Finger Guide` button | Toggle pastel finger-zone colors and legend |
| `Keyboard` button | Show or hide the on-screen keyboard |
| `My Progress` button | View completed lessons, stars, stats, and export CSV |
| `Switch User` button | Return to the student welcome screen |

## Data Storage & Privacy

All student data stays local inside `data/` (excluded from Git via `.gitignore`):

```text
data/
├── users.json              # Student names, random avatar_id, timestamps
└── students/
    └── <user_id>.json      # Per-student lesson bests, stars, weak-key counts
```

Writes use atomic temp-file replacement (`os.replace`) and both stores recover cleanly if a JSON file is missing or corrupted.

## Architecture

```mermaid
flowchart LR
    U["UserLoginView (name-only + avatars)"] --> MW["MainWindow (QStackedWidget)"]
    MW --> T["TutorWidget (KH / EN lessons)"]
    MW --> KB["OnScreenKeyboardWidget (ANSI 104-key block)"]
    T --> KI["key_input.py (scan-code / AltGr / shortcuts)"]
    T --> TE["TypingSession (guided metrics & stars)"]
    TE --> L["lessons.py + nida_layout.py"]
    MW --> US["UserStore (data/users.json)"]
    TE --> PS["ProgressStore (data/students/*.json)"]
```

| Path | Responsibility |
| --- | --- |
| `main.py` | Application entry point (`Fusion` style + explicit light `QPalette`). |
| `src/nida_layout.py` | Pure-Python Khmer (NiDA) key map across `normal` / `shift` / `altgr`, scan-code & VK resolution, display helpers. |
| `src/lessons.py` | 22-lesson KH/EN curriculum, ANSI finger-zone map, greedy multi-codepoint Khmer tokenizer. |
| `src/typing_engine.py` | `TypingSession` state machine (WPM, CPM, accuracy, stars, sprint timeout) and `build_weak_key_drill()`. |
| `src/key_input.py` | Physical-keyboard modifier, `Right Alt` (AltGr), shortcut pass-through, and fallback helpers. |
| `src/user_store.py` | Student profile CRUD, duplicate/case-insensitive name lookup, and per-student progress paths. |
| `src/progress_store.py` | Atomic per-student JSON persistence for best scores, stars, attempts, and weak keys. |
| `src/avatars.py` | 10 pure-Qt `QPainter` cartoon avatars (zero external image files). |
| `src/user_dialog.py` | Classroom welcome screen, circular progress rings, teacher management dialog, and CSV export. |
| `src/tutor_widget.py` | Single-line prompt renderer, live stat cards, next-key/finger callout, and completion banner. |
| `src/keyboard_widget.py` | Realistic 5-row US ANSI keyboard with opposite-hand `Shift` highlighting and hit/miss flashes. |
| `src/main_window.py` | Window shell, stylesheet, header bar, student switching, and status bar. |
| `tests/` | `unittest` suite (`test_nida_layout.py`, `test_tutor.py`, `test_users.py`, `test_app.py`). |

## Running Tests

The test suite uses Python's built-in `unittest` module and runs Qt tests headlessly (`QT_QPA_PLATFORM=offscreen`):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Currently: **35 tests** covering NiDA mappings, compound-vowel tokenization, every lesson round-tripping with zero dropped characters, session metrics and timeouts, opposite-hand `Shift` highlighting, `Shift + Space` enforcement, progress/user persistence, and corrupt-JSON recovery.

## Version History Note

Earlier commits on `main` (up to `dbc478f`) held the original JavaScript/Electron version of TypingKhmer. Starting from `8122057`, the repository was rebuilt as this offline Python/PySide6 desktop app while preserving the full prior Git history.
