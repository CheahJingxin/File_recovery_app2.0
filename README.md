# Phone File Recovery

A Windows desktop tool for recovering deleted photos and files from Android
phones over USB (ADB). C++17 recovery engine exposed to a PySide6 UI via
pybind11, with a mock/demo mode that needs no phone or native build, and an
optional XAMPP web launcher.

**Honest limitation:** modern Android (10+) encrypts internal storage.
Without root, true deleted-block recovery isn't possible — this app finds
recoverable items in accessible trash/media locations (Quick/Deep scan) and
can attempt raw block carving (RAW Recovery) only on rooted devices.

## What's implemented

- **C++ engine** (`native/`) — ADB client (CreateProcess-based on Windows,
  with a portable popen fallback for dev builds on other platforms), device
  enrichment, filesystem scanning over the spec's trash/media paths,
  signature-based file carving (JPG/PNG/GIF/BMP/TIFF/MP4/AVI/MKV/MP3/WAV/
  PDF/OLE/ZIP/RAR/7z/ISO/SQLite/PST/EML), a thread-safe logger, and the
  `RecoveryEngine` façade — all exposed to Python as `recovery_engine` via
  `native/python/bindings.cpp`.
- **Python app** (`python/app/`) — `MockRecoveryEngine` (works with zero
  setup) and `NativeRecoveryEngine` (wraps the compiled module) behind a
  shared `EngineBase` interface, selected automatically by
  `engine/create_engine()`; full PySide6 UI with the 3-pane layout
  (devices / results / preview), Photos & Files tabs with filters and sort,
  Settings/History/Setup Help dialogs, QThread workers for device/scan/
  recovery, SQLite history, JSON settings, and CSV/JSON export.
- **XAMPP launcher** (`index.php`, `launch.php`, `web/style.css`) — a
  localhost-only page that spawns the app in demo mode.

## Verified in this build

Everything below was actually compiled/run and checked, not just written:

- The native module **builds cleanly with CMake + g++** and the resulting
  `recovery_engine` shared library **imports successfully in Python**,
  correctly exposing all enums/structs and running `RecoveryEngine`
  methods (including a real `adb devices` subprocess call via the portable
  fallback path).
- `MockRecoveryEngine` was **run end-to-end**: device listing, a full
  Quick Scan with live progress/item callbacks, `RAW` scan carving, item
  recovery to disk, and Pillow-based preview generation all produced
  correct results.
- The **entire PySide6 app was launched headlessly**
  (`QT_QPA_PLATFORM=offscreen`) and driven through real user flows: device
  refresh, Quick Scan, RAW Scan (37 carved items in one run), preview with
  rotate/zoom, live filtering, and CSV export — all passed.
- `python/tests/test_mock_engine.py` — **5/5 tests pass** (device listing,
  quick scan completion, item availability, RAW carve results, recovery +
  report file writing).

**Not verified** (couldn't be, in a Linux sandbox): the Windows-specific
`CreateProcessA` path in `adb_client.cpp` (only the `#else` popen fallback
was exercised), an actual MSVC/Ninja build, and anything requiring a real
Android device or XAMPP/PHP (no `php` binary was available to even lint
`index.php`/`launch.php` — review those two files before relying on them).

## Quick start — demo mode (no phone, no native build)

```bat
cd File_recovery_app2.0
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
scripts\run_demo.bat
```

Or manually:

```bat
set FILE_RECOVERY_MOCK=1
cd python
..\.venv\Scripts\python.exe -m app
```

Or start Apache in XAMPP, browse to
`http://localhost/File_recovery_app2.0/`, and click **Launch desktop app**.

## Building the native engine

Prerequisites: CMake 3.18+, Visual Studio Build Tools (MSVC), Python 3.11+.

```bat
.venv\Scripts\activate
pip install pybind11
scripts\build_native.bat
```

Equivalent by hand:

```bat
cmake -S . -B build -DPython_EXECUTABLE="%CD%\.venv\Scripts\python.exe"
cmake --build build --config Release
```

The module lands in `python/recovery_engine*.pyd`. Verify:

```bat
cd python
..\.venv\Scripts\python.exe -c "import recovery_engine; print(recovery_engine.ScanMode.Raw)"
```

## Using a real Android device

1. Settings → About phone → tap **Build number** 7 times → Developer
   Options unlocked.
2. Developer Options → enable **USB debugging**.
3. Connect via USB, tap **Allow** on the phone's authorization prompt.
4. Make sure `FILE_RECOVERY_MOCK` is unset and Demo mode is off in Settings.
5. `cd python && ..\.venv\Scripts\python.exe -m app`, then Refresh, select
   the device, and run Quick / Deep / RAW.

## Project layout

```
File_recovery_app2.0/
├── CMakeLists.txt              # root: C++17, add_subdirectory(native)
├── requirements.txt
├── index.php / launch.php      # XAMPP demo launcher
├── web/style.css
├── scripts/
│   ├── run_demo.bat
│   └── build_native.bat
├── data/
│   ├── settings.json           # default settings, overwritten at runtime
│   ├── history.db              # created at first run (SQLite)
│   ├── cache/  thumbnails/  carve_cache/
├── third_party/platform-tools/ # optional bundled adb.exe goes here
├── native/
│   ├── CMakeLists.txt
│   ├── include/recovery/*.hpp
│   ├── src/*.cpp
│   └── python/bindings.cpp     # PYBIND11_MODULE(recovery_engine, ...)
└── python/
    ├── app/
    │   ├── __main__.py  main_window.py  utils.py  preview_image.py
    │   ├── engine/      (base.py, mock_engine.py, native_engine.py, factory)
    │   ├── controllers/ managers/ models/ widgets/ workers/
    │   └── resources/styles.qss
    └── tests/test_mock_engine.py
```

## Environment variables

| Variable | Purpose |
|---|---|
| `FILE_RECOVERY_MOCK=1` | Force the mock engine regardless of settings.json |
| `FILE_RECOVERY_ADB_PATH` | Absolute path to `adb.exe` (skips PATH/bundled lookup) |

## Known gaps / things to double check before shipping

- `adb_client.cpp`'s Windows `CreateProcessA` path is untested (no Windows
  box in this environment) — the logic mirrors standard patterns but give
  it a real run before relying on it.
- File carving is signature-based and intentionally simple (e.g. BMP/TIFF/
  ISO carving has no reliable end-of-file detection, so it's capped by
  size rather than exact-matched) — expect some over- or under-sized
  carved files on RAW recovery from real devices.
- `index.php`/`launch.php` were written carefully but not executed (no PHP
  runtime available here) — test them under actual XAMPP before use.
- No authentication on the PHP launcher beyond the localhost-only check —
  fine for a personal dev tool, not for anything network-exposed.
