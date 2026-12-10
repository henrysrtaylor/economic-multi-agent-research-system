# Guardrails

Guardrails combine code-enforced checks with evidence-handling instructions.
They reduce risk but do not guarantee a correct or safe answer.

## Input and output screening

The [backend](../app/backend.py) accepts non-empty, whitespace-trimmed messages
of up to 10,000 characters and validates conversation IDs.
The [shared pipeline](../agenticfactchecker/utils/pipeline.py) then:

1. Moderates user input using Azure AI Content Safety.
2. Checks the user prompt with Prompt Shields.
3. Runs the investigation only if input passes.
4. Moderates the completed answer in chunks of up to 10,000 characters before
   returning it or saving history.

Hate, Sexual, SelfHarm and Violence currently block at severity **4 or above**.
Thresholds are configured in [ChatConfig](../agenticfactchecker/chat/config.py).
Unavailable or malformed screening results raise errors rather than bypassing
the check.

Threshold values can be **2** (low), **4** (medium) or **6** (high).
Output chunking avoids truncation but does not preserve full-report context
for detection. These utilities supplement, rather than configure or replace,
deployment-level Foundry content filters.

Web/news evidence is separately checked **inside the MCP process**, using Content
Safety's document Prompt Shields, in batches of up to five evidence objects.
Detected attacks quarantine the search result; screening failures prevent that
evidence from being returned.
This external-document check applies to web/news retrieval, not every tool.

Harmful-content moderation runs in the backend, not MCP. Both processes still
need Azure authentication because moderation and Prompt Shields are Azure
Content Safety APIs. Missing MCP credentials cause evidence screening to fail,
not be skipped.

The [screening utilities](../agenticfactchecker/utils/content_safety.py) also
work independently: `moderate_text(text)` returns severities and blocked
categories; `shield_prompt(texts, source=...)` returns ordered attack flags.
Use `"user"` for individually screened prompts or `"external"` for batches of
up to five documents. Standalone callers must act on the returned signals.
Requests use a 45-second timeout with no redirects or automatic retries.
Invalid inputs, authentication failures and incomplete responses raise errors,
not safe-content defaults.

## Execution limits

- **50 tool calls per investigation**, shared across nested calls.
- **20 tool calls per researcher invocation**, shared with its specialists and
  critic; these also consume the overall allowance.
- Decision calls are exempt from both tool budgets so a usable partial report
  can still receive a verdict.
- Per-agent model-call and token limits also apply.

Budgets use the [context variables](system-architecture.md#context-variables).
Agent-as-tool calls count towards the applicable budgets unless they are
decision calls. Exhausted budgets and tool exceptions become explicit tool
failure results.

Known tools with valid JSON arguments consume an allowance before schema
validation or execution, even if they then fail. Unknown tools, invalid JSON
and budget-rejected attempts do not consume slots. Model calls, HTTP retries
and screening requests are not counted. A researcher retry gets a fresh research
allowance, but never resets the overall cap; there is no reserved critic budget.

For programmatic investigations, prefer the shared `chat_logic` pipeline.
Calling agents directly requires setting and restoring the appropriate budget
context; non-decision tools fail explicitly when no overall budget is configured.

## Prompt-level safeguards and limits

Prompts require evidence-backed figures, source citations, preserved claim
meaning, critic review and explicit uncertainty. Only the decision component
may assign verdicts; research reports must not propose them. These are model
instructions, not deterministic enforcement.

The application has no user authentication, persistent conversation store or
production access-control layer. Keep it local unless those controls are added.
