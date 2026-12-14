[Español](README.md) | **English**

# Beatrice — Forbidden Library

> *«No file escapes my records in these 400 years, I suppose.»*

A lightweight, cross-platform local file indexer and offline search engine for external hard drives and massive media libraries, backed by **SQLite (FTS5)** with automatic drive detection on **Linux** and **Windows**.

---

## Key Features

* **Fast indexing by drive or folder:** Scans entire external drives or specific directories, with an optional filter to prioritize video folders (`Videos/`).
- **Smart differential sync:** Re-scanning an already registered drive or subfolder inserts only new files, updates modified ones, and purges orphaned records removed from disk—leaving your existing catalog untouched if you cancel mid-scan.
* **Instant offline search:** Locate files across all registered drives by name, drive label, or category without having the external drives plugged in.
* **Cross-drive duplicate finder:** Detects exact duplicate files (by name & size or by exact byte size) across your entire drive collection and calculates recoverable space.
* **Direct file manager integration:** Double-clicking any result opens its containing folder directly in your system's file manager (`xdg-open` on Linux, File Explorer on Windows).
* **Portable single-file database:** Stores your entire catalog in a single `data/beatrice.db` SQLite file with full Unicode support (Kanji, Kana, accents, and special symbols) without touching or moving a single file on your drives.
* **Bilingual UI (English / Spanish):** Automatically detects your OS language on first launch and allows instant live switching (`EN` / `ES`) from the top bar.

---

## Screenshots

### Multi-Drive Offline Catalog (Linux)
![Main interface in English](assets/screenshots/Beako_EN_main.png)

### Cross-Drive Duplicate Finder
![Duplicate finder in English](assets/screenshots/Beako_EN_duplicates.png)

### Portable Build on Windows 10 / 11
![Native execution on Windows](assets/screenshots/Beako_EN_Windows.png)

---

## Installation & Usage

### Option A: Windows 10 / 11 (Portable Executable — No Python Required)

1. Download **`Beatrice-Windows-x64.zip`** from the **[Releases](https://github.com/alphaser/beatrice/releases)** section.
2. Extract the archive into a local folder with write permissions (e.g., `C:\Beatrice\`).
3. Run **`Beatrice.exe`**.
   * *Note:* If Windows SmartScreen displays a warning because it is an unsigned independent binary, click **More info → Run anyway**.

### Option B: Linux (Debian / Ubuntu / Mint)

1. Clone the repository and enter the project directory:

       git clone https://github.com/alphaser/beatrice.git
       cd beatrice

2. Ensure Python 3 with Tkinter support (`python3-tk` on Debian/Ubuntu-based distros) is installed:

       sudo apt install python3-tk

3. Launch the application:

       python3 main.py

---

## Project Structure

    beatrice/
    ├── main.py              # Application entry point
    ├── build_windows.bat    # PyInstaller build script for Windows
    ├── assets/              # Icons, graphic assets, and screenshots
    ├── src/                 # Modular source code (GUI, scanner, SQLite DB, and i18n)
    ├── README.md            # Spanish documentation
    ├── README_EN.md         # English documentation
    └── data/
        ├── beatrice.db      # SQLite database generated automatically on first run
        └── config.json      # Saved UI language preference

---

## Changelog

### v1.2.0 (2026-12-14)
- **Differential sync & orphan purging:** Re-scanning an already registered drive or subfolder (`sync_drive_files`) inserts only new files, updates modified entries (size/`mtime`), and removes records that no longer exist on disk.
- **FTS5 index integrity & safe cancellation:** Added the `AFTER UPDATE` (`files_au`) trigger to SQLite FTS5 and preserved existing catalog records intact if a scan is cancelled mid-way.

### v1.1.0 (2026-12-10)
* **Bilingual interface (English / Spanish):** Added `src/i18n.py` with automatic OS locale detection, persistent language preferences (`data/config.json`), and live `ES` / `EN` switching without restarting.
* **Linux file manager fix:** Fixed `xdg-open` invocation when opening folders from search results or the duplicate finder on Linux.

### v1.0.0 (2026-12-10)
* **Full cross-platform support:** Native detection of mount points on Linux (`/media`, `/mnt`) and logical drives on Windows (`D:\`, `E:\`, etc.).
* **Portable Windows (64-bit) build:** Standalone PyInstaller executable (`Beatrice.exe`) validated on a clean Windows 10 environment with zero external dependencies.
* **Unicode cataloging & FTS5 search:** Full support for Japanese filenames (Kanji, Hiragana, Katakana) and special characters.

---

## Bug Reports & Feature Requests

If you encounter a bug or have ideas to improve **Beatrice**, please open a ticket in the **[Issues](https://github.com/alphaser/beatrice/issues)** tab:

1. **Bug reports:** Include your operating system (e.g., Debian, Ubuntu, Windows 10/11), Beatrice version, and steps to reproduce the issue.
2. **Feature requests:** Describe the proposed feature and your use case.

---

## License

Distributed under the **MIT License**. You are free to use, copy, modify, merge, publish, and distribute this software provided that the copyright notice and permission notice are included in all copies or substantial portions of the software.
