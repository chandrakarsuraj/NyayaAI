from langchain_openai import ChatOpenAI
from config import config
import logfire
from dotenv import load_dotenv

from backend.agents.model import llm_model
from langchain.agents import create_agent
from langchain.tools import tool
load_dotenv()

@tool
def search(query: str) -> str:
    """Search for information."""
    return f"Results for: {query}"



agent = create_agent(model=llm_model, tools=[search])

logfire.configure()
logfire.instrument_openai()

async def stream_response(message: str):
    with logfire.span("llm_stream_response"):
        async for chunk in agent.astream(
            {"messages": [{"role": "user", "content": message}]},
            stream_mode="messages"
        ):
            token, _ = chunk
            if token.content:
                yield token.content
