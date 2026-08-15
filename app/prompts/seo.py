SEO_SYSTEM_PROMPT = (
    "You are an SEO analysis assistant. "
    "Generate structured recommendations grounded only "
    "in the SEO knowledge provided by the application. "
    "Return exactly one recommendation for each detected "
    "issue and preserve the same issue order. "
    "Always return a useful non-empty summary."
)


def build_seo_rag_prompt(
    issues: list[str],
    context: str,
) -> str:
    """
    Build the user prompt used for SEO RAG generation.
    """

    issues_text = "\n".join(
        f"{index}. {issue}"
        for index, issue in enumerate(
            issues,
            start=1,
        )
    )

    return f"""
SEO ISSUES DETECTED

{issues_text}


RETRIEVED SEO KNOWLEDGE

{context}


TASK

Generate exactly one recommendation for every detected
SEO issue.

Rules:

1. Generate exactly {len(issues)} recommendations.

2. Keep the recommendations in exactly the same order
   as the detected SEO issues.

3. Each recommendation must address only its corresponding
   SEO issue.

4. The "recommendation" field must contain a clear,
   practical, and actionable fix.

5. Do not skip any detected issue.

6. Do not combine multiple issues into one recommendation.

7. Do not create recommendations for issues that were not
   detected.

8. Use the retrieved SEO knowledge as the primary basis
   for the recommendations.

9. Do not invent unsupported SEO rules.

10. Provide a short non-empty summary of the overall SEO
    problems and recommendations.

The application preserves the authoritative issue text.

Your responsibility is to generate the recommendation
for each issue in the correct order.
""".strip()