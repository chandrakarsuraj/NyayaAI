import logfire
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from backend.schemas.basic_chat import ChatRequest

router = APIRouter()


@router.post("/chat")
async def chat(chat_request: ChatRequest, request: Request):
    logfire.info("Chat endpoint called")
    legal_agent = request.app.state.legal_agent
    agent_config = {"configurable": {"thread_id": chat_request.thread_id}}

    async def generate():
        async for token, _metadata in legal_agent.astream(
            {"messages": [{"role": "user", "content": chat_request.message}]},
            config=agent_config,
            stream_mode="messages",
        ):
            if token.content:
                yield f"data: {token.content}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
    )