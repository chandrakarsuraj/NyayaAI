from pydantic import BaseModel, Field


class UserProfile(BaseModel):
    profession: str | None = None
    expertise: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    response_preferences: list[str] = Field(default_factory=list)
    jurisdiction: str | None = None
    preferred_language: str | None = None


class SemanticMemory(BaseModel):
    subject: str
    predicate: str
    object: str
    context: str | None = None


class EpisodicMemory(BaseModel):
    situation: str
    action: str
    outcome: str | None = None
    context: str | None = None


class ProceduralMemory(BaseModel):
    instruction: str
    task_type: str
    context: str | None = None
