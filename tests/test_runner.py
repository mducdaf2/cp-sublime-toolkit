import io
import os
import subprocess
from contextlib import redirect_stdout
from pathlib import Path

import cp_toolkit.runner as runner


def test_compile_cpp_compiler_not_found(monkeypatch, tmp_path):
    monkeypatch.setattr(runner.shutil, "which", lambda name: None)
    src = tmp_path / "a.cpp"
    src.write_text("int main(){}", encoding="utf-8")
    out = tmp_path / "a.exe"
    try:
        runner.compile_cpp(src, out, {"compiler": "g++", "standard": "gnu++17", "optimize": "2", "extra_flags": ""})
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "not found in PATH" in str(e)


def test_compile_cpp_failure_reports_stderr(monkeypatch, tmp_path):
    monkeypatch.setattr(runner.shutil, "which", lambda name: "g++")

    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args=args[0], returncode=1, stdout="", stderr="boom")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    src = tmp_path / "a.cpp"
    src.write_text("int main(){}", encoding="utf-8")
    out = tmp_path / "a.exe"

    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            runner.compile_cpp(src, out, {"compiler": "g++", "standard": "gnu++17", "optimize": "2", "extra_flags": ""})
            assert False, "expected RuntimeError"
        except RuntimeError as e:
            assert str(e) == "Compilation failed."
    output = buf.getvalue()
    assert "COMPILATION FAILED" in output
    assert "boom" in output


def test_execute_timeout(monkeypatch, tmp_path):
    def fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=args[0], timeout=kwargs.get("timeout"), output=b"partial", stderr=b"err")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    res = runner.execute(tmp_path / "prog.exe", "1 2\n", 0.1)
    assert res["status"] == "TIME_LIMIT"
    assert res["output"] == "partial"
    assert res["stderr"] == "err"
    assert res["returncode"] is None


def test_mode_auto_ac_wa_tle_rte(monkeypatch):
    tests = [
        {"input": "1\n", "expected": "1"},
        {"input": "2\n", "expected": "2"},
        {"input": "3\n", "expected": "3"},
        {"input": "4\n", "expected": "4"},
    ]
    results = [
        {"status": "OK", "output": "1\n", "stderr": "", "returncode": 0, "time": 0.001},
        {"status": "OK", "output": "nope\n", "stderr": "", "returncode": 0, "time": 0.002},
        {"status": "TIME_LIMIT", "output": "", "stderr": "", "returncode": None, "time": 2.0},
        {"status": "RUNTIME_ERROR", "output": "", "stderr": "segfault", "returncode": 139, "time": 0.003},
    ]

    def fake_execute(binary_path, input_data, timeout):
        return results.pop(0)

    monkeypatch.setattr(runner, "execute", fake_execute)

    buf = io.StringIO()
    with redirect_stdout(buf):
        runner.mode_auto(Path("fake.exe"), tests, {"timeout": 2.0})
    out = buf.getvalue()
    assert "Test #1" in out and "AC" in out
    assert "Test #2" in out and "WA" in out
    assert "Expected" in out and "Actual" in out
    assert "Test #3" in out and "TLE" in out
    assert "Test #4" in out and "RTE" in out
    assert "FAILED: 3/4 tests" in out


def test_main_no_pause_skips_pause_and_uses_cache(monkeypatch, tmp_path):
    # Prepare a fake cpp and cached path; force compile/run to no-op via monkeypatch.
    src = tmp_path / "main.cpp"
    src.write_text("int main(){}", encoding="utf-8")
    cache = tmp_path / "cp_target.txt"
    cache.write_text(str(src) + "\n", encoding="utf-8")

    monkeypatch.setattr(runner, "compile_cpp", lambda *a, **k: None)
    monkeypatch.setattr(runner, "mode_manual", lambda *a, **k: None)
    monkeypatch.setattr(runner, "parse_source", lambda s: ({"mode": "manual", "standard": "gnu++17", "optimize": "2"}, []))

    # Make gettempdir() point to tmp_path so --from-cache reads our file
    monkeypatch.setattr(runner.tempfile, "gettempdir", lambda: str(tmp_path))

    # If pause was attempted on Windows, this would blow up; --no-pause should prevent it.
    if os.name == "nt":
        import msvcrt  # type: ignore

        def boom(*a, **k):
            raise AssertionError("msvcrt.getch should not be called with --no-pause")

        monkeypatch.setattr(msvcrt, "getch", boom)

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = runner.main(["--from-cache", "--no-pause"])
    assert code == 0
    assert "[File]" in buf.getvalue()
    assert "MANUAL" in buf.getvalue()
