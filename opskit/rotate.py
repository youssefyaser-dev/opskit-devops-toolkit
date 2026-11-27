"""Backup retention: keep the newest N daily, weekly, monthly and yearly backups; plan first, delete only on request."""
import os
import re
from datetime import datetime, date

STAMP = re.compile(r"(\d{4})-?(\d{2})-?(\d{2})")


def stamp_of(name):
    m = STAMP.search(name)
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def plan(names, daily=7, weekly=4, monthly=6, yearly=0):
    """Return (keep, delete, skipped). Within each period the newest backup wins. Names without a date are skipped, never deleted."""
    dated = sorted(((stamp_of(n), n) for n in names if stamp_of(n)), reverse=True)
    skipped = sorted(n for n in names if not stamp_of(n))
    keep = {}
    def take(key_fn, limit, label):
        seen = []
        for d, n in dated:
            k = key_fn(d)
            if k in seen:
                continue
            if len(seen) >= limit:
                break
            seen.append(k)
            keep.setdefault(n, []).append(label)
    take(lambda d: d, daily, "daily")
    take(lambda d: d.isocalendar()[:2], weekly, "weekly")
    take(lambda d: (d.year, d.month), monthly, "monthly")
    take(lambda d: d.year, yearly, "yearly")
    delete = [n for _, n in dated if n not in keep]
    return {n: keep[n] for _, n in dated if n in keep}, delete, skipped


def apply(directory, delete):
    removed = []
    for n in delete:
        p = os.path.join(directory, n)
        if os.path.isfile(p) and os.path.dirname(os.path.realpath(p)) == os.path.realpath(directory):
            os.remove(p)
            removed.append(n)
    return removed
