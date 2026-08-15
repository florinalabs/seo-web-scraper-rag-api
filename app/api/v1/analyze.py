from fastapi import APIRouter

from app.schemas.seo import (
    SEOAnalyzeRequest,
    SEOAnalyzeResponse,
)
from app.services.ai_service import AIService
from app.services.scraper_service import ScraperService
from app.services.seo_service import SEOService


router = APIRouter(
    prefix="/analyze",
    tags=["SEO"],
)


scraper_service = ScraperService()
seo_service = SEOService()
ai_service = AIService()


@router.post(
    "",
    response_model=SEOAnalyzeResponse,
)
async def analyze_page(
    request: SEOAnalyzeRequest,
) -> SEOAnalyzeResponse:
    """
    Full SEO + RAG analysis pipeline.

    Flow:
    1. Scrape the webpage.
    2. Apply deterministic SEO rules.
    3. Use detected issues as the RAG query.
    4. Retrieve relevant SEO knowledge from Qdrant.
    5. Send retrieved knowledge to Qwen.
    6. Return SEO data + AI recommendations.
    """

    # ---------------------------------------------------------
    # Step 1:
    # Download the page and collect raw SEO facts.
    # ---------------------------------------------------------
    scraped_data = await scraper_service.scrape(
        str(request.url)
    )

    # ---------------------------------------------------------
    # Step 2:
    # Analyze the scraped facts using deterministic SEO rules.
    #
    # This produces things like:
    #
    # seo_score
    # issues
    # ---------------------------------------------------------
    analysis = seo_service.analyze(
        scraped_data
    )

    # ---------------------------------------------------------
    # Step 3:
    # Use the detected SEO issues to run the RAG pipeline.
    #
    # AIService will:
    #
    # issues
    #   ↓
    # RetrievalService
    #   ↓
    # EmbeddingGemma
    #   ↓
    # Qdrant
    #   ↓
    # relevant SEO knowledge
    #   ↓
    # Qwen
    #   ↓
    # recommendations
    # ---------------------------------------------------------
    ai_result = await ai_service.generate_recommendations(
        issues=analysis["issues"]
    )

    # ---------------------------------------------------------
    # Step 4:
    # Add the RAG result to our existing SEO analysis.
    # ---------------------------------------------------------
    analysis["ai"] = ai_result

    # ---------------------------------------------------------
    # Step 5:
    # Validate everything through Pydantic and return it.
    # ---------------------------------------------------------
    return SEOAnalyzeResponse(
        **analysis
    )