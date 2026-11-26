"""FlowAI: a DevOps incident assistant with runbook retrieval and health checks.

Two variants are kept side by side so that changes can be measured:
  baseline  one round of tool calls, original system prompt, fixed-size chunks
  improved  up to three tool rounds, a grounded prompt that cites runbooks and
            refuses to guess, section-aware chunks, and a verification pass that
            removes or flags details not found in the tool results
"""

from __future__ import annotations

import os

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool

from app.grounding import find_unsupported

SYSTEM_BASELINE = (
    "You are FlowAI, an autonomous DevOps and incident assistant."
    " You MUST use your available tools (`check_system_health` and"
    " `search_runbooks`) to investigate issues before providing a final"
    " response. Combine health check results and runbook instructions into a"
    " clear, actionable remediation summary."
)

SYSTEM_IMPROVED = (
    "You are FlowAI, a DevOps incident assistant.\n"
    "Rules:\n"
    "1. Before answering, call `search_runbooks` for troubleshooting steps and"
    " call `check_system_health` for any service that is named.\n"
    "2. Use ONLY steps, commands and settings that appear in the tool results."
    " Never invent commands, thresholds or settings.\n"
    "3. Cite the runbook file for each step, for example [db_timeout.md].\n"
    "4. If the runbooks do not cover the problem, say 'No relevant runbook"
    " found' and recommend escalating to the on-call engineer. Do not guess.\n"
    "5. Keep the answer short, in three parts: Diagnosis, Steps, Escalation."
)

MOCK_STATUSES = {
    "database": (
        "WARNING: Database connection pool at 98% capacity. Active queries"
        " timing out."
    ),
    "api-gateway": "CRITICAL: Upstream service returning HTTP 502 Bad Gateway.",
    "worker-node": "OK: CPU usage at 45%, memory normal.",
}


def make_tools(retriever, variant: str = "improved") -> dict:
    """Build the two tools around a retriever (injected so tests can fake it)."""

    @tool
    def search_runbooks(query: str) -> str:
        """Search operational runbooks for troubleshooting steps."""
        docs = retriever.invoke(query)
        if not docs:
            return "No relevant runbooks found."
        if variant == "baseline":
            return "\n\n".join(d.page_content for d in docs)
        return "\n\n".join(
            f"\n{d.page_content}"
            for d in docs
        )

    @tool
    def check_system_health(service_name: str) -> str:
        """Check the simulated health status of a service."""
        return MOCK_STATUSES.get(
            service_name.lower(),
            f"Service '{service_name}' status: Unknown or unreachable.",
        )

    return {"search_runbooks": search_runbooks, "check_system_health": check_system_health}


def default_llm(tools: dict):
    from langchain_openai import ChatOpenAI

    model = os.environ.get("FLOWAI_MODEL", "gpt-4o-mini")
    return ChatOpenAI(model=model, temperature=0).bind_tools(list(tools.values()))


class FlowAIAgent:
    def __init__(self, variant: str = "improved", llm=None, retriever=None):
        if variant not in ("baseline", "improved"):
            raise ValueError("variant must be 'baseline' or 'improved'")
        self.variant = variant
        if retriever is None:
            from app.rag import get_retriever

            retriever = get_retriever(variant)
        self.tools = make_tools(retriever, variant)
        self.llm = llm or default_llm(self.tools)
        self.system_prompt = SYSTEM_BASELINE if variant == "baseline" else SYSTEM_IMPROVED
        self.max_rounds = 1 if variant == "baseline" else 3
        self.verify = variant == "improved"

    def invoke(self, query: str) -> str:
        return self.invoke_detailed(query)["answer"]

    def invoke_detailed(self, query: str) -> dict:
        """Run the agent and return the answer plus everything needed to audit it."""
        messages = [("system", self.system_prompt), ("human", query)]
        trace: list[dict] = []

        for round_no in range(self.max_rounds + 1):
            response = self.llm.invoke(messages)
            if not response.tool_calls or round_no == self.max_rounds:
                break
            messages.append(response)
            for call in response.tool_calls:
                tool_fn = self.tools.get(call["name"])
                if tool_fn is None:
                    continue
                output = str(tool_fn.invoke(call["args"]))
                trace.append({"tool": call["name"], "args": call["args"], "output": output})
                messages.append(ToolMessage(content=output, tool_call_id=call.get("id")))

        body = response.content or ""
        context = "\n".join(step["output"] for step in trace)
        result = {
            "variant": self.variant,
            "answer": body,
            "answer_body": body,
            "trace": trace,
            "context": context,
            "unsupported_initial": [],
            "unsupported_final": [],
            "retried": False,
            "needs_review": False,
        }

        if self.verify and body:
            initial = find_unsupported(body, context, query)
            result["unsupported_initial"] = initial
            if initial:
                result["retried"] = True
                messages.append(AIMessage(content=body))
                messages.append((
                    "human",
                    "These items in your answer are not in the tool results: "
                    + ", ".join(initial)
                    + ". Rewrite the answer using only the tool results."
                    " Remove those items, or say they are unverified.",
                ))
                body = self.llm.invoke(messages).content or body
                result["answer_body"] = body
            final = find_unsupported(body, context, query)
            result["unsupported_final"] = final
            if final:
                result["needs_review"] = True
                body_with_note = (
                    body
                    + "\n\n**Needs human review:** these details were not found in"
                    " the runbooks or health checks: "
                    + ", ".join(f"`{t}`" for t in final)
                )
                result["answer"] = body_with_note
            else:
                result["answer"] = body
        return result