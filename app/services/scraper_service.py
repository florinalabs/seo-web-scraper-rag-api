from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.exceptions import (
    ScraperConnectionError,
    ScraperHTTPError,
    ScraperRedirectError,
    ScraperTimeoutError,
)
from app.services.url_validator_service import URLValidatorService


class ScraperService:
    def __init__(self):
        """
        Create the services used by the scraper.
        """

        # Every URL must pass our SSRF/security validation
        # before HTTPX is allowed to request it.
        self.url_validator = URLValidatorService()

    async def scrape(self, url: str) -> dict:
        """
        Download a webpage and extract raw SEO information.

        Responsibilities:
        - Validate URLs
        - Prevent SSRF
        - Safely follow redirects
        - Handle network errors
        - Download HTML
        - Parse SEO information

        This service only collects facts.

        SEO scoring belongs to SEOService.
        """

        headers = {
            "User-Agent": (
                "Mozilla/5.0 "
                "(compatible; SEO-Web-Scraper/1.0)"
            )
        }

        # ---------------------------------------------------------
        # 1. Validate the original URL
        # ---------------------------------------------------------

        # UnsafeURLError is intentionally NOT caught here.
        #
        # We want it to travel to our FastAPI exception handler,
        # which turns it into HTTP 400.
        await self.url_validator.validate(url)

        current_url = url

        # Maximum number of redirects we allow.
        max_redirects = 5

        # ---------------------------------------------------------
        # 2. Download the webpage
        # ---------------------------------------------------------
        try:
            async with httpx.AsyncClient(
                timeout=20.0,

                # IMPORTANT:
                # We follow redirects manually because every
                # redirect destination must also pass the
                # URL security validator.
                follow_redirects=False,

                headers=headers,
            ) as client:

                redirect_count = 0

                while True:
                    # -------------------------------------------------
                    # Request the currently validated URL
                    # -------------------------------------------------
                    response = await client.get(
                        current_url
                    )

                    # -------------------------------------------------
                    # 3. Handle redirects manually
                    # -------------------------------------------------
                    if response.is_redirect:

                        location = response.headers.get(
                            "location"
                        )

                        # A redirect response should tell us where
                        # it wants us to go.
                        if not location:
                            raise ScraperRedirectError(
                                "Website returned a redirect without "
                                "a Location header."
                            )

                        redirect_count += 1

                        # Stop infinite redirect chains.
                        if redirect_count > max_redirects:
                            raise ScraperRedirectError(
                                "Website exceeded the maximum "
                                "number of allowed redirects."
                            )

                        # Redirects may be relative:
                        #
                        # /new-page
                        #
                        # Convert it into:
                        #
                        # https://example.com/new-page
                        next_url = urljoin(
                            current_url,
                            location,
                        )

                        # ---------------------------------------------
                        # SECURITY:
                        # Validate the redirect BEFORE requesting it.
                        # ---------------------------------------------
                        #
                        # Example attack:
                        #
                        # https://safe-site.com
                        #        ↓ redirect
                        # http://127.0.0.1:8000
                        #
                        # The validator blocks the second URL.
                        await self.url_validator.validate(
                            next_url
                        )

                        current_url = next_url

                        continue

                    # -------------------------------------------------
                    # 4. Check final HTTP response
                    # -------------------------------------------------

                    # Raises HTTPStatusError for:
                    #
                    # 404
                    # 403
                    # 500
                    # 503
                    # etc.
                    response.raise_for_status()

                    # We successfully reached the final page.
                    break

        # ---------------------------------------------------------
        # 5A. Website timeout
        # ---------------------------------------------------------
        except httpx.TimeoutException as exc:
            raise ScraperTimeoutError(
                "The website took too long to respond."
            ) from exc

        # ---------------------------------------------------------
        # 5B. Unable to connect
        # ---------------------------------------------------------
        #
        # Examples:
        # - domain is offline
        # - connection refused
        # - server unavailable
        except httpx.ConnectError as exc:
            raise ScraperConnectionError(
                "Unable to connect to the requested website."
            ) from exc

        # ---------------------------------------------------------
        # 5C. Other HTTP/network communication problems
        # ---------------------------------------------------------
        except httpx.RequestError as exc:
            raise ScraperConnectionError(
                "An error occurred while communicating "
                "with the requested website."
            ) from exc

        # ---------------------------------------------------------
        # 5D. Website returned 4xx / 5xx
        # ---------------------------------------------------------
        except httpx.HTTPStatusError as exc:

            status_code = exc.response.status_code

            raise ScraperHTTPError(
                f"The website returned HTTP status {status_code}."
            ) from exc

        # ---------------------------------------------------------
        # IMPORTANT:
        #
        # We do NOT catch:
        #
        # UnsafeURLError
        # ScraperRedirectError
        #
        # They are already our own application exceptions and
        # should travel up to FastAPI.
        # ---------------------------------------------------------

        # Final URL after all safe redirects.
        final_url = str(response.url)

        # ---------------------------------------------------------
        # 6. Parse HTML
        # ---------------------------------------------------------
        soup = BeautifulSoup(
            response.text,
            "lxml",
        )

        # ---------------------------------------------------------
        # 7. Page title
        # ---------------------------------------------------------
        title = None

        if soup.title:
            title = soup.title.get_text(
                strip=True
            ) or None

        # ---------------------------------------------------------
        # 8. Meta description
        # ---------------------------------------------------------
        meta_description = None

        meta_tag = soup.find(
            "meta",
            attrs={"name": "description"},
        )

        if meta_tag:
            content = meta_tag.get("content")

            if content:
                meta_description = content.strip()

        # ---------------------------------------------------------
        # 9. Headings
        # ---------------------------------------------------------
        h1 = [
            heading.get_text(
                " ",
                strip=True,
            )
            for heading in soup.find_all("h1")
        ]

        h2 = [
            heading.get_text(
                " ",
                strip=True,
            )
            for heading in soup.find_all("h2")
        ]

        h3 = [
            heading.get_text(
                " ",
                strip=True,
            )
            for heading in soup.find_all("h3")
        ]

        # ---------------------------------------------------------
        # 10. Canonical URL
        # ---------------------------------------------------------
        canonical = None

        canonical_tag = soup.find(
            "link",
            attrs={"rel": "canonical"},
        )

        if canonical_tag:
            href = canonical_tag.get("href")

            if href:
                canonical = urljoin(
                    final_url,
                    href,
                )

        # ---------------------------------------------------------
        # 11. Robots meta tag
        # ---------------------------------------------------------
        robots = None

        robots_tag = soup.find(
            "meta",
            attrs={"name": "robots"},
        )

        if robots_tag:
            content = robots_tag.get("content")

            if content:
                robots = content.strip()

        # ---------------------------------------------------------
        # 12. Images
        # ---------------------------------------------------------
        images = soup.find_all("img")

        missing_alt = 0

        for image in images:
            alt = image.get("alt")

            if alt is None or not alt.strip():
                missing_alt += 1

        image_stats = {
            "total": len(images),
            "missing_alt": missing_alt,
        }

        # ---------------------------------------------------------
        # 13. Links
        # ---------------------------------------------------------
        page_domain = (
            urlparse(final_url).hostname or ""
        ).lower()

        internal_links = set()
        external_links = set()

        for anchor in soup.find_all(
            "a",
            href=True,
        ):
            href = anchor.get("href")

            if not href:
                continue

            href = href.strip()

            # Ignore non-HTTP navigation.
            if href.startswith(
                (
                    "#",
                    "mailto:",
                    "tel:",
                    "javascript:",
                )
            ):
                continue

            # Convert relative URLs into absolute URLs.
            absolute_url = urljoin(
                final_url,
                href,
            )

            parsed_url = urlparse(
                absolute_url
            )

            # Only count HTTP / HTTPS links.
            if parsed_url.scheme not in (
                "http",
                "https",
            ):
                continue

            link_domain = (
                parsed_url.hostname or ""
            ).lower()

            if link_domain == page_domain:
                internal_links.add(
                    absolute_url
                )
            else:
                external_links.add(
                    absolute_url
                )

        link_stats = {
            "total": (
                len(internal_links)
                + len(external_links)
            ),
            "internal": len(
                internal_links
            ),
            "external": len(
                external_links
            ),
        }

        # ---------------------------------------------------------
        # 14. Visible word count
        # ---------------------------------------------------------

        # Remove HTML that isn't visible page content.
        for element in soup(
            [
                "script",
                "style",
                "noscript",
            ]
        ):
            element.decompose()

        page_text = soup.get_text(
            " ",
            strip=True,
        )

        words = page_text.split()

        word_count = len(words)

        # ---------------------------------------------------------
        # 15. Return RAW SEO facts
        # ---------------------------------------------------------
        return {
            "url": final_url,
            "status_code": response.status_code,

            "title": title,
            "meta_description": meta_description,

            "h1": h1,
            "h2": h2,
            "h3": h3,

            "canonical": canonical,
            "robots": robots,

            "word_count": word_count,

            "images": image_stats,
            "links": link_stats,
        }