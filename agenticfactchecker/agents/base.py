import re
from typing import TYPE_CHECKING

from langchain_core.messages import (
    AIMessage,
    SystemMessage,
    ToolMessage,
    convert_to_openai_messages,
)
from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool
from openai import OpenAI

from agenticfactchecker.tools.common import parse_tool_arguments, run_tool_call

if TYPE_CHECKING:  # imported for type checkers only
    from openai.types.chat.chat_completion import Choice

THINK_BLOCK = re.compile(r"<think>(.*?)</think>", re.DOTALL)


def split_reasoning(reply) -> tuple[str, str]:
    """Return (reasoning, answer) from a model reply.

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
    return reasoning, content.strip()


class BaseAgent:
    # Subclasses set this to the tools the agent is allowed to call.
    tools: list[BaseTool] = []

    def __init__(
        self,
        client: OpenAI,
        model: str,
        system_prompt: str,
        temperature: float,
        reasoning_effort: str,
        max_tokens: int,
        max_loop_model_calls: int,
        show_thinking: bool = False,
    ):
        self.client = client
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self.max_tokens = max_tokens
        self.max_loop_model_calls = max_loop_model_calls
        # Print the agent's thinking and tool calls as it runs.
        self.show_thinking = show_thinking

        # tool_schemas: sent to model so it knows which tools exist
        # tools_by_name: lookup to find the python function when
        # the model asks for a tool
        self.tool_schemas = [convert_to_openai_tool(t) for t in self.tools]
        self.tools_by_name = {t.name: t for t in self.tools}

    def _call_model(self, messages: list) -> Choice:
        """Call chat endpoint using client."""
        kwargs = {}
        if self.tool_schemas:  # some providers reject an empty tools list
            kwargs["tools"] = self.tool_schemas

        completion = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            reasoning_effort=self.reasoning_effort,
            max_tokens=self.max_tokens,
            messages=convert_to_openai_messages(
                [SystemMessage(content=self.system_prompt), *messages]
            ),
            **kwargs,
        )
        return completion.choices[0]

    def _show_step(self, reasoning: str, calls: list) -> None:
        """Print the agent's thinking and the tools it is calling."""
        name = type(self).__name__
        if reasoning:
            print(f"\n[{name} thinking] {reasoning}")
        if calls:
            print(f"[{name} calling] {', '.join(c.function.name for c in calls)}")

    def run(self, messages: list) -> str:
        """Run the agent loop until the model answers without tool calls or
        max_loop_model_calls model calls have been made.
        """

        for _ in range(self.max_loop_model_calls):
            choice = self._call_model(messages)
            reply = choice.message
            calls = reply.tool_calls or []
            reasoning, content = split_reasoning(reply)

            if self.show_thinking:  # before any return, so the final step is shown
                self._show_step(reasoning, calls)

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

            for call in calls:
                result = run_tool_call(call, self.tools_by_name)
                messages.append(ToolMessage(content=result, tool_call_id=call.id))

        return "[Stopped]: model-call limit reached."
