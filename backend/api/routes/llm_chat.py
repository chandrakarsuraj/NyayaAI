from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from backend.agents.basic_agent import stream_response
import logfire
from backend.schemas.basic_chat import ChatRequest
router = APIRouter()

logfire.configure()



@router.post("/chat")
async def chat(request: ChatRequest):
    logfire.info("Chat endpoint called")
    async def generate():
        async for token in stream_response(request.message):
            yield f"data: {token}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
    )