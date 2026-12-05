from langchain_openai import ChatOpenAI
from config import config
import logfire
llm = ChatOpenAI(
    model=config.llm_model,
    streaming=True,
)
logfire.configure()
logfire.instrument_openai()

async def stream_response(message: str):
    with logfire.span("llm_stream_response"):
        async for chunk in llm.astream(message):
            if chunk.content:
                yield chunk.content
