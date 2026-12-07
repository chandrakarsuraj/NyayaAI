"""Public request and response schemas for conversation history APIs."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)

    @field_validator("title")
    @classmethod
    def normalize_optional_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class ConversationRenameRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def require_nonempty_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("title must not be empty")
        return normalized


class ConversationMessageRequest(BaseModel):
    message: str = Field(min_length=1)

    @field_validator("message")
    @classmethod
    def require_nonempty_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("message must not be empty")
        return normalized


class ConversationMetadata(BaseModel):
    conversation_id: UUID
    thread_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    conversations: list[ConversationMetadata]
    total: int
    limit: int
    offset: int


class ConversationMessage(BaseModel):
    id: str | None
    role: Literal["human", "ai"]
    content: Any
    timestamp: datetime | None = None


class ConversationHistoryResponse(ConversationMetadata):
    messages: list[ConversationMessage]


class ConversationMessageResponse(BaseModel):
    conversation_id: UUID
    thread_id: UUID
    assistant_response: ConversationMessage
