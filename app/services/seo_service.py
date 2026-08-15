class SEOService:
    def analyze(self, data: dict) -> dict:
        """
        Analyze scraped webpage data and generate
        deterministic SEO issues and a score.

        This is a heuristic training score.
        It is NOT meant to represent a Google ranking score.
        """

        score = 100
        issues: list[str] = []

        # ---------------------------------------------------------
        # TITLE
        # ---------------------------------------------------------

        title = data.get("title")

        if not title:
            score -= 20

            issues.append(
                "Page is missing a title tag."
            )

        else:
            title_length = len(title)

            if title_length < 30:
                score -= 5

                issues.append(
                    "Title may be too short."
                )

            elif title_length > 60:
                score -= 5

                issues.append(
                    "Title may be too long."
                )

        # ---------------------------------------------------------
        # META DESCRIPTION
        # ---------------------------------------------------------

        meta_description = data.get(
            "meta_description"
        )

        if not meta_description:
            score -= 15

            issues.append(
                "Page is missing a meta description."
            )

        else:
            description_length = len(
                meta_description
            )

            if description_length < 100:
                score -= 5

                issues.append(
                    "Meta description may be too short."
                )

            elif description_length > 170:
                score -= 5

                issues.append(
                    "Meta description may be too long."
                )

        # ---------------------------------------------------------
        # H1
        # ---------------------------------------------------------

        h1 = data.get(
            "h1",
            [],
        )

        if len(h1) == 0:
            score -= 15

            issues.append(
                "Page does not contain an H1 heading."
            )

        elif len(h1) > 1:
            score -= 5

            issues.append(
                "Page contains multiple H1 headings."
            )

        # ---------------------------------------------------------
        # CANONICAL
        # ---------------------------------------------------------

        if not data.get("canonical"):
            score -= 10

            issues.append(
                "Page does not define a canonical URL."
            )

        # ---------------------------------------------------------
        # IMAGES
        # ---------------------------------------------------------

        images = data.get(
            "images",
            {},
        )

        missing_alt = images.get(
            "missing_alt",
            0,
        )

        if missing_alt > 0:
            score -= min(
                missing_alt * 2,
                10,
            )

            issues.append(
                f"{missing_alt} image(s) are missing alt text."
            )

        # ---------------------------------------------------------
        # CONTENT
        # ---------------------------------------------------------

        word_count = data.get(
            "word_count",
            0,
        )

        if word_count < 300:
            score -= 5

            issues.append(
                "Page has relatively little textual content."
            )

        # ---------------------------------------------------------
        # INTERNAL LINKS
        # ---------------------------------------------------------

        links = data.get(
            "links",
            {},
        )

        if links.get(
            "internal",
            0,
        ) == 0:
            score -= 5

            issues.append(
                "Page does not contain internal links."
            )

        # ---------------------------------------------------------
        # ROBOTS
        # ---------------------------------------------------------

        robots = data.get("robots")

        if (
            robots
            and "noindex" in robots.lower()
        ):
            issues.append(
                "Page contains a noindex directive."
            )

        # Never return negative scores.
        score = max(
            score,
            0,
        )

        return {
            **data,
            "seo_score": score,
            "issues": issues,
        }