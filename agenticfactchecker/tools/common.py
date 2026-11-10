"""Common tool functions used across agents."""

import json


# Define tool calling
def run_tool_call(call, tools_by_name: dict) -> str:
    tool = tools_by_name[call.function.name]
    arguments = json.loads(call.function.arguments)
    return str(tool.invoke(arguments))

