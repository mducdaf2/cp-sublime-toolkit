"""Runner for cp-toolkit.

Preserves exact behavior from _legacy_sources/cp_runner.py:
- [CP]/[INPUT]/[OUTPUT] parsing
- compile + run + timeout/RTE/WA/AC reporting
- compact minimal ANSI layout (no BOLD)
- --no-pause / CP_NO_PAUSE / --from-cache / temp cp_target.txt fallback
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .parser import compare_output, parse_source

# ============================================================
# ANSI COLORS (Match cf_submit.py, no BOLD to avoid white boxes)
# ============================================================

class C:
    RESET = "\033[0m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    GRAY = "\033[90m"


def color(text, style):
    # type: (Any, str) -> str
    if os.getenv("NO_COLOR"):
        return str(text)
    return f"{style}{text}{C.RESET}"


def log(text=""):
    # type: (Any) -> None
    print(text, flush=True)


def print_block(label, content):
    # type: (str, str) -> None
    lines = content.splitlines()
    if not lines:
        log("    {0} {1}".format(color(f"[{label}]", C.GRAY), color("(empty)", C.GRAY)))
        return
    if len(lines) == 1:
        log("    {0} {1}".format(color(f"[{label}]", C.GRAY), lines[0]))
        return
    log("    {0}".format(color(f"[{label}]", C.GRAY)))
    for line in lines:
        log(f"      {line}")


# ============================================================
# COMPILATION & EXECUTION
# ============================================================

def compile_cpp(source_path, output_path, config):
    # type: (Path, Path, Dict[str, Any]) -> None
    compiler = config["compiler"]
    if shutil.which(compiler) is None:
        raise RuntimeError(f"Compiler '{compiler}' not found in PATH.")

    command = [
        compiler,
        str(source_path),
        "-o",
        str(output_path),
        "-std={0}".format(config["standard"]),
        "-O{0}".format(config["optimize"]),
        "-pipe",
    ]
    command.extend(config["extra_flags"].split())

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        log(color(">>> COMPILATION FAILED!", C.RED))
        if result.stdout:
            log(result.stdout.rstrip())
        if result.stderr:
            log(result.stderr.rstrip())
        raise RuntimeError("Compilation failed.")


def execute(binary_path, input_data, timeout):
    # type: (Path, str, float) -> Dict[str, Any]
    start = time.perf_counter()
    try:
        result = subprocess.run(
            [str(binary_path)],
            input=input_data,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return {
            "status": "OK" if result.returncode == 0 else "RUNTIME_ERROR",
            "output": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
            "time": time.perf_counter() - start,
        }
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout or ""
        stderr = error.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        return {
            "status": "TIME_LIMIT",
            "output": stdout,
            "stderr": stderr,
            "returncode": None,
            "time": time.perf_counter() - start,
        }


# ============================================================
# MODES
# ============================================================

def mode_auto(binary_path, tests, config):
    # type: (Path, List[Dict[str, str]], Dict[str, Any]) -> None
    passed = 0
    total = len(tests)

    for i, test in enumerate(tests, 1):
        res = execute(binary_path, test["input"], config["timeout"])

        if res["status"] == "TIME_LIMIT":
            status, success = "TLE", False
        elif res["status"] == "RUNTIME_ERROR":
            status, success = "RTE", False
        else:
            success = compare_output(res["output"], test["expected"])
            status = "AC" if success else "WA"

        if success:
            passed += 1

        icon = "?" if success else "?""✗"
        st_color = C.GREEN if success else C.RED
        st_str = f"{status:<4}"
        ms_str = "{0:.2f} ms".format(res["time"] * 1000)
        log(
            f"  {color(icon, st_color)} Test #{i:<3} {color(st_str, st_color)} {color(ms_str, C.GRAY)}"
        )

        if not success:
            print_block("Input", test["input"])
            print_block("Expected", test["expected"])
            print_block("Actual", res["output"])
            if res["stderr"]:
                print_block("Stderr", res["stderr"])
            if res["status"] == "RUNTIME_ERROR":
                log("    {0} {1}".format(color("Exit code:", C.RED), res["returncode"]))
            elif res["status"] == "TIME_LIMIT":
                log("    {0} {1}s".format(color("Timeout:", C.RED), config["timeout"]))

    if passed == total:
        log(color(f">>> ALL TESTS PASSED! ({passed}/{total})", C.GREEN))
    else:
        log(color(f">>> FAILED: {total - passed}/{total} tests", C.RED))


def mode_manual(binary_path):
    # type: (Path) -> None
    eof_hint = "Ctrl+Z + Enter" if os.name == "nt" else "Ctrl+D"
    log(color(f"Interactive mode ({eof_hint} for EOF):", C.GRAY))
    log(color("-" * 40, C.GRAY))

    start = time.perf_counter()
    try:
        result = subprocess.run([str(binary_path)])
        elapsed = time.perf_counter() - start
        returncode = result.returncode
        interrupted = False
    except KeyboardInterrupt:
        elapsed = time.perf_counter() - start
        returncode = None
        interrupted = True

    log(color("-" * 40, C.GRAY))
    ms = f"{elapsed * 1000:.2f} ms"
    if interrupted:
        log(color(f">>> INTERRUPTED (Ctrl+C | {ms})", C.YELLOW))
    elif returncode == 0:
        log(color(f">>> SUCCESS ({ms})", C.GREEN))
    else:
        log(color(f">>> RUNTIME ERROR (exit code {returncode} | {ms})", C.RED))


# ============================================================
# CLI / MAIN
# ============================================================

def _read_cached_target():
    # type: () -> Optional[str]
    cache = Path(tempfile.gettempdir()) / "cp_target.txt"
    if not cache.is_file():
        return None
    try:
        content = cache.read_text(encoding="utf-8", errors="replace").strip()
    except Exception:
        return None
    if not content:
        return None
    # first non-empty line
    for line in content.splitlines():
        line = line.strip()
        if line:
            return line
    return None


def _parse_args(argv):
    # type: (List[str]) -> Dict[str, Any]
    args = {
        "file": None,  # type: Optional[str]
        "no_pause": False,
        "from_cache": False,
    }
    positional = []  # type: List[str]
    for arg in argv:
        if arg == "--no-pause":
            args["no_pause"] = True
        elif arg == "--from-cache":
            args["from_cache"] = True
        elif arg in ("-h", "--help"):
            args["help"] = True
            return args
        elif arg.startswith("-"):
            raise ValueError(f"Unknown argument: {arg}")
        else:
            positional.append(arg)
    if positional:
        args["file"] = positional[0]
    if len(positional) > 1:
        raise ValueError("Too many positional arguments.")
    return args


def _usage():
    # type: () -> str
    return "Usage: cp-run <source.cpp> [--no-pause] [--from-cache]"


def main(argv=None):
    # type: (Optional[List[str]]) -> int
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _parse_args(argv)
    except ValueError as e:
        log(color(str(e), C.RED))
        log(_usage())
        return 1

    if args.get("help"):
        log(_usage())
        return 0

    file_arg = args["file"]
    if not file_arg and (args["from_cache"] or len(argv) == 0):
        file_arg = _read_cached_target()

    if not file_arg:
        log(color(_usage(), C.RED))
        return 1

    source_path = Path(file_arg).resolve()
    if not source_path.exists() or source_path.suffix.lower() != ".cpp":
        log(color("Error: Invalid .cpp source file.", C.RED))
        return 1

    no_pause = bool(args["no_pause"]) or ("--no-pause" in sys.argv)

    try:
        source = source_path.read_text(encoding="utf-8-sig", errors="replace")
        config, tests = parse_source(source)

        mode_str = config["mode"].upper()
        info = "{0} -O{1}".format(config["standard"], config["optimize"])
        if config["mode"] == "auto":
            info += ", {0} test{1}".format(len(tests), "s" if len(tests) != 1 else "")

        log(
            "{0} {1}  |  {2} {3} {4}".format(
                color("[File]", C.CYAN),
                source_path.name,
                color("[Mode]", C.CYAN),
                mode_str,
                color(f"({info})", C.GRAY),
            )
        )

        with tempfile.TemporaryDirectory(prefix="cp_judge_") as temp_dir:
            binary_name = "solution.exe" if os.name == "nt" else "solution"
            binary_path = Path(temp_dir) / binary_name

            compile_cpp(source_path, binary_path, config)

            if config["mode"] == "auto":
                mode_auto(binary_path, tests, config)
            else:
                mode_manual(binary_path)

    except Exception as error:
        if str(error) != "Compilation failed.":
            log(color(f">>> ERROR: {error}", C.RED))
        return 1
    finally:
        if os.name == "nt" and not os.getenv("CP_NO_PAUSE") and not no_pause:
            try:
                import msvcrt

                print()
                print(color("Press any key to close...", C.GRAY), flush=True)
                msvcrt.getch()
            except (ImportError, OSError, KeyboardInterrupt):
                pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
