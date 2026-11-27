"""Single-file HTML status report: light and dark themes, responsive, no external assets."""
from html import escape

CSS = """
:root{--bg:#f6f7fb;--card:#fff;--ink:#141a2a;--mut:#667089;--line:#e7eaf2;--acc:#4f46e5;--ok:#12a150;--bad:#e5484d;--warn:#f5a524;--chip:#eef0ff}
:root[data-theme=dark]{--bg:#0d1017;--card:#151a24;--ink:#e8ecf6;--mut:#8b95ad;--line:#232a39;--acc:#8b93ff;--ok:#3ddc84;--bad:#ff6369;--warn:#ffc53d;--chip:#1e2440}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0d1017;--card:#151a24;--ink:#e8ecf6;--mut:#8b95ad;--line:#232a39;--acc:#8b93ff;--ok:#3ddc84;--bad:#ff6369;--warn:#ffc53d;--chip:#1e2440}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 Inter,ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:32px 20px 60px}header{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:26px}
h1{font-size:26px;letter-spacing:-.02em;margin:0}.sub{color:var(--mut);font-size:13px;margin-top:2px}h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--mut);margin:34px 0 12px}
button{background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:8px 12px;font:inherit;cursor:pointer}
.grid{display:grid;gap:14px}.g4{grid-template-columns:repeat(4,1fr)}.g2{grid-template-columns:1fr 1fr}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;box-shadow:0 1px 2px #0000000a}
.k{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.06em}.v{font-size:28px;font-weight:700;letter-spacing:-.02em;margin-top:4px}.v small{font-size:14px;color:var(--mut);font-weight:500}
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:99px;font-size:12px;font-weight:600}.pill:before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
.up{color:var(--ok);background:color-mix(in srgb,var(--ok) 14%,transparent)}.down{color:var(--bad);background:color-mix(in srgb,var(--bad) 14%,transparent)}
table{width:100%;border-collapse:collapse}td,th{padding:11px 8px;text-align:left;border-bottom:1px solid var(--line)}tr:last-child td{border:0}th{font-size:12px;color:var(--mut);font-weight:600}.n{text-align:right;font-variant-numeric:tabular-nums}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px}.mut{color:var(--mut)}
.bars{display:flex;align-items:flex-end;gap:3px;height:110px}.bars i{flex:1;background:var(--acc);border-radius:4px 4px 0 0;min-height:2px;opacity:.85}.bars i:hover{opacity:1}
.stack{display:flex;height:14px;border-radius:99px;overflow:hidden;background:var(--line)}.stack b{display:block}.legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:10px;font-size:13px;color:var(--mut)}.legend span:before{content:"";display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:6px;background:var(--c)}
.keep{background:var(--chip);color:var(--acc);padding:2px 8px;border-radius:6px;font-size:12px;margin-right:4px}.del{color:var(--bad)}
@media(max-width:820px){.g4{grid-template-columns:1fr 1fr}.g2{grid-template-columns:1fr}}@media(max-width:480px){.g4{grid-template-columns:1fr}.v{font-size:24px}}
"""

JS = "const r=document.documentElement,b=document.getElementById('t');b.onclick=()=>{const d=(r.dataset.theme||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'))==='dark';r.dataset.theme=d?'light':'dark'}"


def _n(x):
    return f"{x:,}"


def _size(b):
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024 or u == "GB":
            return f"{b:.0f} {u}" if u == "B" else f"{b:.1f} {u}"
        b /= 1024


def html_report(title, checks=None, logs=None, backups=None, generated=""):
    out = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>{CSS}</style></head><body><div class="wrap">',
           f'<header><div><h1>{escape(title)}</h1><div class="sub">{escape(generated)}</div></div><button id="t" type="button">Light / dark</button></header>']
    if checks is not None:
        up = sum(1 for c in checks if c["ok"])
        avg = sum(c["ms"] for c in checks) / len(checks) if checks else 0
        out.append(f'<div class="grid g4"><div class="card"><div class="k">Services</div><div class="v">{len(checks)}</div></div><div class="card"><div class="k">Healthy</div><div class="v" style="color:var(--ok)">{up}</div></div>'
                   f'<div class="card"><div class="k">Failing</div><div class="v" style="color:{"var(--bad)" if len(checks) - up else "var(--ink)"}">{len(checks) - up}</div></div><div class="card"><div class="k">Average response</div><div class="v">{avg:.0f}<small> ms</small></div></div></div>')
        rows = "".join(f'<tr><td><b>{escape(c["name"])}</b><div class="mut mono">{escape(c["target"])}</div></td><td><span class="pill {"up" if c["ok"] else "down"}">{"Up" if c["ok"] else "Down"}</span></td><td class="mut">{escape(c["detail"])}</td><td class="n mono">{c["ms"]:.0f} ms</td></tr>' for c in checks)
        out.append(f'<h2>Services</h2><div class="card"><table><tr><th>Service</th><th>Status</th><th>Detail</th><th class="n">Time</th></tr>{rows}</table></div>')
    if logs and logs.get("requests"):
        L = logs
        p95 = '-' if L['p95'] is None else f"{L['p95'] * 1000:.0f}"
        out.append(f'<h2>Traffic</h2><div class="grid g4"><div class="card"><div class="k">Requests</div><div class="v">{_n(L["requests"])}</div></div><div class="card"><div class="k">Error rate (5xx)</div><div class="v">{L["error_rate"] * 100:.2f}<small> %</small></div></div>'
                   f'<div class="card"><div class="k">p95 latency</div><div class="v">{p95}<small> ms</small></div></div><div class="card"><div class="k">Transferred</div><div class="v">{_size(L["bytes"])}</div></div></div>')
        hours = list(L["per_hour"].values()); mx = max(hours)
        bars = "".join(f'<i style="height:{v / mx * 100:.0f}%" title="{escape(h)}: {v}"></i>' for h, v in L["per_hour"].items())
        colors = {"2xx": "var(--ok)", "3xx": "var(--acc)", "4xx": "var(--warn)", "5xx": "var(--bad)"}
        stack = "".join(f'<b style="width:{v / L["requests"] * 100:.2f}%;background:{colors.get(k, "var(--mut)")}"></b>' for k, v in L["status_classes"].items())
        legend = "".join(f'<span style="--c:{colors.get(k, "var(--mut)")}">{k} {_n(v)}</span>' for k, v in L["status_classes"].items())
        out.append(f'<div class="grid g2" style="margin-top:14px"><div class="card"><div class="k">Requests per hour</div><div class="bars" style="margin-top:14px">{bars}</div></div><div class="card"><div class="k">Status codes</div><div class="stack" style="margin-top:22px">{stack}</div><div class="legend">{legend}</div></div></div>')
        def tbl(rows, head):
            return f'<table><tr><th>{head}</th><th class="n">Count</th></tr>' + "".join(f'<tr><td class="mono">{escape(str(p))}</td><td class="n">{_n(c)}</td></tr>' for p, c in rows) + "</table>"
        out.append(f'<div class="grid g2" style="margin-top:14px"><div class="card"><div class="k">Top paths</div>{tbl(L["top_paths"], "Path")}</div><div class="card"><div class="k">Paths with server errors</div>{tbl(L["top_errors"], "Path") if L["top_errors"] else "<p class=mut>None.</p>"}</div></div>')
    if backups:
        keep, delete, skipped = backups
        rows = "".join(f'<tr><td class="mono">{escape(n)}</td><td>{"".join(f"<span class=keep>{l}</span>" for l in labels)}</td><td>Keep</td></tr>' for n, labels in keep.items())
        rows += "".join(f'<tr><td class="mono del">{escape(n)}</td><td></td><td class="del">Delete</td></tr>' for n in delete[:8])
        if len(delete) > 8:
            rows += f'<tr><td class="mut" colspan="3">and {len(delete) - 8} more to delete</td></tr>'
        out.append(f'<h2>Backup retention plan</h2><div class="card"><table><tr><th>File</th><th>Why kept</th><th>Action</th></tr>{rows}</table></div>')
    out.append(f"</div><script>{JS}</script></body></html>")
    return "".join(out)
