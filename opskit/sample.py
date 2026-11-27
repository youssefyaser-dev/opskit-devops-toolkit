"""Deterministic sample data for demos and tests."""
import random
from datetime import datetime, timedelta, timezone

PATHS = [("/", 30, 0.04), ("/api/products", 22, 0.08), ("/api/orders", 12, 0.22), ("/login", 9, 0.12), ("/static/app.js", 16, 0.01), ("/api/search", 8, 0.35), ("/checkout", 3, 0.5)]


def access_log(path, lines=4000, seed=3):
    rnd = random.Random(seed)
    start = datetime(2026, 11, 20, 0, 0, tzinfo=timezone.utc)
    weights = [p[1] for p in PATHS]
    rows = []
    if True:
        for i in range(lines):
            day = rnd.randrange(2)
            hour = rnd.choices(range(24), [1 + 5 * max(0, 1 - abs(h - 14) / 7) for h in range(24)])[0]
            t = start + timedelta(days=day, hours=hour, seconds=rnd.randrange(3600))
            hour_boost = 1
            p, _, base = rnd.choices(PATHS, weights)[0]
            r = rnd.random()
            status = 500 if r < 0.012 * (3 if p == "/checkout" else 1) else 404 if r < 0.05 else 302 if r < 0.08 else 200
            rt = max(0.004, rnd.gauss(base, base / 3)) * (4 if status == 500 else 1) / (1 if hour_boost == 2 else 1)
            ip = f"203.0.113.{rnd.choices(range(1, 60), [1 / (k + 1) for k in range(59)])[0]}"
            rows.append((t, f'{ip} - - [{t.strftime("%d/%b/%Y:%H:%M:%S +0000")}] "GET {p} HTTP/1.1" {status} {rnd.randrange(300, 40000)} "-" "Mozilla/5.0" {rt:.3f}\n'))
    with open(path, "w") as fh:
        fh.writelines(line for _, line in sorted(rows))
