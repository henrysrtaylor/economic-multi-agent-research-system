"""Local chat API with in-memory conversation history."""

import logging
import os
from datetime import datetime
from functools import cache
from typing import Annotated
from uuid import UUID, uuid4

import requests
import uvicorn
from azure.core.exceptions import AzureError
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from langchain_core.messages import BaseMessage
from openai import OpenAIError
from pydantic import BaseModel, StringConstraints

from agenticfactchecker.agents import agent_builder
from agenticfactchecker.agents.base import BaseAgent
from agenticfactchecker.chat.pipeline import ChatBlockedError, chat_logic

load_dotenv()

app = FastAPI(title="Local Fact Checker")
logger = logging.getLogger(__name__)

# Acts as history look up.
# For production systems, this needs an authentication loop
# Would also need to look at how we share budget for production systems
conversations: dict[UUID, list[BaseMessage]] = {}


class ChatRequest(BaseModel):
    message: Annotated[  # applies stringconstants to incoming strings
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]
    conversation_id: UUID | None = None


class ChatResponse(BaseModel):
    response: str
    conversation_id: UUID


@cache
def get_orchestrator() -> BaseAgent:
    return agent_builder(
        "orchestrator",
        current_month_year=datetime.today().strftime("%A, %d %B %Y"),
    )


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id
    if conversation_id is not None and conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if conversation_id is None:
        conversation_id = uuid4()  # create a conversation ID to return
    messages = conversations.get(conversation_id, [])

    try:
        response, updated_messages = chat_logic(
            request.message, messages, get_orchestrator()
        )
    except ChatBlockedError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except (
        AzureError,
        OpenAIError,
        requests.RequestException,
        ValueError,
        RuntimeError,
    ) as error:
        logger.error("Chat investigation failed: %s", type(error).__name__)
        raise HTTPException(
            status_code=503,
            detail=(
                "Couldn't safely complete that request. "
                "Your conversation history is unchanged. Please try again."
            ),
        ) from error

    conversations[conversation_id] = updated_messages
    return ChatResponse(response=response, conversation_id=conversation_id)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.environ["BACKEND_HOST"],
        port=int(os.environ["BACKEND_PORT"]),
    )
