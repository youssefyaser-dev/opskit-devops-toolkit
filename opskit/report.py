"""Single-file HTML status report: light and dark themes, responsive, only an optional web font link."""
from html import escape

CSS = """
:root{--bg:#f2f5f3;--card:#fff;--ink:#0d1a14;--mut:#5f7268;--line:#dbe5df;--acc:#00a35c;--ok:#00a35c;--bad:#e5484d;--warn:#d98a00;--chip:#e3f6ec;--glow:#00a35c22;--grid:#0d1a140a}
:root[data-theme=dark],:root:not([data-theme=light]){--bg:#070b09;--card:#0d1511;--ink:#dff5e8;--mut:#76907f;--line:#1a2a21;--acc:#2dff8a;--ok:#2dff8a;--bad:#ff5c63;--warn:#ffc53d;--chip:#0f2a1c;--glow:#2dff8a22;--grid:#2dff8a08}
*{box-sizing:border-box}body{margin:0;background:var(--bg);background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px),radial-gradient(60% 40% at 80% -10%,var(--glow),transparent);background-size:32px 32px,32px 32px,auto;color:var(--ink);font:14px/1.55 'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,monospace;-webkit-font-smoothing:antialiased}
.wrap{max-width:1100px;margin:0 auto;padding:30px 20px 60px}header{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:26px;padding-bottom:18px;border-bottom:1px solid var(--line)}
.logo{display:flex;align-items:center;gap:12px}.logo i{width:38px;height:38px;border:1px solid var(--acc);border-radius:10px;display:grid;place-items:center;color:var(--acc);font-style:normal;font-weight:800;box-shadow:0 0 18px var(--glow),inset 0 0 12px var(--glow)}
h1{font:700 24px 'Space Grotesk','JetBrains Mono',sans-serif;letter-spacing:-.02em;margin:0}.sub{color:var(--mut);font-size:12px;margin-top:2px}.sub:before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--ok);margin-right:8px;box-shadow:0 0 8px var(--ok);animation:blink 2s infinite}@keyframes blink{50%{opacity:.35}}
h2{font-size:12px;text-transform:uppercase;letter-spacing:.18em;color:var(--mut);margin:36px 0 12px}h2:before{content:"// ";color:var(--acc)}
button{background:var(--card);color:var(--acc);border:1px solid var(--line);border-radius:8px;padding:8px 12px;font:inherit;font-size:12px;cursor:pointer}button:hover{border-color:var(--acc);box-shadow:0 0 12px var(--glow)}
.grid{display:grid;gap:14px}.g4{grid-template-columns:repeat(4,1fr)}.g2{grid-template-columns:1fr 1fr}
.card{background:linear-gradient(180deg,color-mix(in srgb,var(--card) 92%,var(--acc)),var(--card));border:1px solid var(--line);border-radius:12px;padding:18px 20px;position:relative}.card:before{content:"";position:absolute;left:12px;right:12px;top:-1px;height:1px;background:linear-gradient(90deg,transparent,var(--acc),transparent);opacity:.5}
.k{font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.14em}.v{font:700 32px 'Space Grotesk','JetBrains Mono',sans-serif;letter-spacing:-.02em;margin-top:6px}.v small{font:500 13px 'JetBrains Mono',monospace;color:var(--mut)}
.pill{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;border:1px solid}.pill:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor;box-shadow:0 0 8px currentColor}
.up{color:var(--ok);background:color-mix(in srgb,var(--ok) 10%,transparent);border-color:color-mix(in srgb,var(--ok) 40%,transparent)}.down{color:var(--bad);background:color-mix(in srgb,var(--bad) 10%,transparent);border-color:color-mix(in srgb,var(--bad) 45%,transparent)}
table{width:100%;border-collapse:collapse}td,th{padding:11px 8px;text-align:left;border-bottom:1px solid var(--line)}tr:last-child td{border:0}th{font-size:11px;color:var(--mut);font-weight:600;text-transform:uppercase;letter-spacing:.1em}.n{text-align:right;font-variant-numeric:tabular-nums}tbody tr:hover td{background:var(--glow)}
.mono{font-size:12.5px}.mut{color:var(--mut)}
.bars{display:flex;align-items:flex-end;gap:3px;height:120px}.bars i{flex:1;background:linear-gradient(180deg,var(--acc),color-mix(in srgb,var(--acc) 15%,transparent));border-radius:3px 3px 0 0;min-height:2px;box-shadow:0 0 10px var(--glow)}.bars i:hover{filter:brightness(1.4)}
.stack{display:flex;height:14px;border-radius:4px;overflow:hidden;background:var(--line);gap:2px}.stack b{display:block}.legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px;font-size:12px;color:var(--mut)}.legend span:before{content:"";display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;background:var(--c);box-shadow:0 0 6px var(--c)}
.keep{background:var(--chip);color:var(--acc);padding:2px 8px;border-radius:5px;font-size:11px;margin-right:4px;border:1px solid color-mix(in srgb,var(--acc) 30%,transparent)}.del{color:var(--bad)}
@media(max-width:820px){.g4{grid-template-columns:1fr 1fr}.g2{grid-template-columns:1fr}}@media(max-width:480px){.g4{grid-template-columns:1fr}.v{font-size:26px}}
"""

JS = "const r=document.documentElement,b=document.getElementById('t');b.onclick=()=>{const d=(r.dataset.theme||'dark')==='dark';r.dataset.theme=d?'light':'dark'}"


def _n(x):
    return f"{x:,}"


def _size(b):
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024 or u == "GB":
            return f"{b:.0f} {u}" if u == "B" else f"{b:.1f} {u}"
        b /= 1024


def html_report(title, checks=None, logs=None, backups=None, generated=""):
    out = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet"><style>{CSS}</style></head><body><div class="wrap">',
           f'<header><div class="logo"><i>&gt;_</i><div><h1>{escape(title)}</h1><div class="sub">{escape(generated)}</div></div></div><button id="t" type="button">Light / dark</button></header>']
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
