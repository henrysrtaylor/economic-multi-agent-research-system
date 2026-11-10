import json
import os

from dotenv import load_dotenv
from openai import OpenAI
from langchain_core.utils.function_calling import convert_to_openai_tool
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from typing import TYPE_CHECKING

from agenticfactchecker.prompts.common import load_prompt
from agenticfactchecker.tools.common import run_tool_call
from agenticfactchecker.tools import (
    get_country_codes_world_bank,
    get_name_economic_indicators_world_bank,
    get_data_economic_indicators_world_bank,
)


if TYPE_CHECKING:
    from openai.types.chat import ChatCompletionMessage
    
    
# Load tools in format that the OpenAI api expects
# Group tools into an easily iterable list for LangGraph
# tool_schemas: sent to model so the model knows which tools exist
# tools_by_name: lookup to find python function when model asks for a tool
agent_tools = [
    get_country_codes_world_bank,
    get_name_economic_indicators_world_bank,
    get_data_economic_indicators_world_bank,
]
tool_schemas = [convert_to_openai_tool(tool) for tool in agent_tools]
tools_by_name = {tool.name: tool for tool in agent_tools}


class FactCheckerAgent():
    def __init__(
        self,
        client: OpenAI,
        model: str,
        system_prompt: str,
        temperature: float,
        reasoning_effort: str,
        max_tokens: int,
        max_tool_rounds: int,
    ):
        self.client = client
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self.max_tokens = max_tokens
        self.max_tool_rounds = max_tool_rounds
        
        self.tools_by_name = tools_by_name
        
    def call_model(
        self,
        messages: list
    ) -> "ChatCompletionMessage":
        """Call chat endpoint using client."""
        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            reasoning_effort=self.reasoning_effort,
            max_tokens=self.max_tokens,
            messages=convert_to_openai_messages(
                [
                    SystemMessage(
                        content=self.system_prompt
                    ), 
                    *messages
                ]
            ),
            tools=tool_schemas,
        )
        return completion.choices[0].message
    
    def run_agent(self, messages: list) -> str:
        """Run agent loop, enabling tool calls."""

        for _ in range(self.max_tool_rounds):
            reply = self.call_model(messages)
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
                result = run_tool_call(call, self.tools_by_name)
                messages.append(
                    ToolMessage(
                        content=result,
                        tool_call_id=call.id
                    )
                )

        return "Stopped: tool-call limit reached."

########################################################################
# <think> ...reasoning... </think>
# Let me look up the country code first.
# <tool_call>{"name": "...", "arguments": {...}}</tool_call>



# Load variables from .env file
load_dotenv()


# Model deployment
BASE_URL = os.getenv("LLM_BASE_URL", None)
MODEL_NAME = os.getenv("LLM_MODEL", None)
API_KEY = os.getenv("LLM_API_KEY", None)

# Agent parameters
TEMPERATURE = 0
REASONING_EFFORT = "low"
MAX_TOKENS = 6000
MAX_TOOL_ROUNDS = 8

# Chat parameters
MAX_HISTORY = 10
SHOW_THINKING = True

# Client parameters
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
SYS_PROMPT = load_prompt("factchecker")

agent = FactCheckerAgent(
    client = client,
    model = MODEL_NAME,
    system_prompt = SYS_PROMPT,
    temperature = TEMPERATURE,
    reasoning_effort = REASONING_EFFORT,
    max_tokens = MAX_TOKENS,
    max_tool_rounds = MAX_TOOL_ROUNDS,
)


query = "What was UK inflation between 2019 and 2021?"

messages = [HumanMessage(content=query)]
print(agent.run_agent(messages))
