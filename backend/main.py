from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from api.auth.firebase import initialize_firebase
from api.routes.health import router as health_router
from api.routes.home import router as home_router
from api.routes.llm_chat import router as llm_chat_router
from api.routes.conversations import router as conversations_router
from database.session import sqlalchemy_lifespan

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting NyayaAI API")
    initialize_firebase()

    async with sqlalchemy_lifespan(app):
        yield


app = FastAPI(
    title="NyayaAI API",
    description="AI-powered Indian Legal Research Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
)


# Register API routers
app.include_router(health_router, prefix="/api/v1")
app.include_router(home_router, prefix="/api/v1")
app.include_router(llm_chat_router, prefix="/api/v1")
app.include_router(conversations_router, prefix="/api/v1")

