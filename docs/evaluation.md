# Evaluation

The evaluation runner measures routing, verdict accuracy, tool reliability,
latency and report quality. It calls the same screened chat pipeline as the
backend, but without HTTP or SSE. Cases run sequentially, each with a fresh
orchestrator and empty history.

## Dataset

The golden dataset is [eval/data/raw.jsonl](../eval/data/raw.jsonl):
one complete JSON object per line, with no blank lines or comments.
Use `val` cases for tuning and keep `test` cases held out for final comparisons.
Select the split with `SPLIT` in [eval/run.py](../eval/run.py).

Each case records:

- `id`, `seq_id`, `split` and the user `input`.
- `required_agents` and `required_tools` for routing checks.
- `expected_overall_decision`, using one of the five verdict categories.
- `required_report_facts`, including important figures, units and caveats.
- Verification dates and source URLs documenting the gold evidence.

Establish gold facts through direct source checks, not the agent's own answer.
`expected_research_claim` is authoring context and is not currently scored.
The runner supports single-turn cases, not multi-turn conversation evaluation.

## Metrics

| Metric | What it measures |
| --- | --- |
| Agent coverage | Whether all required agent names were called. |
| Tool routing | Whether all required tool names were called; argument values are not scored. |
| Overall verdict accuracy | Exact category match against the last decision marked `is_overall: true`. |
| Tool-attempt failure rate | Failed ordinary-tool attempts divided by total attempts; excludes agent-as-tool calls. |
| Investigation latency | Time for the screened investigation, excluding judge calls. |
| Relevance, coherence, fluency | Model-judged answer quality, scored 1-5. |
| Groundedness | Model-judged support from successful evidence-tool outputs, scored 1-5. |
| Completeness | Fraction of required gold facts correctly expressed, scored 0-1. |

Routing checks inspect recorded names, not successful execution. Ordinary-tool
records include attempts rejected before execution, such as budget failures.
Groundedness is unavailable when no successful evidence-tool records exist and
is excluded from that metric's average. Tool failure status is based on exceptions
and `[Tool Failure]` results; not every empty result or error-like message is
counted as a failure. A successful record is not proof of useful or valid evidence.

Aggregates include mean scores and mean, median, p95 and maximum latency.
The aggregate tool failure rate uses total failures divided by total attempts,
not the mean of per-case rates.

## Traces and outputs

The `investigation_trace` [context variable](system-architecture.md#context-variables)
collects agent/tool names, arguments, results and errors for one case.
Groundedness uses successful World Bank data and web/news results, not the
agent's report as its own evidence.

Each run creates a timestamped directory under `eval\runs\<split>` containing:

- `results.json`: answers, decisions and detailed judgments.
- `metrics.json`: per-case metrics and aggregates.
- `traces.jsonl`: execution records for diagnosing failures.

Snapshots are saved after completed cases; an aborted run preserves partial
output and re-raises the error. Traces can contain full inputs and retrieved
content, so review them before sharing. Generated run outputs are excluded from
Git and Docker build contexts.

## Run

Configure the normal research and screening services, set `JUDGE_MODEL`, and
start the MCP server. Then run from the repository root:

Bash and PowerShell

```bash
uv sync --locked --group eval
uv run --locked --group eval python -m eval.run
```

The dataset and artifacts are local, but investigations and judges call remote
services and can incur costs. Review traces alongside scores: the small,
World Bank-focused dataset does not establish broad web/news performance,
multi-turn quality or safety coverage.

Implementation: [runner](../eval/run.py),
[scoring and persistence](../agenticfactchecker/evaluation/common.py),
[judges](../agenticfactchecker/evaluation/judges.py).
