from typing import TYPE_CHECKING

from langchain_core.messages import (
    AIMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langchain_core.utils.function_calling import convert_to_openai_tool
from openai import OpenAI

from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.tools import agenticfactchecker_tools
from agenticfactchecker.tools.common import parse_tool_arguments, run_tool_call

if TYPE_CHECKING:  # imported for type checkers only
    from openai.types.chat.chat_completion import Choice


# Load tools in format that the OpenAI api expects
# tool_schemas: sent to model so the model knows which tools exist
# tools_by_name: lookup to find python function when model asks for a tool
tool_schemas = [convert_to_openai_tool(tool) for tool in agenticfactchecker_tools]
tools_by_name = {tool.name: tool for tool in agenticfactchecker_tools}


class FactCheckerAgent(BaseAgent):
    def __init__(
        self,
        client: OpenAI,
        model: str,
        system_prompt: str,
        temperature: float,
        reasoning_effort: str,
        max_tokens: int,
        max_loop_model_calls: int,
    ):
        self.client = client
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self.max_tokens = max_tokens
        self.max_loop_model_calls = max_loop_model_calls

        self.tools_by_name = tools_by_name

    def _call_model(self, messages: list) -> Choice:
        """Call chat endpoint using client."""
        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            reasoning_effort=self.reasoning_effort,
            max_tokens=self.max_tokens,
            messages=convert_to_openai_messages(
                [SystemMessage(content=self.system_prompt), *messages]
            ),
            tools=tool_schemas,
        )
        return completion.choices[0]

    def run(self, messages: list) -> str:
        """Run the agent loop until the model answers without tool calls or
        max_loop_model_calls model calls have been made.
        """

        for _ in range(self.max_loop_model_calls):
            choice = self._call_model(messages)
            reply = choice.message

            # if finish is due to token limits
            if choice.finish_reason == "length":
                return "Response was cut off by the token limit."

            calls = reply.tool_calls or []

            messages.append(
                AIMessage(
                    content=reply.content or "",
                    tool_calls=[
                        {
                            "name": call.function.name,
                            "args": parse_tool_arguments(
                                call.function.arguments, default={}
                            ),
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
                messages.append(ToolMessage(content=result, tool_call_id=call.id))

        return "[Stopped]: model-call limit reached."
