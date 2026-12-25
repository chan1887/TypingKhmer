<div align="center">

<img src="assets/app_icon.png" alt="TypingKhmer App Icon" width="116" />

# TypingKhmer

**Offline Khmer (NiDA) & English (QWERTY) Typing Tutor for Classrooms**

*កម្មវិធីហាត់វាយអក្សរខ្មែរ (NiDA) និងអង់គ្លេស សម្រាប់សិស្សថ្មីរហូតដល់វាយបានលឿន*

![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D4?style=flat-square&logo=windows11&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/GUI-PySide6%20(Qt%206)-41CD52?style=flat-square&logo=qt&logoColor=white)
![Offline](https://img.shields.io/badge/Mode-100%25%20Offline-F97316?style=flat-square)
<br />
![Lessons](https://img.shields.io/badge/Lessons-30%20(20%20KH%20%2B%2010%20EN)-6366F1?style=flat-square)
![Avatars](https://img.shields.io/badge/Avatars-500%20Unique-EC4899?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-50%20Passing-10B981?style=flat-square)

</div>

---

**TypingKhmer** is a fast, friendly, **100% offline** desktop typing tutor built for students learning **Khmer (NiDA)** and **English (QWERTY)** from beginner to fast touch typing on shared school PCs. It bundles its own **`Khmer OS Battambang`** font, custom icon, transparent typing-hands overlay, and **500 unique cartoon avatars** — and compiles down to a single portable **`TypingKhmer.exe`** with zero internet connection, zero database, and zero setup required.

## Highlights

| Feature | What you get |
| --- | --- |
| **True Khmer (NiDA)** | Full 48-key mapping based on official Windows `KBDKNI.DLL` (`00010453` / SIL `basic_kbdkni.kmn`), resolved by hardware scan code so it works reliably across keyboards. |
| **30 Structured Lessons** | **20 Khmer (NiDA)** lessons (Home Row → Top Row → Bottom Row → Subscripts & Numbers → Speed & 5-Min Test) + **10 English (QWERTY)** lessons, plus `1-Min`, `2-Min`, and **`5-Min Test`** modes. |
| **OS Layout Enforcement** | Live Windows `GetKeyboardLayout(0)` check shows a warning banner (`Alt + Shift` / `Win + Space`) if the student's Windows keyboard doesn't match the active lesson language. |
| **ANSI 104-Key Visual Guide** | Authentic 5-row staggered main block taking **70% of workspace height**, finger-zone pastel colors, `F`/`J` anchor bars, **opposite-hand `Shift`** highlighting, and visual-only mode (ignores mouse clicks). |
| **Full Hands Overlay** | Real transparent left & right hands aligned pixel-accurately (`0.0 px`) to every finger's home-row and target key, with smooth gliding, active-fingertip highlight ring, toggle button, and saved **`0%–100%` opacity slider**. |
| **Smart Khmer Color Feedback** | Single-character (English) / single-cluster (Khmer) coloring — completed **green**, active **indigo**, wrong key **red** — preserving HarfBuzz shaping with zero broken dotted circles. |
| **Animated Celebration Popup** | Fading celebration dialog on lesson finish with bouncy sequential golden stars, falling confetti (for 2–3 stars), animated WPM/Accuracy count-up, missed keys note, **`Try Again`**, and **`Next Lesson →`**. |
| **500 Unique Avatars & Profiles** | Name-only entry (returning names resume; new names auto-save), **500 unique pure-Qt cartoon avatars**, circular progress rings, and isolated per-student JSON history. |
| **Top 1 → Top 10,000+ Ranking** | Always-visible live **`★ Top Ranking`** panel on the welcome screen plus full virtualized `QTableView` dialog with Top 3 podium, `All` / `Khmer` / `English` scopes, `#rank`/name search, `Jump to Me`, and Excel-safe CSV export. |
| **Portable Offline `.exe`** | Single **`TypingKhmer.exe`** (~40 MB) built with PyInstaller (`build_exe.ps1`), with `KhmerOSbattambang.ttf`, icons, and hand sprites bundled inside. |

## Features in Detail

### Welcome Screen, Profiles & 500 Avatars
- Warm sunlit pastel classroom screen featuring the custom sprout-keycap **TypingKhmer** icon and bilingual greeting (`សួស្តី! សូមស្វាគមន៍មកកាន់ TypingKhmer`).
- **Name-only entry**: type a name and press `Enter` or click **Start Typing →** — no passwords, emails, or class forms.
  - Existing name (case/space-insensitive) → resumes that student's progress and jumps to their first unfinished lesson.
  - New name → saves automatically with a random avatar from **500 unique combinations** (`10 species × 5 color palettes × 5 accessories × 2 expressions`: `cat`, `bear`, `bunny`, `frog`, `panda`, `fox`, `owl`, `chick`, `koala`, `robot` with bows, glasses, crowns, sprouts, happy & wink moods), drawn purely with Qt `QPainter`.
- Pastel student cards with **circular progress rings**, **`#rank · %`** pills, golden **`★` stars**, best WPM chips, search filter, and 24-card grid cap for instant performance even with 10,000+ students.
- **Teacher tools** (**My Progress** / **Manage Students**): rename or delete students, inspect a full 30-lesson completion table, and **Export CSV** (`utf-8-sig` for clean Khmer display in Microsoft Excel).
- **Live Leaderboard (`Top 1` to `Top 10,000+`)**: always visible right on the welcome screen and accessible from the tutor header (`★ Top Ranking`). Supports `All` / `Khmer` / `English` scopes, `Top 10 / 50 / 100 / 1,000 / 10,000 / All`, `#rank` jump, `Jump to Me`, and CSV export.

### Guided Typing Tutor & On-Screen Keyboard
- **Single-line sliding prompt** with adjustable `Khmer OS Battambang` font size (**default `28 pt`**, adjustable **`14–54 pt`**) and clean distraction-free prompt card.
- **Exact per-unit coloring**: completed text turns green (`#15803d`), waiting active unit is indigo (`#e0e7ff`), mid-cluster progress is soft green (`#dcfce7`), and wrong keypresses highlight red (`#fee2e2` / `#b91c1c`) alongside a red next-key badge.
- **Live OS keyboard layout check**: detects English vs. Khmer on Windows every `350ms` via `GetKeyboardLayout(0)` and displays live `OS: Khmer (KH)` / `OS: English (EN)` in the status bar. Typing is blocked with a clear red banner whenever the OS layout mismatches the lesson language.
- **Guide-only keyboard**: mouse clicks on on-screen keys are intentionally ignored so students build real muscle memory on their physical keyboard while keeping hover tooltips.
- **Full transparent hands overlay**: separate left/right hand sprites anchored to exact measured fingernail coordinates (`A S D F` + `Space` and `Space` + `J K L ;`). The active hand smoothly glides so the assigned fingertip + green ring lands dead-center on every target letter, with a **`Hands`** toggle and **`0%–100%` opacity slider** saved automatically to `data/ui_settings.json`.
- **Responsive across window sizes**: works cleanly from **`840×600`** up to **`1920×1080+`**, clamping dialogs to the active monitor's available area and compacting toolbar labels below `980px`.
- **Smooth performance**: caches scaled hand pixmaps, home-row anchor geometry, per-keycap rendered faces (across `Normal`/`Shift`/`AltGr`), and Khmer shaping clusters so typing on long passages like Lesson 20 stays crisp and responsive.

### Animated Celebration Popup
When a student finishes any lesson, a non-blocking celebration popup opens with:
- Smooth fade-in (`OutCubic`), sequential bouncing star pop-in (`OutBack`), and falling pastel confetti (2–3 stars)
- Animated count-up **`WPM`** and **`Accuracy`** tiles alongside **`Time`**, **`Errors`**, and missed keys
- Bilingual headline (`អស្ចារ្យណាស់! Awesome!`, `ល្អណាស់! Great Job!`, or `ខិតខំបន្ត! Good Try!`)
- **`Try Again`** (restarts the lesson) and **`Next Lesson →`** (`Enter` advances immediately)

## Khmer (NiDA) Key Rules

TypingKhmer follows real Windows Khmer (NiDA / `KBDKNI.DLL`) conventions so students learn real-world typing habits:

- **`Shift + Space`** inserts a **visible space** (`U+0020`) — plain **`Space`** inserts `ZWSP` (`U+200B`), just like Windows Khmer (NiDA).
- **`J`** inserts Coeng (`្`, `U+17D2`) for stacking subscripts (e.g., `X` + `J` + `M` + `Shift + E` + `R` → `ខ្មែរ`).
- **Compound vowel keys** match as **one step**:
  - `Shift + A` → `ាំ` · `Shift + V` → `េះ` · `Shift + ;` → `ោះ` · `,` → `ុំ` · `Shift + ,` → `ុះ`
- **`Right Alt`** or **`Ctrl + Alt`** activates **`AltGr`** for rare Khmer vowels & punctuation (such as `៖` = `AltGr + ;`, `ៈ` = `AltGr + '`, ASCII comma `,` = `AltGr + ,`, `ឱ` = `AltGr + O`).
- **Opposite-hand `Shift`**: left-hand keys light up **Right `Shift`**, right-hand keys light up **Left `Shift`**, and `Shift + Space` lights up both.

## Curriculum (30 Lessons)

<details open>
<summary><strong>Khmer (NiDA) — 20 Lessons</strong> (source: <code>khmer_unicode_typing_lessons_20_lessons.md</code>)</summary>

| ID | Section | Title | Goal |
| --- | --- | --- | --- |
| <code>kh&#8209;01</code> | 1 · Home Row | មេរៀនទី ១៖ ដៃឆ្វេងជួរកណ្ដាល (`A–G`) | 10 WPM |
| <code>kh&#8209;02</code> | 1 · Home Row | មេរៀនទី ២៖ ដៃស្ដាំជួរកណ្ដាល (`H–;`) | 12 WPM |
| <code>kh&#8209;03</code> | 1 · Home Row | មេរៀនទី ៣៖ ផ្សំជួរកណ្ដាលទាំងសងខាង | 13 WPM |
| <code>kh&#8209;04</code> | 1 · Home Row | មេរៀនទី ៤៖ ដៃឆ្វេងជួរកណ្ដាល + Shift | 14 WPM |
| <code>kh&#8209;05</code> | 1 · Home Row | មេរៀនទី ៥៖ ដៃស្ដាំជួរកណ្ដាល + Shift | 14 WPM |
| <code>kh&#8209;06</code> | 2 · Top Row | មេរៀនទី ៦៖ ដៃឆ្វេងជួរលើ (`Q–T`) | 15 WPM |
| <code>kh&#8209;07</code> | 2 · Top Row | មេរៀនទី ៧៖ ដៃស្ដាំជួរលើ (`Y–P`) | 15 WPM |
| <code>kh&#8209;08</code> | 2 · Top Row | មេរៀនទី ៨៖ ផ្សំជួរលើ និងជួរកណ្ដាល | 16 WPM |
| <code>kh&#8209;09</code> | 2 · Top Row | មេរៀនទី ៩៖ ដៃឆ្វេងជួរលើ + Shift | 16 WPM |
| <code>kh&#8209;10</code> | 2 · Top Row | មេរៀនទី ១០៖ ដៃស្ដាំជួរលើ + Shift | 16 WPM |
| <code>kh&#8209;11</code> | 3 · Bottom Row | មេរៀនទី ១១៖ ដៃឆ្វេងជួរក្រោម (`Z–B`) | 16 WPM |
| <code>kh&#8209;12</code> | 3 · Bottom Row | មេរៀនទី ១២៖ ដៃស្ដាំជួរក្រោម (`N–.`) | 17 WPM |
| <code>kh&#8209;13</code> | 3 · Bottom Row | មេរៀនទី ១៣៖ ផ្សំជួរក្រោម + Shift | 17 WPM |
| <code>kh&#8209;14</code> | 4 · Subscripts | មេរៀនទី ១៤៖ ជើងអក្សរ (`J`) ២ តួ | 18 WPM |
| <code>kh&#8209;15</code> | 4 · Subscripts | មេរៀនទី ១៥៖ ជើងអក្សរ ៣ តួ និងផ្ញើជើង | 18 WPM |
| <code>kh&#8209;16</code> | 4 · Subscripts | មេរៀនទី ១៦៖ វណ្ណយុត្តិ និងសញ្ញាពិសេស | 18 WPM |
| <code>kh&#8209;17</code> | 4 · Subscripts | មេរៀនទី ១៧៖ លេខខ្មែរ និងក្បៀស (`1–0`) | 18 WPM |
| <code>kh&#8209;18</code> | 5 · Speed & Tests | មេរៀនទី ១៨៖ ប្រយោគខ្លីៗប្រចាំថ្ងៃ | 18 WPM |
| <code>kh&#8209;19</code> | 5 · Speed & Tests | មេរៀនទី ១៩៖ ការវាយអត្ថបទខ្លី | 20 WPM |
| <code>kh&#8209;20</code> | 5 · Speed & Tests | មេរៀនទី ២០៖ តេស្តល្បឿន (`5-Min Test`) | 20 WPM |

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

## Quick Start (From Source)

```powershell
# 1. Create and populate the virtual environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Launch TypingKhmer
.\.venv\Scripts\python.exe main.py
```

## Build Portable Windows `.exe`

Package TypingKhmer into a single standalone **`dist\TypingKhmer.exe`** (~40 MB, no Python install needed on target PCs):

```powershell
# Install PyInstaller once (build-time only)
.\.venv\Scripts\python.exe -m pip install pyinstaller

# Build dist\TypingKhmer.exe with bundled icon, hand sprites, and Khmer OS Battambang font
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_exe.ps1
```

Copy **`dist\TypingKhmer.exe`** to any Windows 10/11 PC (optionally alongside your `data/` folder to carry existing student profiles). Student data is automatically created in a `data/` folder right next to `TypingKhmer.exe`.

> **Note:** Windows Defender SmartScreen may prompt for an unsigned personal `.exe` — click **More info → Run anyway**.

## Offline Classroom Lab Deployment (Source Mode)

```powershell
# On an online PC: download wheels once
python -m pip download -r requirements.txt -d wheels

# On each offline PC: copy repo + wheels/, then install
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

*(Because `assets/KhmerOSbattambang.ttf` is bundled and registered at startup via `QFontDatabase.addApplicationFont()`, Khmer renders properly even if the font isn't pre-installed in Windows Fonts.)*

## Controls & Shortcuts

| Key / Control | Action |
| --- | --- |
| `Enter` (Welcome) | Start typing with entered name (auto-saves new names) |
| `Esc` (Tutor) | Restart current lesson |
| `Alt + Shift` / `Win + Space` | Switch Windows OS keyboard between Khmer (NiDA) and English |
| `Right Alt` / `Ctrl + Alt` | `AltGr` layer on Khmer (NiDA) |
| `Shift + Space` | Visible space between Khmer words |
| `Hands` + slider | Toggle full transparent hands overlay and adjust opacity (`0%–100%`) |
| `Finger Guide` | Toggle pastel finger-zone colors and legend |
| `Keyboard` | Show or hide the on-screen keyboard |
| `My Progress` / `★ Top Ranking` | View 30-lesson progress report, global leaderboard, or export CSV |
| `Switch User` | Return to the student welcome screen |

## Data Storage & Privacy

All student data stays local inside `data/` (gitignored):

```text
data/
├── users.json              # Student names, avatar_id (1 of 500), timestamps
├── ui_settings.json        # Saved hands overlay visibility & opacity
└── students/
    └── <user_id>.json      # Per-student lesson bests, stars, weak-key counts
```

## Architecture

```mermaid
flowchart TD
    U["UserLoginView (name-only + 500 avatars)"] --> MW["MainWindow (QStackedWidget)"]
    U --> IL["InlineLeaderboardPanel (Top 1..10,000+)"]
    MW --> T["TutorWidget (30 lessons + OS check)"]
    MW --> KB["OnScreenKeyboardWidget (ANSI + hands)"]
    T --> CD["LessonCompleteDialog (stars + confetti)"]
    T --> KI["key_input.py (scan-code / AltGr / OS layout)"]
    T --> TE["TypingSession (metrics & stars)"]
    TE --> L["lessons.py + nida_layout.py"]
    MW --> US["UserStore + paths.py"]
    TE --> PS["ProgressStore"]
    MW --> A["assets/ (icon, hands, Khmer font)"]
```

| Path | Responsibility |
| --- | --- |
| `main.py` | App entry point (`Fusion` style, light `QPalette`, Windows `AppUserModelID`, icon, bundled font registration). |
| `src/paths.py` | Frozen-safe `ASSETS_DIR` (`_MEIPASS`) and persistent `DEFAULT_DATA_DIR` (next to `.exe`). |
| `src/nida_layout.py` | Pure-Python Khmer (NiDA) key map across `normal` / `shift` / `altgr`, scan-code & VK resolution. |
| `src/lessons.py` | 30-lesson KH/EN curriculum, ANSI finger-zone map, greedy multi-codepoint Khmer tokenizer. |
| `src/typing_engine.py` | `TypingSession` state machine (WPM, CPM, accuracy, stars, sprint timeout) and weak-key drills. |
| `src/key_input.py` | Physical modifier, `Right Alt` (AltGr), shortcut pass-through, and live Windows `GetKeyboardLayout(0)` helper. |
| `src/avatars.py` | **500 unique pure-Qt `QPainter` cartoon avatars** (with full legacy ID compatibility). |
| `src/leaderboard.py` | Unlimited ranking engine (`RankEntry`, tie-breakers, `all`/`kh`/`en` scopes, `#rank` jump/search). |
| `src/leaderboard_dialog.py` | Virtualized `QTableView` model, full `LeaderboardDialog` (Top 3 podium + CSV), and `InlineLeaderboardPanel`. |
| `src/completion_dialog.py` | Animated lesson-complete popup (fade-in, bouncy stars, confetti, count-up WPM/accuracy). |
| `src/user_store.py` | Student profile CRUD, case-insensitive lookup, and isolated progress paths. |
| `src/progress_store.py` | Atomic per-student JSON persistence for best scores, stars, attempts, and weak keys. |
| `src/user_dialog.py` | Classroom welcome screen, circular progress rings, teacher management dialog, and CSV export. |
| `src/tutor_widget.py` | Single-line cluster-colored prompt, OS layout banner, live stats, and next-key/finger callout. |
| `src/keyboard_widget.py` | Realistic 5-row US ANSI keyboard, cached keycap faces, and per-key aligned full hands overlay. |
| `src/main_window.py` | Responsive window shell (`840×600`+), header bar, student switching, debounced settings save, status bar. |
| `assets/` | Bundled `app_icon.ico`, `app_icon.png`, `hand_left.png`, `hand_right.png`, `KhmerOSbattambang.ttf`. |
| `build_exe.ps1` | One-command PyInstaller builder for portable `dist\TypingKhmer.exe`. |
| `tests/` | `unittest` suite covering layout, lessons, avatars, leaderboard scale, hands alignment, popup, and window sizes. |

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Currently: **50 unit tests** running headlessly (`QT_QPA_PLATFORM=offscreen`), covering NiDA mappings, all 30 lessons round-tripping with zero dropped characters, `Shift + Space` enforcement, OS layout blocking, single-unit Khmer cluster coloring, guide-only keyboard click ignoring, 10,000-row virtualized leaderboard, 500 unique avatars rendering, animated completion popup, per-key `≤ 1 px` fingertip alignment, hands opacity persistence, responsive window sizes, and dialog screen clamping.

## Version History Note

Earlier commits on `main` (up to `dbc478f`) held the original JavaScript/Electron version of TypingKhmer. Starting from `8122057`, the project was rebuilt as this offline Python/PySide6 desktop app while preserving the full prior Git history.
