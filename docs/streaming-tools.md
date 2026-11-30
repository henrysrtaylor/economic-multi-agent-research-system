# Streaming tool progress

## Goal and status

Plan only; streaming is not implemented yet.

Show live execution steps in the terminal frontend while the investigation runs.
Keep the existing synchronous agents and API calls. Send the final answer only
after screening succeeds.

Do not stream raw model reasoning, tool arguments, retrieved evidence, credentials
or exception messages. Progress should use safe tool names and statuses.

## Architecture

```text
Synchronous investigation worker
        |
        | puts progress events into a request-local queue
        v
FastAPI async stream
        |
        | sends SSE-framed events over the POST response
        v
Terminal frontend
```

The worker thread runs the existing chat pipeline. The asynchronous stream
reads its queue, sends progress and notices disconnects without blocking on
synchronous model or API requests.

The queue is a thread-safe inbox between these activities. Give each request
its own queue, cancellation flag and event emitter. Propagate that request
context to nested agents and tools; do not put it on the cached agent or use
a single global progress queue.

`emit` is an ordinary helper we will write, not a Python built-in. Its job is
to enqueue a typed event, not write directly to the network. Install its
request context inside the worker so nested calls can access it, then clear
that context in a `finally` block.

This is a medium-sized change around execution and transport, not an async
rewrite of all agents. It does not add support for concurrent investigations:
conversation updates still assume one investigation at a time. Budget context
must be propagated or installed explicitly inside a new worker thread.
Do not allow a new investigation while a cancelled worker is still cleaning up.

## Events

Use a small, explicitly validated event contract:

| Event | Safe data | Meaning |
|---|---|---|
| `tool_started` | Call ID, parent call ID if nested, tool name | Invocation is starting |
| `tool_completed` | Matching call ID, tool name | Invocation completed without a recognised failure |
| `tool_failed` | Matching call ID, tool name, safe failure category | Invocation failed or was rejected |
| `final` | Screened response, conversation ID | Turn completed successfully |
| `error` | Safe category and user-facing message | Turn failed; no successful final event |

Call IDs distinguish repeated calls and match starts to completions. Parent IDs
allow the frontend to associate specialist calls with their nested tools.
Emit terminal status for every started call, unless cancellation ends the stream.
Rejected calls, such as exhausted budgets, must not appear as successful execution.

Existing failure handling serves a different audience: `[Tool Failure]` results
tell the model what happened. Failure events tell the frontend, so a failed step
does not stay displayed as running. Keep both.

Some tools return failure strings rather than raising. Account for existing
failure markers and agent stop/truncation results; a returned string alone does
not prove successful research. Do not introduce a broad exception handler that
turns unexpected errors into success.

## Code changes

### 1. Shared tool runner

In [tools/common.py](../agenticfactchecker/tools/common.py):

- Replace temporary tool-call prints with request-local event emission.
- Assign a call ID and track nesting around each invocation.
- Emit started, completed or failed events using safe fields only.
- Keep existing budget enforcement and agent-facing failure results.
- Explicitly re-raise cancellation before the ordinary exception handler.

Illustrative flow, not a complete implementation:

```python
check_cancelled()
emit(tool_started)
result = tool.invoke(arguments)
check_cancelled()
emit(tool_completed_or_failed)
```

### 2. Backend worker and streaming response

In [backend.py](../scripts/backend.py):

- Validate the request and conversation ID before starting the stream.
- Run `chat_logic` in a worker thread with its request context installed.
- Use `StreamingResponse` with `text/event-stream`.
- Read the queue asynchronously without blocking the event loop.
- Encode JSON events as complete SSE frames.
- Send safe error events for failures after the stream has begun.
- Coordinate history commit, cancellation and final-event delivery.
- Signal cancellation on disconnect or stream cleanup, and retain ownership
  of the worker until it finishes cleanup.
- Arrange terminal worker signalling in `finally`, so the stream does not
  wait indefinitely after an exception.

Example wire format:

```text
event: tool_started
data: {"id":"call-1","parent_id":null,"tool":"research_world_bank"}

event: final
data: {"response":"Screened answer","conversation_id":"..."}

```

Each frame ends with a blank line. This is a streaming POST response, not
browser `EventSource`, which normally uses GET.

Before streaming, normal HTTP errors such as 404 and 422 remain available.
After response headers have been sent, the backend cannot change the status
to 503; it must send an error event instead. Preserve generic frontend messages
and keep technical diagnostics server-side.

If necessary, send SSE comment heartbeats while no events are available, so
long model calls do not leave intermediaries with a completely idle connection.

### 3. Frontend incremental reader

In [frontend.py](../scripts/frontend.py):

- Open the request with `stream=True` and close it reliably.
- Keep handling non-success HTTP responses before parsing events.
- Read incrementally rather than calling `response.json()`.
- Parse SSE frames, including blank-line boundaries and comment heartbeats.
- Validate each event's fields before using them.
- Display safe progress immediately and the final answer at completion.
- Update the conversation ID only after receiving a valid final event.
- Treat malformed events or EOF without a final/error event as a failed response,
  not success.
- On interruption or exit, close the response so the backend can detect disconnect.

`stream=True` and `StreamingResponse` are small switches, but the queue,
event parsing, error handling and lifecycle code are not one-line changes.
This streams execution steps, not final-answer tokens.

## Cooperative cancellation

Each request owns a `threading.Event`. When the backend detects disconnect,
it sets the event. The worker checks it and raises a dedicated
`InvestigationCancelled` exception before starting further work.

Check cancellation before:

- Every model request, including critic and decision requests.
- Every tool invocation and subsequent iteration.
- Every HTTP attempt, retry and pagination request.
- Each input/output screening request.
- Committing conversation history.

Check after external calls return as well, before consuming their results or
starting more work. Cover [base.py](../agenticfactchecker/agents/base.py),
[decision_verdict.py](../agenticfactchecker/agents/decision_verdict.py),
[tools/common.py](../agenticfactchecker/tools/common.py) and
[content_safety.py](../agenticfactchecker/utils/content_safety.py).
The critic uses the base model-call method, but its separate run method still
needs to preserve cancellation behaviour.

SDK-managed retries need explicit attention: application-level checks do not
intercept retries performed internally by the model client. For streamed
investigations, disable automatic SDK retries and implement cancellation-aware
retries if retaining existing retry behaviour is required.

Do not force-kill a Python thread. Allow the current dispatched external request
to finish; after cancellation is observed, start no further model/tool calls
or retries.

```text
External request starts
Frontend disconnects
Backend sets cancellation flag
External request finishes
Worker observes cancellation and exits
No next model request or tool call
```

Cancellation must escape `run_tool_call`; otherwise its broad exception handler
would convert it to `[Tool Failure]`, allowing the model to continue.

Disconnect detection and dispatch can race. A cancellation check cannot retract
a request already dispatched, and detection is not instantaneous. State this
limitation rather than promising immediate termination.

Current model clients have no explicit timeout. Cancellation alone cannot bound
how long an in-flight request takes to finish. Decide and document suitable
timeouts if bounded worker shutdown is required.

## Screening and conversation history

Keep the pipeline's copy-on-success history behaviour:

- Progress events contain only safe execution metadata.
- Unscreened output never reaches the frontend.
- Failed or cancelled turns do not save incomplete history.
- Successful turns commit only complete, screened history.

Make the final commit/disconnect boundary explicit and coordinated. If
cancellation wins before commit, discard the turn. If successful commit wins,
the turn is complete even if the connection drops before the frontend receives
the final event. Do not promise atomic delivery and storage over HTTP; that
would need acknowledgement/recovery beyond this plan.

## Validation before considering it complete

Use deterministic fake models/tools and local streaming tests, not paid model
calls, for the core lifecycle checks:

1. A started event arrives while a deliberately blocked tool is still running.
2. Nested calls have matching IDs and correctly ordered terminal events.
3. Exceptions and existing failure-string results produce failure events.
4. Progress contains no raw arguments, evidence, reasoning or exception bodies.
5. Input/output screening failures produce no unscreened final event.
6. Disconnect during an external call allows that call to finish but prevents
   subsequent models, tools, HTTP retries and screening requests.
7. Failed/cancelled turns leave history unchanged and clear request context.
8. A successful turn produces one valid final event and commits complete history.
9. The documented commit/disconnect race behaves consistently.
10. The frontend handles heartbeats, malformed events, early EOF and interruption.
11. The next serial investigation starts only after the previous worker cleans up.

Existing tool budgets, guardrails, friendly errors and normal successful chat
behaviour must remain intact.

## Suggested implementation order

1. Define request context, event types and cancellation exception.
2. Add emission and cancellation checks to tools, models and screening.
3. Add backend queue, worker and SSE lifecycle.
4. Update the frontend to parse and display events.
5. Verify cancellation, history commit and failure paths end-to-end.

No changes to application code are part of writing this plan.
