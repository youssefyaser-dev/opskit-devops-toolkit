"""Access-log analysis for the nginx/Apache 'combined' format, with an optional request time field."""
import math
import re
from collections import Counter, defaultdict
from datetime import datetime

LINE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>[A-Z]+) (?P<path>\S+)[^"]*" '
    r'(?P<status>\d{3}) (?P<bytes>\d+|-)(?: "[^"]*" "[^"]*")?(?: (?P<rt>\d+(?:\.\d+)?))?\s*$')


def parse_line(line):
    m = LINE.match(line)
    if not m:
        return None
    d = m.groupdict()
    try:
        ts = datetime.strptime(d["time"], "%d/%b/%Y:%H:%M:%S %z")
    except ValueError:
        return None
    return {"ip": d["ip"], "ts": ts, "method": d["method"], "path": d["path"].split("?")[0],
            "status": int(d["status"]), "bytes": 0 if d["bytes"] == "-" else int(d["bytes"]),
            "rt": float(d["rt"]) if d["rt"] else None}


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    k = max(0, min(len(sorted_vals) - 1, math.ceil(p / 100 * len(sorted_vals)) - 1))
    return sorted_vals[k]


def analyze(lines, top=8):
    rows, bad = [], 0
    for line in lines:
        if not line.strip():
            continue
        r = parse_line(line)
        if r:
            rows.append(r)
        else:
            bad += 1
    if not rows:
        return {"requests": 0, "unparsed": bad}
    classes = Counter(f"{r['status'] // 100}xx" for r in rows)
    errors = classes["5xx"]
    rts = sorted(r["rt"] for r in rows if r["rt"] is not None)
    per_hour = Counter(r["ts"].strftime("%Y-%m-%d %H:00") for r in rows)
    by_path = defaultdict(lambda: [0, 0, 0.0])
    for r in rows:
        s = by_path[r["path"]]
        s[0] += 1
        s[1] += r["status"] >= 500
        s[2] += r["rt"] or 0
    slow = sorted(((p, v[2] / v[0]) for p, v in by_path.items() if v[2]), key=lambda x: -x[1])[:top]
    return {
        "requests": len(rows), "unparsed": bad,
        "unique_ips": len({r["ip"] for r in rows}),
        "bytes": sum(r["bytes"] for r in rows),
        "status_classes": dict(sorted(classes.items())),
        "error_rate": round(errors / len(rows), 4),
        "p50": percentile(rts, 50), "p95": percentile(rts, 95), "p99": percentile(rts, 99),
        "top_paths": Counter(r["path"] for r in rows).most_common(top),
        "top_errors": Counter(r["path"] for r in rows if r["status"] >= 500).most_common(top),
        "top_ips": Counter(r["ip"] for r in rows).most_common(top),
        "slowest_paths": [(p, round(v, 3)) for p, v in slow],
        "per_hour": dict(sorted(per_hour.items())),
        "first": min(r["ts"] for r in rows).isoformat(), "last": max(r["ts"] for r in rows).isoformat(),
    }
