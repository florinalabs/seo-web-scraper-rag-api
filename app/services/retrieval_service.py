from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService


class RetrievalService:
    """
    Retrieve relevant SEO knowledge from Qdrant.

    RAG retrieval flow:

    user/problem text
          ↓
    create embedding
          ↓
    search Qdrant
          ↓
    return most similar knowledge chunks
    """

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()

    async def retrieve(
        self,
        query: str,
        limit: int = 3,
    ) -> list[dict]:
        """
        Find SEO knowledge that is semantically related
        to the query.
        """

        # ---------------------------------------------------------
        # 1. Convert the search query into an embedding
        # ---------------------------------------------------------
        query_vector = await self.embedding_service.embed(
            query
        )

        # ---------------------------------------------------------
        # 2. Search Qdrant using vector similarity
        # ---------------------------------------------------------
        results = self.vector_store.search(
            vector=query_vector,
            limit=limit,
        )

        # ---------------------------------------------------------
        # 3. Convert Qdrant results into simple dictionaries
        # ---------------------------------------------------------
        retrieved = []

        for result in results:
            payload = result.payload or {}

            retrieved.append(
                {
                    "score": result.score,
                    "text": payload.get("text"),
                    "source": payload.get("source"),
                    "chunk_index": payload.get(
                        "chunk_index"
                    ),
                }
            )

        return retrieved