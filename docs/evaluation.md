# Evaluation

## Overview

The evaluation suite measures agent/tool selection, overall verdict accuracy,
tool-attempt reliability, investigation latency and report quality. It combines
deterministic checks with LLM judges for relevance, coherence, fluency,
groundedness and completeness.

The runner is [eval/run.py](../eval/run.py), with loading, scoring and saving
helpers in [evaluation/utils.py](../agenticfactchecker/evaluation/utils.py) and
judges in [evaluation/judges.py](../agenticfactchecker/evaluation/judges.py).
It runs sequentially and calls the
shared screened `chat_logic` directly, without the HTTP backend.
Each case starts with a new orchestrator and empty conversation history.
The runner supports single-turn evaluation only.

The dataset and run artifacts are local. Investigations still call the configured
model and research APIs; local storage does not mean offline inference.

### Module layout

```text
agenticfactchecker\
  evaluation\
    __init__.py
    judges.py
    utils.py
eval\
  run.py
  data\
    raw.jsonl
  runs\
```

- `agenticfactchecker.evaluation.judges` contains cached judge builders,
  built-in evaluator wrappers, and the custom completeness schema and scoring.
- `agenticfactchecker.evaluation.utils` contains dataset loading, investigation
  execution, deterministic checks, evidence extraction, aggregation and saving.
- `eval.run` is the command-line runner. It coordinates execution and evaluation.

Evaluation helpers are part of the application package; datasets and generated
artifacts remain outside it. Default data and output paths resolve to the
repository's top-level `eval` directory relative to the helper module, not the
shell's working directory. These defaults assume a source checkout; an installed
wheel does not include the dataset or run directories.

## Golden dataset

### Format

The golden dataset is [eval/data/raw.jsonl](../eval/data/raw.jsonl).
It is a local **JSONL file: one complete JSON object per line**, with no enclosing
array. The loader expects a valid JSON object on every line, so do not add
blank lines or comments.

Gold expectations must be established through direct API/tool checks and
manually reviewed evidence, not an agent's answer. The dataset contains
World Bank cases. Statistical values can be revised; record verification
sources and dates when adding cases or publishing dataset versions.

### What each case needs

| Field | Contents | Use |
| --- | --- | --- |
| `id` | Numeric case identifier. | Connects the case, results, metrics and trace. |
| `seq_id` | Numeric turn position, starting at `1`. | Identifies the turn; the runner does not preserve history between rows. |
| `input` | Exact user question or claim, including relevant geography and dates. | Investigation input, relevance and coherence evaluation. |
| `expected_research_claim` | Expected self-contained claim passed to the researcher; `null` can represent no expected research call. | Reserved for question-parsing evaluation; not scored by the runner. |
| `required_agents` | List of objects containing an `agent` name. An optional `caller` field is accepted. | Agent coverage checks names only; `caller` is ignored. |
| `required_tools` | Object keyed by tool name, with an argument dictionary as each value. | Tool routing checks the keys only. Argument dictionaries are retained as authoring context, not scored. |
| `expected_overall_decision` | One category for the complete user claim: `Strong accept`, `Weak accept`, `Neutral`, `Weak reject` or `Strong reject`. | Overall verdict accuracy. Sub-claims are not scored. |
| `required_report_facts` | Non-empty list of individually checkable facts and caveats, including units, periods and numeric tolerances where necessary. | Report-completeness evaluation. |

Each row must have a unique `(id, seq_id)` pair. The loader does not enforce
uniqueness or validate the full schema. Supported cases are single-turn claims
with `seq_id: 1` and one gold overall decision. Greeting and clarification-only
cases without a gold decision are not supported by verdict scoring.

### Example

The following dataset case is formatted across lines for readability. Store
the complete object on **one line** in the JSONL file.

```json
{
  "id": 1,
  "seq_id": 1,
  "input": "According to World Bank data, UK real GDP grew by 5% in 2023.",
  "expected_research_claim": "Check whether World Bank data supports the claim that United Kingdom real GDP grew by 5% in 2023.",
  "required_agents": [
    {"caller": "orchestrator", "agent": "researcher"},
    {"caller": "researcher", "agent": "world_bank"},
    {"caller": "researcher", "agent": "critic"},
    {"caller": "orchestrator", "agent": "decision_verdict"}
  ],
  "required_tools": {
    "get_country_codes_world_bank": {
      "country_name": ["United Kingdom"]
    },
    "list_indicators_world_bank": {},
    "get_indicator_data_world_bank": {
      "indicator_codes": ["NY.GDP.MKTP.KD.ZG"],
      "country_codes": ["GBR"],
      "year_start": 2023,
      "year_end": 2023
    }
  },
  "expected_overall_decision": "Strong reject",
  "required_report_facts": [
    "World Bank data reports UK annual real GDP growth of approximately 0.27% in 2023, not 5%.",
    "The indicator measures annual inflation-adjusted GDP growth, not the level of GDP."
  ]
}
```

`expected_overall_decision` applies to the complete input. Tool requirements are
defined by the keys of `required_tools`: for example,
`list_indicators_world_bank: {}` requires a catalogue call. Argument values do
not affect routing scores.

## Trace capture

[`run_tool_call`](../agenticfactchecker/tools/common.py) records execution data
used by the metrics: component names, arguments, returned outputs, exceptions
and ordinary-tool outcomes.

The [`investigation_trace` ContextVar](../agenticfactchecker/tools/common.py)
holds the trace for the active execution context. The
[evaluation runner](../eval/run.py) creates a fresh trace
dictionary per case and installs it with `.set()`. Nested calls access that same
dictionary, so their records accumulate in one investigation. Records are
appended before invocation and updated with their results or errors. The
previous context is restored with `.reset()` in `finally`.

### Trace configuration

The evaluation runner owns the trace scope:

```python
trace = {"agents": [], "tools": []}
token = investigation_trace.set(trace)
try:
    response = run_case(user_input)
finally:
    investigation_trace.reset(token)
```

Neither `run_case` nor `chat_logic` accepts trace arguments. Tools read the
active dictionary directly from the ContextVar. The runner retains its own
reference, so it can save partial records after an exception even after the
context is reset. Ordinary backend requests do not install a trace; the
ContextVar defaults to `None`, which disables recording.

### What is recorded

| Record | Fields |
| --- | --- |
| Agent call | `agent`, parsed `arguments`, and returned `result` or exception `error`. |
| Ordinary-tool attempt | `tool`, `arguments`, `result` when available, `status` (`success` or `failed`), and exception `error` where applicable. |
| Decision call | Agent record whose arguments include the judged `claim`, `evidence_report` and required boolean `is_overall`. |

Ordinary-tool attempts are recorded before validation, so rejected attempts are
not lost. Arguments initially contain the raw JSON string and are replaced by a
dictionary if parsing succeeds. Malformed arguments remain raw in the trace.

Ordinary-tool outcomes are `failed` for exceptions, rejected calls and returned
strings beginning with `[Tool Failure]`. A valid "no data found" response is
`success`: this describes execution, not evidence quality or claim truth.

Agent-wrapper calls belong in `agents`, not `tools`. Tool-attempt failure rate
therefore excludes the researcher, specialists, critic and decision wrappers.
Rejected agent calls before invocation are not recorded as agent events.
Caller IDs, per-call timing and internal model reasoning are not captured.

Keep traces local and review them before sharing: arguments and outputs can
contain complete user claims, reports and retrieved evidence. Do not put
credentials or authentication headers into datasets or artifacts.

## Local output per run

Each run creates a unique timestamped directory before executing cases:

```text
eval\
  data\
    raw.jsonl
  run.py
  runs\
    <run-id>\
      results.json
      metrics.json
      traces.jsonl
```

| File | Contents |
| --- | --- |
| `results.json` | JSON array of detailed case results: identifiers, input, final response, decisions, deterministic checks and full judge outputs, including explanations and per-fact completeness judgments. |
| `metrics.json` | JSON array of per-case scores, durations and counts, followed by the aggregate row. Groundedness is `null` when evidence is unavailable. No explanations or nested judgments. |
| `traces.jsonl` | One JSON object per line containing `id`, `seq_id` and the execution `trace`. |

The detailed `decision` result contains `result`, `passed` and `expected`, with
an `error` if the overall decision is unavailable or invalid.
`tool_routing` and `agent_coverage` results list missing requirements.
`tool_failures` contains `failed_attempts`, `total_attempts` and `rate`.

Metrics use `0` and `1` for failed/passed checks and decimal fractions for
rates, not percentages. Durations are in seconds.
The aggregate row uses **`"id": "agg", "seq_id": "agg"`**. Match other rows
across files by their numeric `(id, seq_id)`; the aggregate has no corresponding
result or trace.

Files are updated after each completed case in the same run directory. Each
file is written to a temporary file and then replaced, so an interrupted write
does not truncate its previous snapshot. The three replacements are not a
single transaction.

If an investigation or evaluation raises, the runner saves the current case's
partial trace, any returned response and recorded judge outputs, and an error
type/message in `results.json`, then re-raises the error. This also covers
`KeyboardInterrupt`; forced process termination and power loss cannot trigger
failure saving. Trace records still in flight are not checkpointed during a case.
Result rows have `status: "completed"` or `"failed"`. Failed cases have no metric
row and are excluded from aggregates; if none completed, metrics is `[]`.
Previous run directories are not overwritten. Saving requires a writable disk;
storage failures still propagate.

## Implemented metrics

Selection, verdict matching and execution metrics use deterministic Python
checks. Report-quality metrics use the judges described below.

| Metric key | Per-case calculation | Aggregate |
| --- | --- | --- |
| `tool_routing` | `1` if every required tool name appears in the trace; otherwise `0`. Extra/repeated calls are allowed. | Mean of case scores: fraction of cases satisfying all required tools. |
| `agent_coverage` | `1` if every required agent name appears; otherwise `0`. Caller relationships are ignored. | Mean of case scores. |
| `verdict_accuracy` | Compare the last decision marked `is_overall: true` with `expected_overall_decision`; match is `1`, otherwise `0`. | Mean of case scores. |
| `tool_attempt_failure_rate` | Failed ordinary-tool attempts divided by all ordinary-tool attempts. Rejections count. No attempts gives `0`. Lower is better. | Total failed attempts divided by total attempts, not the mean of case rates. No attempts across the run gives `0`. |
| `latency_seconds` | `perf_counter()` difference around `run_case`, including orchestrator setup, screening, model calls and tool work; excluding metric checks and saving. | Mean duration. |
| `tool_attempts` | Number of ordinary-tool attempts. | Sum across cases. |
| `failed_tool_attempts` | Number of failed ordinary-tool attempts. | Sum across cases. |
| `relevance` | Built-in judge evaluates whether the response addresses the user query, scored 1-5. | Mean score. |
| `coherence` | Built-in judge evaluates logical organisation and consistency using query and response, scored 1-5. | Mean score. |
| `fluency` | Built-in judge evaluates the response's language quality, scored 1-5. | Mean score. |
| `groundedness` | Built-in judge compares the response with successful research-tool outputs, scored 1-5; `null` if no evidence is available. | Mean of available scores; `null` if none are available. |
| `completeness` | Custom judge checks each gold fact; correctly present facts / required facts, scored 0-1. | Mean of case scores. |

### Judge configuration and execution

Install the optional evaluation dependencies with `uv sync --group eval`.
Judges use `JUDGE_MODEL` on the resource configured by `FOUNDRY_URL`, with Entra
authentication. In `.env`, `JUDGE_MODEL='${CHAT_MODEL}'` reuses the chat
deployment; a separate judge deployment can be specified to keep evaluation
fixed while changing agent models. Restart after changing configuration because
judge builders are cached.

The runner calls relevance, coherence, fluency, groundedness when evidence is
available, and completeness after each investigation. All judge time is
excluded from `latency_seconds`. SDK built-in evaluators use their default
pass threshold of 3; full outputs retain explanations and threshold information,
while metrics store raw scores.

Groundedness context includes only successful `get_indicator_data_world_bank`
and `search_web_news` attempts. Exact duplicate tool/argument/result records
are removed. Full results, including returned source URLs and metadata, are
preserved without truncation. Catalogue lookups, country-code lookups, failed
attempts and agent summaries are excluded. Groundedness measures support from
the supplied evidence, not independent source truth. No evidence skips the
judge and records an explicit unavailable result with a `null` score.

Completeness sends numbered `required_report_facts` and the final report to the
judge using structured output. Pydantic validates `index`, `present` and `reason`;
scoring additionally requires exactly one judgment per gold fact. Equivalent
wording is allowed; missing or incorrect facts fail. Python calculates the
fraction, so extra report content does not increase completeness.

Judge exceptions and invalid outputs currently abort the run rather than create
fallback scores. A relevance, fluency or coherence score is not a factual-accuracy
check, and judge assessments require manual review.

Routing measures selection, not successful execution. A correctly named tool
with invalid arguments can pass routing and count as a failed attempt.
Empty routing requirements score `1`. Routing scores are whole-case
pass/fail, not the fraction of individual requirements satisfied.

### Overall verdict selection

The orchestrator marks overall decision calls with `is_overall: true` and
sub-claim calls with `false`. This marker is trace metadata; it is not sent to
the decision model.

The evaluator scans decisions backwards and selects the last marked overall
call, even if a sub-claim call occurred later. A failed latest overall call does
not fall back to an earlier successful one. A missing overall call or invalid
choice fails the comparison with an explicit explanation.

The marker identifies the decision target without claim-text matching. Correct
labeling depends on
the orchestrator. The evaluator does not score sub-claim verdicts or whether the
final report reproduces the decision.

### Latency statistics

The aggregate row also contains:

- `latency_median_seconds`: middle duration, averaging the two middle durations
  for an even number of cases.
- `latency_p95_seconds`: nearest-rank p95. Sort durations and take the
  `ceil(0.95 * number_of_cases)`-th observation.
- `latency_max_seconds`: longest duration.

Small samples provide a weak estimate of tail latency; for fewer than 20 cases,
nearest-rank p95 equals the maximum. Timing is descriptive, not pass/fail.
Exceptions that abort execution are not saved as separate failed-investigation
timings.

## Valuable metrics to expand

These are possible additions, not implemented requirements:

- **Question parsing accuracy:** did the researcher receive the intended
  geography, dates, measure, qualifiers and complete claim?
- **Report completeness:** what fraction of required gold facts and caveats
  were correctly expressed?
- **Groundedness:** does the retrieved evidence support the final report?
- **Relevance:** does the report answer the actual user question?
- **Budget exhaustion rate:** how often do investigations hit the overall or
  researcher limit? Useful for identifying overly expensive research paths.
- **Failure breakdown:** distinguish validation, authentication, timeout,
  rate-limit and service failures rather than relying only on one failure rate.
- **Clarification handling:** does the system ask for essential missing context
  rather than make unsupported assumptions?
- **Task completion:** did the agent finish the requested investigation, rather
  than merely call the required components? Evaluate against a gold completion
  checklist with judge or manual review.
- **Repeatability:** do repeated runs of the same case produce consistently
  correct outcomes? Compare success rates and verdict variation across runs.
- **Failure recovery:** does the agent handle timeouts, unavailable sources and
  invalid responses appropriately? Inject controlled failures and check recovery,
  stopping and explicit failure reporting.
- **Termination/loop rate:** does the investigation finish naturally, or repeat
  calls until a budget or model-loop limit stops it? Use trace analysis and
  additional stop-reason capture.
- **Cost efficiency and token usage:** measure calls, tokens and monetary cost
  per successful investigation, alongside quality. This requires additional
  usage capture; low cost alone does not imply good performance.
- **Citation support:** do cited sources support the claims attached to them?
  Use evidence-aware judge or manual review, not just URL-presence checks.
- **Unnecessary tool use:** are calls redundant or unrelated to the task?
  Use judge or manual labeling; extra calls are not automatically unnecessary.

Prioritise task completion, failure recovery and repeatability after the planned
semantic checks. Together they test whether investigations finish, cope with
problems and behave reliably, beyond agent/tool-name coverage.

Tool-argument scoring, caller-aware agent routing, individual agent/tool latency
and decision reproduction are intentionally outside the current scope.

## TODO

### Remaining judge work

Built-in report judges use the
[Azure AI Evaluation SDK](https://learn.microsoft.com/en-us/python/api/overview/azure/ai-evaluation-readme?view=azure-python).
The remaining planned semantic metric is question parsing.

| Metric | Evaluator | Inputs | Planned output |
| --- | --- | --- | --- |
| Question parsing | Custom semantic judge, with deterministic missing/unexpected-call checks. | `expected_research_claim` and actual researcher `research_claim`. | Per-case pass/fail plus explanation; equivalent wording is allowed. |

For groundedness, gold report facts are not the evidence context. Use recorded
source/tool outputs; agent summaries are not independent sources. Groundedness
does not independently establish whether an original source is true.

Store explanations and per-fact judgments in results, with raw numeric scores
in metrics. Judge calls should operate on saved outputs where possible, so
re-evaluation does not require another investigation. Keep judge time and cost
separate from investigation latency. Judge calls still send their evaluation
inputs to the configured model; keep hosted artifact tracing/upload disabled
unless explicitly approved.

### Dataset expansion and train/test split

- Expand beyond the current two cases using manually verified API/tool evidence.
  Cover comparisons, trends, multi-part claims, misleading wording,
  insufficient/conflicting evidence and tool failures.
- Include cases discovered through real use. Review inputs for sensitive content
  before committing them.
- Split into development/train and held-out test files. Here "train" means cases
  used for prompt/rubric tuning; model training is not required.
- A starting target is 30 development cases and 5 held-out cases. Coverage and
  quality matter more than reaching a particular count.
- Keep all turns of a case in the same split. Do not tune prompts or evaluator
  rubrics using held-out test failures.
- Freeze and version dataset releases. Record verification sources/dates,
  application revision, evaluator version, judge deployment and relevant
  settings with runs; run manifests are not implemented yet.
- Compare baseline and candidate on the same dataset release and split.
  Repeatedly tuned cases are regression/development cases, not independent tests.

### Runner improvements

- Allow continuing after case-level failures; currently errors are saved and
  re-raised without converting them into scores.
- Validate dataset schema and unique IDs before calling paid services.
- Preserve conversation history for sequential turns within each case.
- Define N/A behavior for future semantic metrics and no-decision cases.
  Current routing empty-requirement scores and no-tool failure rates remain as
  documented above.

## Running and reviewing

### Run

From the repository root, configure service access as described in the
[README](../README.md) and [API access notes](notes.md#api-access), then run:

```powershell
uv run --group eval python -m eval.run
```

The runner reads `eval\data\raw.jsonl`, enables tracing, prints case results and
writes the three output files under `eval\runs\<run-id>`. Dataset, split and
judge configuration are not exposed as command-line options. A live run can incur
model/API charges; it does not require starting the local backend.

### Review

1. Read `metrics.json` for case scores and the `"agg"` row. Exclude that row when
   counting cases; inspect failure rates and latency separately from quality.
2. For a failed check, use the same `(id, seq_id)` in `results.json` to find
   missing agents/tools, expected versus returned overall verdict, or failure
   counts.
3. Inspect the matching line in `traces.jsonl` for actual requests, tool results,
   rejections, error messages and the `is_overall` decision marker.
4. Review the final report and judge explanations manually. Inspect individual
   completeness judgments and whether groundedness used sufficient evidence.
   High judge scores do not prove factual correctness; semantic question-parsing
   evaluation remains unimplemented.
5. Check that empty requirements or no-tool cases are not hiding missing gold
   expectations. A normal "no data" response is not an execution failure, but
   may explain an insufficient-evidence verdict.
6. When changing prompts or models, use the same verified cases and retain
   previous runs. Small datasets and p95 estimates should not be treated as
   proof of general reliability.

Evaluation requires decision markers, returned outputs and tool statuses in
the trace. Runs missing these fields must be collected again rather than
reconstructed with assumed values. Review new cases and judge explanations
manually before relying on aggregate scores.
