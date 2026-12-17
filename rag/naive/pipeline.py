import logging
from rag.database import get_database_pool
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from langmem import create_search_memory_tool

from rag.memory.memory_manager import memory_manager
from rag.memory.service import MemoryService
from rag.model import llm_model
from rag.naive.prompt import NAIVE_RAG_SYSTEM_PROMPT
from rag.naive.retriever import NaiveRetriever
from rag.rag_base import BaseRAGPipeline

logger = logging.getLogger(__name__)

load_dotenv()


class NaiveRAGPipeline(BaseRAGPipeline):
    def __init__(self):
        self.system_prompt = NAIVE_RAG_SYSTEM_PROMPT
        self.model = llm_model
        self.retriever = NaiveRetriever()

    async def retrieve(
        self,
        query: str,
        config: dict | None = None,
    ):

        logger.info("Naive RAG retrieving documents")

        documents = await self.retriever.retrieve(
            query=query,
            k=3,
        )

        logger.info("Naive RAG retrieved %d documents", len(documents))

        return documents

    async def generate(
        self,
        query: str,
        config: dict,
    ):

        logger.info("Naive RAG generating response")

        async with get_database_pool() as pool:
            checkpointer = AsyncPostgresSaver(pool)
            store = AsyncPostgresStore(pool)

            # 1. Retrieve documents
            documents = await self.retrieve(query, config)

            # 2. Build context
            context = "\n\n".join([f"""
                    Document {index + 1}:
                    Content: {doc.page_content}
                    Metadata: {doc.metadata}
                    """ for index, doc in enumerate(documents)])

            logger.debug("Naive RAG context assembled from %d documents", len(documents))

            # 3. Memory search tool
            memory_search_tool = create_search_memory_tool(
                namespace=("memories", "{user_id}"),
                store=store,
            )

            # 4. Create legal agent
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

            # 5. Stream response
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

            # 6. Store conversation memory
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
