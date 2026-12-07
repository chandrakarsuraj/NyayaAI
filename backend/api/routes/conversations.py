"""Authenticated endpoints for conversation metadata and LangGraph history."""

import logging
from typing import Annotated
from uuid import UUID

from backend.api.auth.dependencies import get_authenticated_db_user
from backend.database.session import get_db_session
from backend.schemas.conversations import (
    ConversationCreateRequest,
    ConversationHistoryResponse,
    ConversationListResponse,
    ConversationMessageRequest,
    ConversationMessageResponse,
    ConversationMetadata,
    ConversationRenameRequest,
)
from backend.services.conversations import (
    AgentExecutionError,
    CheckpointerReadError,
    ConversationNotFound,
    conversation_service,
)
from datamodel.models.public import User
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/conversations", tags=["Conversations"])


def _metadata(conversation) -> ConversationMetadata:
    # The datamodel spec uses the conversation UUID as its LangGraph thread_id.
    return ConversationMetadata(
        conversation_id=conversation.id,
        thread_id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
    )


def _agent_from_request(request: Request):
    agent = getattr(request.app.state, "legal_agent", None)
    if agent is None:
        raise HTTPException(status_code=503, detail="Conversation service is unavailable")
    return agent


def _database_error() -> HTTPException:
    logger.exception("Conversation database operation failed")
    return HTTPException(status_code=503, detail="Conversation database is unavailable")


@router.post(
    "",
    response_model=ConversationMetadata,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    payload: ConversationCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
) -> ConversationMetadata:
    try:
        conversation = await conversation_service.create(session, user.id, payload.title)
        return _metadata(conversation)
    except SQLAlchemyError:
        await session.rollback()
        raise _database_error() from None


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ConversationListResponse:
    try:
        conversations, total = await conversation_service.list_for_user(
            session,
            user.id,
            limit=limit,
            offset=offset,
        )
        return ConversationListResponse(
            conversations=[_metadata(conversation) for conversation in conversations],
            total=total,
            limit=limit,
            offset=offset,
        )
    except SQLAlchemyError:
        await session.rollback()
        raise _database_error() from None


@router.get("/{thread_id}", response_model=ConversationHistoryResponse)
async def get_conversation(
    thread_id: UUID,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
) -> ConversationHistoryResponse:
    try:
        conversation, messages = await conversation_service.history(
            session,
            _agent_from_request(request),
            user.id,
            thread_id,
        )
    except ConversationNotFound:
        raise HTTPException(status_code=404, detail="Conversation not found") from None
    except CheckpointerReadError:
        logger.exception("Could not read conversation checkpoint state")
        raise HTTPException(
            status_code=503,
            detail="Conversation history is temporarily unavailable",
        ) from None
    except SQLAlchemyError:
        await session.rollback()
        raise _database_error() from None

    metadata = _metadata(conversation)
    return ConversationHistoryResponse(**metadata.model_dump(), messages=messages)


@router.post(
    "/{thread_id}/messages",
    response_model=ConversationMessageResponse,
)
async def send_message(
    thread_id: UUID,
    payload: ConversationMessageRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
) -> ConversationMessageResponse:
    try:
        conversation = await conversation_service.get_owned(session, user.id, thread_id)
        assistant_response = await conversation_service.send_message(
            session,
            _agent_from_request(request),
            conversation,
            payload.message,
        )
    except ConversationNotFound:
        raise HTTPException(status_code=404, detail="Conversation not found") from None
    except AgentExecutionError:
        logger.exception("LangGraph message execution failed")
        await session.rollback()
        raise HTTPException(
            status_code=502,
            detail="Unable to process the message right now",
        ) from None
    except SQLAlchemyError:
        await session.rollback()
        raise _database_error() from None

    return ConversationMessageResponse(
        conversation_id=conversation.id,
        thread_id=conversation.id,
        assistant_response=assistant_response,
    )


@router.patch("/{thread_id}", response_model=ConversationMetadata)
async def rename_conversation(
    thread_id: UUID,
    payload: ConversationRenameRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
) -> ConversationMetadata:
    try:
        conversation = await conversation_service.get_owned(session, user.id, thread_id)
        conversation = await conversation_service.rename(session, conversation, payload.title)
        return _metadata(conversation)
    except ConversationNotFound:
        raise HTTPException(status_code=404, detail="Conversation not found") from None
    except SQLAlchemyError:
        await session.rollback()
        raise _database_error() from None


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    thread_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
) -> Response:
    try:
        conversation = await conversation_service.get_owned(session, user.id, thread_id)
        await conversation_service.soft_delete(session, conversation)
    except ConversationNotFound:
        raise HTTPException(status_code=404, detail="Conversation not found") from None
    except SQLAlchemyError:
        await session.rollback()
        raise _database_error() from None

    # Checkpoint rows are deliberately retained; a separate retention-aware cleanup
    # process may purge them after the application's retention policy is defined.
    return Response(status_code=status.HTTP_204_NO_CONTENT)
