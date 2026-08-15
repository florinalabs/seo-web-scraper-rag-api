from pydantic import BaseModel, HttpUrl


# ---------------------------------------------------------
# Request
# ---------------------------------------------------------
class SEOAnalyzeRequest(BaseModel):
    url: HttpUrl


# ---------------------------------------------------------
# Scraper statistics
# ---------------------------------------------------------
class ImageStats(BaseModel):
    total: int
    missing_alt: int


class LinkStats(BaseModel):
    total: int
    internal: int
    external: int


# ---------------------------------------------------------
# One AI recommendation
# ---------------------------------------------------------
#
# Instead of returning:
#
# "recommendations": [
#     "Add a meta description."
# ]
#
# we now return:
#
# "recommendations": [
#     {
#         "issue": "Page is missing a meta description.",
#         "recommendation": "Add a useful meta description."
#     }
# ]
#
# This lets us connect each recommendation directly
# to the SEO issue it is fixing.
#
class AISEORecommendation(BaseModel):
    issue: str
    recommendation: str


# ---------------------------------------------------------
# Raw structured response expected FROM the LLM
# ---------------------------------------------------------
#
# Qwen must generate:
#
# {
#     "summary": "...",
#     "recommendations": [
#         {
#             "issue": "...",
#             "recommendation": "..."
#         }
#     ]
# }
#
class AISEOResponse(BaseModel):
    summary: str
    recommendations: list[AISEORecommendation]


# ---------------------------------------------------------
# Final RAG result returned by our application
# ---------------------------------------------------------
#
# Qwen generates:
#
# - summary
# - recommendations
#
# Our application adds:
#
# - sources
#
class AIRAGResult(BaseModel):
    summary: str
    recommendations: list[AISEORecommendation]
    sources: list[str]


# ---------------------------------------------------------
# Final SEO API response
# ---------------------------------------------------------
class SEOAnalyzeResponse(BaseModel):
    url: str
    status_code: int

    title: str | None
    meta_description: str | None

    h1: list[str]
    h2: list[str]
    h3: list[str]

    canonical: str | None
    robots: str | None

    word_count: int

    images: ImageStats
    links: LinkStats

    seo_score: int
    issues: list[str]

    # -----------------------------------------------------
    # RAG / AI analysis
    # -----------------------------------------------------
    ai: AIRAGResult | None = None