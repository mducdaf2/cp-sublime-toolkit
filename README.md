# cp-sublime-toolkit

Small, no-nonsense competitive programming toolkit for a Sublime Text + Windows workflow.

It keeps the original `cp_runner.py` / `cf_submit.py` behavior, but packages it as a maintainable Python CLI + Sublime integration:

- **`cp-run` / `run`**: compile and run a `.cpp` file, auto-judge `[CP]` test blocks, or drop into manual mode.
- **`cp-submit` / `submit`**: serve a one-shot Codeforces submit payload on localhost for a browser extension, then track verdicts via the Codeforces API.
- **Sublime package (`CP-Toolkit`)**: `Ctrl+B` runs the current C++ file in a Terminus panel via `run`.

## Features

- Parses embedded test blocks from C++ source comments:
  - `[CP]` config (`mode`, `timeout`, compiler options)
  - `[INPUT]` / `[OUTPUT]` sample pairs
- Auto mode: AC/WA/TLE/RTE reporting with per-test timing
- Manual mode fallback when no tests are present
- Preserves Codeforces URL parsing for both:
  - `https://codeforces.com/contest/<id>/problem/<index>`
  - `https://codeforces.com/problemset/problem/<id>/<index>`
- One-shot local handoff endpoint: `http://127.0.0.1:27121/getSubmit` (CPH-style browser extension flow)
- Tracks submission verdicts from `codeforces.com/api/user.status`
- Zero third-party runtime dependencies (standard library only)

## Repository layout

```text
src/cp_toolkit/          # Python package (parser/runner/submitter/config)
integrations/sublime/    # Sublime package files (build + plugin + keymap)
bin/                     # Windows command wrappers (run.bat / submit.bat)
scripts/                 # Installer (adds bin to PATH, installs Sublime package junction)
templates/               # template.cpp + config.example.json
tests/                   # pytest unit tests (mocked network/subprocess)
_legacy_sources/         # Original working scripts (kept for reference)
```

## Prerequisites

- Python **3.9+** (for the CLI/package)
- `g++` in `PATH` (MinGW-w64 or equivalent) for C++ compilation
- Sublime Text (for editor integration)
- [Terminus](https://packagecontrol.io/packages/Terminus) package in Sublime Text (required by `Ctrl+B` integration)
- A browser extension/userscript that polls `http://127.0.0.1:27121/getSubmit` and submits to Codeforces (CPH-style submit flow)

## Installation

### Option 1: Windows quick install (recommended for this workflow)

From the repo root:

```bat
scripts\install.bat
```

What it does:
- Adds `<repo>\bin` to your **User PATH** (safely; removes legacy `C:\cp` duplicate if present)
- Creates `%USERPROFILE%\.cp-toolkit\config.json` **only if missing** (does not overwrite)
- Installs Sublime integration by creating a junction:
  - `%APPDATA%\Sublime Text\Packages\CP-Toolkit` -> `<repo>\integrations\sublime`
- Backs up old standalone Sublime files (`cp_runner.py`, `cp_terminus_run.py`, old build files) into `Packages\User\_cp_backup\`

After install:
1. Open a **new terminal** (to pick up PATH changes)
2. In Sublime Text: `Tools -> Build System -> CP20Judge`

### Option 2: Python package install (editable)

```bash
python -m pip install -e .
```

This installs console commands:
- `cp-run`
- `cp-submit`

You can still use the `bin\run.bat` / `bin\submit.bat` wrappers without installing the package (they set `PYTHONPATH` to `src/`).

## Usage

### Run / judge a C++ file

```bash
run A.cpp
# or
cp-run A.cpp
# or
python -m cp_toolkit run A.cpp
```

Sublime Text:
- Open a `.cpp` file
- Press `Ctrl+B` (build system: `CP20Judge`)
- The plugin saves the file, writes the path to `%TEMP%\cp_target.txt`, opens/focuses Terminus, and sends `run`

### Submit to Codeforces (via browser extension handoff)

Add a problem link comment in your `.cpp` file (first 40 lines are scanned):

```cpp
// Link problem: https://codeforces.com/contest/4/problem/A
```

Then run:

```bash
submit A.cpp
# or (auto .cpp extension)
submit A
# or
cp-submit A.cpp
# or
python -m cp_toolkit submit A.cpp
```

What happens:
1. The tool parses handle + problem URL from the source header (or URL arg).
2. It starts a one-shot local server on `http://127.0.0.1:27121/getSubmit`.
3. Your browser extension reads the payload and submits to Codeforces.
4. The tool polls `user.status` and prints the verdict (queue/running/accepted/rejected).

## C++ template format (`[CP]` block)

The runner reads the first C-style block comment containing `[CP]` or `[INPUT]`.

```cpp
/*
[CP]
mode (auto / manual) = auto
timeout = 2
standard = gnu++17
optimize = 2
compiler = g++
extra_flags =

[INPUT]
5
[OUTPUT]
YES

[INPUT]
3
[OUTPUT]
NO
*/
```

Notes:
- `mode=auto` with no tests falls back to `manual`.
- If no `[CP]` block is found, the runner uses manual mode.

## Configuration

User config path:
- Windows: `%USERPROFILE%\.cp-toolkit\config.json`

The installer creates this file from `templates/config.example.json` if it does not exist.

Example (`templates/config.example.json`):

```json
{
  "handle": "",
  "language_id": 89,
  "standard": "gnu++17",
  "optimize": "2",
  "compiler": "g++",
  "timeout": 2.0,
  "port": 27121,
  "chrome_timeout": 8,
  "track_timeout": 120,
  "poll_interval": 2.2
}
```

Handle resolution order for submit:
1. CLI arg (future extension point / explicit override path in code)
2. `- Codeforces: <handle>` in the `.cpp` header (first 40 lines)
3. `handle` in `%USERPROFILE%\.cp-toolkit\config.json`

If no handle can be resolved, submit exits with a clear error.

## Development

Install dev dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run checks:

```bash
ruff check src tests
pytest -v
```

## Notes / Troubleshooting

- **`submit` times out waiting for Chrome**: make sure your browser extension is running and listening for `http://127.0.0.1:27121/getSubmit`.
- **Port 27121 already in use**: close the conflicting process or change `port` in your user config.
- **`g++` not found**: install MinGW-w64 and add it to `PATH`.
- **Sublime build does nothing**: verify Terminus is installed and build system is set to `CP20Judge`.

## Legacy sources

The original working scripts are preserved in `_legacy_sources/` for reference/migration verification.
