
from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore

from langmem import create_search_memory_tool

from backend.agents.model import llm_model
from database import get_database_pool, get_database_url

from rag.rag_base import BaseRAGPipeline
from rag.hybrid.prompt import HYBRID_RAG_SYSTEM_PROMPT
from rag.hybrid.fusion import reciprocal_rank_fusion

from rag.memory.service import MemoryService
from rag.memory.memory_manager import memory_manager

import logfire


load_dotenv()


class HybridRAGPipeline(BaseRAGPipeline):

    def __init__(self):
        self.system_prompt = HYBRID_RAG_SYSTEM_PROMPT
        self.model = llm_model

    async def generate(self, query: str, config: dict):
        logfire.info(f"HybridRAGPipeline: Generating response for query: {query}")
        async with get_database_pool() as pool:

            # 1. Initialize persistence
            checkpointer = AsyncPostgresSaver(pool)
            store = AsyncPostgresStore(pool)

            # 2. Initialize embeddings
            embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
            )

            # 3. Initialize vector store
            vector_store = PGVector(
                embeddings=embeddings,
                collection_name="legal_judgments",
                connection=get_database_url(),
                use_jsonb=True,
            )

            # 4. Semantic retrieval
            vector_results = vector_store.similarity_search(
                query,
                k=5,
            )

            # 5. Keyword retrieval using PostgreSQL FTS
            keyword_sql = """
                SELECT
                    e.document,
                    e.cmetadata
                FROM langchain_pg_embedding e
                JOIN langchain_pg_collection c
                    ON e.collection_id = c.uuid
                WHERE
                    c.name = %s
                    AND to_tsvector(
                        'simple',
                        COALESCE(e.document, '')
                    ) @@ plainto_tsquery('simple', %s)
                ORDER BY
                    ts_rank_cd(
                        to_tsvector(
                            'simple',
                            COALESCE(e.document, '')
                        ),
                        plainto_tsquery('simple', %s)
                    ) DESC
                LIMIT %s
            """

            async with pool.connection() as conn:

                cursor = await conn.execute(
                    keyword_sql,
                    (
                        "legal_judgments",
                        query,
                        query,
                        5,
                    ),
                )

                rows = await cursor.fetchall()

            keyword_results = [
                Document(
                    page_content=row[0],
                    metadata=row[1] or {},
                )
                for row in rows
            ]

            # 6. Reciprocal Rank Fusion
            documents = reciprocal_rank_fusion(
                [
                    vector_results,
                    keyword_results,
                ],
            )

            documents = documents[:5]

            # 7. Build context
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

            # 8. Memory search tool
            memory_search_tool = create_search_memory_tool(
                namespace=("memories", "{user_id}"),
                store=store,
            )

            # 9. Create legal agent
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

            # 10. Stream response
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

            # 11. Store conversation memory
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
