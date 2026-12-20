from rag.database import get_database_pool, get_database_url
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

from rag.hybrid.fusion import reciprocal_rank_fusion


class HybridRetriever:
    def __init__(self):
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
        )

        self.vector_store = PGVector(
            embeddings=embeddings,
            collection_name="legal_judgments",
            connection=get_database_url(),
            use_jsonb=True,
        )

    async def retrieve(
        self,
        query: str,
        k: int = 5,
    ) -> list[Document]:

        # 1. Semantic retrieval
        vector_results = self.vector_store.similarity_search(
            query,
            k=k,
        )

        # 2. Keyword retrieval using PostgreSQL FTS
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

        async with get_database_pool() as pool:
            async with pool.connection() as conn:
                cursor = await conn.execute(
                    keyword_sql,
                    (
                        "legal_judgments",
                        query,
                        query,
                        k,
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

        # 3. Reciprocal Rank Fusion
        documents = reciprocal_rank_fusion(
            [
                vector_results,
                keyword_results,
            ],
        )

        return documents[:k]
