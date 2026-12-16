
from langchain_core.documents import Document

from rag.naive.pipeline import NaiveRAGPipeline
from rag.hybrid.pipeline import HybridRAGPipeline


class RetrievalTools:

    def __init__(self):

        self.naive_pipeline = NaiveRAGPipeline()
        self.hybrid_pipeline = HybridRAGPipeline()

    async def retrieve(
        self,
        strategy: str,
        query: str,
    ) -> list[Document]:

        if strategy == "naive":

            documents = await self.naive_pipeline.retrieve(
                query=query
            )

        elif strategy == "hybrid":

            documents = await self.hybrid_pipeline.retrieve(
                query=query
            )

        else:
            raise ValueError(
                f"Unsupported retrieval strategy: {strategy}"
            )

        return documents
