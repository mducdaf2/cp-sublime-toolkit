from pathlib import Path

from cp_toolkit.parser import (
    compare_output,
    extract_cf_info,
    extract_handle,
    normalize,
    parse_source,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_problem.cpp"


def test_parse_source_extracts_config_and_tests():
    source = FIXTURE.read_text(encoding="utf-8")
    config, tests = parse_source(source)

    assert config["mode"] == "auto"
    assert config["timeout"] == 2.0
    assert config["standard"] == "gnu++17"
    assert len(tests) == 2
    assert tests[0]["input"] == "8"
    assert tests[0]["expected"] == "YES"
    assert tests[1]["input"] == "5"
    assert tests[1]["expected"] == "NO"


def test_parse_source_manual_when_no_tests_or_no_cp_block():
    no_tests = """
/*
[CP]
mode = auto
timeout = 1
*/
int main() {}
"""
    config, tests = parse_source(no_tests)
    assert config["mode"] == "manual"
    assert tests == []

    no_block = "int main() { return 0; }"
    config2, tests2 = parse_source(no_block)
    assert config2["mode"] == "manual"
    assert tests2 == []


def test_extract_cf_info_contest_and_problemset_urls():
    contest_text = "// Link problem: https://codeforces.com/contest/4/problem/A?locale=en"
    url, name, contest_id, idx = extract_cf_info(contest_text)
    assert url == "https://codeforces.com/contest/4/problem/A"
    assert name == "A"
    assert contest_id == "4"
    assert idx == "A"

    problemset_text = "https://codeforces.com/problemset/problem/50/A"
    url2, name2, contest_id2, idx2 = extract_cf_info(problemset_text)
    assert url2 == "https://codeforces.com/problemset/problem/50/A"
    assert name2 == "50A"
    assert contest_id2 == "50"
    assert idx2 == "A"


def test_extract_handle_and_compare_helpers():
    header = """
    - Author: Someone
    - Codeforces: daf_2
    """
    assert extract_handle(header) == "daf_2"
    assert extract_handle("no handle here") is None

    assert normalize("  1   2\n3\t") == "1 2 3"
    assert compare_output("YES\n", "  YES  ")
    assert not compare_output("YES", "NO")
