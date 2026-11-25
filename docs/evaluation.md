# Evaluation plan

Draft for review.

## Goal

Evaluate the whole research chain, not just the final answer: whether the
question is understood, the right agents and tools are used, and the final
verdict and report are relevant, complete and supported.

## Golden dataset

Create 35 manually verified cases using the available tools: **30 development
cases and 5 held-out test cases**. Keep all turns of a case in the same split.
Cover numerical
claims, comparisons, trends, multi-part and causal claims, misleading framing
and insufficient evidence.

For this personal project, 35 cases is a manageable starting point. For a more
substantial evaluation, aim for at least 50 cases in total, including at least
10 held-out test cases. These are planning targets, not a guarantee of statistical
reliability; coverage and evaluation purpose also matter.

Include edge cases such as ambiguous dates or geography, multi-turn
clarifications, missing or conflicting data, tool errors and broader or split
tool requests. Add cases discovered through real use after manual verification.

### Format

Use **JSONL: one complete JSON object per user turn**, with no enclosing array.
Store development and held-out cases in separate files. Keep authoring sources,
execution traces and scores separate from gold expectations; never include
credentials.

### Dataset releases

Collect newly discovered edge cases separately, then periodically review and
publish a frozen dataset release (v1, v2, etc.). Do not silently change the
dataset during a benchmark run.

Record the dataset version, application revision, evaluator/rubric version,
judge deployment and relevant settings with each run. When releasing v2, run
the baseline and candidate on the same v2 cases; report unchanged-case results
separately where useful. Raw v1 and v2 averages are not directly comparable.

Keep discovered failures in the development/regression set. Maintain a held-out
test set that is not used for tuning, replacing exposed cases when needed.
Version the evaluation code/configuration separately from the dataset.

### What each case needs

| Field | Minimum contents | Used by |
| --- | --- | --- |
| `id` | Numeric case identifier, shared by turns in the same case. | Links the input, trace and evaluation results. |
| `seq_id` | Numeric turn position within the case, starting at 1. | Orders multi-turn execution and identifies turn-level results. |
| `input` | Exact user message as a string, including any dates or context needed for that turn. | Backend request and Relevance. |
| `expected_research_claim` | Expected self-contained claim string passed to the researcher; `null` when no research call is expected. Equivalent wording is allowed. | Question parsing accuracy. |
| `required_agents` | Minimum agent identities and expected callers. | Agent routing. |
| `required_tools` | Object keyed by tool name, with a dictionary of minimum required arguments as each value. `{}` requires the call but does not check its arguments. | Tool routing and Tool arguments. |
| `expected_decisions` | Claim text and accepted categories for the overall claim and distinct sub-claims; no separate claim ID. | Verdict accuracy. |
| `required_report_facts` | List of strings, each containing one required fact or caveat, including necessary units, dates and any numeric tolerances. | Report completeness. |

### Dataset rules

- The pair (`id`, `seq_id`) is unique. Execute turns in sequence, preserve actual
  conversation history within a case and reset it between cases.
- Identify judgments by case ID, sequence ID and field/list position.
- Compare the researcher's single `research_claim` argument semantically with
  `expected_research_claim`. Preserve geography, dates, measure and qualifiers
  such as "caused" or "always".
- For clarification-only turns, use `null` for the expected research claim and
  empty requirement lists/objects where appropriate. No expected or actual
  research call means parsing is N/A; a missing required or unexpected call
  fails.
- Tool arguments describe minimum coverage, not an exact trace. Wider ranges,
  extra countries and multiple valid calls are allowed.
- Score only manually verified cases. Do not add fields unrelated to the
  selected metrics or force verdicts on ambiguous questions.

### Example case

The following is pretty-printed JSON for readability. In the actual JSONL
dataset, this entire object occupies one line.

**Illustrative only:** the 1.0% observation below is a synthetic fixture, not a
verified UK statistic. Manually establish the correct report facts and verdict
before turning this illustration into a scored case.

The input explicitly requests news coverage as well as checking a numerical
claim, so both data and web/news research are justified.

```json
{
  "id": 1,
  "seq_id": 1,
  "input": "UK real GDP grew by 5% in 2023. Is that supported by World Bank data, and how did UK news coverage explain the country's economic performance that year?",
  "expected_research_claim": "Check whether World Bank data supports the claim that United Kingdom real GDP grew by 5% in 2023, and research how UK news coverage explained the country's economic performance in 2023.",
  "required_agents": [
    {"caller": "orchestrator", "agent": "researcher"},
    {"caller": "orchestrator", "agent": "decision_verdict"},
    {"caller": "researcher", "agent": "world_bank"},
    {"caller": "researcher", "agent": "web_news"},
    {"caller": "researcher", "agent": "critic"}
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
    },
    "search_web_news": {
      "query": "UK news coverage explaining the country's economic performance in 2023",
      "region": "GB",
      "responseFilter": ["news"]
    }
  },
  "expected_decisions": [
    {
      "claim": "UK real GDP grew by 5% in 2023.",
      "accepted_categories": ["Strong reject"]
    }
  ],
  "required_report_facts": [
    "The fixture reports UK annual real GDP growth of 1.0% in 2023, not 5%.",
    "Historical World Bank figures can be revised."
  ]
}
```

The numerical claim receives a verdict. The open question about news coverage
requires a sourced explanation, not a separate truth category; its factual
assertions are assessed for relevance and groundedness. Add any essential,
manually verified news findings to the required report facts when authoring
the real case.

Tool routing uses the keys of `required_tools`. Tool arguments uses only entries
with non-empty argument dictionaries. Evaluate minimum coverage across calls:

- **Date ranges:** the actual range must include the required period, not
  have identical endpoints. A request for 2022-2023 satisfies a requirement
  for 2023.
- **Countries, indicators and result categories:** required items must be
  covered; additional items are allowed. Accept equivalent scalar/list inputs
  where the tool supports them.
- **Multiple calls:** combine their coverage while preserving related arguments.
  Separate calls for each required country or year can pass. A call for the
  correct country in the wrong year plus a call for the correct year in the
  wrong country cannot satisfy that country/year requirement.
- **Free-text queries:** use semantic judgment for the required topic, geography
  and period, not exact wording. Structured codes still match exactly.

These are argument checks, not evidence-success checks: a correctly scoped
request can satisfy coverage even if execution fails.

For `search_web_news` in the main example, the evaluator checks query meaning,
region `GB` and inclusion of the required `news` category. Either of these
calls can satisfy the requirement; allowing additional web results also passes:

```json
[
  {
    "query": "UK economic performance in 2023 explained by news coverage",
    "region": "GB",
    "responseFilter": ["web", "news"]
  },
  {
    "query": "News analysis of United Kingdom economic performance during 2023",
    "region": "GB",
    "responseFilter": ["news"]
  }
]
```

Each contributing call must preserve the required query scope and region;
an unrelated news search cannot satisfy this requirement.
`responseFilter` specifies eligible categories, not a guarantee of returned
evidence. Dates in the query express search intent, not an enforced date filter.

For evaluation, agent components such as `decision_verdict` are counted under
agent routing, not tool routing, even when exposed through tool wrappers.

For multi-part claims, add a decision entry for each distinct sub-claim as
well as the overall claim. Add clarification expectations where the case
requires them. Tool-attempt failures and latency come
from actual run traces, not invented gold timings. Traces and results should
reference the case ID, sequence ID and dataset revision.

Groundedness also needs no gold field: compare the final report with retrieved
evidence in the same run's trace. The gold dataset does not supply that evidence.

## Metrics

Keep quality, execution reliability and performance separate rather than
combining them into one score. All ratios below are reported as percentages
(numerator / denominator x 100).

The execution trace is the primary artifact, including intermediate inputs and
outputs, the final report and timestamps. Gold expectations are comparison
references, not substitutes for the trace.
For groundedness, use the evidence returned to the system in the trace rather
than treating the gold fact list as the complete set of allowable assertions.

The next two columns show the comparison inputs explicitly. "Not required"
means the metric is calculated from the trace alone.

| Metric | Category | Golden dataset | Traces | How we judge it | How we score it | Azure AI Evaluation: built-in or custom |
| --- | --- | --- | --- | --- | --- | --- |
| Question parsing accuracy | Quality | Expected research claim string, or `null` when no research call is expected. | Actual `research_claim` argument passed by the orchestrator to the researcher. | LLM judge compares claim meaning, including geography, dates, measure and qualifiers, allowing equivalent wording. One pass/fail judgment per expected request; missing required calls fail. | Pass/fail per applicable turn; passing turns / applicable turns across the dataset. Expected-and-actual absence is N/A; an unexpected research call fails. | Custom LLM evaluator with deterministic checks for missing/unexpected calls. |
| Agent routing | Quality | Minimum agent requirements: agent identity and expected caller, with accepted alternatives if specified. | Agent-call events with names and parent/caller IDs. | Code checks each requirement for at least one matching call at the expected caller boundary. | Required agent requirements satisfied / required agent requirements. | Custom deterministic evaluator. |
| Verdict accuracy | Quality | Expected category or explicitly accepted categories for each overall claim and distinct sub-claim. | Decision-model responses and their target claims; final report for a separate reproduction check. | Match decisions to their target claims, then compare categories in code. Separately compare the final report with the actual decision responses for faithful reproduction. | Correct decisions / expected decisions. Missing required decisions fail. Report overall and sub-claim results separately. | Custom category-matching evaluator. |
| Report completeness | Quality | Individually checkable required facts, including essential units, dates, relationships, caveats and any accepted numeric tolerances. | Final report. | LLM judge marks each required fact correctly present or absent/incorrect, allowing paraphrases. | Required facts correctly expressed / required gold facts. Extra facts do not increase this score. | Custom per-fact LLM evaluator. Built-in Response Completeness uses a holistic rubric, not our fact-count percentage. |
| Groundedness | Quality | Not required. | Final-report assertions compared with retrieved source/tool evidence available to the system in the same run. | LLM judge checks evidence support with stated qualifications. Agent summaries are not independent source evidence; this does not independently verify source truth. | Built-in 1-5 score and explanation; retain its pass/fail output and configured threshold. Not an assertion-level percentage. | Built-in `GroundednessEvaluator`; map final report to response and retrieved evidence to context. |
| Relevance | Quality | Current input message and earlier input messages for the same case. No gold reference report is required. | Final report and actual conversation history up to the evaluated turn. | LLM judge checks whether the report answers the actual question, including clarifications, geography, period and scope, without drifting. Use the user messages, not the orchestrator's interpretation, as the reference. | Built-in 1-5 score and explanation; retain its pass/fail output and configured threshold. | Built-in `RelevanceEvaluator`; map the user question with relevant context to query and final report to response. |
| Tool routing | Tool quality | Tool names: keys of `required_tools`. | Tool-call events across all agent levels. | Code checks that each named tool was called at least once. Extra calls are allowed. | Required distinct tools called / required distinct tools. | Custom deterministic evaluator; built-in tool accuracy does not express our minimum-selection percentage. |
| Tool arguments | Tool quality | Non-empty argument dictionaries in `required_tools`, keyed by tool name, defining minimum coverage. | Recorded arguments across invocations of each tool. | Code checks required structured values, date-range inclusion and combined coverage across calls while preserving argument relationships. LLM judges free-text meaning. Broader valid requests are allowed. | Tools whose calls cover all required argument constraints / tools with non-empty required argument dictionaries. Missing required calls fail; empty dictionaries are excluded. | Custom coverage evaluator, with LLM judging for free text; built-in tool accuracy does not implement these coverage rules. |
| Tool-attempt failure rate | Tool reliability | Not required. | Tool invocation statuses, results, rejections and exceptions. | Code classifies each invocation using the tool execution contract, including explicit `[Tool Failure]` results even when the wrapper returns normally. | Failed invocations / all tool invocations. Lower is better. | Custom deterministic evaluator. |
| End-to-end latency | Latency | Not required; an agreed timing target may be added later. | Request acceptance timestamp before screening and response completion or explicit failure timestamp for the same investigation. | Code subtracts start from end, including screening and retries but excluding evaluation-judge time. | End minus start in seconds; report median, p95 and maximum. | Custom timing calculation from backend trace, not evaluator execution time. |
| Agent/tool latency | Latency | Not required. | Start/end timestamps or durations on individual agent/tool spans, paired by call ID. | Code calculates elapsed time per invocation, grouped by agent/tool. | End minus start in seconds; report median, p95 and maximum per agent/tool. Do not sum overlapping nested durations. | Custom timing calculation from invocation spans. |

Extra calls do not fail the minimum-routing checks, but any resulting evidence
or report errors still count. Completeness checks expected facts; groundedness
checks evidence support; relevance checks whether the question is answered.
Agent routing checks required calls, not overall investigation success.

Missing required behaviour counts as failure. A metric with no applicable
requirements is N/A. Average applicable per-case percentages for dataset
summaries, retaining counts and individual failures.

Separate invalid arguments, configuration/authentication errors, timeouts,
rate limits, service errors, malformed responses and budget exhaustion.
A valid "no data available" response is not an execution failure.

Routing can pass even if execution fails. Each retry counts as another tool
invocation. For dataset tool-attempt failure rate, divide total failed
invocations by total invocations and show both counts.

Report median, p95 and maximum latency, separating completed reports from failed
investigations. With 35 cases, p95 is only a rough tail indicator, especially
when reporting the 5-case held-out set separately.
Latency is initially descriptive, not pass/fail. Once a target is agreed,
report the percentage of investigations completed within it.

## Framework choice

**Selected approach:** Azure AI Evaluation SDK with built-in groundedness and
relevance evaluators, and custom evaluators for our remaining metric definitions.
Keep the JSONL dataset framework-independent.

Use code for deterministic checks and LLM judges for semantic checks as
specified in the metrics table. Use the built-in rubrics for groundedness and
relevance; preserve our custom scoring rules elsewhere. Capture execution
traces in the backend. Configure a separate judge deployment so it can remain
fixed while agent models change.

Validate Foundry judge compatibility and data handling before full
implementation. Store results locally and keep hosted tracing disabled unless
explicitly approved.

## Development steps

### 1. Local FastAPI backend

- Keep raw reasoning/debug printing out of backend execution, including nested
  agents. Initially show a simple waiting indicator.
- Expose investigation execution through a chat endpoint; make the existing
  chat interface use it.
- Preserve screening, conversation handling and tool-budget behaviour in the
  backend. For personal use, run one investigation at a time without locking;
  concurrent requests require isolated budgets and protected history updates.

### 2. Live progress and cooperative cancellation

- Emit request-scoped execution events for agent/tool starts, completions and
  failures, including nested calls. Display safe step messages, not raw model
  reasoning, sensitive arguments or unscreened tool results.
- Run the investigation in a worker thread and forward events through a
  request-specific queue. Stream them from FastAPI using SSE framing; have the
  frontend consume the POST response incrementally.
- Send the final response only after screening passes and history is committed.
  Failures after streaming starts use explicit error events rather than a new
  HTTP status.
- On frontend disconnect, signal cancellation. Allow the current external
  request to finish, but check cancellation before subsequent model/tool calls,
  nested agent execution and retries, including client-library retries.
  Do not forcefully terminate the worker thread.
- Stop cancelled investigations without committing the incomplete turn.
  Check cancellation before history commit and clean up the worker and queue.
  Cancellation detected after commit cannot undo a completed turn.
- Use the same execution-event source for live progress and the trace in step 3.

### 3. Opt-in, request-scoped execution trace

- Add `include_trace`, defaulting to `false`, to return a structured,
  request-isolated trace, including on failures where possible.
- Keep traces local and opt-in. Exclude credentials, authentication headers and
  private model reasoning.

**Trace definition:** one structured record per user turn, containing the
request/response and the nested calls made while processing it. It records
observable execution, not internal model reasoning.

| Trace content | Required fields |
| --- | --- |
| Request | Investigation ID, exact user input, conversation history supplied to the backend, start/end timestamps, elapsed duration and completion/failure status. |
| Response | Final user-facing report or explicit failure. |
| Calls | Unique call ID, parent call ID, kind (`agent` or `tool`), component name, inputs/arguments, returned output, status, start/end timestamps and elapsed duration. |
| Errors | Failed call ID or request-level failure, error category and a safe diagnostic message. Preserve explicit tool-error/failure outcomes even when a wrapper returns normally. |
| Progress | Ordered execution-status events with timestamp, related call ID and a short safe message such as "Researching World Bank data" or "Reviewing the evidence". |

Use parent IDs to reconstruct caller relationships and preserve all nested
calls, including the researcher, specialists, critic and decision component.
Capture actual researcher and decision arguments, decision responses, source
tool results and the final report without silently truncating evaluation
content. Use monotonic elapsed durations for timing and UTC timestamps for
inspection. Keep unavailable fields explicit on interrupted runs.

Emit progress messages from actual stage/call events and record them in the
trace, not from raw model reasoning. The final-return endpoint cannot display
these steps live on its own.

Feed trace collection from the execution events introduced in step 2. Do not
repeatedly poll the accumulated trace or expose detailed trace payloads to the
progress display. Keep final-response screening and history commit rules unchanged.

### 4. Evaluation runner script

- Load JSONL cases and call the same endpoint with `include_trace: true`,
  preserving multi-turn history.
- Link responses and traces to case ID, sequence ID and dataset revision.
- Run Azure AI Evaluation evaluators and save judgments, explanations and
  aggregate metrics locally.
- Execute sequentially; prove the workflow on two or three verified cases
  before running the 30 development cases and 5 held-out test cases.

Use one investigation path for chat and evaluation. No separate evaluation
service or UI is needed.

### 5. Local evaluation storage

Use a local `eval` directory with versioned datasets and separate run outputs:

```text
eval\
  datasets\
    v1\
      development.jsonl
      test.jsonl
  runs\
    <run-id>\
      manifest.json
      traces.jsonl
      results.jsonl
      summary.json
```

- **Datasets:** manually verified gold rows. Keep released versions unchanged.
- **Manifest:** run ID, dataset version/split, application and evaluator
  revisions, judge deployment, relevant configuration and run timestamps.
  Do not record secrets.
- **Traces:** one record per evaluated turn, adding its numeric `id` and
  `seq_id` to the backend trace.
- **Results:** one record per turn with metric scores, judge explanations,
  per-requirement judgments and explicit evaluation errors.
- **Summary:** aggregate scores/counts, latency statistics and failed or
  incomplete evaluations, reported separately for development and test.

Write trace and result records as turns finish so interrupted runs retain
completed work. Give each run a unique directory; do not overwrite previous
results. Keep generated run outputs ignored by Git. Dataset inclusion in
version control requires reviewing the inputs for sensitive content.

"Local evaluation" means the runner and artifacts are local. LLM judges still
call the separately configured Foundry deployment; it does not mean offline
inference. Do not upload artifacts to hosted tracing or Foundry project storage
unless explicitly approved.

## Running and reviewing

Review the initial 35 cases' judgments manually, retaining explanations and
failure details. Report individual results and aggregate metrics; genuinely
non-applicable checks are N/A, not automatic passes.

Keep held-out cases out of prompt tuning. Repeatedly tuned cases become
regression tests rather than independent evaluation.

