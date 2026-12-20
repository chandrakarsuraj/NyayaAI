from langmem import create_memory_store_manager

from rag.memory.schemas import (EpisodicMemory, ProceduralMemory,
                                SemanticMemory, UserProfile)
from rag.model import llm_model

memory_manager = create_memory_store_manager(
    llm_model,
    namespace=("memories", "{user_id}"),
    schemas=[
        UserProfile,
        SemanticMemory,
        EpisodicMemory,
        ProceduralMemory,
    ],
    instructions="""
    Extract and maintain four types of user memories.

    1. UserProfile:
       Maintain the user's consolidated profile.

    2. SemanticMemory:
       Extract durable facts and relationships.

    3. EpisodicMemory:
       Extract meaningful experiences and outcomes.

    4. ProceduralMemory:
       Extract reusable instructions and workflows.

    Search existing memories before updating.
    Avoid duplicates.
    Update outdated information when appropriate.
    Only retain useful, durable information.
    """,
    enable_inserts=True,
    enable_deletes=True,
)
