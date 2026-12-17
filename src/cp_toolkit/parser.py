"""Parsing utilities for cp-toolkit.

Preserves legacy behavior from _legacy_sources/cp_runner.py and _legacy_sources/cf_submit.py.
"""

import re

# ============================================================
# DEFAULT CONFIGURATION (runner)
# ============================================================

DEFAULT_RUNNER_CONFIG = {
    "mode": "auto",
    "timeout": 2,
    "standard": "gnu++17",
    "optimize": "2",
    "compiler": "g++",
    "extra_flags": "",
}


# ============================================================
# SOURCE PARSING (runner)
# ============================================================

def extract_cp_block(source):
    # type: (str) -> str | None
    comments = re.findall(r"/\*(.*?)\*/", source, re.DOTALL)
    for comment in comments:
        if "[CP]" in comment or "[INPUT]" in comment:
            return comment
    return None


def parse_runner_config(content):
    # type: (str) -> dict
    config = DEFAULT_RUNNER_CONFIG.copy()
    match = re.search(
        r"^[ \t]*\[CP\][ \t]*\r?\n(.*?)(?=^[ \t]*\[INPUT\][ \t]*$|\Z)",
        content,
        re.DOTALL | re.MULTILINE,
    )

    if match:
        for line in match.group(1).splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = [part.strip() for part in line.split("=", 1)]
            key = re.sub(r"\(.*?\)", "", key).strip().lower()
            if key in config:
                config[key] = value

    try:
        config["timeout"] = float(config["timeout"])
    except (TypeError, ValueError) as err:
        raise ValueError("Invalid timeout configuration.") from err

    if config["timeout"] <= 0:
        raise ValueError("timeout must be greater than 0.")

    config["mode"] = str(config["mode"]).strip().lower()
    config["standard"] = str(config["standard"]).strip()
    config["optimize"] = str(config["optimize"]).strip()
    config["compiler"] = str(config["compiler"]).strip()
    config["extra_flags"] = str(config["extra_flags"]).strip()
    return config


def parse_tests(content):
    # type: (str) -> list[dict[str, str]]
    pattern = (
        r"^[ \t]*\[INPUT\][ \t]*\r?\n"
        r"(.*?)"
        r"^[ \t]*\[OUTPUT\][ \t]*\r?\n"
        r"(.*?)"
        r"(?=^[ \t]*\[INPUT\][ \t]*$|\Z)"
    )
    matches = re.findall(pattern, content, re.DOTALL | re.MULTILINE)
    return [
        {"input": inp.strip("\r\n"), "expected": expected.strip("\r\n")}
        for inp, expected in matches
    ]


def parse_source(source):
    # type: (str) -> tuple[dict, list[dict[str, str]]]
    content = extract_cp_block(source)
    if content is None:
        config = DEFAULT_RUNNER_CONFIG.copy()
        config["mode"] = "manual"
        return config, []

    config = parse_runner_config(content)
    tests = parse_tests(content)

    if config["mode"] not in ("auto", "manual"):
        raise ValueError("Unknown mode: {0}".format(config["mode"]))
    if not tests:
        config["mode"] = "manual"

    return config, tests


# ============================================================
# OUTPUT COMPARISON (runner)
# ============================================================

def normalize(text):
    # type: (str) -> str
    return " ".join(text.split())


def compare_output(actual, expected):
    # type: (str, str) -> bool
    return normalize(actual) == normalize(expected)


# ============================================================
# CODEFORCES METADATA (submitter)
# ============================================================

def extract_handle(text):
    # type: (str) -> str | None
    m = re.search(r"Codeforces\s*:\s*([A-Za-z0-9_.-]+)", text, re.IGNORECASE)
    return m.group(1) if m else None


def extract_cf_info(text):
    # type: (str) -> tuple[str | None, str | None, str | None, str | None]
    m_line = re.search(r"Link\s*problem\s*:\s*(https?://\S+)", text, re.IGNORECASE)
    target = m_line.group(1) if m_line else text

    m_contest = re.search(
        r"https?://(?:[a-z0-9-]+\.)?codeforces\.com/contest/(\d+)/problem/([A-Za-z0-9]+)",
        target,
    )
    if m_contest:
        cid, idx = m_contest.groups()
        return "https://codeforces.com/contest/{0}/problem/{1}".format(cid, idx), idx, cid, idx

    m_prob = re.search(
        r"https?://(?:[a-z0-9-]+\.)?codeforces\.com/problemset/problem/(\d+)/([A-Za-z0-9]+)",
        target,
    )
    if m_prob:
        cid, idx = m_prob.groups()
        return (
            "https://codeforces.com/problemset/problem/{0}/{1}".format(cid, idx),
            "{0}{1}".format(cid, idx),
            cid,
            idx,
        )

    return None, None, None, None
