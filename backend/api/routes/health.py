import logging
from datetime import UTC, datetime

from fastapi import APIRouter

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    logger.info("Health check endpoint called")
    return {
        "status": "healthy",
        "service": "NyayaAI API",
        "timestamp": datetime.now(UTC).isoformat(),
    }
