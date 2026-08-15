from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)

from app.core.config import settings


class VectorStoreService:
    """
    Handles storing and searching embeddings in Qdrant.
    """

    def __init__(self):
        # Qdrant is running as another service in Podman.
        #
        # Example:
        # http://qdrant:6333
        self.client = QdrantClient(
            url=settings.qdrant_url
        )

        self.collection_name = (
            settings.qdrant_collection
        )

    def ensure_collection(
        self,
        vector_size: int,
    ) -> None:
        """
        Create the Qdrant collection if it does not exist.

        vector_size must match the size of the embeddings
        produced by our embedding model.
        """

        exists = self.client.collection_exists(
            collection_name=self.collection_name
        )

        if exists:
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=vector_size,

                # Cosine similarity is commonly used
                # for semantic embedding search.
                distance=Distance.COSINE,
            ),
        )

    def upsert(
        self,
        point_id: str,
        vector: list[float],
        payload: dict,
    ) -> None:
        """
        Insert or update one vector in Qdrant.

        payload contains the original information
        associated with the vector.

        Example payload:

        {
            "text": "...",
            "source": "technical-seo.md",
            "topic": "meta_description"
        }
        """

        # Make sure our collection exists before storing.
        self.ensure_collection(
            vector_size=len(vector)
        )

        self.client.upsert(
            collection_name=self.collection_name,
            points=[
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            ],
        )

    def search(
        self,
        vector: list[float],
        limit: int = 5,
    ):
        """
        Find the most semantically similar vectors.

        Query embedding
             ↓
        Qdrant
             ↓
        closest knowledge chunks
        """

        result = self.client.query_points(
            collection_name=self.collection_name,
            query=vector,
            limit=limit,
            with_payload=True,
        )

        return result.points