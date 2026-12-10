#!/usr/bin/env python3
"""
Batch evaluation of the NASA RAG system.

Loads evaluation_dataset.txt, runs every question end to end
(retrieve from ChromaDB -> answer with the LLM -> score with RAGAS),
prints a summary per question plus an aggregate per metric, and writes
results/batch_eval.json and results/batch_eval.md.

Usage:
    python batch_evaluate.py [--dataset evaluation_dataset.txt] [--n-results 5]
                             [--chroma-dir ./chroma_db_openai]
                             [--collection-name nasa_space_missions_text]
                             [--model gpt-4.1-mini] [--no-mission-filter] [--limit N]
"""

import argparse
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

REQUIRED_KEYS = ("ID", "CATEGORY", "QUESTION", "EXPECTED")


def load_dataset(path: str) -> List[Dict[str, str]]:
    """Parse the block format of evaluation_dataset.txt (see the header of that file)"""
    text = Path(path).read_text(encoding="utf-8")
    items, current = [], {}
    for raw in text.splitlines() + [""]:
        line = raw.strip()
        if line.startswith("#"):
            continue
        if not line:
            if current:
                items.append(current)
                current = {}
            continue
        if ":" not in line:
            raise ValueError(f"{path}: malformed line (expected 'KEY: value'): {raw!r}")
        key, value = line.split(":", 1)
        current[key.strip().upper()] = value.strip()
    for item in items:
        missing = [k for k in REQUIRED_KEYS if not item.get(k)]
        if missing:
            raise ValueError(f"{path}: entry {item.get('ID', '?')} is missing {', '.join(missing)}")
        item.setdefault("MISSION", "all")
    if not items:
        raise ValueError(f"{path}: no questions found")
    return items


def aggregate(results: List[Dict]) -> Dict[str, Dict[str, float]]:
    """Mean, min, max and count of every numeric metric over all questions"""
    per_metric: Dict[str, List[float]] = {}
    for r in results:
        for name, value in r.get("scores", {}).items():
            if isinstance(value, (int, float)):
                per_metric.setdefault(name, []).append(float(value))
    return {
        name: {
            "mean": round(statistics.mean(values), 4),
            "min": round(min(values), 4),
            "max": round(max(values), 4),
            "n": len(values),
        }
        for name, values in sorted(per_metric.items())
    }


def to_markdown(meta: Dict, results: List[Dict], summary: Dict) -> str:
    metrics = list(summary.keys())
    lines = [
        "# Batch evaluation results",
        "",
        f"- Run: {meta['timestamp']}",
        f"- Collection: `{meta['chroma_dir']}` / `{meta['collection_name']}`",
        f"- Answer model: `{meta['model']}`, top-k: {meta['n_results']}, "
        f"mission filter: {'on' if meta['mission_filter'] else 'off'}",
        f"- Questions: {len(results)}",
        "",
        "## Aggregate per metric",
        "",
        "| Metric | Mean | Min | Max | n |",
        "|---|---|---|---|---|",
    ]
    for name, agg in summary.items():
        lines.append(f"| {name} | {agg['mean']:.3f} | {agg['min']:.3f} | {agg['max']:.3f} | {agg['n']} |")
    lines += ["", "## Per question", "",
              "| ID | Category | Mission | " + " | ".join(metrics) + " | Note |",
              "|---|---|---|" + "---|" * len(metrics) + "---|"]
    for r in results:
        cells = []
        for m in metrics:
            v = r["scores"].get(m)
            cells.append(f"{v:.3f}" if isinstance(v, (int, float)) else "-")
        note = r["scores"].get("error") or r["scores"].get("warning") or ""
        lines.append(f"| {r['id']} | {r['category']} | {r['mission']} | " + " | ".join(cells) + f" | {note} |")
    lines += ["", "## Answers", ""]
    for r in results:
        lines += [f"### {r['id']} ({r['category']}): {r['question']}", "",
                  f"**Expected:** {r['expected']}", "",
                  f"**Answer:** {r['answer']}", "",
                  f"**Retrieved sources:** {', '.join(r['sources']) or 'none'}", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch RAGAS evaluation of the NASA RAG system")
    parser.add_argument("--dataset", default="evaluation_dataset.txt")
    parser.add_argument("--chroma-dir", default="./chroma_db_openai")
    parser.add_argument("--collection-name", default="nasa_space_missions_text")
    parser.add_argument("--n-results", type=int, default=5, help="top-k chunks per question")
    parser.add_argument("--model", default="gpt-4.1-mini")
    parser.add_argument("--no-mission-filter", action="store_true",
                        help="ignore the MISSION field and search all missions")
    parser.add_argument("--limit", type=int, default=0, help="only the first N questions")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()

    import rag_client
    import llm_client
    import ragas_evaluator

    dataset = load_dataset(args.dataset)
    if args.limit:
        dataset = dataset[:args.limit]

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("OPENAI_API_KEY is not set (environment or .env)", file=sys.stderr)
        return 2

    collection, ok, error = rag_client.initialize_rag_system(args.chroma_dir, args.collection_name)
    if not ok:
        print(f"Cannot open collection: {error}. Run embedding_pipeline.py first.", file=sys.stderr)
        return 2

    results = []
    for i, item in enumerate(dataset, 1):
        mission = None if args.no_mission_filter else item.get("MISSION")
        started = time.time()
        docs = rag_client.retrieve_documents(collection, item["QUESTION"], args.n_results, mission)
        documents = docs["documents"][0] if docs and docs.get("documents") else []
        metadatas = docs["metadatas"][0] if docs and docs.get("metadatas") else []
        context = rag_client.format_context(documents, metadatas)
        try:
            answer = llm_client.generate_response(api_key, item["QUESTION"], context, [], args.model)
        except Exception as e:
            answer = f"Error generating response: {e}"
        scores = ragas_evaluator.evaluate_response_quality(
            item["QUESTION"], answer, documents, reference=item["EXPECTED"])
        result = {
            "id": item["ID"],
            "category": item["CATEGORY"],
            "mission": item.get("MISSION", "all"),
            "question": item["QUESTION"],
            "expected": item["EXPECTED"],
            "answer": answer,
            "sources": [f"{m.get('mission')}/{m.get('source')}#{m.get('chunk_index')}" for m in metadatas],
            "scores": scores,
            "seconds": round(time.time() - started, 1),
        }
        results.append(result)

        shown = ", ".join(f"{k}={v:.3f}" for k, v in scores.items() if isinstance(v, (int, float)))
        problem = scores.get("error") or scores.get("warning")
        print(f"[{i}/{len(dataset)}] {item['ID']} ({item['CATEGORY']}, {result['mission']}): "
              f"{shown or 'no scores'}{' | ' + problem if problem else ''}")

    summary = aggregate(results)
    print("\nAggregate per metric (mean / min / max / n):")
    for name, agg in summary.items():
        print(f"  {name:<24} {agg['mean']:.3f} / {agg['min']:.3f} / {agg['max']:.3f} / {agg['n']}")

    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset": args.dataset,
        "chroma_dir": args.chroma_dir,
        "collection_name": args.collection_name,
        "model": args.model,
        "n_results": args.n_results,
        "mission_filter": not args.no_mission_filter,
    }
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "batch_eval.json").write_text(
        json.dumps({"meta": meta, "aggregate": summary, "results": results}, indent=2), encoding="utf-8")
    (out_dir / "batch_eval.md").write_text(to_markdown(meta, results, summary), encoding="utf-8")
    print(f"\nWrote {out_dir / 'batch_eval.json'} and {out_dir / 'batch_eval.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
