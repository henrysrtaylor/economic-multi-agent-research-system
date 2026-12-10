# Streaming

The backend uses **Server-Sent Events (SSE)** on `POST /chat`.
It streams progress messages during an investigation, then sends one screened
final answer. It does **not** stream model tokens or internal reasoning.

SSE keeps one HTTP response open so the backend can send updates as they become
available. This fits the one-way progress feed without needing WebSockets.
Because this endpoint uses `POST`, a browser client would use streaming `fetch`,
not the native `EventSource` API, which opens GET requests.

## How it works

1. The backend creates an `asyncio.Queue` for the request.
2. The investigation binds it to the `progress_queue` context variable and runs
   as an async task.
3. Tool execution calls `emit_progress`, which adds a short status message to
   that queue, such as "Getting World Bank data...".
4. The response generator forwards queued messages as SSE events.
5. The investigation always enqueues `None` when it ends. This stops progress
   reading, after which the backend sends the final result or a handled error.

The context variable keeps nested tool updates attached to the correct request
without adding a queue parameter to every function. See
[context variables](system-architecture.md#context-variables).

### Successful request lifecycle

```mermaid
sequenceDiagram
    participant Client as Console frontend
    participant Stream as Backend SSE generator
    participant Task as Investigation task
    participant Queue as Request queue
    participant Tools as Agents and tools

    Client->>Stream: POST /chat
    Stream->>Task: create_task(investigate())
    Task->>Task: Bind progress_queue and screen input
    Task->>Tools: Run orchestrator and nested tools
    loop Each tool start
        Tools->>Queue: emit_progress(message)
        Queue-->>Stream: Await next queued message
        Stream-->>Client: progress event
    end
    Tools-->>Task: Completed answer
    Task->>Task: Screen output
    Task->>Queue: Enqueue None in finally
    Queue-->>Stream: Stop progress reader
    Stream->>Task: Await result
    Task-->>Stream: Screened answer and updated history
    Stream->>Stream: Commit history
    Stream-->>Client: final event
```

`None` is an internal completion marker, not an SSE event. It is enqueued on
failure too, so the stream does not wait forever for another progress message.
After reading it, the generator awaits the task to obtain either its result or
its exception. A greeting or blocked input may produce no progress events.

## Events

Each frame has an `event:` line, a JSON `data:` line and a blank line.

| Event | JSON fields | Meaning |
| --- | --- | --- |
| `progress` | `message` | A tool or agent is starting work; not evidence that it succeeded. |
| `final` | `response`, `conversation_id` | The screened answer and conversation identifier. |
| `error` | `message` | A blocked request or handled investigation failure. |

### Example exchange

A new conversation starts with this JSON request body:

```json
{"message":"Check UK GDP growth in 2023."}
```

The response has content type `text/event-stream`. A shortened illustrative
response looks like:

```text
event: progress
data: {"message":"Getting research..."}

event: progress
data: {"message":"Getting World Bank data..."}

event: final
data: {"response":"The completed, screened report.","conversation_id":"b7aec350-fd23-4f2c-8e88-9a9f337bc484"}

```

Send the returned `conversation_id` alongside `message` on the next request.
For a handled failure, the terminal event is `error` instead of `final`:

```text
event: error
data: {"message":"I'm sorry, I can't share that response."}

```

JSON serialization escapes newlines inside messages, so a multi-line report
does not accidentally split an SSE frame.

## Frontend consumption

The console sends the request with `stream=True` and reads UTF-8 lines
incrementally. It collects the `event` and `data` fields until a blank line
completes the frame, then validates the JSON with the shared payload models.
It supports multiple `data` lines and ignores SSE comments.

Progress is printed immediately with flushing enabled. The final report is
printed as one completed answer. Unknown event names, invalid payloads and
incomplete frames are treated as errors, not successful responses.

## Errors and cancellation

Validation errors and unknown conversation IDs return ordinary HTTP errors
before streaming begins: **422** for invalid request data and **404** for an
unknown conversation. Once streaming starts, handled investigation failures
use an `error` event instead of changing the HTTP status. An HTTP 200 therefore
does not by itself mean the investigation succeeded.

Tool failures are normally returned to the agent as tool results, not raised
as streaming errors. The agent may still produce a screened `final` answer
explaining missing evidence. Model-call and token limits can also return stop
messages through `final`; this event is not a guarantee of complete research.

History is committed only after successful screening. Disconnecting cancels an
unfinished investigation. The console frontend retains the conversation ID
only after receiving `final` and treats a stream ending without a terminal
event as a failure.

Cancellation does not guarantee that already-started remote requests or
synchronous work stop immediately.

If delivery fails after the backend commits history, the client may miss the
final event even though the turn was saved. There is no acknowledgement or
exactly-once delivery mechanism.

## Current limitations

- Progress describes tool starts, not completion percentages. Concurrent tools
  can interleave updates.
- There are no heartbeat events, event IDs, automatic reconnection or replay.
  Quiet periods during model calls and screening are normal.
- The progress queue is unbounded; there is no explicit queue backpressure.
- The console has no request timeout. Any proxy added in front of the backend
  must allow long-running responses and avoid buffering the progress feed.
- Request-local queues isolate progress, but do not make overlapping updates to
  the same conversation history safe.

Implementation: [backend](../app/backend.py), [frontend](../app/frontend.py)
and [progress emission](../agenticfactchecker/tools/common.py).
