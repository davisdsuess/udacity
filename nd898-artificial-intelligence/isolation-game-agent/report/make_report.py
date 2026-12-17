"""Build report.pdf from experiments/results/*.json and report/analysis.md.

    python report/make_report.py
    sh report/html2pdf.sh "$PWD/report/report.html" "$PWD/report.pdf"

Needs matplotlib and markdown (not part of the project's runtime).
"""
import base64
import io
import json
import math
import re
from pathlib import Path

import markdown
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "experiments" / "results"


def wilson(k, n, z=1.96):
    """95 % Wilson score interval for k successes in n trials."""
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def blocks(logfile):
    """Wins per block (normal games, fair games) from a run_match progress log."""
    text = (RES / logfile).read_text()
    return [(b.count("+"), len(b)) for b in re.findall(r"Running \d+ games:\n([+-]+)", text)]


base = json.loads((RES / "winrate_minimax_150ms_baseline.json").read_text())["baseline"]
cust = json.loads((RES / "winrate_minimax_150ms_custom.json").read_text())["custom"]
h2h = json.loads((RES / "headtohead_150ms.json").read_text())
depth = json.loads((RES / "depth_150ms.json").read_text())

rows = [
    ("Baseline (#my_moves − #opponent_moves) vs. MINIMAX", base["wins"], base["games"], blocks("log_winrate_baseline.txt")),
    ("Custom (territory heuristic) vs. MINIMAX", cust["wins"], cust["games"], blocks("log_winrate_custom.txt")),
    ("Custom vs. Baseline (head-to-head)", h2h["custom_wins"], h2h["games"], blocks("log_headtohead.txt")),
]

table = ["<table><tr><th>Experiment (fair matches, 50 rounds, 150 ms per move)</th><th>Wins / games</th>"
         "<th>Win rate</th><th>95 % CI</th><th>Normal games</th><th>Fair (swapped) games</th></tr>"]
for name, k, n, bl in rows:
    lo, hi = wilson(k, n)
    table.append(f"<tr><td>{name}</td><td>{k} / {n}</td><td>{k / n:.1%}</td><td>{lo:.1%} – {hi:.1%}</td>"
                 f"<td>{bl[0][0]} / {bl[0][1]}</td><td>{bl[1][0]} / {bl[1][1]}</td></tr>")
table.append("</table>")

depth_table = ["<table><tr><th>Agent</th><th>Moves searched</th><th>Median depth</th><th>Mean depth</th>"
               "<th>Min</th><th>Max</th></tr>"]
for name in ("baseline", "custom"):
    d = depth[name]
    depth_table.append(f"<tr><td>{name}</td><td>{d['moves']}</td><td>{float(d['median']):g}</td><td>{d['mean']}</td>"
                       f"<td>{d['min']}</td><td>{d['max']}</td></tr>")
depth_table.append("</table>")

fig, ax = plt.subplots(figsize=(8, 3.2))
labels = ["Baseline vs. MINIMAX", "Custom vs. MINIMAX", "Custom vs. Baseline"]
rates = [k / n for _, k, n, _ in rows]
errs = [[r - wilson(k, n)[0] for r, (_, k, n, _) in zip(rates, rows)],
        [wilson(k, n)[1] - r for r, (_, k, n, _) in zip(rates, rows)]]
ax.barh(labels, rates, xerr=errs, color=["#9e9e9e", "#4f81bd", "#4f81bd"], capsize=4)
ax.axvline(0.5, color="black", linestyle="--", linewidth=1)
for i, (r, (_, k, n, _)) in enumerate(zip(rates, rows)):
    ax.text(wilson(k, n)[1] + 0.02, i, f"{r:.1%}", va="center")
ax.set_xlim(0, 1.1)
ax.invert_yaxis()
ax.set_xlabel("Win rate (200 games each, 95 % confidence interval)")
fig.tight_layout()
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=160)
chart = f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'

html_body = markdown.markdown((ROOT / "report" / "analysis.md").read_text(), extensions=["tables"])
for key, value in {"{{CHART}}": chart, "{{TABLE_WINRATE}}": "".join(table),
                   "{{TABLE_DEPTH}}": "".join(depth_table)}.items():
    html_body = html_body.replace(f"<p>{key}</p>", value).replace(key, value)
css = """
body{font-family:-apple-system,Helvetica,Arial,sans-serif;font-size:10.5pt;line-height:1.45;max-width:180mm;margin:auto;color:#222}
h1{font-size:17pt;margin-bottom:2pt} h2{font-size:13pt;margin-top:16pt;border-bottom:1px solid #ccc}
table{border-collapse:collapse;font-size:8.8pt;margin:6pt 0 10pt} td,th{border:1px solid #bbb;padding:2pt 5pt;text-align:right}
td:first-child,th:first-child{text-align:left} th{background:#f0f0f0} img{width:100%}
code{font-size:9pt} @page{size:A4;margin:14mm}
"""
(ROOT / "report" / "report.html").write_text(
    f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{html_body}</body></html>")
print("wrote report/report.html")
