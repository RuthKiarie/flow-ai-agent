# FlowAI: DevOps Incident Assistant with Measured RAG Quality

**Live demo:** https://flow-ai-agent-rk.streamlit.app/

FlowAI helps triage incidents. It checks simulated service health, searches operational runbooks, and writes a remediation plan that cites sources.

## Run it

```bash
pytest -q                                  # 26 offline tests, no API key needed
python -m evals.run --variant both --rebuild
streamlit run streamlit_app.py
```
