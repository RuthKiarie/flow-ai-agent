"""The evaluation set must be consistent with the runbooks it tests."""
from pathlib import Path

from evals.run import load_cases

RUNBOOKS = Path("data/runbooks")


def test_case_ids_are_unique_and_balanced():
    cases = load_cases()
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids))
    assert sum(c["kind"] == "in" for c in cases) >= 15
    assert sum(c["kind"] == "out" for c in cases) >= 5


def test_expected_runbooks_exist_and_contain_the_required_facts():
    for case in load_cases():
        if case["kind"] == "out":
            assert case["expected_sources"] == [] and case["must_include"] == []
            continue
        text = " ".join((RUNBOOKS / s).read_text().lower() for s in case["expected_sources"])
        for fact in case["must_include"]:
            assert fact.lower() in text, f"{case['id']}: '{fact}' not in its runbook"


def test_every_runbook_is_tested_at_least_twice():
    cases = [c for c in load_cases() if c["kind"] == "in"]
    for path in RUNBOOKS.glob("*.md"):
        covered = sum(path.name in c["expected_sources"] for c in cases)
        assert covered >= 2, f"{path.name} has {covered} cases"