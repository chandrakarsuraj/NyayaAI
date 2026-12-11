from rag.naive.pipeline import NaiveRAGPipeline


class RAGFactory:

    @staticmethod
    def create(strategy: str, **kwargs):

        strategies = {
            "naive": NaiveRAGPipeline,
        }

        pipeline = strategies.get(strategy)

        if not pipeline:
            raise ValueError(f"Unsupported RAG strategy: {strategy}")

        return pipeline(**kwargs)