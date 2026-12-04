from langchain_core.messages import AIMessage

from agenticfactchecker.agents.base import BaseAgent, split_response


class CriticAgent(BaseAgent):
    tools = []

    async def run(self, messages: list) -> str:
        """Review the draft with one model call, without a tool-use loop."""
        choice = await self._call_model(messages)
        calls, _, content = split_response(choice.message)

        if choice.finish_reason == "length":
            return "Response was cut off by the token limit."

        if calls:
            raise ValueError("The critic returned tool calls but has no tools.")

        messages.append(AIMessage(content=content))
        return content
