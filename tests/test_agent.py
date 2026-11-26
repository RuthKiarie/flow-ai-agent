"""Agent logic tested with a scripted fake model: no network, no API key."""
from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from app.agent import FlowAIAgent


class FakeRetriever:
    def __init__(self, docs):
        self.docs = docs

    def invoke(self, query):
        return self.docs


class ScriptedLLM:
    """Returns pre-written AIMessages in order and records what it was sent."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def invoke(self, messages):
        self.calls.append(list(messages))
        return self.replies.pop(0)


def tool_call(name, args, call_id="1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


DOC = Document(
    page_content="Runbook: Disk Full / Troubleshooting Steps\n1. Run df -h to see usage.",
    metadata={"source": "disk_full.md", "section": "Troubleshooting Steps"},
)


def agent(variant, replies):
    llm = ScriptedLLM(replies)
    return FlowAIAgent(variant=variant, llm=llm, retriever=FakeRetriever([DOC])), llm


def test_improved_runs_tools_then_returns_a_grounded_answer():
    a, _ = agent("improved", [
        tool_call("search_runbooks", {"query": "disk full"}),
        AIMessage(content="Run `df -h` [disk_full.md]."),
    ])
    out = a.invoke_detailed("disk is full")
    assert out["answer"] == "Run `df -h` [disk_full.md]."
    assert out["trace"][0]["tool"] == "search_runbooks"
    assert "" in out["trace"][0]["output"]
    assert not out["needs_review"] and not out["retried"]


def test_invented_command_triggers_one_retry_and_is_removed():
    a, llm = agent("improved", [
        tool_call("search_runbooks", {"query": "disk full"}),
        AIMessage(content="Run `df -h` and `rm -rf /var`."),
        AIMessage(content="Run `df -h` [disk_full.md]."),
    ])
    out = a.invoke_detailed("disk is full")
    assert out["retried"] and out["unsupported_initial"] == ["rm -rf /var"]
    assert out["unsupported_final"] == [] and not out["needs_review"]
    assert out["answer"] == "Run `df -h` [disk_full.md]."
    assert len(llm.calls) == 3


def test_unfixed_invented_detail_is_flagged_for_human_review():
    a, _ = agent("improved", [
        tool_call("search_runbooks", {"query": "disk full"}),
        AIMessage(content="Run `rm -rf /var`."),
        AIMessage(content="Run `rm -rf /var`."),
    ])
    out = a.invoke_detailed("disk is full")
    assert out["needs_review"]
    assert "Needs human review" in out["answer"]
    assert "Needs human review" not in out["answer_body"]


def test_baseline_makes_one_tool_round_and_skips_verification():
    a, llm = agent("baseline", [
        tool_call("check_system_health", {"service_name": "database"}),
        AIMessage(content="Run `rm -rf /var`."),
    ])
    out = a.invoke_detailed("db is slow")
    assert out["answer"] == "Run `rm -rf /var`."
    assert not out["retried"] and not out["needs_review"]
    assert len(llm.calls) == 2


def test_improved_allows_several_tool_rounds():
    a, llm = agent("improved", [
        tool_call("check_system_health", {"service_name": "database"}, "a"),
        tool_call("search_runbooks", {"query": "database"}, "b"),
        AIMessage(content="No relevant runbook found. Escalate to on-call."),
    ])
    out = a.invoke_detailed("db is slow")
    assert [t["tool"] for t in out["trace"]] == ["check_system_health", "search_runbooks"]
    assert len(llm.calls) == 3


def test_invoke_returns_text_for_compatibility():
    a, _ = agent("improved", [AIMessage(content="No relevant runbook found.")])
    assert a.invoke("anything") == "No relevant runbook found."