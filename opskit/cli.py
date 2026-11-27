import argparse
import json
import os
import sys
from datetime import datetime

from . import __version__
from .checks import ConfigError, load_config, run_all, to_dicts
from .logs import analyze
from .report import html_report
from .rotate import apply, plan
from .sample import access_log


def _fmt_checks(results):
    w = max(len(r.name) for r in results)
    return "\n".join(f"{'UP  ' if r.ok else 'DOWN'}  {r.name.ljust(w)}  {r.ms:7.1f} ms  {r.detail}" for r in results)


def main(argv=None):
    p = argparse.ArgumentParser(prog="opskit", description="Service checks, log analysis and backup rotation.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="run the checks in a TOML file; exit 1 if any fail")
    c.add_argument("config"); c.add_argument("--json", action="store_true"); c.add_argument("--report")
    l = sub.add_parser("logs", help="analyze an access log")
    l.add_argument("logfile"); l.add_argument("--json", action="store_true"); l.add_argument("--report"); l.add_argument("--top", type=int, default=8)
    l.add_argument("--max-error-rate", type=float, help="exit 1 when the 5xx rate is above this fraction")
    r = sub.add_parser("rotate", help="plan or apply backup retention for a directory")
    r.add_argument("directory"); r.add_argument("--daily", type=int, default=7); r.add_argument("--weekly", type=int, default=4)
    r.add_argument("--monthly", type=int, default=6); r.add_argument("--yearly", type=int, default=0)
    r.add_argument("--delete", action="store_true", help="really delete; without it nothing is touched"); r.add_argument("--report")
    s = sub.add_parser("sample-log"); s.add_argument("out"); s.add_argument("--lines", type=int, default=4000)
    a = p.parse_args(argv)
    now = datetime.now().strftime("Generated %Y-%m-%d %H:%M")
    try:
        if a.cmd == "sample-log":
            access_log(a.out, a.lines); print(f"wrote {a.lines} lines to {a.out}"); return 0
        if a.cmd == "check":
            results = run_all(load_config(a.config))
            print(json.dumps(to_dicts(results), indent=2) if a.json else _fmt_checks(results))
            if a.report:
                open(a.report, "w", encoding="utf-8").write(html_report("Service status", checks=to_dicts(results), generated=now))
            return 0 if all(x.ok for x in results) else 1
        if a.cmd == "logs":
            with open(a.logfile, encoding="utf-8", errors="replace") as fh:
                res = analyze(fh, a.top)
            if a.json:
                print(json.dumps(res, indent=2, default=str))
            elif not res["requests"]:
                print("no parsable requests")
            else:
                print(f"requests {res['requests']}  unique ips {res['unique_ips']}  error rate {res['error_rate'] * 100:.2f}%  p95 {res['p95']}")
                print("status:", " ".join(f"{k}={v}" for k, v in res["status_classes"].items()))
                for path, n in res["top_paths"]:
                    print(f"  {n:6d}  {path}")
            if a.report:
                open(a.report, "w", encoding="utf-8").write(html_report("Traffic report", logs=res, generated=now))
            if a.max_error_rate is not None and res.get("error_rate", 0) > a.max_error_rate:
                return 1
            return 0
        if a.cmd == "rotate":
            names = sorted(n for n in os.listdir(a.directory) if os.path.isfile(os.path.join(a.directory, n)))
            keep, delete, skipped = plan(names, a.daily, a.weekly, a.monthly, a.yearly)
            for n, why in keep.items():
                print("keep  ", n, "(" + ", ".join(why) + ")")
            for n in delete:
                print("delete", n)
            for n in skipped:
                print("skip  ", n, "(no date in name)")
            if a.delete:
                print(f"removed {len(apply(a.directory, delete))} file(s)")
            else:
                print(f"dry run: {len(delete)} file(s) would be deleted; pass --delete to apply")
            if a.report:
                open(a.report, "w", encoding="utf-8").write(html_report("Backup retention", backups=(keep, delete, skipped), generated=now))
            return 0
    except (ConfigError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
