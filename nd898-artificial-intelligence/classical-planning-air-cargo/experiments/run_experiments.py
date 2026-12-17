"""Run run_search.py for many problem/search combinations and collect the metrics.

Each combination runs in its own process with a timeout, so one slow search
cannot block the others. Raw output goes to experiments/raw/, the parsed
metrics to experiments/results.csv.

Usage: python experiments/run_experiments.py [--workers N] [--timeout S] P:S,S,... ...
e.g.   python experiments/run_experiments.py 1:1-11 2:1-11 3:1,3,4,5,8,9
"""
import argparse
import csv
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "experiments" / "raw"
CSV = ROOT / "experiments" / "results.csv"
FIELDS = ["problem", "search_id", "search", "heuristic", "status", "actions",
          "expansions", "goal_tests", "new_nodes", "plan_length", "seconds"]

sys.path.insert(0, str(ROOT))
SEARCH_NAMES = [
    ("breadth_first_search", ""), ("depth_first_graph_search", ""), ("uniform_cost_search", ""),
    ("greedy_best_first_graph_search", "h_unmet_goals"), ("greedy_best_first_graph_search", "h_pg_levelsum"),
    ("greedy_best_first_graph_search", "h_pg_maxlevel"), ("greedy_best_first_graph_search", "h_pg_setlevel"),
    ("astar_search", "h_unmet_goals"), ("astar_search", "h_pg_levelsum"),
    ("astar_search", "h_pg_maxlevel"), ("astar_search", "h_pg_setlevel"),
]


def parse_spec(spec):
    p, s = spec.split(":")
    ids = []
    for part in s.split(","):
        if "-" in part:
            a, b = map(int, part.split("-"))
            ids += list(range(a, b + 1))
        else:
            ids.append(int(part))
    return [(int(p), i) for i in ids]


def run_one(problem, search_id, timeout):
    name, heuristic = SEARCH_NAMES[search_id - 1]
    out_file = RAW / f"p{problem}_s{search_id:02d}.txt"
    row = dict(problem=problem, search_id=search_id, search=name, heuristic=heuristic)
    start = time.time()
    try:
        proc = subprocess.run([sys.executable, "run_search.py", "-p", str(problem), "-s", str(search_id)],
                              cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        text = proc.stdout + proc.stderr
        m = re.search(r"#\s*Actions\s+Expansions\s+Goal Tests\s+New Nodes\s*\n\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", text)
        t = re.search(r"Plan length: (\d+)\s+Time elapsed in seconds: ([\d.eE+-]+)", text)
        if proc.returncode == 0 and m and t:
            row.update(status="ok", actions=m[1], expansions=m[2], goal_tests=m[3], new_nodes=m[4],
                       plan_length=t[1], seconds=f"{float(t[2]):.3f}")
        else:
            row.update(status=f"error rc={proc.returncode}")
    except subprocess.TimeoutExpired as e:
        text = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        text += f"\nTIMEOUT after {timeout} s\n"
        row.update(status=f"timeout>{timeout}s")
    out_file.write_text(text)
    print(f"p{problem} s{search_id:02d} {name} {heuristic}: {row['status']} "
          f"({time.time() - start:.0f} s wall)", flush=True)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=1800)
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = [j for spec in args.specs for j in parse_spec(spec)]
    rows = {}
    if CSV.exists():
        with CSV.open() as f:
            for r in csv.DictReader(f):
                rows[(int(r["problem"]), int(r["search_id"]))] = r
    with ThreadPoolExecutor(args.workers) as pool:
        for row in pool.map(lambda j: run_one(*j, args.timeout), jobs):
            rows[(row["problem"], row["search_id"])] = row
            with CSV.open("w", newline="") as f:
                w = csv.DictWriter(f, FIELDS)
                w.writeheader()
                for k in sorted(rows):
                    w.writerow({k2: rows[k].get(k2, "") for k2 in FIELDS})


if __name__ == "__main__":
    main()
