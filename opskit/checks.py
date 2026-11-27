"""Service checks: HTTP and TCP, run concurrently, configured with a TOML file."""
import socket
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, asdict

try:
    import tomllib
except ImportError:  # Python 3.10
    import tomli as tomllib


class ConfigError(ValueError):
    pass


@dataclass
class Result:
    name: str
    kind: str
    target: str
    ok: bool
    ms: float
    detail: str


def load_config(path):
    with open(path, "rb") as fh:
        try:
            cfg = tomllib.load(fh)
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"invalid TOML: {exc}") from exc
    checks = cfg.get("check")
    if not isinstance(checks, list) or not checks:
        raise ConfigError("config needs at least one [[check]] table")
    seen = set()
    for c in checks:
        name = c.get("name")
        if not name or name in seen:
            raise ConfigError(f"check names must be present and unique: {name!r}")
        seen.add(name)
        kind = c.get("type", "http")
        if kind == "http" and not str(c.get("url", "")).startswith(("http://", "https://")):
            raise ConfigError(f"{name}: http check needs an http(s) url")
        if kind == "tcp" and not (c.get("host") and isinstance(c.get("port"), int)):
            raise ConfigError(f"{name}: tcp check needs host and integer port")
        if kind not in ("http", "tcp"):
            raise ConfigError(f"{name}: unknown type {kind!r}")
    return cfg


def run_check(c, default_timeout=5.0):
    timeout = float(c.get("timeout", default_timeout))
    kind = c.get("type", "http")
    start = time.perf_counter()
    try:
        if kind == "tcp":
            target = f"{c['host']}:{c['port']}"
            with socket.create_connection((c["host"], c["port"]), timeout=timeout):
                pass
            return Result(c["name"], kind, target, True, _ms(start), "connected")
        target = c["url"]
        req = urllib.request.Request(target, headers={"User-Agent": "opskit/1.0"})
        expect = int(c.get("expect_status", 200))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status, body = resp.status, resp.read(65536).decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            status, body = exc.code, ""
        if status != expect:
            return Result(c["name"], kind, target, False, _ms(start), f"status {status}, expected {expect}")
        needle = c.get("contains")
        if needle and needle not in body:
            return Result(c["name"], kind, target, False, _ms(start), f"body missing {needle!r}")
        slow = c.get("max_ms")
        if slow and _ms(start) > float(slow):
            return Result(c["name"], kind, target, False, _ms(start), f"slower than {slow} ms")
        return Result(c["name"], kind, target, True, _ms(start), f"status {status}")
    except (OSError, urllib.error.URLError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        return Result(c["name"], kind, c.get("url") or f"{c.get('host')}:{c.get('port')}", False, _ms(start), str(reason))


def _ms(start):
    return round((time.perf_counter() - start) * 1000, 1)


def run_all(cfg, workers=8):
    defaults = cfg.get("defaults", {})
    timeout = float(defaults.get("timeout", 5.0))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda c: run_check(c, timeout), cfg["check"]))
    return results


def to_dicts(results):
    return [asdict(r) for r in results]
