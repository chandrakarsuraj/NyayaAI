
from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from langmem import create_search_memory_tool

from backend.agents.model import llm_model
from database import get_database_pool

from rag.rag_base import BaseRAGPipeline
from rag.hybrid.prompt import HYBRID_RAG_SYSTEM_PROMPT
from rag.hybrid.retriever import HybridRetriever

from rag.memory.service import MemoryService
from rag.memory.memory_manager import memory_manager

import logfire


load_dotenv()


class HybridRAGPipeline(BaseRAGPipeline):

    def __init__(self):
        self.system_prompt = HYBRID_RAG_SYSTEM_PROMPT
        self.model = llm_model
        self.retriever = HybridRetriever()

    # Retrieval only — reusable by Agentic RAG
    async def retrieve(
        self,
        query: str,
        config: dict | None = None,
    ):
        logfire.info(
            f"HybridRAGPipeline: Retrieving documents for query: {query}"
        )

        documents = await self.retriever.retrieve(
            query=query,
            k=5,
        )

        logfire.info(
            f"Hybrid RAG retrieved {len(documents)} documents"
        )

        return documents

    # Retrieval + answer generation
    async def generate(self, query: str, config: dict):

        logfire.info(
            f"HybridRAGPipeline: Generating response for query: {query}"
        )

        async with get_database_pool() as pool:

            # 1. Initialize persistence
            checkpointer = AsyncPostgresSaver(pool)
            store = AsyncPostgresStore(pool)

            # 2. Retrieve relevant documents
            documents = await self.retrieve(query=query)

            # 3. Build context
            context = "\n\n".join(
                [
                    f"""
                    Document {index + 1}:
                    Content: {doc.page_content}
                    Metadata: {doc.metadata}
                    """
                    for index, doc in enumerate(documents)
                ]
            )

            logfire.info(
                f"Hybrid RAG retrieved context: {context}"
            )

            # 4. Memory search tool
            memory_search_tool = create_search_memory_tool(
                namespace=("memories", "{user_id}"),
                store=store,
            )

            # 5. Create legal agent
            legal_agent = create_agent(
                model=self.model,
                tools=[memory_search_tool],
                system_prompt=self.system_prompt.format(
                    context=context,
                ),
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

            # 6. Stream response
            answer_parts = []

            async for token, metadata in legal_agent.astream(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": query,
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

            # 7. Store conversation memory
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

            logfire.info(
                f"Storing hybrid RAG conversation: {conversation}"
            )

            memory_service = MemoryService(
                memory_manager=memory_manager,
                store=store,
            )

            memory_service.submit(
                messages=conversation,
                config=config,
            )
