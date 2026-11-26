# FlowAI: DevOps Incident Assistant with Measured RAG Quality

**Live demo:** https://flow-ai-agent-rk.streamlit.app/

FlowAI helps triage incidents. It checks simulated service health, searches operational runbooks, and writes a remediation plan that cites sources.

## Run it

```bash
pytest -q                                  # 26 offline tests, no API key needed
python -m evals.run --variant both --rebuild
streamlit run streamlit_app.py
```
## How FlowAI is evaluated

### What is compared

| | Baseline | Improved |
| --- | --- | --- |
| Chunking | fixed 500-character chunks | one chunk per runbook section, with title and section name |
| System prompt | original | cites runbooks, uses only tool results, refuses to guess |
| Tool rounds | 1 | up to 3 |
| Verification | none | details not found in tool results are removed or flagged for human review |

Both variants use the same six simulated runbooks, the same model and the same questions, so the only differences are the ones in the table.

### The evaluation set

`cases.jsonl` has 24 hand-written incident questions:
- 18 in-scope (3 per runbook): each names the runbook that should be retrieved and the key facts a correct answer must contain.
- 6 out-of-scope (for example Kubernetes or Kafka problems that no runbook covers): the correct behaviour is to say no runbook was found.

`tests/test_cases.py` checks that every expected fact really appears in its runbook, so the set cannot drift away from the data.

### Metrics

| Metric | Meaning |
| --- | --- |
| Retrieval hit@4, MRR | Is the right runbook in the top 4 results, and how high? |
| Fact coverage | Share of required facts present in the answer |
| Hallucination rate | Share of answers with a command or setting in backticks that is not in the tool results |
| Abstains correctly | Out-of-scope questions where the answer says no runbook was found |
| Wrongly abstains | In-scope questions where it refused anyway |
| Flagged for human review | Answers still carrying unverified details after the retry |

### Run it

```bash
export OPENAI_API_KEY=...
python -m evals.run --variant both --rebuild
```

This writes `evals/results/*.json` (every answer, for inspection) and `evals/RESULTS.md` (the comparison table). Use `--limit 3` for a quick smoke test.

### Limits you should know about

- Small set. 24 questions is enough to catch regressions, not to claim a benchmark. One case is 4 to 6 percentage points.
- The hallucination metric and the improved agent use the same grounding check. The improved variant is built to pass it, so its score will look good by design. Read at least 10 answers in results/*.json by hand, especially from the baseline, and note what the check misses.
- It only sees details in backticks. An invented step written in plain words is not caught.
- Abstention is detected by phrases such as "no relevant runbook". A correct refusal in other words counts as a miss.
- Results vary slightly between runs, even at temperature 0. Run it twice and report the range if the numbers matter.
- Runbooks and health data are simulated.
