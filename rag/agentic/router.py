
from backend.agents.model import llm_model

from rag.agentic.schema import RetrievalDecision
from rag.agentic.prompt import ROUTER_SYSTEM_PROMPT



class StrategyRouter:

    def __init__(self):
        self.router_model = llm_model.with_structured_output(
            RetrievalDecision
        )

    async def route(self, query: str) -> RetrievalDecision:

        decision = await self.router_model.ainvoke(
            [
                {
                    "role": "system",
                    "content": ROUTER_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": query,
                },
            ]
        )

        return decision
