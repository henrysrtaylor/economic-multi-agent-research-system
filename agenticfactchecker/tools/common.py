"""Common tool functions used across agents."""

import json
import os
from collections.abc import Generator
from contextlib import contextmanager

import requests
from dotenv import load_dotenv

load_dotenv()

TOOL_ATTEMPTS = 2
REQUEST_TIMEOUT = 45
_tool_budget: dict[str, int] = {}


@contextmanager
def overall_tool_budget(limit: int) -> Generator[None]:
    """Share one tool allowance across an investigation and its nested agents."""
    if type(limit) is not int or limit <= 0:
        raise ValueError("The investigation tool budget must be a positive integer.")
    _tool_budget["remaining"] = limit
    try:
        yield
    finally:
        _tool_budget.clear()


@contextmanager
def researcher_tool_budget(limit: int) -> Generator[None]:
    """Cap nested research across handoffs without resetting the total budget."""
    if not _tool_budget:
        raise RuntimeError("No investigation tool budget was configured.")
    if type(limit) is not int or limit <= 0:
        raise ValueError("The researcher tool budget must be a positive integer.")
    _tool_budget.setdefault("research_remaining", limit)
    previous_active = _tool_budget.get("research_active", 0)
    _tool_budget["research_active"] = 1
    try:
        yield
    finally:
        _tool_budget["research_active"] = previous_active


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
def run_tool_call(call, tools_by_name: dict) -> str:
    # TODO: REMOVE AND MOVE TO STREAMING BACK TO FRONTEND AND ADD THINKING signal
    print(
        f"[Tool call] {call.function.name} "
        f"{call.function.arguments}"
        f"(budget before call: {_tool_budget.get('remaining', 'not configured')})",
        flush=True,
    )
    try:
        tool = tools_by_name.get(call.function.name, None)
        if tool is None:
            return (
                f"[Tool Failure]: Unknown tool. Available tools: {list(tools_by_name)}"
            )
        arguments = parse_tool_arguments(call.function.arguments)
        if not _tool_budget:
            return "[Tool Failure]: No investigation tool budget was configured."
        if _tool_budget["remaining"] <= 0:
            return "[Tool Failure]: Investigation tool-call budget exhausted."
        if call.function.name == "researcher" and (
            _tool_budget.get("research_remaining") == 0
        ):
            return "[Tool Failure]: Researcher tool-call budget exhausted."
        if _tool_budget.get("research_active"):
            remaining = _tool_budget["research_remaining"]
            if remaining <= 0:
                return "[Tool Failure]: Researcher tool-call budget exhausted."
            _tool_budget["research_remaining"] -= 1
        _tool_budget["remaining"] -= 1
        return str(tool.invoke(arguments))

    except Exception as e:  # if cannot read args or other exceptions
        return f"[Tool Failure]: {call.function.name} failed: {e}"
