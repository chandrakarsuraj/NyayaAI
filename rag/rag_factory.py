from rag.naive.pipeline import NaiveRAGPipeline
from rag.hybrid.pipeline import HybridRAGPipeline

class RAGFactory:

    @staticmethod
    def create(strategy: str, **kwargs):

        strategies = {
            "naive": NaiveRAGPipeline,
            "hybrid": HybridRAGPipeline,
        }

        pipeline = strategies.get(strategy)

        if not pipeline:
            raise ValueError(f"Unsupported RAG strategy: {strategy}")

        return pipeline(**kwargs)