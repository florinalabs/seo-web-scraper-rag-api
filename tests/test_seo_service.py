from app.services.seo_service import SEOService


# ---------------------------------------------------------
# Create the service once for these unit tests.
# ---------------------------------------------------------
seo_service = SEOService()


def make_good_page() -> dict:
    """
    Return SEO data representing a reasonably healthy page.

    This fixture should NOT trigger any SEO penalties.

    Each test can copy this data and change only the
    specific field it wants to test.
    """

    return {
        "url": "https://example.com/good-page",
        "status_code": 200,

        # Within our acceptable title length.
        "title": (
            "A Useful Example Page About Web Development"
        ),

        # Keep this safely inside our current
        # acceptable 100-170 character range.
        #
        # Important:
        # The previous fixture was longer than 170
        # characters and caused an unexpected -5 penalty.
        "meta_description": (
            "This page provides practical information about modern "
            "web development, APIs, architecture, testing, performance, "
            "and software engineering."
        ),

        # Exactly one H1.
        "h1": [
            "Web Development Guide"
        ],

        "h2": [
            "Introduction",
            "Architecture",
        ],

        "h3": [],

        # Canonical is present.
        "canonical": (
            "https://example.com/good-page"
        ),

        "robots": "index, follow",

        # Above our current 300-word threshold.
        "word_count": 500,

        # Images exist, but none are missing alt text.
        "images": {
            "total": 2,
            "missing_alt": 0,
        },

        # Contains internal links.
        "links": {
            "total": 10,
            "internal": 7,
            "external": 3,
        },
    }


# =========================================================
# HEALTHY PAGE
# =========================================================


def test_good_page_has_full_score():
    """
    A page that satisfies all of our current rules
    should receive a score of 100.
    """

    data = make_good_page()

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 100
    assert result["issues"] == []


# =========================================================
# TITLE
# =========================================================


def test_short_title_reduces_score():
    """
    A title shorter than our preferred range
    should reduce the score by 5.
    """

    data = make_good_page()

    data["title"] = "Short title"

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 95

    assert (
        "Title may be too short."
        in result["issues"]
    )


def test_missing_title_reduces_score():
    """
    Missing title should receive the larger
    missing-title penalty.
    """

    data = make_good_page()

    data["title"] = None

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 80


# =========================================================
# META DESCRIPTION
# =========================================================


def test_missing_meta_description():
    """
    Missing meta description currently costs 15 points.
    """

    data = make_good_page()

    data["meta_description"] = None

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 85

    assert (
        "Page is missing a meta description."
        in result["issues"]
    )


def test_short_meta_description():
    """
    A present but unusually short meta description
    should lose 5 points.
    """

    data = make_good_page()

    data["meta_description"] = (
        "Very short description."
    )

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 95


# =========================================================
# HEADINGS
# =========================================================


def test_missing_h1_reduces_score():
    """
    A page without an H1 currently loses 15 points.
    """

    data = make_good_page()

    data["h1"] = []

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 85


def test_multiple_h1_reduces_score():
    """
    Multiple H1 elements currently lose 5 points.
    """

    data = make_good_page()

    data["h1"] = [
        "First H1",
        "Second H1",
    ]

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 95


# =========================================================
# CANONICAL
# =========================================================


def test_missing_canonical():
    """
    Missing canonical URL currently loses 10 points.
    """

    data = make_good_page()

    data["canonical"] = None

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 90

    assert (
        "Page does not define a canonical URL."
        in result["issues"]
    )


# =========================================================
# IMAGE ALT TEXT
# =========================================================


def test_missing_image_alt_text_reduces_score():
    """
    Each missing alt currently costs 2 points.

    Three missing alt attributes:

        3 × 2 = 6 points
    """

    data = make_good_page()

    data["images"] = {
        "total": 5,
        "missing_alt": 3,
    }

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 94


def test_image_alt_penalty_is_capped():
    """
    Missing-alt penalties should not exceed
    the configured maximum of 10 points.
    """

    data = make_good_page()

    data["images"] = {
        "total": 20,
        "missing_alt": 20,
    }

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 90


# =========================================================
# CONTENT
# =========================================================


def test_low_word_count():
    """
    Pages below the current 300-word threshold
    lose 5 points.
    """

    data = make_good_page()

    data["word_count"] = 100

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 95

    assert (
        "Page has relatively little textual content."
        in result["issues"]
    )


# =========================================================
# INTERNAL LINKS
# =========================================================


def test_no_internal_links():
    """
    A page with no internal links loses 5 points.
    """

    data = make_good_page()

    data["links"] = {
        "total": 5,
        "internal": 0,
        "external": 5,
    }

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 95

    assert (
        "Page does not contain internal links."
        in result["issues"]
    )


# =========================================================
# MULTIPLE PROBLEMS
# =========================================================


def test_multiple_issues_accumulate_penalties():
    """
    Test that penalties work together.

    Missing meta:      -15
    Missing canonical: -10
    Low content:       -5
    No internal links: -5

    Expected:

        100 - 15 - 10 - 5 - 5 = 65
    """

    data = make_good_page()

    data["meta_description"] = None
    data["canonical"] = None
    data["word_count"] = 50

    data["links"] = {
        "total": 2,
        "internal": 0,
        "external": 2,
    }

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] == 65

    assert len(
        result["issues"]
    ) == 4


# =========================================================
# SCORE SAFETY
# =========================================================


def test_score_never_goes_below_zero():
    """
    Even a very poor page should never return
    a negative SEO score.
    """

    data = make_good_page()

    data["title"] = None
    data["meta_description"] = None
    data["h1"] = []
    data["canonical"] = None
    data["word_count"] = 0

    data["images"] = {
        "total": 100,
        "missing_alt": 100,
    }

    data["links"] = {
        "total": 0,
        "internal": 0,
        "external": 0,
    }

    result = seo_service.analyze(
        data
    )

    assert result["seo_score"] >= 0