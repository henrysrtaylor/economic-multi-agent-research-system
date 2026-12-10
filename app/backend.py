"""Local chat API with in-memory conversation history."""

import logging
import os
from collections.abc import AsyncIterator
from asyncio import CancelledError, Queue, create_task
from contextlib import asynccontextmanager, suppress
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


class MessageData(BaseModel):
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
            MessageData(message=message)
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
        """Run chat logic with this request's progress queue available to tools.

        Return the screened answer and updated history. Always enqueue None
        when execution ends so the progress reader knows to stop, even on failure.
        """
        # set progress queue for invesigation
        # define in function so it can access variables directly
        try:
            with progress_queue.set(updates):
                return await chat_logic(
                    request.message, messages, get_orchestrator()
                )
        finally:
            updates.put_nowait(None)
    
    async def stream() -> AsyncIterator[str]:
        """Schedule the investigation and yield its progress as SSE events.

        The investigation task produces queue messages. This async generator
        forwards events from read_progress() while the investigation runs.
        """
        # create_task allows us to run investigation while we await messages
        # ie create the task, but handler (backend route - /chat) continues
        investigation = create_task(investigate())
        
        # investigate triggers updates to populate
        try:
            # Forward the event from read_progress()
            # async for repeatedy requests the next string
            # this block is just a wrapper for read_progress
            # async for is a loop with is defined in read_progress
            # when read_progress gets None, it breaks
            # yield here pauses the loop and "returns" the event async
            # remember tool calling adds tools to the ContextVar queue
            # via emit_progress. When chat_logic finishes,
            # investigation() adds None to the queue, stopping this loop
            async for event in read_progress(updates):
                yield event
            
            # await finished investigation
            # after None returned from read_progress
            response, updated_messages = await investigation
            
            # update conversation ID
            conversations[conversation_id] = updated_messages
            
            yield encode_event(
                "final",
                ChatResponse(
                    response=response,
                    conversation_id=conversation_id
                )
            )
        
        # add handling for streaming errors
        except ChatBlockedError as e:
            yield encode_event(
                "error", 
                MessageData(message=str(e))
            )
        
        except (
            AzureError,
            OpenAIError,
            requests.RequestException,
            ValueError,
            RuntimeError,
        ) as e:
            logger.error(
                f"Chat investigation failed: {type(e).__name__}"
            )
            yield encode_event(
               "error",
               MessageData(
                   message=(
                       "Couldnt safely complete that request. "
                       "Your conversation history is unchanged. "
                       "Please try again."
                   )
               ) 
            )
        
        # if service disconnects or user quits or we leave stream 
        finally:
            # we check and ask investigation to finish
            if not investigation.done():
                investigation.cancel()
                # supress cancelation erroer
                with suppress(CancelledError):
                    await investigation
            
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
