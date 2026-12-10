"""Payload models shared by the chat backend and frontend."""

from uuid import UUID

from pydantic import BaseModel


class ChatResponse(BaseModel):
    response: str
    conversation_id: UUID


class MessageData(BaseModel):
    message: str
