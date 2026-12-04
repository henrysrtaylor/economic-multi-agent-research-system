"""Local chat API with in-memory conversation history."""

import logging
import os
from contextlib import asynccontextmanager
from functools import lru_cache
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
from agenticfactchecker.agents.common import close_azure_credential
from agenticfactchecker.utils.pipeline import ChatBlockedError, chat_logic

load_dotenv()


# add lifespan for clean up credentials after app closes.
# argument is app, as FastAPI uses this to call it internally
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # yield hands back control to fastapi where requests are served
        # function is paused here without finishing it
        yield
    finally:  # fastapi shuts down
        try:  # clean up orchestrator
            if get_orchestrator.cache_info().currsize:
                await get_orchestrator().client.close()
        finally:
            get_orchestrator.cache_clear()
            await close_azure_credential()


# Acts as history look up.
# For production systems, this needs an authentication loop
# Would also need to look at how we share budget for production systems
conversations: dict[UUID, list[BaseMessage]] = {}


app = FastAPI(title="Local Fact Checker", lifespan=lifespan)
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: Annotated[  # applies stringconstants to incoming strings
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]
    conversation_id: UUID | None = None


class ChatResponse(BaseModel):
    response: str
    conversation_id: UUID


@lru_cache(maxsize=1)
def get_orchestrator() -> BaseAgent:
    return agent_builder("orchestrator")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id
    if conversation_id is not None and conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if conversation_id is None:
        conversation_id = uuid4()  # create a conversation ID to return
    messages = conversations.get(conversation_id, [])

    try:
        response, updated_messages = await chat_logic(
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
        app, host=os.environ["BACKEND_HOST"], port=int(os.environ["BACKEND_PORT"])
    )
