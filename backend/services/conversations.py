"""Business logic for user-owned conversations and LangGraph history."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from datamodel.models.public import Conversation
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from rag.database import get_database_pool
from schemas.conversations import ConversationMessage
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


class ConversationNotFound(Exception):
    """Raised when a conversation is absent, deleted, or not user-owned."""


class AgentExecutionError(Exception):
    """Raised when LangGraph cannot execute or return an assistant response."""


class CheckpointerReadError(Exception):
    """Raised when conversation checkpoint state cannot be read."""


class ConversationService:
    """Own conversation metadata operations and LangGraph integration."""

    async def create(
        self,
        session: AsyncSession,
        user_id: UUID,
        title: str | None = None,
    ) -> Conversation:
        conversation = Conversation(
            user_id=user_id,
            title=title or "New Chat",
        )
        session.add(conversation)
        await session.commit()
        await session.refresh(conversation)
        return conversation

    async def list_for_user(
        self,
        session: AsyncSession,
        user_id: UUID,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[Conversation], int]:
        filters = (
            Conversation.user_id == user_id,
            Conversation.is_deleted.is_(False),
        )
        total = await session.scalar(
            select(func.count()).select_from(Conversation).where(*filters)
        )
        result = await session.scalars(
            select(Conversation)
            .where(*filters)
            .order_by(
                Conversation.updated_at.desc(),
                Conversation.created_at.desc(),
                Conversation.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(result.all()), int(total or 0)

    async def get_owned(
        self,
        session: AsyncSession,
        user_id: UUID,
        thread_id: UUID,
    ) -> Conversation:
        conversation = await session.scalar(
            select(Conversation).where(
                Conversation.id == thread_id,
                Conversation.user_id == user_id,
                Conversation.is_deleted.is_(False),
            )
        )
        if conversation is None:
            raise ConversationNotFound
        return conversation

    async def history(
        self,
        session: AsyncSession,
        user_id: UUID,
        thread_id: UUID,
    ) -> tuple[Conversation, list[ConversationMessage]]:
        conversation = await self.get_owned(session, user_id, thread_id)
        # Do not hold an ORM transaction while loading checkpoint state.
        await session.commit()
        config = {"configurable": {"thread_id": str(conversation.id)}}
        try:
            async with get_database_pool() as pool:
                checkpointer = AsyncPostgresSaver(pool)
                checkpoint = await checkpointer.aget_tuple(config)
        except Exception as error:
            raise CheckpointerReadError from error

        values = (
            checkpoint.checkpoint.get("channel_values", {})
            if checkpoint is not None
            else {}
        )
        raw_messages = values.get("messages", []) if isinstance(values, dict) else []
        messages = [
            serialized
            for message in raw_messages
            if (serialized := self._serialize_message(message)) is not None
        ]
        return conversation, messages

    async def send_message(
        self,
        session: AsyncSession,
        agent: Any,
        conversation: Conversation,
        message: str,
    ) -> ConversationMessage:
        # Release the metadata SELECT transaction before the potentially long LLM call.
        await session.commit()
        config = {"configurable": {"thread_id": str(conversation.id)}}
        try:
            result = await agent.ainvoke(
                {"messages": [{"role": "user", "content": message}]},
                config=config,
            )
        except Exception as error:
            raise AgentExecutionError from error

        values = result if isinstance(result, dict) else getattr(result, "values", {})
        raw_messages = values.get("messages", []) if isinstance(values, dict) else []
        assistant_message = next(
            (message for message in reversed(raw_messages) if isinstance(message, AIMessage)),
            None,
        )
        if assistant_message is None:
            raise AgentExecutionError("LangGraph returned no assistant message")

        if conversation.title == "New Chat":
            conversation.title = message[:255]
        conversation.updated_at = datetime.now(UTC)
        await session.commit()
        serialized = self._serialize_message(assistant_message)
        if serialized is None:
            raise AgentExecutionError("LangGraph returned an unsupported assistant message")
        return serialized

    async def rename(
        self,
        session: AsyncSession,
        conversation: Conversation,
        title: str,
    ) -> Conversation:
        conversation.title = title
        conversation.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(conversation)
        return conversation

    async def soft_delete(
        self,
        session: AsyncSession,
        conversation: Conversation,
    ) -> None:
        conversation.is_deleted = True
        conversation.updated_at = datetime.now(UTC)
        await session.commit()

    async def touch(
        self,
        session: AsyncSession,
        conversation: Conversation,
    ) -> None:
        conversation.updated_at = datetime.now(UTC)
        await session.commit()

    @staticmethod
    def _serialize_message(message: Any) -> ConversationMessage | None:
        if isinstance(message, HumanMessage):
            role = "human"
        elif isinstance(message, AIMessage):
            role = "ai"
        else:
            return None

        message_id = getattr(message, "id", None)
        return ConversationMessage(
            id=str(message_id) if message_id is not None else None,
            role=role,
            content=message.content,
            timestamp=ConversationService._message_timestamp(message),
        )

    @staticmethod
    def _message_timestamp(message: BaseMessage) -> datetime | None:
        timestamp = getattr(message, "timestamp", None)
        if timestamp is not None:
            parsed = ConversationService._parse_timestamp(timestamp)
            if parsed is not None:
                return parsed

        for metadata in (
            getattr(message, "additional_kwargs", {}),
            getattr(message, "response_metadata", {}),
        ):
            if not isinstance(metadata, dict):
                continue
            for key in ("timestamp", "created_at", "created"):
                parsed = ConversationService._parse_timestamp(metadata.get(key))
                if parsed is not None:
                    return parsed
        return None

    @staticmethod
    def _parse_timestamp(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
        if isinstance(value, (int, float)):
            try:
                return datetime.fromtimestamp(value, tz=UTC)
            except (OverflowError, OSError, ValueError):
                return None
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value)
            except ValueError:
                return None
            return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
        return None


conversation_service = ConversationService()
