# Agentic Fact Checker

# political / economic focus?

To work on:

- evaluation setup
- Better tests
- async tool calls?
- streaming tool calls to frontend (plan in docs/streaming)
- MCP host?
- frontend streamlit?
- Containerise frontend and backend as microservices - network?
- Docker compoase both at once?
- documentation
- tool validation between - change contracts etc
- add disclaimer to readme and also in cli or frontend - not responsinle for unfactual info nor controversial opionions. Use as a reasearch tool
- disclaimer to readme and front end saying - decision based on found evidence from sources. Not vertified the original source. label based on provided infomation, indicator of confidence but should not be treated as definitive probability. Also decision models are a new space.
- on topic first pass guardrail for eco fact checking

- change name? Economic multi agent research system? emars
- if reject or something, any evidence what caused this? ie did migration cause NHS spending to icnrease >> NO, but here is what could have instead
- This has happened up to now so what will happen if this trend continues based on X, Y, Z
- Future trends? OECD SDMX, IMF Data API / DataMapper API or even linear reg?
- Why questions also not just claims fact checking, like how or what or why

----------------------- 

- Foundry intergrated with hosted agents??
- Explore patterns of message queues rather than just tool calls?
- memory?


<!-- 
1. IMF Data API / DataMapper API (Best for Global Outlooks)
API Availability: Yes.

How it works: The IMF provides robust public APIs utilizing the SDMX standard ([https://api.imf.org/external/sdmx/3.0](https://api.imf.org/external/sdmx/3.0)) as well as a dedicated DataMapper API ([https://www.imf.org/external/datamapper/api/v2](https://www.imf.org/external/datamapper/api/v2)).

What you can pull: You can programmatically query multi-year outlook datasets (like the World Economic Outlook) for GDP growth forecasts, inflation projections, and financial balances by country code without needing an API key.

2. OECD SDMX REST API (Best for Developed Country Outlooks)
API Availability: Yes.

How it works: The OECD hosts its massive Economic Outlook forecasting datasets directly on its public SDMX-JSON REST API ([https://sdmx.oecd.org/public/rest](https://sdmx.oecd.org/public/rest)).

What you can pull: Semiannual projections for member countries (including the UK and USA) covering growth, employment, and fiscal gaps. Because it uses standard SDMX paths, it follows the same architecture style as the OECD historical toolset. -->

## Related Projects

- [Secure Azure ML environment](https://github.com/henrysrtaylor/azure-secure-ml-env): Infrastructure for securely hosting ML workloads.
- [Azure RAG workflow accelerator](https://github.com/henrysrtaylor/azure-rag-accelerator): Retrieval-augmented generation workflows with your data.

## Core Components

- sample

### World Bank data flow

The researcher groups related statistical evidence needs for the same countries
and period into one World Bank specialist request. The specialist owns indicator
selection and country-code lookup; the researcher has no direct catalogue tool.

The agent uses three tools in [tools/world_bank.py](agenticfactchecker/tools/world_bank.py):

1. `list_indicators_world_bank`: choose a measure from the local catalogue.
2. `get_country_codes_world_bank`: resolve country names to World Bank codes.
3. `get_indicator_data_world_bank`: fetch the chosen measures, countries and years.
   It returns values with units, missing years and the request URLs for citations.

The `topics`, `country_name`, `indicator_codes` and `country_codes` arguments
require JSON arrays, even for one item (for example `{"topics": ["macro_growth"]}`).
Plain strings and JSON-encoded array strings are rejected by tool validation.

The first two tools are independent and can run together; the third uses their
results. For example, to check UK GDP growth in 2023, find the GDP growth indicator,
resolve the United Kingdom to `GBR`, then fetch that indicator for 2023.

The tool module loads the catalogue once and keeps two dictionaries: one grouped
by topic for browsing, and one keyed by indicator code for validation and fetching.
Topic names in the tool description and runtime validation come from the
catalogue; adding a topic does not require updating a separate type definition.
Country matching and the cached country list live in the tool module.
[tools/common.py](agenticfactchecker/tools/common.py) handles HTTP requests and
retries. The data request and pagination loop live directly in
`get_indicator_data_world_bank`.
API and response errors propagate to the shared tool runner in
[tools/common.py](agenticfactchecker/tools/common.py), which returns a
`[Tool Failure]` message. The World Bank tools do not catch and reformat those
errors themselves.

In the [catalogue](agenticfactchecker/tools/utils/world_bank_indicators.json),
`source` is a World Bank database ID (`2` means World Development Indicators),
not the name of the original organisation that supplied a figure.

## Investigation tool budgets

Every model request receives the current local date, including specialist,
critic and decision requests. The date is refreshed for each request, so the
cached orchestrator does not retain yesterday's date. Agents are instructed
to distinguish forecasts and incomplete current-year data from actuals.

Each turn allows at most 50 tool calls. Each researcher invocation gets a fresh
allowance of 40 nested calls, including specialist handoffs, their tools and
critic calls; a retry gets a new research allowance but does not reset the
overall budget. There are no separate reserves for
critic review or decisions. These limits are in `ChatConfig`.
Rejected budget attempts do not consume a call, and unused
research capacity does not bypass the overall cap.
The overall budget dictionary is created per turn and the researcher budget
per researcher invocation. Both are accessed through `ContextVar` objects.
Nested research calls subtract from both budgets; calls outside research
subtract only from the overall budget. Setup and cleanup use `try/finally`
in the chat pipeline and researcher wrapper, not context-manager helpers.

## Future Roadmap

- sample

## Project Structure

```text
py-project-starter/
├── .github/
│   └── workflows/
│       └── ci.yml          # Continuous integration workflow
├── project_name/           # Application package
│   ├── utils/              # Reusable helper modules
│   ├── __init__.py         # Public package interface
│   └── main.py             # Application entry point
├── tests/                  # Test suite
├── docs/                   # Documentation
├── .env.example            # Environment variable template
├── .gitignore              # Git ignore rules
├── pyproject.toml          # Project and tool configuration
├── README.md               # Project documentation
└── uv.lock                 # Locked dependency versions
```

## Getting Started

### Prerequisites

You need:

- Python 3.12 or later
- Git
- [uv](https://docs.astral.sh/uv/)

Install uv on Windows:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Install uv on Linux or macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Clone the Repository

```powershell
git clone https://github.com/henrysrtaylor/algorithmic-chess-lab.git
cd algorithmic-chess-lab
```

### Install Dependencies

From the project root, create or update the local virtual environment and
install the project dependencies:

```powershell
uv sync
```

### Configure API access

Copy the template once, then edit your local `.env`:

```powershell
Copy-Item .env.example .env
```

Do not overwrite an existing `.env`; add any missing settings instead.
The application loads `.env` automatically, and existing process environment
variables take precedence. Restart the application after changing configuration.
The real `.env` is ignored by Git; commit only placeholders in `.env.example`.

| Variable | Purpose |
| --- | --- |
| `BACKEND_HOST` | Local backend bind address and frontend destination; use `127.0.0.1` for local-only access |
| `BACKEND_PORT` | Local backend port, shared by backend startup and the frontend |
| `FOUNDRY_URL` | Foundry's OpenAI-compatible chat base URL: `https://<resource-name>.services.ai.azure.com/openai/v1/` |
| `CHAT_MODEL` | Your deployed chat model's deployment name, shared by all agents |
| `DECISION_MODEL` | Your decision model's deployment name, used by the verdict component and standalone demo |
| `FOUNDRY_TOKEN_SCOPE` | Shared Entra token scope for Foundry chat and decisions: `https://ai.azure.com/.default` |
| `CONTENT_SAFETY_ENDPOINT` | Content Safety resource root URL for standalone moderation and Prompt Shields utilities |
| `CONTENT_SAFETY_TOKEN_SCOPE` | Entra token scope for both Content Safety utilities: `https://cognitiveservices.azure.com/.default` |
| `CONTENT_SAFETY_API_VERSION` | Required REST API version for moderation and Prompt Shields: `2024-09-01` |
| `WEBIQ_API_URL` | Web IQ Auto endpoint; changing to a specialized search endpoint also requires adapting the request and response format |
| `WEBIQ_API_KEY` | Your Web IQ API key |
| `WORLD_BANK_API_URL` | World Bank API base URL; no API key is required |

Replace the Foundry URL and deployment placeholders with your own values. Chat
agents use Foundry only, authenticated through `DefaultAzureCredential`; there
is no local-provider switch or model API-key fallback. For local development,
run `az login` with an identity that has permission to call the deployments.
When hosted in Azure, use an appropriately authorised managed identity.
The client refreshes Entra tokens automatically.
If a 401 error reports an incorrect audience (`https://ai.azure.com`), check that
`FOUNDRY_TOKEN_SCOPE` is `https://ai.azure.com/.default` in both `.env` and any
overriding process environment variable, then restart the application.

The chat URL is not the project URL (`/api/projects/...`) or the native decision
endpoint (`/providers/microsoft/v1/systemone`). The OpenAI client library remains
in use for Foundry's chat API; it does not send requests to OpenAI's hosted service.
If chat returns `Missing required query parameter: api-version`, check that
`FOUNDRY_URL` ends in `/openai/v1/`, not `/api/projects/<project-name>`.
This v1 chat endpoint does not require an `api-version` query parameter.
Web IQ keeps its separate API-key authentication, and World Bank needs no key.

Required settings are checked when the relevant service is used. Agent tuning
and request limits remain in their Python modules. The standalone decision-model
demo reuses the Foundry URL and token scope, derives the native decision endpoint,
and uses `DECISION_MODEL` rather than `CHAT_MODEL`.
Run it with `uv run python scripts\decision_model.py`.

The standalone verdict component can also be constructed with
`decision_verdict_builder()` (imported from `agenticfactchecker.agents`) and called with
`.run(claim, evidence_report)`. It sends one native decision request with the
Python verdict rubric, without chat parameters or a tool-use loop. Supply the
original claim and evidence-rich report without a proposed verdict. Its output
is a JSON string containing the verdict answer, including probabilities; it does
not independently verify sources.

The orchestrator has both `researcher` and `decision_verdict` tools. The researcher
returns a critic-reviewed evidence report without verdicts or confidence scores.
The orchestrator is instructed to request a separate decision for the overall
claim and every distinct sub-claim, then present each returned category and its
**Decision-model confidence**. All five category confidence values for the overall
claim and each sub-claim appear in one shared table under **Confidence in decision:**. It must not
choose verdicts itself or calculate an overall result from sub-claim decisions.
These probabilities describe the decision model's classification of the supplied
evidence, not independently verified probabilities that the claim is true.
This workflow is prompt-directed, not enforced by a fixed execution pipeline.

The final report starts with the claim and assumptions, then an **At a glance**
summary containing the overall verdict, main finding and key caveat. The summary
does not replace the full research. Multi-part claims get an overview table, and
detailed findings consistently separate **Data shows**, **Interpretation** and
**Uncertainty**, preserving all figures, explanations and local caveats.
Historical context and limitations follow, with methods, the shared confidence
table and sources at the end. Numbered citations refer to descriptive source
links rather than displaying long URLs throughout the report. Layout is also
prompt-directed; it is not enforced by a separate report renderer.

## Development

### Local backend and console frontend

Start the backend from the repository root:

```powershell
uv run --no-sync python scripts\backend.py
```

In another terminal, start the frontend:

```powershell
uv run python scripts\frontend.py
```

The frontend sends `POST /chat` with `{"message": "Your claim"}`. The backend
returns `{"response": "...", "conversation_id": "..."}`. Supply that ID on
subsequent requests to continue the conversation; omit it to start a new one.
Interactive API documentation is available at `http://127.0.0.1:8000/docs`.
Enter `exit` or `quit` to close the frontend.

Both scripts load `BACKEND_HOST` and `BACKEND_PORT` from `.env`; existing process
environment variables take precedence. Restart both after changing them.
The API documentation URL above assumes the example settings
(`127.0.0.1:8000`). Start the backend through its Python script to use these
settings; a direct Uvicorn CLI invocation uses its own host/port options.

The frontend displays conversational assistant messages for failures, not HTTP
codes or backend error details. Failed requests do not change the frontend's
conversation ID.

The backend owns screening, agent execution, tool budgets and full conversation
history. This personal-use backend assumes one investigation at a time; requests
are not locked or queued. Do not send overlapping requests because conversation
updates are not concurrency-safe. Tool budgets are execution-context-local. History is
in memory, lost on restart, and requires a single worker. Unknown conversation
IDs return 404, blocked content returns 403, invalid requests return 422 and
handled investigation failures return 503. Failed turns do not commit history.
Input messages must contain 1-10,000 characters after trimming.

This is an unauthenticated local development API: conversation IDs are not
authorization. Keep it bound to loopback; authentication, persistence, history
retrieval, streaming and evaluation tracing are not implemented. The console
waits for the final response without a client timeout because investigations
can be long-running.

### Content Safety utilities

`agenticfactchecker.utils.content_safety` provides standalone `moderate_text`
and `shield_prompt` functions. They do not configure or replace deployment-level
Foundry content filters. The chat loop screens user input with both functions
before adding it to history or invoking the orchestrator. Final responses are
moderated before display, and history is committed only after the response passes.
Responses longer than 10,000 characters are screened in consecutive chunks without
truncating the report; chunking does not preserve full-report context for detection.

`chat_logic(user_input, messages, orchestratoragent)` in
[chat/pipeline.py](agenticfactchecker/chat/pipeline.py) runs one screened investigation without console
input or output of its own. It returns the response and bounded updated history
only after screening passes, leaving the supplied history unchanged.
Blocked content raises `ChatBlockedError`; other errors propagate to the caller.
The backend handles agent setup; the CLI only sends messages and displays
responses or errors. Agents do not print
reasoning or tool-call progress; reasoning tags are still removed from answers.
Execution tracing is not implemented.

The web/news tool screens complete evidence records, including their source
metadata, in groups of up to five before returning them to the specialist agent.
If any record is flagged, the entire search result is quarantined with an explicit
`[Tool Failure]`, rather than silently removing selected evidence. Screening
errors propagate to the existing tool error handler. Empty search results remain
empty and require no screening call.

Flagged input/output or screening failures stop the affected operation. The chat
reports failures without committing the attempted conversation turn. Any future
progress display should use safe execution-status events, not raw model reasoning.

Set `CONTENT_SAFETY_ENDPOINT` to an Azure AI Content Safety resource's HTTPS root
URL (see `.env.example`). It can be the same Foundry resource when it supports
Content Safety: use `https://<resource-name>.services.ai.azure.com`, without the
chat `/openai/v1/` path. A standalone Content Safety resource endpoint also works.
The signed-in identity needs **Cognitive Services User**
or equivalent analysis permissions on that resource, and network access.
Authentication uses `DefaultAzureCredential` with
the required `CONTENT_SAFETY_TOKEN_SCOPE` environment variable (normally
`https://cognitiveservices.azure.com/.default`), independently of
`FOUNDRY_TOKEN_SCOPE`. There is no hard-coded scope fallback. Restart after changing
either scope because token providers are cached. Both utilities read the required
`CONTENT_SAFETY_API_VERSION` environment variable (`2024-09-01` in the template).
Foundry chat uses the v1 route in `FOUNDRY_URL`; it has no `api-version` query
parameter to configure.

```python
from agenticfactchecker.utils.content_safety import (
    moderate_text,
    shield_prompt,
)

moderation = moderate_text(text)
blocked = moderation["blocked_categories"]
user_attacks = shield_prompt([user_prompt], source="user")
external_attacks = shield_prompt(passages, source="external")
```

Moderation checks Hate, Sexual, SelfHarm and Violence. Edit each category's value
in `ChatConfig.CONTENT_SAFETY_THRESHOLDS` in `agenticfactchecker/chat/config.py`:
`2` (low), `4` (medium, default), or `6` (high); a category meets the
blocking policy at or above its threshold. Prompt Shields accepts one non-empty
list of texts and a required source: `"user"` for user-jailbreak screening, or
`"external"` for document-injection screening. It returns a list of attack flags
in the same order as the input. User texts are screened individually (one request
per text); external texts are screened together, up to five per call. No text is
silently truncated or omitted. Results are screening signals, not
proof of safety, accuracy or malicious intent. Callers must decide how to handle
flagged content, including legitimate research quotations.

Invalid input raises `ValueError`; authentication, network and JSON-decoding
errors propagate from their libraries. HTTP failures and incomplete screening
results raise `RuntimeError`, never a safe-content fallback. Requests have a
45-second timeout, do not follow redirects or automatically retry, and do not
log submitted text, tokens or response bodies. Moderation rejects text over
10,000 characters instead of silently truncating it; Prompt Shields service
input-size limits also apply. No Azure resources are provisioned by these utilities.

### Investigation tool budget

`ChatConfig.MAX_TOTAL_TOOL_CALLS` sets the overall tool-call budget per chat
investigation (default: 50). The chat scopes this allowance around the orchestrator
run, and nested researcher, specialist, critic and decision tools share it.
Permission checks and argument validation remain unchanged. Each permitted,
JSON-parsed attempt consumes one slot, even if tool-schema validation or execution
fails. Unknown tools and invalid JSON are rejected before consuming a slot.

Once exhausted, the tool runner returns an explicit `[Tool Failure]` without
executing further tools. Existing per-agent model-loop limits still apply; this
budget does not count model calls, HTTP retries or Content Safety requests.
The chat pipeline sets `overall_tool_budget` before running the orchestrator
and resets it in `finally`, including after exceptions. Each researcher
invocation sets a fresh `researcher_tool_budget` and resets it in its own
`finally`. No active flag is needed: the presence of a researcher budget means
calls count against both allowances. Separate chat contexts do not overwrite each other's
budgets. Parallel tools within the same investigation would still share counters
and need concurrency-safe counting; new worker threads need explicit context
propagation.

For programmatic runs, prefer `chat_logic`, which handles budget setup and cleanup.
If calling an agent directly, set the overall context variable with a fresh
budget dictionary and reset its returned token in `finally`, as the pipeline
does. The researcher tool wrapper sets its own budget; if bypassing that wrapper
to run a researcher agent directly, set and reset its context variable as well.
Model-requested tools invoked without an active budget return an explicit
configuration failure.

Run the configured checks with:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
