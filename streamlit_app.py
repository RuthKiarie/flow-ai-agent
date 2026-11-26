import os

import streamlit as st

from app.agent import FlowAIAgent

VARIANT = os.environ.get("FLOWAI_VARIANT", "improved")

st.set_page_config(
    page_title="FlowAI: DevOps Incident Assistant", page_icon="🤖", layout="wide"
)

with st.sidebar:
    st.header("About FlowAI")
    st.markdown(
        "FlowAI is a DevOps incident assistant. It checks (simulated) service"
        " health and searches operational runbooks, then writes a short"
        " remediation plan that cites its sources."
    )
    st.divider()
    st.subheader("How it works")
    st.markdown(
        "1. **LLM with tool calling:** OpenAI `gpt-4o-mini` through LangChain."
        " The project was first prototyped locally with Ollama.\n"
        "2. **RAG over runbooks:** section-aware chunks, OpenAI embeddings and a"
        " Chroma vector store.\n"
        "3. **Grounding check:** commands and settings in the answer must appear"
        " in the runbooks or health checks. Anything else is removed or flagged"
        " for human review.\n"
        "4. **Honest refusals:** if no runbook covers the problem, it says so."
    )
    st.divider()
    st.caption(
        "Runbooks and health data are simulated. Measured results are in"
        " `evals/RESULTS.md`."
    )

st.title("🤖 FlowAI: Incident Assistant")
st.markdown("Ask about a failing service, a timeout or an alert.")

if "agent" not in st.session_state:
    with st.spinner("Loading runbook index..."):
        st.session_state.agent = FlowAIAgent(variant=VARIANT)
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Describe the incident, for example: the API returns 502")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"), st.status("Investigating...", expanded=True) as status:
        try:
            result = st.session_state.agent.invoke_detailed(prompt)
            for step in result["trace"]:
                st.write(f"Tool `{step['tool']}` with `{step['args']}`")
            if result["retried"]:
                st.write("Removed details that were not in the runbooks.")
            status.update(label="Done", state="complete", expanded=False)
            reply = result["answer"]
        except Exception as exc:  # noqa: BLE001  (show any failure in the UI)
            status.update(label="Error", state="error", expanded=True)
            reply = f"Error while running the agent: {exc}"
        st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})