from pathlib import Path

from app.rag import load_runbook_chunks

RUNBOOKS = sorted(p.name for p in Path("data/runbooks").glob("*.md"))


def test_both_strategies_chunk_every_runbook_with_a_source():
    for variant in ("baseline", "improved"):
        chunks = load_runbook_chunks(variant)
        assert {c.metadata["source"] for c in chunks} == set(RUNBOOKS)


def test_improved_chunks_carry_title_and_section_context():
    chunks = load_runbook_chunks("improved")
    assert all(c.page_content.startswith("Runbook: ") for c in chunks)
    assert all(c.metadata.get("section") for c in chunks)


def test_improved_keeps_troubleshooting_steps_together():
    steps = [
        c for c in load_runbook_chunks("improved")
        if c.metadata["source"] == "db_timeout.md"
        and c.metadata["section"] == "Troubleshooting Steps"
    ]
    assert len(steps) == 1
    assert "pg_stat_activity" in steps[0].page_content
    assert "max_connections" in steps[0].page_content


def test_unknown_variant_is_rejected():
    import pytest

    with pytest.raises(ValueError):
        load_runbook_chunks("other")