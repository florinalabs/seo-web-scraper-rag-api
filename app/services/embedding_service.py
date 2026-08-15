import httpx

from app.core.config import settings


class EmbeddingService:
    """
    Generate embedding vectors using Ollama.

    Example:

    "Meta descriptions help explain a page"
                ↓
        embeddinggemma
                ↓
    [0.12, -0.03, 0.08, ...]
    """

    async def embed(
        self,
        text: str,
    ) -> list[float]:
        """
        Convert one text string into an embedding vector.
        """

        payload = {
            "model": settings.ollama_embedding_model,
            "input": text,
        }

        async with httpx.AsyncClient(
            timeout=60.0
        ) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/embed",
                json=payload,
            )

            response.raise_for_status()

        data = response.json()

        # Ollama returns:
        #
        # {
        #   "model": "embeddinggemma",
        #   "embeddings": [
        #       [0.01, -0.02, ...]
        #   ]
        # }
        #
        # We sent one string, so return the first vector.
        return data["embeddings"][0]