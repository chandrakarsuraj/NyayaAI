from database import get_database_pool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from config import config
import logfire
from fastapi import FastAPI
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from backend.agents.model import llm_model
from langchain.agents import create_agent
from langchain.tools import tool
from langchain.agents.middleware import SummarizationMiddleware
load_dotenv()


@asynccontextmanager
async def agent_lifespan(app: FastAPI):
    """Initialize and manage the legal agent resources."""

    async with get_database_pool() as pool:

        # Initialize persistence
        checkpointer = AsyncPostgresSaver(pool)
        store = AsyncPostgresStore(pool)

        await checkpointer.setup()
        await store.setup()
        # Create legal agent
        legal_agent = create_agent(
            model=llm_model,
            tools=[],
            checkpointer=checkpointer,
            middleware=[
                SummarizationMiddleware(
                    model=llm_model,
                    trigger=("tokens", 4000),
                    keep=("messages", 20),
                )
            ],
        )

        # Expose resources to FastAPI
        app.state.db_pool = pool
        app.state.checkpointer = checkpointer
        app.state.store = store
        app.state.legal_agent = legal_agent

        yield
