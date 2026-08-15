import asyncio
import ipaddress
import socket
from urllib.parse import urlparse

from app.core.exceptions import UnsafeURLError


class URLValidatorService:
    """
    Validate URLs before the scraper requests them.

    Main goal:
    Prevent SSRF (Server-Side Request Forgery).

    We only allow public HTTP/HTTPS URLs.

    Examples that should be blocked:
    - http://localhost
    - http://127.0.0.1
    - http://192.168.1.10
    - http://10.0.0.5
    - http://169.254.169.254
    - file:///etc/passwd
    """

    ALLOWED_SCHEMES = {
        "http",
        "https",
    }

    BLOCKED_HOSTNAMES = {
        "localhost",
        "localhost.localdomain",
    }

    async def validate(self, url: str) -> None:
        """
        Validate a URL.

        If the URL is safe:
            returns None

        If the URL is unsafe:
            raises UnsafeURLError
        """

        # ---------------------------------------------------------
        # 1. Parse the URL
        # ---------------------------------------------------------
        parsed = urlparse(url)

        # ---------------------------------------------------------
        # 2. Only allow HTTP and HTTPS
        # ---------------------------------------------------------
        #
        # We do NOT want:
        #
        # file://
        # ftp://
        # ssh://
        # data:
        # etc.
        if parsed.scheme not in self.ALLOWED_SCHEMES:
            raise UnsafeURLError(
                "Only http and https URLs are allowed."
            )

        # ---------------------------------------------------------
        # 3. URL must contain a hostname
        # ---------------------------------------------------------
        hostname = parsed.hostname

        if not hostname:
            raise UnsafeURLError(
                "URL does not contain a valid hostname."
            )

        hostname = hostname.lower()

        # ---------------------------------------------------------
        # 4. Block obvious local hostnames
        # ---------------------------------------------------------
        if hostname in self.BLOCKED_HOSTNAMES:
            raise UnsafeURLError(
                "Localhost URLs are not allowed."
            )

        if hostname.endswith(".localhost"):
            raise UnsafeURLError(
                "Localhost URLs are not allowed."
            )

        # ---------------------------------------------------------
        # 5. Don't allow username/password inside URLs
        #
        # Example:
        #
        # http://user:password@example.com
        # ---------------------------------------------------------
        if parsed.username or parsed.password:
            raise UnsafeURLError(
                "URLs containing credentials are not allowed."
            )

        # ---------------------------------------------------------
        # 6. Check if hostname itself is an IP address
        # ---------------------------------------------------------
        #
        # Example:
        #
        # http://127.0.0.1
        # http://192.168.1.5
        #
        try:
            ip = ipaddress.ip_address(hostname)

        except ValueError:
            # Not an IP address.
            # It's probably a domain like example.com.
            ip = None

        if ip is not None:
            self._validate_ip(ip)
            return

        # ---------------------------------------------------------
        # 7. Resolve domain name to IP addresses
        # ---------------------------------------------------------
        #
        # This is important.
        #
        # A domain could look harmless:
        #
        # evil-example.com
        #
        # but resolve to:
        #
        # 127.0.0.1
        #
        # or:
        #
        # 192.168.1.10
        #
        # So we check the resolved IPs too.
        resolved_ips = await self._resolve_hostname(
            hostname
        )

        if not resolved_ips:
            raise UnsafeURLError(
                "Hostname could not be resolved."
            )

        # ---------------------------------------------------------
        # 8. Every resolved address must be safe
        # ---------------------------------------------------------
        for resolved_ip in resolved_ips:
            self._validate_ip(
                resolved_ip
            )

    async def _resolve_hostname(
        self,
        hostname: str,
    ) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
        """
        Resolve a domain name to its IP addresses.

        Example:

        example.com
              ↓
        93.184.216.34
        """

        try:
            # socket.getaddrinfo() is synchronous.
            #
            # asyncio.to_thread() runs it outside the
            # FastAPI event loop so we don't block other requests.
            results = await asyncio.to_thread(
                socket.getaddrinfo,
                hostname,
                None,
                type=socket.SOCK_STREAM,
            )

        except socket.gaierror as exc:
            raise UnsafeURLError(
                "Hostname could not be resolved."
            ) from exc

        addresses = set()

        for result in results:
            address = result[4][0]

            try:
                addresses.add(
                    ipaddress.ip_address(
                        address
                    )
                )
            except ValueError:
                continue

        return addresses

    def _validate_ip(
        self,
        ip: ipaddress.IPv4Address | ipaddress.IPv6Address,
    ) -> None:
        """
        Allow only globally routable/public IP addresses.

        Blocks:

        127.0.0.1        loopback
        10.0.0.0/8       private
        172.16.0.0/12    private
        192.168.0.0/16   private
        169.254.0.0/16   link-local
        ::1              IPv6 localhost

        It also blocks reserved, multicast, and other
        non-public address ranges.
        """

        if not ip.is_global:
            raise UnsafeURLError(
                f"Access to non-public IP address {ip} is not allowed."
            )