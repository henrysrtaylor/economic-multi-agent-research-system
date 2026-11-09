import json
import os

from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langchain_core.utils.function_calling import convert_to_openai_tool
from openai import OpenAI

from agenticfactchecker.prompts import load_prompt
from agenticfactchecker.tools import all_tools

# Load variables from .env file
load_dotenv()

# Model deployment
BASE_URL = os.getenv("LLM_BASE_URL", None)
MODEL_NAME = os.getenv("LLM_MODEL", None)
API_KEY = os.getenv("LLM_API_KEY", None)

# Model parameters
TEMPERATURE = 0
REASONING_EFFORT = "low"
MAX_TOKENS = 6000

# Chat parameters
MAX_HISTORY = 10
SHOW_THINKING = True
TIMEOUT = None
MAX_RETRIES = 1

# Initialize model pointing to local Ollama runtime
client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=TIMEOUT,
    max_retries=MAX_RETRIES,
)

# Load agent prompts
sys_prompt = load_prompt("factchecker")


# Load tools in format that the OpenAI api expects
# tool_schemas: sent to model so the model knows which tools exist
# tools_by_name: lookup to find python function when model asks for a tool
tool_schemas = [convert_to_openai_tool(tool) for tool in all_tools]
tools_by_name = {tool.name: tool for tool in all_tools}


# Define model calling
def call_model(messages):
    completion = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=TEMPERATURE,
        reasoning_effort=REASONING_EFFORT,
        max_tokens=MAX_TOKENS,
        messages=convert_to_openai_messages(
            [SystemMessage(content=sys_prompt), *messages]
        ),
        tools=tool_schemas,
    )
    return completion.choices[0].message


# Define tool calling
def run_tool_call(call):
    tool = tools_by_name[call.function.name]
    arguments = json.loads(call.function.arguments)
    return str(tool.invoke(arguments))


########################################################################


# <think> ...reasoning... </think>
# Let me look up the country code first.
# <tool_call>{"name": "...", "arguments": {...}}</tool_call>


MAX_TOOL_ROUNDS = 8


def run_agent(messages):
    for _ in range(MAX_TOOL_ROUNDS):
        reply = call_model(messages)
        calls = reply.tool_calls or []

        messages.append(
            AIMessage(
                content=reply.content or "",
                tool_calls=[
                    {
                        "name": call.function.name,
                        "args": json.loads(call.function.arguments),
                        "id": call.id,
                        "type": "tool_call",
                    }
                    for call in calls
                ],
            )
        )

        if not calls:
            return reply.content or ""

        for call in calls:
            result = run_tool_call(call)
            messages.append(ToolMessage(content=result, tool_call_id=call.id))

    return "Stopped: tool-call limit reached."


query = "What was UK inflation between 2019 and 2021?"

messages = [HumanMessage(content=query)]
print(run_agent(messages))
