import pytest

from evals.metrics import abstained, aggregate, fact_coverage, retrieval_scores


def test_retrieval_hit_and_reciprocal_rank():
    assert retrieval_scores(["a.md", "b.md"], ["b.md"]) == {"hit": True, "rr": 0.5}
    assert retrieval_scores(["a.md"], ["a.md"]) == {"hit": True, "rr": 1.0}
    assert retrieval_scores(["a.md"], ["z.md"]) == {"hit": False, "rr": 0.0}


def test_fact_coverage_is_case_insensitive_and_partial():
    assert fact_coverage("Run DF -H now", ["df -h", "du -sh"]) == 0.5
    assert fact_coverage("anything", []) == 1.0


def test_abstention_detection_ignores_normal_escalation_sections():
    assert abstained("No relevant runbook found. Please escalate.")
    assert not abstained("Steps: run df -h. Escalation: contact the platform team.")


def test_aggregate_splits_in_scope_and_out_of_scope():
    records = [
        {"kind": "in", "hit": True, "rr": 1.0, "coverage": 1.0, "abstained": False,
         "unsupported": False, "needs_review": False},
        {"kind": "in", "hit": False, "rr": 0.0, "coverage": 0.0, "abstained": True,
         "unsupported": True, "needs_review": True},
        {"kind": "out", "hit": False, "rr": 0.0, "coverage": 1.0, "abstained": True,
         "unsupported": False, "needs_review": False},
    ]
    m = aggregate(records)
    assert m["cases_in_scope"] == 2 and m["cases_out_of_scope"] == 1
    assert m["retrieval_hit_at_k"] == 0.5
    assert m["fact_coverage"] == 0.5
    assert m["abstention_accuracy"] == 1.0
    assert m["false_abstain_rate"] == 0.5
    assert m["hallucination_rate"] == pytest.approx(1 / 3)
    assert m["review_flag_rate"] == pytest.approx(1 / 3)


def test_aggregate_handles_missing_groups():
    m = aggregate([{"kind": "in", "hit": True, "rr": 1.0, "coverage": 1.0,
                    "abstained": False, "unsupported": False, "needs_review": False}])
    assert m["abstention_accuracy"] is None