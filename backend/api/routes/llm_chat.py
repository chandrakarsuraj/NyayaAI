"""Authenticated compatibility endpoint for streamed chat responses."""

import logging
from typing import Annotated

import logfire
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.auth.dependencies import get_authenticated_db_user
from backend.database.session import get_db_session
from backend.schemas.basic_chat import ChatRequest
from backend.services.conversations import (
    ConversationNotFound,
    conversation_service,
)
from datamodel.models.public import User
from rag.rag_factory import RAGFactory
from backend.agents.model import llm_model
from config import config
logger = logging.getLogger(__name__)
router = APIRouter()




@router.post("/chat")
async def chat(
    chat_request: ChatRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user: Annotated[User, Depends(get_authenticated_db_user)],
):
    logfire.info("Chat endpoint called")
    logfire.info(f"Chat endpoint called with thread_id={chat_request.thread_id}")
    try:
        conversation = await conversation_service.get_owned(
            session,
            user.id,
            chat_request.thread_id,
        )
        # Do not hold a database transaction while the model is generating tokens.
        await session.commit()
    except ConversationNotFound:
        raise HTTPException(status_code=404, detail="Conversation not found") from None
    except SQLAlchemyError:
        await session.rollback()
        logger.exception("Chat ownership lookup failed")
        raise HTTPException(
            status_code=503,
            detail="Conversation database is unavailable",
        ) from None

    # legal_agent = request.app.state.legal_agent
    agent_config = {"configurable": {"thread_id": str(conversation.id), "user_id": user.firebase_uid,}}

    rag_pipeline = RAGFactory.create(
        strategy=config.rag_strategy,
    )
    logfire.info(f"Using RAG strategy: {config.rag_strategy}")

    async def generate():
        try:
            async for token, _metadata in rag_pipeline.generate(
                query=chat_request.message,
                config=agent_config,
            ):
                yield f"data: {token.content}\n\n"

        except Exception:
            logfire.exception("Streaming chat execution failed")
            yield "event: error\ndata: Chat request failed\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
    )
