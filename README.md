# PC Goal Widget (Windows 11 Task Widget)

A sleek, translucent Windows desktop widget built with **PyQt6**, **SQLite**, **APScheduler**, and **winotify** for tracking multi-day goals, daily milestones, and scheduled reminders.

## Download (Windows)

Want to try it without installing Python? Download the standalone Windows executable from GitHub Releases:

- **[Download TaskWidget.exe (Latest Release)](https://github.com/SohamMistry01/Task-Widget/releases/latest/download/TaskWidget.exe)**
- [Browse all releases](https://github.com/SohamMistry01/Task-Widget/releases/latest)

> **First launch note:** Because the `.exe` is unsigned, Windows SmartScreen may show a warning—click **More info → Run anyway** if you trust the source. Your goals and settings are saved in a `data/tasks.db` folder created next to `TaskWidget.exe`.

---

## Features

- **Windows 11 Fluent-Inspired Dark Translucent UI**: Frameless, rounded card overlay (`WA_TranslucentBackground`) with Segoe UI typography and a drop shadow.
- **Draggable & Pinnable**:
  - Click and drag the widget to position it anywhere on your screen; coordinates persist in SQLite.
  - Configurable layer modes: **Pinned to Desktop (Bottom Layer)**, **Normal Floating Window**, or **Always on Top**.
- **2-Step Goal Setup Wizard**:
  - Enter a goal title and choose a date range (up to 180 days) with an interactive `QCalendarWidget` and quick presets (7, 14, 30 days).
  - Dynamically generates daily milestone fields with an **Auto-fill Defaults** option.
- **Flexible Milestone Planning**:
  - Blank days automatically default to placeholders (e.g., `Day 4 Milestone`).
  - **Single-Day Edit**: Click any day card to update its milestone text, toggle completion, or add personal notes.
  - **Batch Edit (`Edit Plan`)**: Edit all milestones in one scrollable view or extend the project by adding 1–60 extra days (`+ Add Days to Plan`).
- **Today's Spotlight & Schedule Recovery**:
  - Highlights today's active target with one-click completion/undo.
  - **Advance Completion (Bank Early)**: Check off future days early; they are automatically tagged as `advanced` (`Banked`).
  - **Delay Detection**: Past uncompleted dates are automatically flagged as `delayed`.
  - **Schedule Recovery**:
    - **Shift +1 Day**: Pushes remaining uncompleted tasks forward by 1 day.
    - **Catch-Up Today**: Realigns uncompleted tasks consecutively starting today.
- **Scheduled Native Notifications**:
  - Background cron reminders via `APScheduler` at configurable morning and evening times (default: `09:00` and `20:00`).
  - Sends native Windows toast notifications with optional sound via `winotify`, falling back to `QSystemTrayIcon` messages if needed.
- **System Tray Integration**:
  - Minimizes cleanly to the Windows system tray (single-click toggles visibility).
  - Context menu actions: *Show Task Widget*, *Create New Goal*, *Edit Milestones Plan*, *Send Test Reminder*, *Settings*, and *Exit*.

---

## Project Architecture

```text
Task-Widget/
├── .github/
│   └── workflows/
│       └── release.yml                  # Auto-builds & publishes TaskWidget.exe on v* tags
├── app/
│   ├── __init__.py
│   ├── config.py                        # App metadata, paths, UI/reminder defaults, status constants
│   ├── database/
│   │   ├── __init__.py
│   │   ├── models.py                    # Project and DailyTask dataclasses
│   │   └── db_manager.py                # SQLite schema, CRUD, progress metrics, schedule shift logic
│   ├── services/
│   │   ├── __init__.py
│   │   ├── notification_service.py      # winotify toast notifications with tray fallback
│   │   └── scheduler_service.py         # APScheduler background reminder jobs
│   └── ui/
│       ├── __init__.py
│       ├── styles.py                    # Dark Fluent-inspired QSS stylesheets
│       ├── widget.py                    # Frameless DesktopWidget & system tray integration
│       ├── components/
│       │   ├── __init__.py
│       │   ├── progress_card.py         # Progress bar, status badges, and recovery controls
│       │   └── task_item.py             # Daily milestone row with quick-check toggle
│       └── dialogs/
│           ├── __init__.py
│           ├── goal_wizard.py           # 2-step goal creation wizard with calendar picker
│           ├── milestones_editor_dialog.py # Bulk milestone editor & extend-goal dialog
│           ├── task_detail_dialog.py    # Single-day goal & notes editor
│           └── settings_dialog.py       # Notification times, pinning mode, and maintenance tools
├── main.py                              # Application entry point
├── requirements.txt                     # Python dependencies
├── run_widget.vbs                       # Silent background launcher (no console window)
├── start_widget.bat                     # Batch launcher for venv\pythonw.exe
├── TaskWidget.spec                      # PyInstaller build specification
├── .gitignore
└── README.md
```

> **Note:** Local runtime data is stored in `data/tasks.db`, which is created automatically on first launch and excluded from version control.

---

## Getting Started

### Prerequisites
- **Windows 10 or 11** (required for `winotify` toast notifications and Windows AppUserModelID support)
- **Python 3.10+** (tested with Python 3.14)

### 1. Set Up the Environment

Using a Conda prefix environment at `venv/` (matches the included launcher scripts directly):
```powershell
conda create --prefix .\venv python=3.14 -y
.\venv\python.exe -m pip install -r requirements.txt
```

Or using standard `venv`:
```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```
*(If you use standard `venv`, update `venv\pythonw.exe` to `venv\Scripts\pythonw.exe` in `run_widget.vbs` and `start_widget.bat`.)*

---

## Running & Bundling

### Development / Terminal Mode
```powershell
.\venv\python.exe main.py
```
*(For standard `venv`, use `.\venv\Scripts\python.exe main.py`.)*

### Run in Background (No Terminal Window)
- **Silent launch:** Double-click `run_widget.vbs` (starts `pythonw.exe` with no flashing console window).
- **Batch launch:** Double-click `start_widget.bat`.

### Auto-Start on Windows Boot
1. Press `Win + R`, type `shell:startup`, and press **Enter**.
2. Right-click inside the Startup folder → **New** → **Shortcut**.
3. Point the shortcut target to `<path-to-repo>\run_widget.vbs`.

### Build a Standalone Executable (PyInstaller)
Using the included single-file spec:
```powershell
.\venv\python.exe -m PyInstaller --noconfirm TaskWidget.spec
```
Or from scratch:
```powershell
.\venv\python.exe -m PyInstaller --onefile --noconsole --name "TaskWidget" main.py
```
The compiled standalone executable is output to `dist/TaskWidget.exe`.

### Publish a Downloadable Release on GitHub
Pushing a version tag (e.g., `v1.0.0`) automatically triggers [`.github/workflows/release.yml`](.github/workflows/release.yml) to build `TaskWidget.exe` and attach it to a GitHub Release so the download link above stays up to date:
```powershell
git tag v1.0.0
git push origin v1.0.0
```

---

## Configuration & Defaults

Key defaults defined in [`app/config.py`](app/config.py):

| Setting | Default |
|---|---|
| `APP_NAME` | `PC Goal Widget` |
| `DB_PATH` | `data/tasks.db` |
| Widget size | `360 × 560` |
| Default position | `(1480, 120)` |
| Pinning mode | `bottom` (Pinned to Desktop) |
| Morning reminder | `09:00` |
| Evening reminder | `20:00` |
| Task statuses | `pending`, `completed`, `advanced`, `delayed`, `skipped` |

All user preferences (window coordinates, pinning mode, notification toggle, and reminder times) are persisted in the `app_settings` table inside `data/tasks.db` and can be updated from the **Settings** dialog.
