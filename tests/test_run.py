"""The evaluation runner, tested with a fake retriever and agent (no API calls)."""
import json

import app.agent
import app.rag
from evals import run
from evals.run import evaluate, summarise


class Doc:
    def __init__(self, source):
        self.metadata = {"source": source}


class FakeRetriever:
    def invoke(self, query):
        return [Doc("a.md"), Doc("db_timeout.md")]


class FakeAgent:
    def __init__(self, variant, retriever=None):
        self.variant = variant

    def invoke_detailed(self, query):
        grounded = "pg_stat_activity" in query
        body = "Run `pg_stat_activity`." if grounded else "Run `kill -9 1`."
        return {"answer": body, "answer_body": body,
                "context": "pg_stat_activity", "needs_review": not grounded}


def test_evaluate_scores_each_case(monkeypatch):
    monkeypatch.setattr(app.rag, "get_retriever", lambda variant: FakeRetriever())
    monkeypatch.setattr(app.agent, "FlowAIAgent", FakeAgent)
    cases = [
        {"id": "x1", "query": "pg_stat_activity slow", "kind": "in",
         "expected_sources": ["db_timeout.md"], "must_include": ["pg_stat_activity"]},
        {"id": "x2", "query": "unrelated", "kind": "out",
         "expected_sources": [], "must_include": []},
    ]
    result = evaluate("improved", cases, rebuild=False)
    first, second = result["records"]
    assert first["hit"] and first["rr"] == 0.5 and first["coverage"] == 1.0
    assert not first["unsupported"]
    assert second["unsupported"] and second["needs_review"]
    assert result["metrics"]["hallucination_rate"] == 0.5


def test_summarise_builds_a_comparison_table(tmp_path):
    metrics = {k: 0.5 for _, k, _ in run.METRIC_ROWS}
    metrics.update(cases_in_scope=18, cases_out_of_scope=6)
    for variant in ("baseline", "improved"):
        (tmp_path / f"{variant}.json").write_text(json.dumps({
            "model": "gpt-4o-mini", "run_at": "2026-11-27 10:00 UTC", "metrics": metrics}))
    table = summarise(tmp_path)
    assert "| Metric | Baseline | Improved |" in table
    assert "Hallucination rate" in table and "50%" in table


def test_summarise_without_results_explains_what_to_do(tmp_path):
    assert "No results yet" in summarise(tmp_path)