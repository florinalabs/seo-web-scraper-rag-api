import json

import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.core.exceptions import (
    AIInvalidResponseError,
    AIServiceError,
    AIServiceTimeoutError,
    AIServiceUnavailableError,
    RetrievalError,
)
from app.prompts.seo import (
    SEO_SYSTEM_PROMPT,
    build_seo_rag_prompt,
)
from app.schemas.seo import (
    AIRAGResult,
    AISEORecommendation,
    AISEOResponse,
)
from app.services.retrieval_service import (
    RetrievalService,
)


class AIService:
    """
    Generate grounded SEO recommendations using RAG.

    Flow:

    SEO issues
        ↓
    RetrievalService
        ↓
    EmbeddingGemma
        ↓
    Qdrant
        ↓
    issue-specific knowledge
        ↓
    SEO prompt
        ↓
    Qwen
        ↓
    structured response
        ↓
    Pydantic validation
        ↓
    business validation
        ↓
    deterministic issue ownership
    """

    def __init__(self):
        self.retrieval_service = (
            RetrievalService()
        )

    async def generate_recommendations(
        self,
        issues: list[str],
    ) -> AIRAGResult:
        """
        Generate exactly one grounded recommendation
        for every detected SEO issue.
        """

        # ---------------------------------------------------------
        # 1. Nothing to analyze
        # ---------------------------------------------------------
        if not issues:
            return AIRAGResult(
                summary=(
                    "No major SEO issues were detected "
                    "by the current rules."
                ),
                recommendations=[],
                sources=[],
            )

        # ---------------------------------------------------------
        # 2. Retrieve knowledge PER ISSUE
        # ---------------------------------------------------------
        #
        # Each detected issue gets its own semantic search.
        #
        # Example:
        #
        # Missing meta description
        #          ↓
        # EmbeddingGemma
        #          ↓
        # Qdrant
        #          ↓
        # meta-descriptions.md
        #
        retrieved_by_issue: list[dict] = []

        for issue in issues:

            try:
                results = (
                    await self.retrieval_service.retrieve(
                        query=issue,
                        limit=1,
                    )
                )

            except RetrievalError:
                # Already converted into our domain
                # exception somewhere below us.
                raise

            except Exception as exc:
                # Temporary boundary protection.
                #
                # Later RetrievalService itself should
                # convert Qdrant/embedding errors into
                # their own custom exceptions.
                raise RetrievalError(
                    "Failed to retrieve SEO knowledge "
                    f"for issue: {issue}"
                ) from exc

            # -----------------------------------------------------
            # Retrieval returned nothing
            # -----------------------------------------------------
            #
            # We DON'T silently allow Qwen to answer without
            # RAG context.
            #
            # Otherwise the application could claim the answer
            # is grounded when it actually came from model memory.
            #
            if not results:
                raise RetrievalError(
                    "No SEO knowledge was found for "
                    f"issue: {issue}"
                )

            best_match = results[0]

            source = best_match.get(
                "source",
            )

            text = best_match.get(
                "text",
            )

            # -----------------------------------------------------
            # Validate retrieved knowledge
            # -----------------------------------------------------
            if not source or not text:
                raise RetrievalError(
                    "Retrieved SEO knowledge is missing "
                    f"required data for issue: {issue}"
                )

            retrieved_by_issue.append(
                {
                    "issue": issue,
                    "source": source,
                    "text": text,
                    "chunk_index": best_match.get(
                        "chunk_index",
                        0,
                    ),
                    "score": best_match.get(
                        "score",
                    ),
                }
            )

        # ---------------------------------------------------------
        # 3. Build issue-specific RAG context
        # ---------------------------------------------------------
        context_parts: list[str] = []

        for index, item in enumerate(
            retrieved_by_issue,
            start=1,
        ):
            context_parts.append(
                (
                    f"Issue {index}\n"
                    f"Detected issue: {item['issue']}\n"
                    f"Source: {item['source']}\n\n"
                    f"{item['text']}"
                )
            )

        context = "\n\n".join(
            context_parts
        )

        # ---------------------------------------------------------
        # 4. Build unique source list
        # ---------------------------------------------------------
        sources = sorted(
            {
                item["source"]
                for item in retrieved_by_issue
            }
        )

        # ---------------------------------------------------------
        # 5. Build prompt
        # ---------------------------------------------------------
        #
        # Prompt construction now belongs to:
        #
        # app/prompts/seo.py
        #
        # AIService only orchestrates the workflow.
        #
        user_prompt = build_seo_rag_prompt(
            issues=issues,
            context=context,
        )

        # ---------------------------------------------------------
        # 6. Build Ollama payload
        # ---------------------------------------------------------
        payload = {
            "model": settings.ollama_model,

            "messages": [
                {
                    "role": "system",
                    "content": (
                        SEO_SYSTEM_PROMPT
                    ),
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],

            # Return one complete response.
            "stream": False,

            # Qwen reasoning output is not required.
            "think": False,

            # Force structured output using the
            # Pydantic-generated JSON Schema.
            "format": (
                AISEOResponse.model_json_schema()
            ),

            "options": {
                "temperature": 0,
            },
        }

        # ---------------------------------------------------------
        # 7. Call Qwen through Ollama
        # ---------------------------------------------------------
        try:
            async with httpx.AsyncClient(
                timeout=120.0
            ) as client:

                response = await client.post(
                    (
                        f"{settings.ollama_base_url}"
                        "/api/chat"
                    ),
                    json=payload,
                )

                response.raise_for_status()

        # ---------------------------------------------------------
        # Ollama timed out
        # ---------------------------------------------------------
        except httpx.TimeoutException as exc:
            raise AIServiceTimeoutError(
                "The AI model took too long "
                "to respond."
            ) from exc

        # ---------------------------------------------------------
        # Cannot connect to Ollama
        # ---------------------------------------------------------
        except httpx.ConnectError as exc:
            raise AIServiceUnavailableError(
                "Unable to connect to the "
                "AI service."
            ) from exc

        # ---------------------------------------------------------
        # Ollama returned HTTP 4xx / 5xx
        # ---------------------------------------------------------
        except httpx.HTTPStatusError as exc:
            status_code = (
                exc.response.status_code
            )

            # Ollama/server failure.
            if status_code >= 500:
                raise AIServiceUnavailableError(
                    "The AI service returned "
                    f"HTTP status {status_code}."
                ) from exc

            # A 4xx usually means our request/model
            # configuration is invalid.
            raise AIServiceError(
                "The AI service rejected the request "
                f"with HTTP status {status_code}."
            ) from exc

        # ---------------------------------------------------------
        # Other HTTP/network errors
        # ---------------------------------------------------------
        except httpx.RequestError as exc:
            raise AIServiceUnavailableError(
                "An error occurred while communicating "
                "with the AI service."
            ) from exc

        # ---------------------------------------------------------
        # 8. Parse Ollama's outer JSON response
        # ---------------------------------------------------------
        try:
            data = response.json()

        except json.JSONDecodeError as exc:
            raise AIInvalidResponseError(
                "The AI service returned invalid JSON."
            ) from exc

        # ---------------------------------------------------------
        # 9. Extract generated content safely
        # ---------------------------------------------------------
        #
        # Expected Ollama response:
        #
        # {
        #   "message": {
        #       "role": "assistant",
        #       "content": "{...}"
        #   }
        # }
        #
        message = data.get(
            "message"
        )

        if not isinstance(
            message,
            dict,
        ):
            raise AIInvalidResponseError(
                "The AI response does not contain "
                "a valid message object."
            )

        content = message.get(
            "content"
        )

        if not isinstance(
            content,
            str,
        ):
            raise AIInvalidResponseError(
                "The AI response does not contain "
                "valid generated content."
            )

        if not content.strip():
            raise AIInvalidResponseError(
                "The AI returned empty generated content."
            )

        # ---------------------------------------------------------
        # 10. Structural validation
        # ---------------------------------------------------------
        #
        # Raw LLM output is untrusted.
        #
        # Qwen JSON
        #     ↓
        # Pydantic
        #     ↓
        # validated AISEOResponse
        #
        try:
            ai_response = (
                AISEOResponse.model_validate_json(
                    content
                )
            )

        except ValidationError as exc:
            raise AIInvalidResponseError(
                "The AI returned data that does not "
                "match the required SEO response schema."
            ) from exc

        # ---------------------------------------------------------
        # 11. Guarantee useful summary
        # ---------------------------------------------------------
        summary = (
            ai_response.summary.strip()
        )

        if not summary:

            issue_count = len(
                issues
            )

            issue_word = (
                "issue"
                if issue_count == 1
                else "issues"
            )

            # Deterministic fallback.
            summary = (
                f"Detected {issue_count} SEO "
                f"{issue_word} that should "
                "be reviewed."
            )

        # ---------------------------------------------------------
        # 12. Business-rule validation
        # ---------------------------------------------------------
        #
        # Pydantic validates STRUCTURE.
        #
        # Our application validates BUSINESS RULES.
        #
        # Example:
        #
        # 5 issues
        #     ↓
        # MUST have 5 recommendations
        #
        if len(
            ai_response.recommendations
        ) != len(issues):

            raise AIInvalidResponseError(
                "The AI did not generate exactly "
                "one recommendation for every "
                "detected SEO issue."
            )

        # ---------------------------------------------------------
        # 13. Build recommendations using AUTHORITATIVE issues
        # ---------------------------------------------------------
        #
        # Python owns:
        #
        #     issue
        #
        # Qwen owns:
        #
        #     recommendation
        #
        recommendations: list[
            AISEORecommendation
        ] = []

        for original_issue, generated in zip(
            issues,
            ai_response.recommendations,
            strict=True,
        ):

            recommendation_text = (
                generated.recommendation.strip()
            )

            # -----------------------------------------------------
            # Reject empty recommendation
            # -----------------------------------------------------
            if not recommendation_text:
                raise AIInvalidResponseError(
                    "The AI generated an empty "
                    "recommendation for SEO issue: "
                    f"{original_issue}"
                )

            recommendations.append(
                AISEORecommendation(
                    # Deterministic application value.
                    issue=original_issue,

                    # AI-generated value.
                    recommendation=(
                        recommendation_text
                    ),
                )
            )

        # ---------------------------------------------------------
        # 14. Return final grounded result
        # ---------------------------------------------------------
        return AIRAGResult(
            summary=summary,
            recommendations=recommendations,
            sources=sources,
        )