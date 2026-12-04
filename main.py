from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.routes.health import router as health_router
from backend.api.routes.home import router as home_router
from backend.api.auth.firebase import initialize_firebase


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_firebase()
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
