# Agent and model architecture

The system uses agents as callable tools rather than a fixed sequence of model
calls. The orchestrator handles the conversation; specialist roles separate
research, review and verdict assignment.

```mermaid
flowchart TD
    User["User conversation"] <--> Orchestrator

    subgraph Chat["CHAT_MODEL: role-specific prompts and settings"]
        Orchestrator["Orchestrator"] -->|"Delegate claim"| Researcher["Researcher"]
        Researcher -->|"Statistical evidence"| WB["World Bank specialist"]
        Researcher -->|"Events and context"| Web["Web/news specialist"]
        Researcher -->|"Review draft"| Critic["Critic: no tools"]
    end

    WB -->|"MCP"| WBTools["Country, indicator and data tools"]
    Web -->|"MCP"| WebTool["Web/news search tool"]
    Orchestrator -->|"Claim and reviewed evidence"| Decision

    subgraph Native["DECISION_MODEL: native systemone API"]
        Decision["Verdict and category probabilities"]
    end
```

Arrows show callable handoffs; results return to the caller. The orchestrator
presents the reviewed evidence and returned decisions to the user.

## Roles

| Component | Responsibility |
| --- | --- |
| Orchestrator | Clarifies claims, delegates research, requests decisions and presents results. |
| Researcher | Breaks a claim into testable parts, gathers evidence and addresses review feedback. |
| World Bank specialist | Selects statistical indicators, resolves countries and retrieves figures. |
| Web/news specialist | Retrieves evidence for events, documents, context and unsupported statistical topics. |
| Critic | Reviews the supplied report for material weaknesses; has no research tools. |
| Decision component | Assigns a verdict and category probabilities from the supplied claim and report. |

The orchestrator can call the researcher and decision component. The researcher
can call both specialists and the critic. Specialists receive only their allowed
MCP tools. Each handoff must be self-contained: nested agents do not automatically
receive the conversation history.

The prompts require early critic review after the first usable evidence batch,
with up to three reviews when material revisions are needed. This is
prompt-directed behaviour, not a hard-coded workflow.

## Model execution

The [base agent](../agenticfactchecker/agents/base.py) implements an async
model/tool loop: call the model, execute requested tools, append their results
and repeat until an answer or model-call limit. Tools requested in the same
model response execute concurrently. Internal reasoning fields and `<think>`
blocks are separated from answer text rather than shown to the user.

All conversational agents use the `CHAT_MODEL` deployment through an
OpenAI-compatible Foundry client. Their temperatures, reasoning effort, token
limits and loop limits differ by role in
[agents/config.py](../agenticfactchecker/agents/config.py).
Prompts live in [prompts](../agenticfactchecker/prompts).

The current local date is refreshed for every model request, including specialist,
critic and decision requests. The cached orchestrator therefore does not retain
yesterday's date. Prompts distinguish forecasts and incomplete current-year
figures from actuals.

## Verdicts are separate

The [decision component](../agenticfactchecker/agents/decision_verdict.py) uses
`DECISION_MODEL` through Foundry's native `systemone` API, not the chat/tool loop.
It receives a claim, a reviewed evidence report and the current date. It cannot
search or independently verify sources.

The orchestrator is instructed to request an overall verdict and a separate
decision for every distinct sub-claim. The five categories are **Strong accept**,
**Weak accept**, **Neutral**, **Weak reject** and **Strong reject**.
Probabilities describe model classification of the supplied report, not
independently verified probabilities that a claim is true.

For programmatic use, `decision_verdict_builder()` from
[agents](../agenticfactchecker/agents/__init__.py) constructs the component.
Its async `.run(claim, evidence_report)` method returns a JSON string containing
the verdict answer and probabilities. Close its client after use.

## User-facing report

Prompts request a short conversational opening and plain-language explanation,
then a compact report for simple claims or fuller findings for complex ones.
Reports preserve the checked claim, assumptions, evidence and caveats. Detailed
findings separate **Data shows**, **Interpretation** and **Uncertainty**.

One shared **Confidence in decision** table shows all five category probabilities
for the overall claim and any sub-claims. Numbered citations map to exact returned
source URLs; the full evidence register stays in decision handoffs unless the
user requests it. No separate renderer enforces this layout.

See [guardrails](guardrails.md) for enforced limits and the distinction between
code checks and prompt instructions.
