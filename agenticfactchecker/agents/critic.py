from langchain_core.messages import AIMessage

from agenticfactchecker.agents.base import BaseAgent, split_reasoning


class CriticAgent(BaseAgent):
    tools = []

    def run(self, messages: list) -> str:
        """Review the draft with one model call, without a tool-use loop."""
        choice = self._call_model(messages)
        reply = choice.message
        calls = reply.tool_calls or []
        reasoning, content = split_reasoning(reply)

        if self.show_thinking:
            self._show_step(reasoning, calls)

        if choice.finish_reason == "length":
            return "Response was cut off by the token limit."

        if calls:
            raise ValueError("The critic returned tool calls but has no tools.")

        messages.append(AIMessage(content=content))
        return content
