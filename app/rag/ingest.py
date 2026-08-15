import asyncio
import uuid
from pathlib import Path

from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService


KNOWLEDGE_DIR = Path("knowledge/seo")


def chunk_text(
    text: str,
    chunk_size: int = 700,
) -> list[str]:
    """
    Split a document into smaller chunks.
    """

    chunks = []

    for start in range(
        0,
        len(text),
        chunk_size,
    ):
        chunk = text[
            start:start + chunk_size
        ].strip()

        if chunk:
            chunks.append(chunk)

    return chunks


def build_point_id(
    source: str,
    chunk_index: int,
) -> str:
    """
    Create a deterministic UUID.

    Same source + same chunk index
    always produces the same Qdrant point ID.

    This makes ingestion idempotent.
    """

    key = f"{source}:{chunk_index}"

    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            key,
        )
    )


async def ingest():
    """
    Read SEO knowledge files, embed them,
    and store them in Qdrant.
    """

    embedding_service = EmbeddingService()
    vector_store = VectorStoreService()

    files = sorted(
        KNOWLEDGE_DIR.glob("*.md")
    )

    print(
        f"Found {len(files)} knowledge files."
    )

    for file_path in files:

        print(
            f"Ingesting: {file_path.name}"
        )

        text = file_path.read_text(
            encoding="utf-8"
        )

        chunks = chunk_text(text)

        for index, chunk in enumerate(chunks):

            # ---------------------------------------------
            # 1. Generate embedding
            # ---------------------------------------------
            vector = await embedding_service.embed(
                chunk
            )

            # ---------------------------------------------
            # 2. Generate deterministic ID
            # ---------------------------------------------
            point_id = build_point_id(
                source=file_path.name,
                chunk_index=index,
            )

            # ---------------------------------------------
            # 3. Upsert into Qdrant
            # ---------------------------------------------
            vector_store.upsert(
                point_id=point_id,
                vector=vector,
                payload={
                    "text": chunk,
                    "source": file_path.name,
                    "chunk_index": index,
                },
            )

            print(
                f"  stored chunk {index + 1}/{len(chunks)}"
            )

    print("Ingestion complete.")


if __name__ == "__main__":
    asyncio.run(
        ingest()
    )