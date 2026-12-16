
from typing import Literal

from pydantic import BaseModel, Field


class RetrievalDecision(BaseModel):
    strategy: Literal["naive", "hybrid"] = Field(
        description="The retrieval strategy selected for the legal question."
    )

    reason: str = Field(
        description="A short explanation for selecting this retrieval strategy."
    )
