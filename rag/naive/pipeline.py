from rag.rag_base import BaseRAGPipeline
from rag.naive.prompt import NAIVE_RAG_SYSTEM_PROMPT
from backend.agents.model import llm_model
from database import get_database_pool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore
from config import config
from dotenv import load_dotenv
from langchain.agents import create_agent
from database import get_database_url
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain.agents.middleware import SummarizationMiddleware
import logfire
from rag.memory.service import MemoryService
from rag.memory.memory_manager import memory_manager
from langmem import create_search_memory_tool
from rag.guardrails.service import guardrails
load_dotenv()


class NaiveRAGPipeline(BaseRAGPipeline):
    def __init__(self):
        self.system_prompt = NAIVE_RAG_SYSTEM_PROMPT
        self.model = llm_model


 
    async def generate(self, query: str, config: dict):
        # Implementation for generating response
        logfire.info(f"NaiveRAGPipeline: Generating response for query: {query}")
        async with get_database_pool() as pool:

            # Initialize persistence
            checkpointer = AsyncPostgresSaver(pool)
            store = AsyncPostgresStore(pool)

            embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
            )


            vector_store = PGVector(
                embeddings=embeddings,
                collection_name="legal_judgments",
                connection=get_database_url(),
                use_jsonb=True,
            )
            documents =  vector_store.similarity_search(query, k=3)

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
            logfire.info(f"Retrieved legal context: {context}")
            memory_search_tool = create_search_memory_tool(
                namespace=("memories", "{user_id}"),
                store=store,
            )
            # Create legal agent
            legal_agent = create_agent(
                model=llm_model,
                tools=[memory_search_tool],
                checkpointer=checkpointer,
                store=store,
                middleware=[
                    # guardrails,
                    SummarizationMiddleware(
                        model=llm_model,
                        trigger=("tokens", 4000),
                        keep=("messages", 20),
                    )
                ],
            )

            message = f"""
            Retrieved Legal Context:
            {context}

            User Question:
            {query}
            """
            answer_parts = []
            async for token, metadata in legal_agent.astream(
                {"messages": [{"role": "user", "content": message}]},
                config=config,
                stream_mode="messages",
            ):
                if isinstance(token.content, str):
                    answer_parts.append(token.content)
                if token.content:
                    yield token, metadata

            conversation = [
                {"role": "user", "content": query},
                {
                    "role": "assistant",
                    "content": "".join(answer_parts),
                },
            ]
            logfire.info(f"Storing conversation in memory: {conversation}")
            memory_service = MemoryService(
            memory_manager=memory_manager,
            store=store,
            )
            memory_service.submit(
                messages=conversation,
                config=config,
            )
