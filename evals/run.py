"""Run the FlowAI evaluation.

Needs OPENAI_API_KEY. Usage:
    python -m evals.run --variant baseline
    python -m evals.run --variant improved
    python -m evals.run --variant both --rebuild

Writes evals/results/<variant>.json and evals/RESULTS.md.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from app.grounding import find_unsupported
from evals.metrics import abstained, aggregate, fact_coverage, retrieval_scores

CASES = Path("evals/cases.jsonl")
RESULTS = Path("evals/results")

METRIC_ROWS = (
    ("Retrieval hit@4 (in-scope)", "retrieval_hit_at_k", "pct"),
    ("Retrieval MRR (in-scope)", "retrieval_mrr", "num"),
    ("Fact coverage (in-scope)", "fact_coverage", "pct"),
    ("Hallucination rate (all cases)", "hallucination_rate", "pct"),
    ("Abstains correctly (out-of-scope)", "abstention_accuracy", "pct"),
    ("Wrongly abstains (in-scope)", "false_abstain_rate", "pct"),
    ("Flagged for human review (all cases)", "review_flag_rate", "pct"),
)


def load_cases(path: Path = CASES) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _fmt(value, style: str) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.0f}%" if style == "pct" else f"{value:.2f}"


def summarise(results_dir: Path = RESULTS) -> str:
    """Markdown comparison table of every saved variant."""
    runs = {}
    for variant in ("baseline", "improved"):
        path = results_dir / f"{variant}.json"
        if path.exists():
            runs[variant] = json.loads(path.read_text())
    if not runs:
        return "No results yet. Run `python -m evals.run --variant both`.\n"
    first = next(iter(runs.values()))
    lines = [
        "# FlowAI evaluation results",
        "",
        (
            f"Cases: {first['metrics']['cases_in_scope']} in-scope, "
            f"{first['metrics']['cases_out_of_scope']} out-of-scope. "
            f"Model: {first['model']}. Last run: {first['run_at']}."
        ),
        "",
        "| Metric | " + " | ".join(v.capitalize() for v in runs) + " |",
        "|---|" + "---|" * len(runs),
    ]
    for label, key, style in METRIC_ROWS:
        cells = " | ".join(_fmt(r["metrics"][key], style) for r in runs.values())
        lines.append(f"| {label} | {cells} |")
    lines += [
        "",
        "Results come from a small hand-written set of simulated incidents, so",
        "treat them as a regression check, not a benchmark. See evals/README.md.",
        "",
    ]
    return "\n".join(lines)


def evaluate(variant: str, cases: list[dict], rebuild: bool) -> dict:
    from app.agent import FlowAIAgent
    from app.rag import build_index, get_retriever

    if rebuild:
        build_index(variant)
    retriever = get_retriever(variant)
    agent = FlowAIAgent(variant=variant, retriever=retriever)

    records = []
    for case in cases:
        retrieved = [d.metadata.get("source", "") for d in retriever.invoke(case["query"])]
        out = agent.invoke_detailed(case["query"])
        body = out["answer_body"]
        scores = retrieval_scores(retrieved, case["expected_sources"])
        records.append({
            "id": case["id"],
            "kind": case["kind"],
            "query": case["query"],
            "retrieved_sources": retrieved,
            "hit": scores["hit"],
            "rr": scores["rr"],
            "coverage": fact_coverage(body, case["must_include"]),
            "abstained": abstained(body),
            "unsupported_items": find_unsupported(body, out["context"], case["query"]),
            "needs_review": out["needs_review"],
            "answer": out["answer"],
        })
        records[-1]["unsupported"] = bool(records[-1]["unsupported_items"])
        print(f"[{variant}] {case['id']} done")

    return {
        "variant": variant,
        "model": os.environ.get("FLOWAI_MODEL", "gpt-4o-mini"),
        "run_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "metrics": aggregate(records),
        "records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--variant", choices=["baseline", "improved", "both"], default="both")
    parser.add_argument("--rebuild", action="store_true", help="rebuild vector indexes")
    parser.add_argument("--limit", type=int, help="only run the first N cases (smoke test)")
    args = parser.parse_args()

    cases = load_cases()[: args.limit] if args.limit else load_cases()
    RESULTS.mkdir(parents=True, exist_ok=True)
    variants = ["baseline", "improved"] if args.variant == "both" else [args.variant]
    for variant in variants:
        result = evaluate(variant, cases, args.rebuild)
        (RESULTS / f"{variant}.json").write_text(json.dumps(result, indent=2))
    Path("evals/RESULTS.md").write_text(summarise())
    print(summarise())


if __name__ == "__main__":
    main()