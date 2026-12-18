<div align="center">

# cp-sublime-toolkit

**A small, no-nonsense Competitive Programming workflow for Sublime Text + Terminus on Windows.**  
Compile/sample-judge C++ locally and hand off Codeforces submissions to a browser extension — with live verdict tracking.

[![CI](https://github.com/mducdaf2/cp-sublime-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/mducdaf2/cp-sublime-toolkit/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Sublime%20Text%20%7C%20Terminus-4C4C4C)
![Code style](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)
![License](https://img.shields.io/badge/license-MIT-2ea44f)

[Features](#features) • [How it works](#how-it-works) • [Installation](#installation) • [Usage](#usage) • [Keybindings](#sublime-keybindings) • [Configuration](#configuration) • [Troubleshooting](#troubleshooting)

</div>

---

## Why this exists

This toolkit keeps a fast local loop inside Sublime Text: write code, press `Ctrl+B`, get sample verdicts in Terminus, then run `submit` to hand the source to a browser extension and track the Codeforces verdict from the terminal.

No heavy framework. No runtime dependencies. Just a Python stdlib CLI + a tiny Sublime package.

## Terminal preview

**Local judge (`Ctrl+B` / `run`)**

```text
[File] A.cpp  |  [Mode] AUTO (gnu++17 -O2, 2 tests)
  ✓ Test #1    AC   3.12 ms
  ✓ Test #2    AC   2.98 ms
>>> ALL TESTS PASSED! (2/2)
```

**Codeforces submit + tracking (`submit A`)**

```text
[File] A.cpp  |  [Handle] your_handle
[Link] https://codeforces.com/contest/4/problem/A (Problem A)
Sending submission to Chrome...
Waiting for Codeforces to register submission for [your_handle]...
>>> ACCEPTED! (5 tests | 31 ms | 2.00 MB)
```

> [!NOTE]
> Output colors are ANSI-based for terminal readability. Set `NO_COLOR=1` to disable colors.

## Features

| Area | What you get |
|---|---|
| **Local judge** | Parses embedded `[CP]` / `[INPUT]` / `[OUTPUT]` blocks, compiles with `g++`, runs tests, reports `AC` / `WA` / `TLE` / `RTE` with timing. |
| **Manual fallback** | Falls back to manual mode when there is no `[CP]` block or no test cases (runs the compiled binary interactively). |
| **Codeforces submitter** | Extracts problem URL + handle from the source header, serves a one-shot payload on `127.0.0.1:<port>/getSubmit`, then polls `user.status` for the verdict. |
| **Sublime + Terminus** | `CP20Judge.sublime-build` calls the Sublime plugin target, which saves the file, stores its path in `%TEMP%\cp_target.txt`, opens/focuses Terminus, and runs `run`. |
| **Zero runtime deps** | `src/cp_toolkit/` uses Python standard library only. Dev tools (`pytest`, `ruff`) are optional extras. |

## How it works

```mermaid
flowchart LR
    subgraph Judge["Local judge loop"]
        A["Sublime Text<br/>Ctrl+B (CP20Judge)"] --> B["cp_terminus_run.py<br/>save file + write %TEMP%\\cp_target.txt"]
        B --> C["Terminus panel<br/>runs: run"]
        C --> D["cp_toolkit.runner<br/>parse [CP]/tests + compile g++"]
        D --> E["Sample verdicts<br/>AC / WA / TLE / RTE"]
    end

    subgraph Submit["Submit + track loop"]
        F["Terminal<br/>submit A.cpp"] --> G["cp_toolkit.submitter<br/>one-shot HTTP server<br/>127.0.0.1:27121/getSubmit"]
        G --> H["Browser extension<br/>(CPH-style listener)"]
        H --> I["Codeforces submit page"]
        I --> J["Codeforces API<br/>user.status polling"]
        J --> K["Terminal verdict<br/>ACCEPTED / WRONG ANSWER / ..."]
    end
```

## Prerequisites

- **Python 3.9+** (CLI/package)
- **g++** available in `PATH` (MinGW-w64 / MSYS2 UCRT64 etc.)
- **Sublime Text** (Windows workflow)
- **[Terminus](https://packagecontrol.io/packages/Terminus)** (Sublime package, required for the integrated run panel)
- A browser extension that polls `http://127.0.0.1:27121/getSubmit` and submits to Codeforces (CPH-style flow)

> [!TIP]
> The local judge (`run` / `cp-run`) works without any browser extension. The extension is only needed for `submit` / `cp-submit`.

## Installation

### Option 1: Windows 1-click installer (recommended)

From the repository root:

```bat
scripts\install.bat
```

What the installer does (`scripts/install.ps1`):

- Adds `<repo>\bin` to the **User PATH** (dedupes entries; removes a legacy `C:\cp` entry if present)
- Creates `%USERPROFILE%\.cp-toolkit\config.json` from `templates/config.example.json` **only if it does not already exist** (never overwrites)
- Finds your Sublime Text `Packages` directory (`%APPDATA%\Sublime Text\Packages` or `Sublime Text 3\Packages`)
- Backs up legacy standalone files (if found) into `Packages\User\_cp_backup\`
- Creates a **Directory Junction**: `Packages\CP-Toolkit` -> `<repo>\integrations\sublime` (checks `ReparsePoint` before removal)

After install:

1. Open a **new terminal** (to pick up PATH changes).
2. In Sublime Text: **Tools -> Build System -> CP20Judge**.
3. Install **Terminus** via Package Control if you haven't already.

### Option 2: Editable Python package

```bash
python -m pip install -e .
```

This installs console commands:

- `cp-run`
- `cp-submit`

You can also run without installing the package:

```bash
python -m cp_toolkit run A.cpp
python -m cp_toolkit submit A.cpp
```

> [!NOTE]
> `bin\run.bat` and `bin\submit.bat` set `PYTHONPATH` to `src/`, so the wrappers work even without `pip install -e .`.

## Usage

### Run / judge a C++ file

```bash
run A.cpp
cp-run A.cpp
python -m cp_toolkit run A.cpp
```

- If no file is passed, `run.bat` / `cp-run --from-cache` can read the target path from `%TEMP%\cp_target.txt` (this is how the Sublime build flow stays clean).
- `--no-pause` disables the Windows "Press any key to close..." pause (the Sublime/Terminus flow uses this).

### Submit to Codeforces (browser handoff)

Add a problem link in the first 40 lines of your `.cpp` file:

```cpp
// Link problem: https://codeforces.com/contest/4/problem/A
```

Then run:

```bash
submit A.cpp
submit A            # .cpp auto-lookup
submit A.cpp https://codeforces.com/contest/4/problem/A
cp-submit A.cpp
python -m cp_toolkit submit A.cpp
```

The submitter:
1. Reads the source file.
2. Resolves handle (CLI/header/config; see [Configuration](#configuration)).
3. Extracts the Codeforces URL (`contest` or `problemset` format).
4. Starts a one-shot local server on `http://127.0.0.1:<port>/getSubmit`.
5. Waits for the browser extension to fetch the payload.
6. Polls Codeforces `user.status` and prints the final verdict.

## Sublime keybindings

Actual bindings from `integrations/sublime/Default (Windows).sublime-keymap` and the package build:

| Context | Key | Action | Notes |
|---|---|---|---|
| C++ source (`source.c++`) | `Ctrl+B` | Run Sublime build (`CP20Judge`) | `CP20Judge.sublime-build` targets `cp_terminus_run` (saves file, writes `%TEMP%\cp_target.txt`, opens/focuses Terminus, sends `run`). |
| Terminus panel (`terminus_view`) for C++ | `F5` | `terminus_send_string` | Sends `run ${file_name}\n` to the active Terminus view. |

## CLI reference

| Command | What it does |
|---|---|
| `run <file.cpp>` | Windows wrapper (`bin\run.bat`): resolves file, `cd`s to file dir, runs `python -u -m cp_toolkit.runner <file> --no-pause`. |
| `run` (no arg) | Reads target from `%TEMP%\cp_target.txt` (used by Sublime/Terminus flow). |
| `cp-run <source.cpp> [--no-pause] [--from-cache]` | Runs the judge directly. `--from-cache` reads `%TEMP%\cp_target.txt` when no file arg is passed. |
| `submit <file.cpp> [problem_url]` | Sends source to local handoff endpoint and tracks Codeforces verdict. `.cpp` extension is auto-added when missing. |
| `cp-submit <file.cpp> [problem_url]` | Same as `submit` via console entrypoint. |
| `python -m cp_toolkit run ...` | Module entrypoint for runner. |
| `python -m cp_toolkit submit ...` | Module entrypoint for submitter. |

## `[CP]` template block

The runner scans the first C-style block comment (`/* ... */`) that contains `[CP]` or `[INPUT]`.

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
8
[OUTPUT]
YES

[INPUT]
5
[OUTPUT]
NO
*/
```

<details>
<summary><strong>[CP] parsing rules / fallback behavior</strong></summary>

- Supported `[CP]` keys: `mode`, `timeout`, `standard`, `optimize`, `compiler`, `extra_flags`.
- `mode` accepts `auto` or `manual` (unknown values raise an error).
- `timeout` is parsed as a float and must be `> 0`.
- If no `[CP]`/`[INPUT]` block is found, the runner uses **manual** mode.
- If `mode=auto` but there are no `[INPUT]/[OUTPUT]` test pairs, the runner falls back to **manual** mode.
- Output comparison is whitespace-normalized (`"YES\n"` matches `"  YES  "`).

</details>

## Configuration

User config file (created by installer if missing):

```text
%USERPROFILE%\.cp-toolkit\config.json
```

Default values (from `templates/config.example.json` / `src/cp_toolkit/config.py`):

| Key | Default | Used by | Description |
|---|---:|---|---|
| `handle` | `""` | submitter | Codeforces handle fallback (used when header/CLI handle is missing). |
| `language_id` | `89` | submitter | Codeforces language ID (e.g. `89` = GNU G++20 13.2). |
| `standard` | `"gnu++17"` | runner | C++ standard passed as `-std=<value>`. |
| `optimize` | `"2"` | runner | Optimization level passed as `-O<value>`. |
| `compiler` | `"g++"` | runner | Compiler executable name/path. |
| `timeout` | `2.0` | runner | Per-test timeout (seconds). |
| `port` | `27121` | submitter | Local handoff server port (`/getSubmit`). |
| `chrome_timeout` | `8` | submitter | Seconds to wait for browser extension pickup. |
| `track_timeout` | `120` | submitter | Max seconds to poll Codeforces verdict. |
| `poll_interval` | `2.2` | submitter | Poll interval for Codeforces API (minimum enforced: `2.0s`). |

**Handle resolution order (submit):** CLI arg (reserved) -> `- Codeforces: <handle>` in `.cpp` header (first 40 lines) -> `handle` in config. If unresolved, submit exits with a clear error.

## Project structure

```text
cp-sublime-toolkit/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.yml
│   │   └── feature_request.yml
│   └── workflows/
│       └── ci.yml
├── bin/
│   ├── run.bat
│   └── submit.bat
├── integrations/
│   └── sublime/
│       ├── .python-version
│       ├── CP20Judge.sublime-build
│       ├── Default (Windows).sublime-keymap
│       └── cp_terminus_run.py
├── scripts/
│   ├── install.bat
│   └── install.ps1
├── src/
│   └── cp_toolkit/
│       ├── __init__.py
│       ├── __main__.py
│       ├── config.py
│       ├── parser.py
│       ├── runner.py
│       └── submitter.py
├── templates/
│   ├── config.example.json
│   └── template.cpp
├── tests/
│   ├── fixtures/
│   │   └── sample_problem.cpp
│   ├── test_parser.py
│   ├── test_runner.py
│   └── test_submitter.py
├── .editorconfig
├── .gitattributes
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## Troubleshooting

<details>
<summary><strong>Chrome extension does not pick up the submission</strong></summary>

- Make sure your CPH-style extension is installed and listening for `http://127.0.0.1:27121/getSubmit`.
- If you're using a Manifest V3 extension, open `chrome://extensions` and reload the extension/service worker, then retry `submit`.
- Check that port `27121` is not already used by another tool (e.g. VS Code CPH). Change `port` in `%USERPROFILE%\.cp-toolkit\config.json` if needed.

</details>

<details>
<summary><strong>Codeforces code box is empty after submit opens</strong></summary>

- On the Codeforces submit page, untick **"Toggle editor"** once (this is a common Codeforces/extension editor quirk), then retry.

</details>

<details>
<summary><strong><code>g++</code> not found / compile fails immediately</strong></summary>

- Install MinGW-w64 (or MSYS2 toolchain) and add the `bin` folder containing `g++.exe` to Windows `PATH`.
- Open a new terminal and verify with `g++ --version`.

</details>

<details>
<summary><strong><code>run</code> / <code>submit</code> is not recognized</strong></summary>

- Re-run `scripts\install.bat` and open a new terminal.
- Or use the package/module form: `python -m cp_toolkit run A.cpp`.

</details>

<details>
<summary><strong>Sublime <code>Ctrl+B</code> does nothing useful</strong></summary>

- Confirm build system is set to **Tools -> Build System -> CP20Judge**.
- Confirm **Terminus** is installed.
- The plugin sends the `run` command; ensure `<repo>\bin` is on PATH (installer handles this).

</details>

## Development

```bash
python -m pip install -e ".[dev]"
ruff check src tests
pytest -v
```

CI runs on Ubuntu + Windows (Python 3.9 and 3.12): see [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

## License

[MIT](LICENSE)
