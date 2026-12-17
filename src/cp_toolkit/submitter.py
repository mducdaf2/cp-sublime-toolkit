"""Codeforces submitter for cp-toolkit.

Preserves legacy behavior from _legacy_sources/cf_submit.py:
- reads .cpp, extracts handle/URL from header (or URL arg)
- serves one-shot payload on http://127.0.0.1:<port>/getSubmit
- tracks verdict via Codeforces user.status API
- English ANSI output (no BOLD)
"""

import json
import os
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

from .config import load_config, resolve_handle
from .parser import extract_cf_info, extract_handle

# ================= ANSI (no BOLD) =================

class C:
    RESET = "\033[0m"
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    GRAY = "\033[90m"


def _c(text, style):
    # type: (Any, str) -> str
    if os.getenv("NO_COLOR"):
        return str(text)
    return f"{style}{text}{C.RESET}"


# ================= CODEFORCES API =================

def fetch_recent_submissions(handle, count=5, timeout=5):
    # type: (str, int, float) -> Optional[List[Dict[str, Any]]]
    url = f"https://codeforces.com/api/user.status?handle={handle}&from=1&count={count}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("status") == "OK":
                return data.get("result", [])
    except Exception:
        pass
    return None


def format_verdict_name(verdict):
    # type: (str) -> str
    mapping = {
        "OK": "ACCEPTED",
        "WRONG_ANSWER": "WRONG ANSWER",
        "TIME_LIMIT_EXCEEDED": "TIME LIMIT EXCEEDED",
        "MEMORY_LIMIT_EXCEEDED": "MEMORY LIMIT EXCEEDED",
        "RUNTIME_ERROR": "RUNTIME ERROR",
        "COMPILATION_ERROR": "COMPILATION ERROR",
        "IDLENESS_LIMIT_EXCEEDED": "IDLENESS LIMIT EXCEEDED",
        "CHALLENGED": "HACKED",
        "SKIPPED": "SKIPPED",
        "PARTIAL": "PARTIAL",
    }
    return mapping.get(verdict, verdict)


def track_submission(handle, contest_id, problem_idx, baseline_id, submit_start_ts,
                     poll_interval=2.2, track_timeout=120):
    # type: (str, str, str, Optional[int], int, float, float) -> None
    print(_c(f"Waiting for Codeforces to register submission for [{handle}]...", C.GRAY))
    time.sleep(2.2)

    deadline = time.time() + track_timeout
    target_sub_id = None  # type: Optional[int]
    last_status_len = 0

    def print_inline(msg):
        # type: (str) -> None
        nonlocal last_status_len
        pad = " " * max(0, last_status_len - len(msg))
        sys.stdout.write("\r" + msg + pad)
        sys.stdout.flush()
        last_status_len = len(msg)

    while time.time() < deadline:
        subs = fetch_recent_submissions(handle, count=5)
        if subs is None:
            print_inline(_c("Waiting for Codeforces API response...", C.YELLOW))
            time.sleep(poll_interval)
            continue

        matched = None
        for sub in subs:
            if target_sub_id is not None:
                if sub.get("id") == target_sub_id:
                    matched = sub
                    break
            else:
                is_newer = (
                    (baseline_id is not None and sub.get("id", 0) > baseline_id)
                    or (baseline_id is None and sub.get("creationTimeSeconds", 0) >= submit_start_ts - 30)
                )
                prob = sub.get("problem", {})
                same_prob = (
                    str(prob.get("contestId", sub.get("contestId", ""))) == str(contest_id)
                    and str(prob.get("index", "")).upper() == str(problem_idx).upper()
                )
                if is_newer and same_prob:
                    matched = sub
                    target_sub_id = sub.get("id")
                    break

        if not matched:
            print_inline(_c("Waiting for submission to appear...", C.GRAY))
            time.sleep(poll_interval)
            continue

        verdict = matched.get("verdict")
        passed = matched.get("passedTestCount", 0)
        sub_id = matched.get("id")
        testset = matched.get("testset", "")

        if verdict is None or verdict == "TESTING":
            if verdict is None:
                print_inline(_c(f"[#{sub_id}] In queue...", C.YELLOW))
            else:
                print_inline(_c(f"[#{sub_id}] Running (passed: {passed} tests)...", C.YELLOW))
            time.sleep(poll_interval)
            continue

        sys.stdout.write("\r" + " " * (last_status_len + 10) + "\r")
        sys.stdout.flush()

        time_ms = matched.get("timeConsumedMillis", 0)
        mem_kb = matched.get("memoryConsumedBytes", 0) // 1024
        mem_str = f"{mem_kb / 1024.0:.2f} MB" if mem_kb >= 1024 else f"{mem_kb} KB"
        sub_url = f"https://codeforces.com/contest/{contest_id}/submission/{sub_id}"

        if verdict == "OK":
            label = "PRETESTS PASSED" if testset == "PRETESTS" else "ACCEPTED"
            print(_c(f">>> {label}!", C.GREEN) + " " + _c(f"({passed} tests | {time_ms} ms | {mem_str})", C.GREEN))
        elif verdict == "COMPILATION_ERROR":
            print(_c(">>> COMPILATION ERROR!", C.RED))
            print(_c(f"Details: {sub_url}", C.GRAY))
        else:
            v_name = format_verdict_name(verdict)
            print(_c(f">>> {v_name} on test {passed + 1}!", C.RED) + " " + _c(f"({time_ms} ms | {mem_str})", C.RED))
            print(_c(f"Details: {sub_url}", C.GRAY))
        return

    print("\n" + _c(f"Tracking timed out ({int(track_timeout)}s). Please check your browser.", C.YELLOW))


# ================= HTTP HANDOFF =================

def make_submit_handler(payload, sent_event):
    # type: (Dict[str, Any], threading.Event) -> type

    class SubmitHandler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (BaseHTTPRequestHandler API)
            if self.path == "/getSubmit":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()

                if not sent_event.is_set():
                    self.wfile.write(json.dumps(payload).encode("utf-8"))
                    sent_event.set()
                else:
                    self.wfile.write(json.dumps({"empty": True}).encode("utf-8"))
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):  # noqa: A003
            pass

    return SubmitHandler


def serve_payload_once(payload, port, timeout_seconds):
    # type: (Dict[str, Any], int, float) -> bool
    sent_event = threading.Event()
    handler = make_submit_handler(payload, sent_event)
    try:
        server = HTTPServer(("127.0.0.1", port), handler)
    except OSError as e:
        raise RuntimeError(f"Port {port} is already in use by another process.") from e

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    sent_ok = sent_event.wait(timeout=timeout_seconds)
    if sent_ok:
        time.sleep(0.2)
    server.shutdown()
    server.server_close()
    return bool(sent_ok)


# ================= MAIN =================

def _usage():
    # type: () -> str
    return "Usage: submit <filename.cpp> [problem_url]"


def main(argv=None):
    # type: (Optional[List[str]]) -> int
    if os.name == "nt":
        os.system("")

    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 1:
        print(_usage())
        return 1

    filepath = argv[0]
    if not os.path.isfile(filepath) and os.path.isfile(filepath + ".cpp"):
        filepath += ".cpp"

    if not os.path.isfile(filepath):
        print(_c(f"Error: File '{filepath}' not found.", C.RED))
        return 1

    with open(filepath, encoding="utf-8") as f:
        source_code = f.read()

    cfg = load_config()
    header_text = "\n".join(source_code.splitlines()[:40])
    try:
        handle = resolve_handle(extract_handle(header_text), cli_handle=None)
    except ValueError as e:
        print(_c(f"Error: {e}", C.RED))
        return 1

    raw_link_source = argv[1] if len(argv) >= 2 else header_text
    clean_url, problem_name, contest_id, problem_idx = extract_cf_info(raw_link_source)

    if not clean_url or not problem_name or not contest_id or not problem_idx:
        print(_c(f"Error: No valid Codeforces problem URL found in '{filepath}'!", C.RED))
        return 1

    baseline_subs = fetch_recent_submissions(handle, count=1)
    baseline_id = baseline_subs[0]["id"] if baseline_subs else None
    submit_start_ts = int(time.time())

    payload = {
        "empty": False,
        "problemName": problem_name,
        "languageId": int(cfg.get("language_id", 89)),
        "sourceCode": source_code,
        "url": clean_url,
    }

    port = int(cfg.get("port", 27121))
    chrome_timeout = float(cfg.get("chrome_timeout", 8))
    track_timeout = float(cfg.get("track_timeout", 120))
    poll_interval = float(cfg.get("poll_interval", 2.2))
    if poll_interval < 2.0:
        poll_interval = 2.0

    print(_c("[File]", C.CYAN) + " " + os.path.basename(filepath) + "  |  " + _c("[Handle]", C.CYAN) + " " + handle)
    print(_c("[Link]", C.CYAN) + " " + clean_url + f" (Problem {problem_name})")
    print("Sending submission to Chrome...")

    try:
        sent_ok = serve_payload_once(payload, port, chrome_timeout)
    except RuntimeError as e:
        print(_c(f"Error: {e}", C.RED))
        return 1

    if not sent_ok:
        print(_c("Timeout waiting for Chrome. Check your browser extension/tab.", C.RED))
        return 1

    try:
        track_submission(
            handle,
            contest_id,
            problem_idx,
            baseline_id,
            submit_start_ts,
            poll_interval=poll_interval,
            track_timeout=track_timeout,
        )
    except KeyboardInterrupt:
        print("\n" + _c("Tracking stopped.", C.GRAY))

    return 0


if __name__ == "__main__":
    sys.exit(main())
