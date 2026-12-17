import json
import threading
import urllib.request
from http.server import HTTPServer

import cp_toolkit.submitter as submitter


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_fetch_recent_submissions_success(monkeypatch):
    payload = {"status": "OK", "result": [{"id": 123, "verdict": "OK"}]}

    def fake_urlopen(req, timeout=5):
        assert "user.status?handle=daf_2&from=1&count=5" in req.full_url
        assert timeout == 5
        return _FakeResponse(payload)

    monkeypatch.setattr(submitter.urllib.request, "urlopen", fake_urlopen)
    result = submitter.fetch_recent_submissions("daf_2", count=5)
    assert result == payload["result"]


def test_fetch_recent_submissions_failure_returns_none(monkeypatch):
    def fake_urlopen(req, timeout=5):
        raise OSError("network down")

    monkeypatch.setattr(submitter.urllib.request, "urlopen", fake_urlopen)
    assert submitter.fetch_recent_submissions("daf_2", count=1) is None


def test_format_verdict_name():
    assert submitter.format_verdict_name("OK") == "ACCEPTED"
    assert submitter.format_verdict_name("WRONG_ANSWER") == "WRONG ANSWER"
    assert submitter.format_verdict_name("COMPILATION_ERROR") == "COMPILATION ERROR"
    assert submitter.format_verdict_name("TIME_LIMIT_EXCEEDED") == "TIME LIMIT EXCEEDED"
    assert submitter.format_verdict_name("SOMETHING_ELSE") == "SOMETHING_ELSE"


def test_track_submission_prints_pretests_and_verdicts(monkeypatch, capsys):
    # PRETESTS PASSED case
    responses = [
        [{"id": 10, "contestId": 100, "problem": {"contestId": 100, "index": "A"},
          "verdict": "TESTING", "passedTestCount": 2, "testset": "PRETESTS",
          "timeConsumedMillis": 31, "memoryConsumedBytes": 1024 * 1024}],
        [{"id": 10, "contestId": 100, "problem": {"contestId": 100, "index": "A"},
          "verdict": "OK", "passedTestCount": 5, "testset": "PRETESTS",
          "timeConsumedMillis": 31, "memoryConsumedBytes": 2 * 1024 * 1024}],
    ]

    def fake_fetch(handle, count=5, timeout=5):
        return responses.pop(0) if responses else []

    monkeypatch.setattr(submitter, "fetch_recent_submissions", fake_fetch)
    monkeypatch.setattr(submitter.time, "sleep", lambda s: None)

    submitter.track_submission("daf_2", "100", "A", baseline_id=9, submit_start_ts=0,
                               poll_interval=2.0, track_timeout=5)
    out = capsys.readouterr().out
    assert "PRETESTS PASSED" in out
    assert "5 tests" in out

    # WRONG_ANSWER case
    responses2 = [
        [{"id": 11, "contestId": 100, "problem": {"contestId": 100, "index": "B"},
          "verdict": "WRONG_ANSWER", "passedTestCount": 2, "testset": "TESTS",
          "timeConsumedMillis": 15, "memoryConsumedBytes": 2048}],
    ]
    monkeypatch.setattr(submitter, "fetch_recent_submissions", lambda *a, **k: responses2.pop(0) if responses2 else [])
    submitter.track_submission("daf_2", "100", "B", baseline_id=10, submit_start_ts=0,
                               poll_interval=2.0, track_timeout=5)
    out2 = capsys.readouterr().out
    assert "WRONG ANSWER on test 3" in out2

    # COMPILATION_ERROR case
    responses3 = [
        [{"id": 12, "contestId": 100, "problem": {"contestId": 100, "index": "C"},
          "verdict": "COMPILATION_ERROR", "passedTestCount": 0, "testset": "TESTS",
          "timeConsumedMillis": 0, "memoryConsumedBytes": 0}],
    ]
    monkeypatch.setattr(submitter, "fetch_recent_submissions", lambda *a, **k: responses3.pop(0) if responses3 else [])
    submitter.track_submission("daf_2", "100", "C", baseline_id=11, submit_start_ts=0,
                               poll_interval=2.0, track_timeout=5)
    out3 = capsys.readouterr().out
    assert "COMPILATION ERROR" in out3


def test_http_getsubmit_payload_delivery_ephemeral_port():
    payload = {
        "empty": False,
        "problemName": "A",
        "languageId": 89,
        "sourceCode": "int main(){}",
        "url": "https://codeforces.com/contest/4/problem/A",
    }
    sent_event = threading.Event()
    handler = submitter.make_submit_handler(payload, sent_event)
    server = HTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/getSubmit")
        with urllib.request.urlopen(req, timeout=2) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            assert resp.status == 200
            assert resp.headers.get("Access-Control-Allow-Origin") == "*"
        assert body == payload
        assert sent_event.is_set()

        # Second request should return {"empty": true}
        with urllib.request.urlopen(req, timeout=2) as resp2:
            body2 = json.loads(resp2.read().decode("utf-8"))
        assert body2 == {"empty": True}

        # Unknown path -> 404
        req404 = urllib.request.Request(f"http://127.0.0.1:{port}/nope")
        try:
            urllib.request.urlopen(req404, timeout=2)
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as e:
            assert e.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
