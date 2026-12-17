from rag.database import get_database_url
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector


class NaiveRetriever:
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
        )

        self.vector_store = PGVector(
            embeddings=self.embeddings,
            collection_name="legal_judgments",
            connection=get_database_url(),
            use_jsonb=True,
        )

    async def retrieve(
        self,
        query: str,
        k: int = 3,
    ) -> list[Document]:

        documents = self.vector_store.similarity_search(
            query,
            k=k,
        )

        return documents
