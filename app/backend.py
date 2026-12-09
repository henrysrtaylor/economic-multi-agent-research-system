"""Local chat API with in-memory conversation history."""

import logging
import os
from collections.abc import AsyncIterator
from asyncio import Queue, create_task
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
from agenticfactchecker.tools.common import progress_queue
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


class ProgressData(BaseModel):
    message: str
    

# helpers
def encode_event(event: str, data: BaseModel) -> str:
    """encode sse event message - ie tool calls."""
    payload = data.model_dump_json()  # generates json representation
    return f"event: {event}\ndata: {payload}\n\n"


async def read_progress(updates: Queue[str | None]) -> AsyncIterator[str]:
    "Reads progress of update queue"
    # Continously loop over updates object
    while True:
        message = await updates.get()
        
        if message is None:
            break
            
        # produces items continously
        yield encode_event(
            "progress",
            ProgressData(message=message)
        )
    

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
    
    # create message queue for streaming to front end
    # each request to orchestrator creates a new queue
    updates: Queue[str | None] = Queue()

    # 1. Create a fresh progress queue for this request with set().
    # 2. Schedule the investigation with create_task().
    # 3. Tools add progress messages to the queue as they run in run_tool_call.
    # 4. The investigation's finally block adds None to signal no more messages.
    async def investigate() -> tuple[str, list[BaseMessage]]:
        # set progress queue for invesigation
        # define in function so it can access variables directly
        try:
            with progress_queue.set(updates):
                return await chat_logic(
                    request.message, messages, get_orchestrator()
                )
        finally:
            updates.put_nowait(None)
            
    try:
        # create_task allows us to run investigation while we await messages
        # ie create the task, but handler (backend route - /chat) continues
        # next line awaits the execution
        investigation = create_task(investigate())  # call invesigation
        response, updated_messages = await investigation  # wait for task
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
