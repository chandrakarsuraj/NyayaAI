
import uuid
from typing import Any

from rag.agentic.pipeline import AgenticRAGPipeline


class RAGAdapter:
    """Adapter between NyayaAI production RAG and DeepEval."""

    def __init__(self) -> None:
        self.pipeline = AgenticRAGPipeline()

    async def evaluate_query(self, query: str) -> dict[str, Any]:

        config = {
            "configurable": {
                "thread_id": f"deepeval-{uuid.uuid4()}",
                "user_id": "deepeval-user",
            }
        }

        # Retrieve documents.
        retrieved_documents = await self.pipeline.retrieve(
            query=query,
        )

        retrieval_context = [
            doc.page_content
            for doc in retrieved_documents
            if getattr(doc, "page_content", None)
        ]

        # Generate answer using production pipeline.
        answer_parts: list[str] = []

        async for token, metadata in self.pipeline.generate(
            query=query,
            config=config,
        ):
            content = getattr(token, "content", "")

            if isinstance(content, str):
                answer_parts.append(content)

            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, str):
                        answer_parts.append(item)

                    elif isinstance(item, dict) and isinstance(
                        item.get("text"), str
                    ):
                        answer_parts.append(item["text"])

        actual_output = "".join(answer_parts).strip()

        return {
            "actual_output": actual_output,
            "retrieval_context": retrieval_context,
        }
