import asyncio
import re
from datetime import date
from typing import TYPE_CHECKING

from langchain_core.messages import (
    AIMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool
from openai import AsyncOpenAI  # OpenAI

from agenticfactchecker.tools.common import parse_tool_arguments, run_tool_call

if TYPE_CHECKING:  # imported for type checkers only
    from openai.types.chat import ChatCompletionMessage, ChatCompletionMessageToolCall
    from openai.types.chat.chat_completion import Choice

    from agenticfactchecker.mcp.adapter import MCPToolAdapter

THINK_BLOCK = re.compile(r"<think>(.*?)</think>", re.DOTALL)


def split_response(
    reply: ChatCompletionMessage,
) -> tuple[list[ChatCompletionMessageToolCall], str, str]:
    """Return (tool_calls, reasoning, content) from a model reply.

    Reasoning comes from a separate field if the provider sends one, and from
    <think>...</think> tags in the content otherwise. Tags are removed from the answer.
    """
    content = reply.content or ""
    field = (
        getattr(reply, "reasoning_content", None)
        or getattr(reply, "reasoning", None)
        or ""
    )

    parts = THINK_BLOCK.findall(content)
    content = THINK_BLOCK.sub("", content)

    # Closing tag with no opening one: the chat template already opened the block.
    if "</think>" in content:
        before, _, content = content.partition("</think>")
        parts.append(before)

    # Opening tag that never closes, e.g. the reply hit the token limit.
    if "<think>" in content:
        content, _, tail = content.partition("<think>")
        parts.append(tail)

    reasoning = "\n".join(p.strip() for p in [field, *parts] if p.strip())
    return reply.tool_calls or [], reasoning, content.strip()


class BaseAgent:
    # Subclasses set this to the agents exposed as callable tools.
    agent_as_tools: list[BaseTool] = []
    mcp_tool_names: set[str] = set()

    def __init__(
        self,
        client: AsyncOpenAI,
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

        # tool_schemas: sent to model so it knows which tools exist
        # tools_by_name: lookup to find the python function when
        # the model asks for a tool
        self.tool_schemas = [convert_to_openai_tool(t) for t in self.agent_as_tools]
        self.tools_by_name: dict[str, BaseTool | MCPToolAdapter] = {
            t.name: t for t in self.agent_as_tools
        }

    async def _call_model(self, messages: list) -> Choice:
        """Call chat endpoint using client."""
        kwargs = {}
        if self.tool_schemas:  # some providers reject an empty tools list
            kwargs["tools"] = self.tool_schemas

        system_prompt = (
            f"Current date: {date.today().isoformat()}. "
            "Use this date for relative periods and source dates. "
            "Distinguish forecasts and incomplete current-year data from actuals; "
            "an unavailable annual figure does not make the current year future.\n\n"
            f"{self.system_prompt}"
        )
        completion = await self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            reasoning_effort=self.reasoning_effort,
            max_tokens=self.max_tokens,
            messages=convert_to_openai_messages(
                [SystemMessage(content=system_prompt), *messages]
            ),
            **kwargs,
        )
        return completion.choices[0]

    async def run(self, messages: list) -> str:
        """Run the agent loop until the model answers without tool calls or
        max_loop_model_calls model calls have been made.
        """

        for _ in range(self.max_loop_model_calls):
            choice = await self._call_model(messages)
            calls, _, content = split_response(choice.message)

            # if finish is due to token limits
            if choice.finish_reason == "length":
                return "Response was cut off by the token limit."

            messages.append(
                AIMessage(
                    content=content,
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
                return content
            
            # concurrent tool calls
            results = await asyncio.gather(
                *(run_tool_call(call, self.tools_by_name) for call in calls)
            )
            # gather preserves input order
            for call, result in zip(calls, results, strict=True):
                messages.append(ToolMessage(content=result, tool_call_id=call.id))

            # sequential
            # for call in calls:
            #     result = await run_tool_call(call, self.tools_by_name)
            #     messages.append(ToolMessage(content=result, tool_call_id=call.id))

        return "[Stopped]: model-call limit reached."
