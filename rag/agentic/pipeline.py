
from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore

from langmem import create_search_memory_tool

from backend.agents.model import llm_model
from database import get_database_pool

from rag.rag_base import BaseRAGPipeline

from rag.agentic.router import StrategyRouter
from rag.agentic.tools import RetrievalTools
from rag.agentic.prompt import AGENTIC_RAG_SYSTEM_PROMPT

from rag.memory.service import MemoryService
from rag.memory.memory_manager import memory_manager

import logfire


load_dotenv()


class AgenticRAGPipeline(BaseRAGPipeline):

    def __init__(self):

        self.model = llm_model

        # 1. Strategy router
        self.router = StrategyRouter()

        # 2. Retrieval tools
        self.retrieval_tools = RetrievalTools()

        # 3. Answer generation prompt
        self.system_prompt = AGENTIC_RAG_SYSTEM_PROMPT

    async def retrieve(
        self,
        query: str,
    ):

        # Step 1: Decide retrieval strategy
        decision = await self.router.route(query)

        logfire.info(
            "Agentic RAG strategy selected",
            strategy=decision.strategy,
            reason=decision.reason,
        )

        # Step 2: Execute selected retrieval strategy
        documents = await self.retrieval_tools.retrieve(
            strategy=decision.strategy,
            query=query,
        )

        logfire.info(
            "Agentic RAG retrieval completed",
            strategy=decision.strategy,
            document_count=len(documents),
        )

        return documents

    async def generate(self, query: str, config: dict):

        logfire.info(
            "Agentic RAG processing query",
            query=query,
        )

        async with get_database_pool() as pool:

            # 1. Initialize persistence
            checkpointer = AsyncPostgresSaver(pool)
            store = AsyncPostgresStore(pool)

            # 2. Strategy selection + retrieval
            documents = await self.retrieve(
                query=query
            )

            # 3. Build retrieved context
            context = "\n\n".join(
                [
                    f"""
            Document {index + 1}

            Content:
            {doc.page_content}

            Metadata:
            {doc.metadata}
            """
                    for index, doc in enumerate(documents)
                ]
            )

            if not context:
                context = "No relevant legal documents were retrieved."

            # 4. Memory search tool
            memory_search_tool = create_search_memory_tool(
                namespace=("memories", "{user_id}"),
                store=store,
            )

            # 5. Create answer generation agent
            legal_agent = create_agent(
                model=self.model,
                tools=[memory_search_tool],
                system_prompt=self.system_prompt,
                checkpointer=checkpointer,
                store=store,
                middleware=[
                    SummarizationMiddleware(
                        model=self.model,
                        trigger=("tokens", 4000),
                        keep=("messages", 20),
                    )
                ],
            )

            # 6. Add retrieved context to user message
            user_message = f"""
Retrieved Legal Documents:

{context}

User Question:

{query}
"""

            # 7. Stream answer
            answer_parts = []

            async for token, metadata in legal_agent.astream(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": user_message,
                        }
                    ]
                },
                config=config,
                stream_mode="messages",
            ):

                if isinstance(token.content, str):
                    answer_parts.append(token.content)

                if token.content:
                    yield token, metadata

            # 8. Store conversation memory
            conversation = [
                {
                    "role": "user",
                    "content": query,
                },
                {
                    "role": "assistant",
                    "content": "".join(answer_parts),
                },
            ]

            memory_service = MemoryService(
                memory_manager=memory_manager,
                store=store,
            )

            memory_service.submit(
                messages=conversation,
                config=config,
            )

            logfire.info(
                "Agentic RAG conversation submitted to memory"
            )
