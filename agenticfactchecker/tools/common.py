"""Common tool functions used across agents."""

import json
import os
from contextvars import ContextVar

import requests
from dotenv import load_dotenv

load_dotenv()

TOOL_ATTEMPTS = 2
REQUEST_TIMEOUT = 45
# when .reset is called on ContextVar - previous values are restored (before .set).
# this means default == None, so we can reset the context to None and then
# the execution will return None. We can then have a certain path
# eg path: if None, dont do something
overall_tool_budget = ContextVar("overall_tool_budget", default=None)
researcher_tool_budget = ContextVar("researcher_tool_budget", default=None)
investigation_trace = ContextVar("investigation_trace", default=None)

# set up progress queue to stream tool calls back to front end
# stores Queue unlike above where "budget" stores a dictionary
progress_queue = ContextVar("progress_queue", default=None)


AGENT_TOOL_NAMES = {
    "researcher": "researcher",
    "research_world_bank": "world_bank",
    "research_web_news": "web_news",
    "critic": "critic",
    "decision_verdict": "decision_verdict",
}

# messages front end recieves when calling each tool
PROGRESS_MESSAGES = {
    "researcher": "Getting research...",
    "research_world_bank": "Getting World Bank data...",
    "research_web_news": "Getting web and news evidence...",
    "critic": "Getting an evidence review...",
    "decision_verdict": "Getting a verdict...",
    "get_country_codes_world_bank": "Getting country codes...",
    "list_indicators_world_bank": "Getting available indicators...",
    "get_indicator_data_world_bank": "Getting economic figures...",
    "search_web_news": "Getting web and news results...",
}


def emit_progress(message: str) -> None:
    """Add message to streaming queue (to frontend).
    Queue created in backend and passed using ContextVar."""
    # get queue from context var
    queue = progress_queue.get()

    # put message into queue without waiting
    # hence why we don't need an await
    if queue is not None:
        queue.put_nowait(message)


def get_required_env(name: str) -> str:
    """Read a required setting without exposing its value in error messages."""
    value = os.getenv(name)
    if value is None or not value.strip():
        raise ValueError(f"{name} environment variable is not set or is empty.")
    return value.strip()


def get(url: str, params: dict) -> requests.Response:
    """GET a URL, retrying once on a timeout or connection failure."""
    for attempt in tuple(range(TOOL_ATTEMPTS)):
        try:
            response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response
        except requests.Timeout, requests.ConnectionError:
            if attempt == 2:
                raise


def post(
    url: str, params: dict, *, headers: dict[str, str] | None = None
) -> requests.Response:
    """POST JSON, retrying once on a timeout or connection failure.

    Only use when replaying the request is acceptable; retries can duplicate
    actions or charges if the first request reached the server.
    """
    for attempt in tuple(range(TOOL_ATTEMPTS)):
        try:
            response = requests.post(
                url, json=params, headers=headers, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response
        except requests.Timeout, requests.ConnectionError:
            if attempt == 2:
                raise


def parse_tool_arguments(raw_arguments: str, default: dict | None = None) -> dict:
    """Parse a tool call's JSON arguments into a dict.

    Raise ValueError if they are not a JSON object, unless a default is given.
    """
    try:
        arguments = json.loads(raw_arguments)
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object.")
    except ValueError:
        # Must add default value as tool requires dictionary
        # If none then raise error.
        if default is None:
            raise
        return default
    return arguments


# Define tool calling
async def run_tool_call(call, tools_by_name: dict) -> str:
    record: dict[str, object] | None = None
    result = None
    overall_budget = overall_tool_budget.get()
    researcher_budget = researcher_tool_budget.get()
    remaining = (
        overall_budget["remaining"] if overall_budget is not None else "not configured"
    )
    # print to console
    # print(
    #     f"[Tool call] {call.function.name} "
    #     f"{call.function.arguments}"
    #     f"(budget before call: {remaining})",
    #     flush=True,
    # )
    try:
        trace = investigation_trace.get()
        agent_name = AGENT_TOOL_NAMES.get(call.function.name)
        if trace is not None and agent_name is None:
            record = {
                "tool": call.function.name,
                "arguments": call.function.arguments,
            }
            trace["tools"].append(record)
        tool = tools_by_name.get(call.function.name, None)
        if tool is None:
            result = (
                f"[Tool Failure]: Unknown tool. Available tools: {list(tools_by_name)}"
            )
            return result
        arguments = parse_tool_arguments(call.function.arguments)
        if record is not None:
            record["arguments"] = arguments
        if call.function.name != "decision_verdict":
            if overall_budget is None:  # has to be set
                result = "[Tool Failure]: No investigation tool budget was configured."
                return result
            if overall_budget["remaining"] <= 0:  # must be above 0
                result = "[Tool Failure]: Investigation tool-call budget exhausted."
                return result
            if researcher_budget is not None:
                remaining = researcher_budget["remaining"]
                if remaining <= 0:
                    result = "[Tool Failure]: Researcher tool-call budget exhausted."
                    return result
                researcher_budget["remaining"] -= 1
            overall_budget["remaining"] -= 1

        # append action to trace
        if trace is not None and agent_name is not None:
            record = {
                "agent": agent_name,
                "arguments": arguments,
            }
            trace["agents"].append(record)

        # get message to send based on function name and add to queue
        message = PROGRESS_MESSAGES.get(call.function.name, "Summoning Clippy...")
        emit_progress(message)

        result = str(await tool.ainvoke(arguments))
        if record is not None:
            # dict are mutable so can change them in place
            record["result"] = result
        return result

    except Exception as e:  # if cannot read args or other exceptions
        if record is not None:
            record["error"] = str(e)
        result = f"[Tool Failure]: {call.function.name} failed: {e}"
        return result
    finally:
        if record is not None and agent_name is None:
            record["status"] = (
                "failed"
                if result is None or result.startswith("[Tool Failure]")
                else "success"
            )
            if result is not None:
                record["result"] = result
