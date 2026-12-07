from contextlib import asynccontextmanager

import logfire
from fastapi import FastAPI
from backend.agents.legal_agent import agent_lifespan
from backend.api.auth.firebase import initialize_firebase
from backend.api.routes.health import router as health_router
from backend.api.routes.home import router as home_router
from backend.api.routes.llm_chat import router as llm_chat_router
from backend.api.routes.conversations import router as conversations_router
from backend.database.session import sqlalchemy_lifespan

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_firebase()

    async with sqlalchemy_lifespan(app):
        async with agent_lifespan(app):
            yield


app = FastAPI(
    title="NyayaAI API",
    description="AI-powered Indian Legal Research Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
)

logfire.configure()
logfire.instrument_system_metrics()
logfire.instrument_fastapi(app)

# Register API routers
app.include_router(health_router, prefix="/api/v1")
app.include_router(home_router, prefix="/api/v1")
app.include_router(llm_chat_router, prefix="/api/v1")
app.include_router(conversations_router, prefix="/api/v1")

