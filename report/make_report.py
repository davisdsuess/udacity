"""Build report.pdf from experiments/results.csv and report/analysis.md.

    python report/make_report.py        # writes report/report.html and the charts
    sh report/html2pdf.sh "$PWD/report/report.html" "$PWD/report.pdf"

Needs pandas, matplotlib and markdown (not part of the project's runtime).
"""
import base64
import io
from pathlib import Path

import markdown
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
df = pd.read_csv(ROOT / "experiments" / "results.csv")
df["label"] = df.apply(lambda r: r["search"].replace("_search", "").replace("_graph", "")
                       + (f" + {r['heuristic']}" if isinstance(r["heuristic"], str) and r["heuristic"] else ""),
                       axis=1)
ok = df[df["status"] == "ok"].copy()
for col in ["actions", "expansions", "plan_length", "seconds"]:
    ok[col] = pd.to_numeric(ok[col])
actions = df.groupby("problem")["actions"].max().astype(int).to_dict()  # same for every search
for p in actions:
    if pd.isna(actions[p]):
        actions[p] = ok[ok.problem == p]["actions"].max()

ORDER = list(dict.fromkeys(df.sort_values("search_id")["label"]))
STYLE = {}
for i, lab in enumerate(ORDER):
    ls = "--" if lab.startswith(("breadth", "depth", "uniform")) else ("-" if lab.startswith("astar") else ":")
    STYLE[lab] = dict(linestyle=ls, marker="osD^v<>ph*X"[i % 11], color=plt.cm.tab20(i / 11))


def chart(metric, ylabel, title):
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    for lab in ORDER:
        sub = ok[ok.label == lab].sort_values("problem")
        if sub.empty:
            continue
        ax.plot([actions[p] for p in sub.problem], sub[metric], label=lab, **STYLE[lab])
    ax.set_yscale("log")
    ax.set_xticks(sorted(actions.values()))
    ax.set_xticklabels([f"{a}\n(P{p})" for p, a in sorted(actions.items())])
    ax.set_xlabel("Number of actions in the domain (problem)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=7, ncol=2, loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'


def table(metric, fmt):
    rows = []
    for lab in ORDER:
        cells = []
        for p in sorted(actions):
            r = df[(df.label == lab) & (df.problem == p)]
            if r.empty:
                cells.append("not run")
            elif r.iloc[0]["status"] != "ok":
                cells.append(r.iloc[0]["status"].replace("timeout>", "timeout &gt; ").replace("s", " s"))
            else:
                cells.append(fmt(float(r.iloc[0][metric])))
        rows.append(f"<tr><td>{lab}</td>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    head = "".join(f"<th>P{p} ({a} actions)</th>" for p, a in sorted(actions.items()))
    return f'<table><tr><th>Search + heuristic</th>{head}</tr>{"".join(rows)}</table>'


text = (ROOT / "report" / "analysis.md").read_text()
blocks = {
    "{{CHART_EXPANSIONS}}": chart("expansions", "Node expansions (log)", "Node expansions vs. domain size"),
    "{{TABLE_EXPANSIONS}}": table("expansions", lambda v: f"{int(v):,}"),
    "{{CHART_TIME}}": chart("seconds", "Search time in seconds (log)", "Search time vs. domain size"),
    "{{TABLE_TIME}}": table("seconds", lambda v: f"{v:,.3f}"),
    "{{CHART_PLAN}}": chart("plan_length", "Plan length (log)", "Plan length vs. domain size"),
    "{{TABLE_PLAN}}": table("plan_length", lambda v: f"{int(v)}"),
}
html_body = markdown.markdown(text, extensions=["tables"])
for k, v in blocks.items():
    html_body = html_body.replace(f"<p>{k}</p>", v).replace(k, v)
css = """
body{font-family:-apple-system,Helvetica,Arial,sans-serif;font-size:10.5pt;line-height:1.45;max-width:180mm;margin:auto;color:#222}
h1{font-size:17pt;margin-bottom:2pt} h2{font-size:13pt;margin-top:16pt;border-bottom:1px solid #ccc}
table{border-collapse:collapse;font-size:8.5pt;margin:6pt 0 10pt} td,th{border:1px solid #bbb;padding:2pt 5pt;text-align:right}
td:first-child,th:first-child{text-align:left} th{background:#f0f0f0} img{width:100%}
@page{size:A4;margin:14mm}
"""
(ROOT / "report" / "report.html").write_text(
    f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{html_body}</body></html>")
print("wrote report/report.html")
