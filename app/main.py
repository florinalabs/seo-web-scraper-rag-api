from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.analyze import router as analyze_router

from app.core.exceptions import (
    # Scraper exceptions
    ScraperConnectionError,
    ScraperHTTPError,
    ScraperRedirectError,
    ScraperTimeoutError,
    UnsafeURLError,

    # AI exceptions
    AIInvalidResponseError,
    AIServiceError,
    AIServiceTimeoutError,
    AIServiceUnavailableError,

    # RAG exceptions
    EmbeddingError,
    RAGError,
    RetrievalError,
    VectorStoreError,
)


app = FastAPI(
    title="SEO Web Scraper API",
    version="1.0.0",
)


# =========================================================
# SCRAPER EXCEPTION HANDLERS
# =========================================================


# ---------------------------------------------------------
# Unsafe URL / SSRF protection
# ---------------------------------------------------------
@app.exception_handler(UnsafeURLError)
async def unsafe_url_handler(
    request: Request,
    exc: UnsafeURLError,
):
    return JSONResponse(
        status_code=400,
        content={
            "error": "unsafe_url",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Website timeout
# ---------------------------------------------------------
@app.exception_handler(ScraperTimeoutError)
async def scraper_timeout_handler(
    request: Request,
    exc: ScraperTimeoutError,
):
    return JSONResponse(
        status_code=504,
        content={
            "error": "website_timeout",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Cannot connect to website
# ---------------------------------------------------------
@app.exception_handler(ScraperConnectionError)
async def scraper_connection_handler(
    request: Request,
    exc: ScraperConnectionError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "website_connection_error",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Website returned HTTP 4xx / 5xx
# ---------------------------------------------------------
@app.exception_handler(ScraperHTTPError)
async def scraper_http_handler(
    request: Request,
    exc: ScraperHTTPError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "website_http_error",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Too many / invalid redirects
# ---------------------------------------------------------
@app.exception_handler(ScraperRedirectError)
async def scraper_redirect_handler(
    request: Request,
    exc: ScraperRedirectError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "website_redirect_error",
            "detail": str(exc),
        },
    )


# =========================================================
# AI EXCEPTION HANDLERS
# =========================================================


# ---------------------------------------------------------
# Ollama / AI model unavailable
# ---------------------------------------------------------
@app.exception_handler(AIServiceUnavailableError)
async def ai_unavailable_handler(
    request: Request,
    exc: AIServiceUnavailableError,
):
    return JSONResponse(
        status_code=503,
        content={
            "error": "ai_service_unavailable",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# AI model timeout
# ---------------------------------------------------------
@app.exception_handler(AIServiceTimeoutError)
async def ai_timeout_handler(
    request: Request,
    exc: AIServiceTimeoutError,
):
    return JSONResponse(
        status_code=504,
        content={
            "error": "ai_service_timeout",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# AI returned invalid / malformed structured output
# ---------------------------------------------------------
@app.exception_handler(AIInvalidResponseError)
async def ai_invalid_response_handler(
    request: Request,
    exc: AIInvalidResponseError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "ai_invalid_response",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Generic AI service failure
# ---------------------------------------------------------
#
# This catches AIServiceError cases that are not one
# of the more specific exceptions above.
#
@app.exception_handler(AIServiceError)
async def ai_service_error_handler(
    request: Request,
    exc: AIServiceError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "ai_service_error",
            "detail": str(exc),
        },
    )


# =========================================================
# RAG EXCEPTION HANDLERS
# =========================================================


# ---------------------------------------------------------
# Semantic retrieval failure
# ---------------------------------------------------------
#
# Examples:
#
# - no suitable SEO knowledge found
# - retrieval pipeline failed
#
@app.exception_handler(RetrievalError)
async def retrieval_error_handler(
    request: Request,
    exc: RetrievalError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "rag_retrieval_error",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Embedding model failure
# ---------------------------------------------------------
#
# Example:
#
# EmbeddingGemma unavailable
#
@app.exception_handler(EmbeddingError)
async def embedding_error_handler(
    request: Request,
    exc: EmbeddingError,
):
    return JSONResponse(
        status_code=503,
        content={
            "error": "embedding_service_error",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Qdrant / vector database failure
# ---------------------------------------------------------
@app.exception_handler(VectorStoreError)
async def vector_store_error_handler(
    request: Request,
    exc: VectorStoreError,
):
    return JSONResponse(
        status_code=503,
        content={
            "error": "vector_store_error",
            "detail": str(exc),
        },
    )


# ---------------------------------------------------------
# Generic RAG failure
# ---------------------------------------------------------
#
# Fallback for future RAG exceptions that inherit
# from RAGError.
#
@app.exception_handler(RAGError)
async def rag_error_handler(
    request: Request,
    exc: RAGError,
):
    return JSONResponse(
        status_code=502,
        content={
            "error": "rag_error",
            "detail": str(exc),
        },
    )


# =========================================================
# BASIC ENDPOINTS
# =========================================================


@app.get("/")
async def root():
    return {
        "message": "SEO Web Scraper API is running"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }


# =========================================================
# API ROUTERS
# =========================================================

app.include_router(
    analyze_router,
    prefix="/api/v1",
)