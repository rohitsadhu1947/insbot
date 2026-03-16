from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    history: list[ChatMessage] = []


class SourceReference(BaseModel):
    product: str
    section: str
    page: int
    company: str = ""


class ChatResponse(BaseModel):
    response: str
    sources: list[SourceReference] = []
    conversation_id: str
