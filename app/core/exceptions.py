class ScraperError(Exception):
    """Base exception for scraper-related errors."""
    pass


class UnsafeURLError(ScraperError):
    """Raised when a URL targets an unsafe/private resource."""
    pass


class ScraperTimeoutError(ScraperError):
    """Raised when a website takes too long to respond."""
    pass


class ScraperConnectionError(ScraperError):
    """Raised when the website cannot be reached."""
    pass


class ScraperHTTPError(ScraperError):
    """Raised when the website returns an HTTP error."""
    pass


class ScraperRedirectError(ScraperError):
    """Raised when redirect handling fails."""
    pass


# =========================================================
# AI Exceptions
# =========================================================

class AIServiceError(Exception):
    """Base exception for AI generation errors."""
    pass


class AIServiceUnavailableError(AIServiceError):
    """
    Raised when Ollama or the configured generation
    model cannot be reached.
    """
    pass


class AIServiceTimeoutError(AIServiceError):
    """Raised when the AI model takes too long to respond."""
    pass


class AIInvalidResponseError(AIServiceError):
    """
    Raised when the AI returns malformed,
    incomplete, or invalid structured output.
    """
    pass


# =========================================================
# RAG Exceptions
# =========================================================

class RAGError(Exception):
    """Base exception for RAG-related errors."""
    pass


class RetrievalError(RAGError):
    """
    Raised when relevant knowledge cannot
    be retrieved for an SEO issue.
    """
    pass


class EmbeddingError(RAGError):
    """Raised when embedding generation fails."""
    pass


class VectorStoreError(RAGError):
    """Raised when a Qdrant operation fails."""
    pass