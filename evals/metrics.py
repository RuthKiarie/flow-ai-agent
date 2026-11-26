"""Metrics for the FlowAI evaluation. All functions are pure and unit-tested."""

from __future__ import annotations

ABSTAIN_PHRASES = (
    "no relevant runbook",
    "no runbook",
    "not covered",
    "does not cover",
    "do not cover",
    "could not find",
    "couldn't find",
    "don't have a runbook",
    "do not have a runbook",
    "not found in the runbook",
)


def retrieval_scores(retrieved_sources: list[str], expected: list[str]) -> dict:
    """hit: any expected runbook in the retrieved list. rr: 1 / rank of the first."""
    for rank, source in enumerate(retrieved_sources, start=1):
        if source in expected:
            return {"hit": True, "rr": 1.0 / rank}
    return {"hit": False, "rr": 0.0}


def fact_coverage(answer: str, must_include: list[str]) -> float:
    """Share of required facts (case-insensitive substrings) found in the answer."""
    if not must_include:
        return 1.0
    text = answer.lower()
    return sum(1 for fact in must_include if fact.lower() in text) / len(must_include)


def abstained(answer: str) -> bool:
    """True when the answer says no runbook covers the question."""
    text = answer.lower()
    return any(phrase in text for phrase in ABSTAIN_PHRASES)


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def aggregate(records: list[dict]) -> dict:
    """Summarise per-case records into the headline metrics."""
    inside = [r for r in records if r["kind"] == "in"]
    outside = [r for r in records if r["kind"] == "out"]
    return {
        "cases_in_scope": len(inside),
        "cases_out_of_scope": len(outside),
        "retrieval_hit_at_k": _mean([float(r["hit"]) for r in inside]),
        "retrieval_mrr": _mean([r["rr"] for r in inside]),
        "fact_coverage": _mean([r["coverage"] for r in inside]),
        "false_abstain_rate": _mean([float(r["abstained"]) for r in inside]),
        "abstention_accuracy": _mean([float(r["abstained"]) for r in outside]),
        "hallucination_rate": _mean([float(r["unsupported"]) for r in records]),
        "review_flag_rate": _mean([float(r["needs_review"]) for r in records]),
    }