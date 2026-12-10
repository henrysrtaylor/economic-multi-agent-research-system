# System architecture

**EMARS (Economic Multi-Agent Research System)** separates the conversation,
investigation logic and external research tools into three processes:

```mermaid
flowchart LR
    Console["Console frontend"] -->|"POST /chat"| API
    API -->|"SSE: progress, final, error"| Console

    subgraph Backend["FastAPI backend process"]
        API["Chat endpoint"] --> Pipeline["Screened chat pipeline"]
        API <--> History["In-memory history"]
        Pipeline --> Agents["Agent runtime"]
        Agents --> Queue["Request progress queue"]
        Queue --> API
    end

    Pipeline -->|"Input/output moderation and user Prompt Shields"| Safety["Azure AI Content Safety"]
    Agents --> Foundry["Foundry chat and decision APIs"]
    Agents -->|"MCP over HTTP"| Handler

    subgraph MCP["MCP server process"]
        Handler["Tool handlers"] --> WBTools["World Bank tools"]
        Handler --> WebTool["Web/news tool and evidence screening"]
    end

    WBTools --> WB["World Bank API"]
    WebTool --> Web["Web IQ API"]
    WebTool -->|"Document Prompt Shields"| Safety
```

The backend and MCP process call Azure independently and need their own Azure
credentials. The local Docker workflow logs in to each of those two containers;
see [Docker authentication](configuration-deployment.md#azure-login-inside-docker).

## Request flow

1. The [console frontend](../app/frontend.py) sends a message and an optional
   conversation ID to the [backend](../app/backend.py).
2. The backend validates the request and starts an investigation.
3. The shared [chat pipeline](../agenticfactchecker/utils/pipeline.py) screens
   the input, runs the orchestrator and screens the completed response.
4. Agents gather and review evidence through specialist agents and MCP tools.
   The decision component classifies the reviewed evidence.
5. Progress updates are streamed while work runs. Only a successfully screened
   final answer commits the updated conversation history.

History is held in backend memory, keyed by UUID, with the latest 25 messages
retained after a successful turn. It is not durable storage, and a conversation
ID is not authentication. This is a local application, not a production
multi-user service.

The [chat pipeline](../agenticfactchecker/utils/pipeline.py) can also be called
directly as `chat_logic(user_input, messages, orchestratoragent)`. It returns
the screened answer and bounded updated history without changing the supplied
history on failure. Evaluation uses this entry point.

The backend assumes sequential use. Conversation updates are not locked, so
overlapping requests for the same conversation can overwrite each other.
In-memory history is lost on restart and is not shared between workers.
See [streaming](streaming.md) for request events and error handling.

## Context variables

Python `ContextVar` carries investigation state through nested async calls
without passing extra arguments through every agent and tool. The variables
are defined in [tools/common.py](../agenticfactchecker/tools/common.py):

| Variable | Purpose |
| --- | --- |
| `progress_queue` | Routes tool-start messages to the current request's SSE stream. |
| `overall_tool_budget` | Shares the remaining tool allowance across an investigation. |
| `researcher_tool_budget` | Shares a smaller allowance across one researcher run and its nested calls. |
| `investigation_trace` | Collects agent and tool records during evaluation. |

Async child tasks inherit the current context. Mutable queue, budget and trace
objects remain shared within that context, so concurrent nested calls contribute
to the same investigation. Each request or evaluation case sets fresh state;
the `with variable.set(...)` blocks restore the previous binding on exit.
These variables are execution state, not model conversation context.

Context variables do not cross the MCP HTTP boundary. Specialist agent loops,
budget accounting, progress emission and trace capture run in the backend
(or evaluation process); the MCP server executes the retrieval tools.

## Related documentation

- [Agent and model architecture](agent-model-architecture.md)
- [Evidence retrieval and tools](evidence-retrieval.md)
- [Guardrails](guardrails.md)
- [Streaming](streaming.md)
- [Evaluation](evaluation.md)
- [Configuration and deployment](configuration-deployment.md)
