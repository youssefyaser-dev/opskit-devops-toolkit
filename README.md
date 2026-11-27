# OpsKit

Three small operations tools behind one command: service checks, access-log analysis and backup rotation. Each can write a single-file HTML report with light and dark themes that works on a phone. Python standard library only (plus `tomli` on Python 3.10).

![Service status](docs/screenshots/status-light.png)

## Commands

```bash
python -m opskit check examples/checks.toml --report status.html
python -m opskit sample-log examples/access.log
python -m opskit logs examples/access.log --report traffic.html --max-error-rate 0.02
python -m opskit rotate /var/backups/db --daily 7 --weekly 4 --monthly 6          # dry run
python -m opskit rotate /var/backups/db --daily 7 --weekly 4 --monthly 6 --delete # apply
```

Exit codes: `0` fine, `1` a check failed or the error rate is over the limit (usable in cron or CI), `2` bad input or configuration.

### check

Reads a TOML file with `[[check]]` tables and runs them concurrently.

```toml
[defaults]
timeout = 4

[[check]]
name = "API"
url = "https://api.example.com/health"
expect_status = 200      # default 200
contains = "ok"          # optional body text
max_ms = 800             # optional latency limit

[[check]]
name = "Database port"
type = "tcp"
host = "10.0.0.5"
port = 5432
```

### logs

Parses the nginx and Apache combined format, with an optional request time as the last field. Reports request volume, status classes, 5xx rate, p50, p95 and p99 latency, busiest and failing paths, top clients and requests per hour. Lines that do not parse are counted, not silently dropped.

### rotate

Keeps the newest backup of each of the last N days, ISO weeks, months and years, taken from the date in the file name (`2026-11-27` or `20261127`). Files without a date in the name are never touched. Nothing is deleted unless `--delete` is given, and deletion refuses any path outside the target directory.

![Traffic, dark theme](docs/screenshots/traffic-dark.png)

| | |
| --- | --- |
| ![Backup plan](docs/screenshots/backups-light.png) | ![Mobile](docs/screenshots/traffic-mobile.png) |

## Tests

```bash
pip install pytest tomli
python -m pytest
```

The tests start a local HTTP server to cover status, body, latency and unreachable checks, and cover log parsing edge cases, percentile maths, retention planning and the CLI exit codes.
The example log is synthetic, generated from a fixed seed.
