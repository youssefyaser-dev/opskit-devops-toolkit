import http.server, os, socket, threading
import pytest
from opskit.checks import ConfigError, load_config, run_all, run_check
from opskit.logs import analyze, parse_line, percentile
from opskit.rotate import apply, plan, stamp_of
from opskit.report import html_report
from opskit.sample import access_log
from opskit.cli import main


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            body = b"all systems nominal"; self.send_response(200)
        elif self.path == "/slow":
            import time; time.sleep(0.3); body = b"late"; self.send_response(200)
        else:
            body = b"nope"; self.send_response(503)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass


@pytest.fixture(scope="module")
def server():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}", s.server_address[1]
    s.shutdown()


def test_http_checks(server):
    url, _ = server
    assert run_check({"name": "a", "url": url + "/ok", "contains": "nominal"}).ok
    r = run_check({"name": "b", "url": url + "/ok", "contains": "missing"}); assert not r.ok and "missing" in r.detail
    r = run_check({"name": "c", "url": url + "/down"}); assert not r.ok and "503" in r.detail
    assert run_check({"name": "d", "url": url + "/down", "expect_status": 503}).ok
    r = run_check({"name": "e", "url": url + "/slow", "max_ms": 50}); assert not r.ok and "slower" in r.detail


def test_tcp_and_unreachable(server):
    _, port = server
    assert run_check({"name": "t", "type": "tcp", "host": "127.0.0.1", "port": port}).ok
    s = socket.socket(); s.bind(("127.0.0.1", 0)); free = s.getsockname()[1]; s.close()
    assert not run_check({"name": "t", "type": "tcp", "host": "127.0.0.1", "port": free, "timeout": 1}).ok
    assert not run_check({"name": "h", "url": f"http://127.0.0.1:{free}/", "timeout": 1}).ok


def test_run_all_keeps_order_and_runs_concurrently(server):
    url, _ = server
    cfg = {"check": [{"name": f"s{i}", "url": url + "/slow"} for i in range(6)]}
    import time; t = time.time(); res = run_all(cfg); assert time.time() - t < 1.4
    assert [r.name for r in res] == [f"s{i}" for i in range(6)]


def write(tmp, text):
    p = tmp / "c.toml"; p.write_text(text); return str(p)


def test_config_validation(tmp_path):
    for bad in ["", "[[check]]\nname='a'\ntype='ftp'", "[[check]]\nname='a'\nurl='ftp://x'", "[[check]]\nname='a'\ntype='tcp'\nhost='h'",
                "[[check]]\nname='a'\nurl='http://x'\n[[check]]\nname='a'\nurl='http://y'", "not toml ["]:
        with pytest.raises(ConfigError):
            load_config(write(tmp_path, bad))
    assert load_config(write(tmp_path, "[[check]]\nname='a'\nurl='http://x'"))["check"][0]["name"] == "a"


LINE = '203.0.113.9 - - [20/Nov/2026:10:15:02 +0000] "GET /api/x?id=4 HTTP/1.1" 500 1234 "-" "curl/8" 0.250'


def test_parse_line_variants():
    r = parse_line(LINE); assert (r["path"], r["status"], r["bytes"], r["rt"]) == ("/api/x", 500, 1234, 0.25)
    r = parse_line('1.2.3.4 - - [20/Nov/2026:10:15:02 +0200] "POST /a HTTP/1.1" 204 -'); assert r["bytes"] == 0 and r["rt"] is None
    assert r["ts"].utcoffset().total_seconds() == 7200
    assert parse_line("garbage") is None and parse_line(LINE.replace("20/Nov", "99/Nov")) is None


def test_percentile():
    v = sorted(range(1, 101)); assert percentile(v, 50) == 50 and percentile(v, 95) == 95 and percentile(v, 100) == 100
    assert percentile([], 50) is None and percentile([7], 99) == 7


def test_analyze_counts_and_unparsed():
    lines = [LINE, LINE.replace("500", "200"), LINE.replace("500", "404"), "junk", ""]
    a = analyze(lines)
    assert a["requests"] == 3 and a["unparsed"] == 1 and a["status_classes"] == {"2xx": 1, "4xx": 1, "5xx": 1}
    assert a["error_rate"] == 0.3333 and a["top_errors"] == [("/api/x", 1)] and a["bytes"] == 3702
    assert analyze(["x"]) == {"requests": 0, "unparsed": 1}


def test_stamp_and_plan():
    assert stamp_of("db-20260105.tar") .isoformat() == "2026-01-05" and stamp_of("db-2026-02-30.tar") is None and stamp_of("x") is None
    from datetime import date, timedelta
    names = [f"b-{(date(2026, 11, 27) - timedelta(days=i)).isoformat()}.gz" for i in range(120)] + ["readme.txt"]
    keep, delete, skipped = plan(names, daily=3, weekly=2, monthly=2)
    assert list(keep)[:3] == ["b-2026-11-27.gz", "b-2026-11-26.gz", "b-2026-11-25.gz"]
    assert skipped == ["readme.txt"] and "readme.txt" not in delete
    assert set(keep) | set(delete) == set(names) - {"readme.txt"} and not set(keep) & set(delete)
    assert "daily" in keep["b-2026-11-27.gz"] and any("monthly" in v for v in keep.values())


def test_plan_zero_limits_keeps_nothing_and_empty():
    assert plan(["a-2026-01-01"], 0, 0, 0)[0] == {} and plan([]) == ({}, [], [])


def test_apply_only_deletes_inside_directory(tmp_path):
    (tmp_path / "a-2026-01-01.gz").write_text("x"); outside = tmp_path.parent / "keepme.txt"; outside.write_text("x")
    assert apply(str(tmp_path), ["a-2026-01-01.gz", "../keepme.txt", "missing"]) == ["a-2026-01-01.gz"] and outside.exists()


def test_report_escapes():
    html = html_report("<b>x</b>", checks=[{"name": "<script>", "kind": "http", "target": "t", "ok": False, "ms": 1.0, "detail": "<i>"}])
    assert "<script>alert" not in html and "&lt;script&gt;" in html and "&lt;b&gt;x" in html and "<script src" not in html


def test_cli_flows(tmp_path, server, capsys):
    url, _ = server
    cfg = write(tmp_path, f"[[check]]\nname='ok'\nurl='{url}/ok'\n")
    assert main(["check", cfg, "--report", str(tmp_path / "r.html")]) == 0 and (tmp_path / "r.html").exists()
    assert main(["check", write(tmp_path, f"[[check]]\nname='bad'\nurl='{url}/down'\n")]) == 1
    assert main(["check", str(tmp_path / "none.toml")]) == 2
    log = str(tmp_path / "a.log"); access_log(log, 500)
    assert main(["logs", log, "--json"]) == 0 and main(["logs", log, "--max-error-rate", "0.0001"]) == 1
    bk = tmp_path / "bk"; bk.mkdir()
    for d in range(1, 15): (bk / f"x-2026-11-{d:02d}.gz").write_text("x")
    assert main(["rotate", str(bk), "--daily", "3", "--weekly", "0", "--monthly", "0"]) == 0 and len(os.listdir(bk)) == 14
    assert main(["rotate", str(bk), "--daily", "3", "--weekly", "0", "--monthly", "0", "--delete"]) == 0 and len(os.listdir(bk)) == 3
