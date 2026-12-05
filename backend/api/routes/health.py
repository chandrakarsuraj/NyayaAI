from datetime import UTC, datetime

import logfire
from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    logfire.info("Health check endpoint called")
    return {
        "status": "healthy",
        "service": "NyayaAI API",
        "timestamp": datetime.now(UTC).isoformat(),
    }
