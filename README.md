<div align="center">

# cp-sublime-toolkit

**Fast C++ local judging and silent Codeforces submission — without leaving Sublime Text.**  
Write, sample-test, and submit from one workflow built around Sublime Text + Terminus on Windows.

[![CI](https://github.com/mducdaf2/cp-sublime-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/mducdaf2/cp-sublime-toolkit/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Sublime%20Text%20%7C%20Terminus-4C4C4C)
![Code style](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)
![License](https://img.shields.io/badge/license-MIT-2ea44f)

[Features](#features) • [Quick Start](#quick-start) • [Usage](#usage) • [Keybindings](#sublime-keybindings) • [Configuration](#configuration) • [Architecture](#how-it-works)

<br/>

<img src="docs/images/local-judge.png" alt="Sublime Text + Terminus showing cp-sublime-toolkit running embedded C++ sample tests with AC results" width="100%" />

<sub>Local judge inside Sublime Text: press <code>Ctrl+B</code>, run embedded samples, and stay in the same Terminus panel.</sub>

</div>

---

## Features

### 1. 1-key local judge inside Sublime Text (`Ctrl+B`)

- **One shortcut, full loop:** save the current `.cpp` file, compile it with `g++`, and run it in your active **Terminus** panel.
- **No panel clutter:** output stays in the same Terminus workflow (no separate popup windows, no extra "Build Results" panel to manage).
- **Ready for the next command:** after judging, you land back at the terminal prompt in the file's directory, so `submit A` is one command away.

### 2. Embedded sample tests & clear failure diagnostics

Keep sample tests right inside your C++ source as a `/* ... */` comment — no extra `.txt` files per problem.

- **`AUTO` mode:** parses `[CP]` settings and `[INPUT]` / `[OUTPUT]` pairs, then reports `AC` / `WA` / `TLE` / `RTE` with millisecond timing.
- **Readable diffs on failure:** prints `[Input]`, `[Expected]`, `[Actual]`, and `Stderr` / `Exit code` / `Timeout` details when something goes wrong.
- **Whitespace-normalized comparison:** output comparison ignores whitespace layout differences.
- **`MANUAL` mode fallback:** if there is no `[CP]` / `[INPUT]` block (or auto mode has no tests), the compiled program runs interactively.

<p align="center">
  <img src="docs/images/wa-diff.png" alt="Terminal output showing a WRONG ANSWER case with Input, Expected, and Actual blocks" width="100%" />
</p>
<p align="center"><sub>When a sample fails, the judge shows the input, expected output, actual output, and runtime details.</sub></p>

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
*/
```

### 3. Silent Codeforces submission & live verdict tracking

Submit without manually copy-pasting source into the browser.

- **Reads metadata from your source header** (first 40 lines): `// Link problem: ...` and `- Codeforces: ...`.
- **Simple command:** `submit A` or `submit A.cpp` (optionally pass a problem URL as the second argument).
- **Browser handoff:** serves a one-shot payload on `http://127.0.0.1:27121/getSubmit` for a CPH-style browser extension/userscript.
- **Live terminal tracking:** polls Codeforces `user.status` and streams status updates like `In queue...` / `Running...`, then prints the final verdict (`ACCEPTED!`, `WRONG ANSWER on test X!`, `COMPILATION ERROR!`, etc.) with time/memory and a submission link when relevant.

<p align="center">
  <img src="docs/images/submit-tracker.png" alt="Terminal output showing Codeforces submission handoff and live ACCEPTED verdict tracking" width="100%" />
</p>
<p align="center"><sub>Submit from the terminal and watch the Codeforces verdict arrive in the same workflow.</sub></p>

```text
[File] A.cpp  |  [Handle] your_handle
[Link] https://codeforces.com/contest/4/problem/A (Problem A)
Sending submission to Chrome...
Waiting for Codeforces to register submission for [your_handle]...
>>> ACCEPTED! (5 tests | 31 ms | 2.00 MB)
```

### 4. Per-problem overrides & zero-dependency portability

- **Per-file control:** override `mode`, `timeout`, `standard`, `optimize`, `compiler`, and `extra_flags` inside the `[CP]` block.
- **Machine-wide defaults:** set your defaults once in `%USERPROFILE%\.cp-toolkit\config.json`.
- **Lightweight by design:** the runtime CLI uses Python standard library only (`>=3.9`).
- **Easy Windows setup:** the installer adds `bin/` to PATH, creates config only if missing, and installs the Sublime package via a Directory Junction so `git pull` updates are picked up immediately.

## Quick Start

### Prerequisites

- **Python 3.9+**
- **g++** in `PATH` (MinGW-w64 / MSYS2 toolchain, etc.)
- **Sublime Text** + **[Terminus](https://packagecontrol.io/packages/Terminus)** (for the integrated local-judge panel)
- A browser listener that polls `http://127.0.0.1:27121/getSubmit` — for example [CPH Submit](https://chromewebstore.google.com/detail/cph-submit/ekplnobooikgpdbobcciehbhcmlklgnc) — for the `submit` command

> [!TIP]
> `run` / `cp-run` works without any browser extension. The extension is only needed for Codeforces submission handoff.

### Option 1: Windows 1-click installer (recommended)

From the repository root:

```bat
scripts\install.bat
```

What it does:

- Adds `<repo>\bin` to **User PATH** (dedupes entries; removes a legacy `C:\cp` entry if present)
- Creates `%USERPROFILE%\.cp-toolkit\config.json` from `templates/config.example.json` **only if missing** (never overwrites)
- Installs the Sublime package as a Directory Junction: `Packages\CP-Toolkit` -> `<repo>\integrations\sublime`
- Backs up old standalone Sublime files into `Packages\User\_cp_backup\` (if found)

Then:

1. Open a **new terminal** (to pick up PATH changes).
2. In Sublime Text, set **Tools -> Build System -> CP20Judge**.

### Option 2: Editable Python install

```bash
python -m pip install -e .
```

This installs console commands: `cp-run` and `cp-submit`.

You can also run without installing:

```bash
python -m cp_toolkit run A.cpp
python -m cp_toolkit submit A.cpp
```

> [!NOTE]
> `bin\run.bat` and `bin\submit.bat` set `PYTHONPATH` to `src/`, so the wrappers work even without `pip install -e .`.

## Usage

### Run / judge locally

```bash
run A.cpp
cp-run A.cpp
python -m cp_toolkit run A.cpp
```

- `run` (no file arg) reads the current target from the Sublime/Terminus integration flow.
- `cp-run --from-cache` reads the cached target when no file argument is passed.
- `--no-pause` disables the Windows "Press any key to close..." pause.

### Submit to Codeforces

Add a problem link near the top of your `.cpp` file:

```cpp
// Link problem: https://codeforces.com/contest/4/problem/A
```

Then run:

```bash
submit A
submit A.cpp
submit A.cpp https://codeforces.com/contest/4/problem/A
cp-submit A.cpp
python -m cp_toolkit submit A.cpp
```

### CLI reference

| Command | What it does |
|---|---|
| `run <file.cpp>` | Windows wrapper (`bin\run.bat`): resolves the file, `cd`s to its folder, runs `python -u -m cp_toolkit.runner <file> --no-pause`. |
| `run` (no arg) | Reads the cached target path used by the Sublime/Terminus flow. |
| `cp-run <source.cpp> [--no-pause] [--from-cache]` | Runs the local judge. `--from-cache` reads the cached target when no file arg is passed. `-h` / `--help` prints usage. |
| `submit <file.cpp> [problem_url]` | Submits via local browser handoff and tracks the verdict. `.cpp` is auto-appended if missing. Optional 2nd arg overrides the problem URL. |
| `cp-submit <file.cpp> [problem_url]` | Same as `submit` via console entrypoint. |
| `python -m cp_toolkit run ...` | Module entrypoint for the runner. |
| `python -m cp_toolkit submit ...` | Module entrypoint for the submitter. |

## Sublime Keybindings

Actual bindings from `integrations/sublime/`:

| Context | Key | Action | What happens |
|---|---|---|---|
| C++ source (`source.c++`) | `Ctrl+B` | Build (`CP20Judge`) | Uses `CP20Judge.sublime-build` (`target: cp_terminus_run`) to save the file, open/focus Terminus, and run `run`. |
| Terminus panel (`terminus_view`, C++ scope) | `F5` | `terminus_send_string` | Sends `run ${file_name}\n` to the active Terminus view. |

## Configuration

Config file (created by installer only if missing):

```text
%USERPROFILE%\.cp-toolkit\config.json
```

Default values (from `templates/config.example.json` / `src/cp_toolkit/config.py`):

| Key | Default | Used by | Description |
|---|---:|---|---|
| `handle` | `""` | submitter | Codeforces handle fallback (used when header/CLI handle is not provided). |
| `language_id` | `89` | submitter | Codeforces language ID sent in the submit payload (default: GNU G++20 13.2). |
| `standard` | `"gnu++17"` | runner | C++ standard passed as `-std=<value>`. |
| `optimize` | `"2"` | runner | Optimization level passed as `-O<value>`. |
| `compiler` | `"g++"` | runner | Compiler executable name/path. |
| `timeout` | `2.0` | runner | Per-test timeout in seconds. |
| `port` | `27121` | submitter | Local handoff server port (`/getSubmit`). |
| `chrome_timeout` | `8` | submitter | Seconds to wait for the browser extension to pick up the payload. |
| `track_timeout` | `120` | submitter | Max seconds to poll Codeforces for the final verdict. |
| `poll_interval` | `2.2` | submitter | Poll interval for `user.status` (minimum enforced: `2.0s`). |

**Handle resolution (submit):** header `- Codeforces: <handle>` -> `handle` in config. If no handle can be resolved, submit exits with a clear error.

<details>
<summary><strong>[CP] block rules & fallback behavior</strong></summary>

- The runner scans the first C-style block comment (`/* ... */`) that contains `[CP]` or `[INPUT]`.
- Supported `[CP]` keys: `mode`, `timeout`, `standard`, `optimize`, `compiler`, `extra_flags`.
- `mode` accepts `auto` or `manual` (unknown mode raises an error).
- `timeout` is parsed as a float and must be `> 0`.
- If no `[CP]` / `[INPUT]` block is found, the runner uses **manual** mode.
- If `mode=auto` but no `[INPUT]` / `[OUTPUT]` test pairs are present, the runner falls back to **manual** mode.
- Output comparison is whitespace-normalized.

</details>

## How It Works

### Local judge flow

```mermaid
flowchart TB
    A["Sublime Text\nCtrl+B (CP20Judge)"] --> B["cp_terminus_run.py\nsave file + cache target path"]
    B --> C["Terminus panel\nruns: run"]
    C --> D["cp_toolkit.runner\nparse [CP]/tests + compile with g++"]
    D --> E["Verdicts in terminal\nAC / WA / TLE / RTE"]
```

### Submit + track flow

```mermaid
flowchart TB
    A["Terminal\nsubmit A.cpp"] --> B["cp_toolkit.submitter\nread header + resolve handle/URL"]
    B --> C["Local one-shot endpoint\nhttp://127.0.0.1:27121/getSubmit"]
    C --> D["Browser extension / userscript\n(CPH-style listener)"]
    D --> E["Codeforces submit page"]
    E --> F["Codeforces API\nuser.status polling"]
    F --> G["Terminal verdict\nACCEPTED / WRONG ANSWER / ..."]
```

## Repository Layout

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

- **`submit` times out waiting for Chrome:** make sure your browser extension is running and listening on `http://127.0.0.1:27121/getSubmit`. For MV3 extensions, reload the extension/service worker in `chrome://extensions`.
- **Port `27121` is already in use:** another tool (e.g. VS Code CPH) may be using it. Change `port` in `%USERPROFILE%\.cp-toolkit\config.json`.
- **Codeforces code box is empty after submit opens:** on the Codeforces submit page, untick **"Toggle editor"** once, then retry.
- **`g++` not found:** install MinGW-w64/MSYS2 and add the folder containing `g++.exe` to Windows `PATH`.
- **`run` / `submit` is not recognized:** rerun `scripts\install.bat` and open a new terminal (or use `python -m cp_toolkit ...`).
- **Noisy/colored output issues:** set `NO_COLOR=1` to disable ANSI colors.

## Development

```bash
python -m pip install -e ".[dev]"
ruff check src tests
pytest -v
```

CI runs Ubuntu + Windows on Python 3.10/3.12, plus Python 3.9 on `ubuntu-24.04` and `windows-latest`: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

## License

[MIT](LICENSE)
