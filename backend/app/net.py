"""SSRF-hardened pinned HTTP transport, robots.txt evaluation, rate limiting and anti-bot checks."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import ipaddress
import time
from typing import Iterable
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpcore
from httpcore._backends.anyio import AnyIOBackend
import httpx

from sqlalchemy.orm import Session

from .safety import domain, is_host_blocked, is_public_ip, resolve_public, website

USER_AGENT = "JobFinderGlobalBot/0.2 (+https://localhost/about; operator-reviewed)"
MAX_HTML_BYTES = 5 * 1024 * 1024
MAX_ROBOTS_BYTES = 512 * 1024
MAX_REDIRECTS = 5
ALLOWED_CONTENT_TYPES = (
    "text/html",
    "application/xhtml+xml",
    "application/json",
    "application/ld+json",
    "application/xml",
    "text/xml",
    "application/rss+xml",
    "application/atom+xml",
    "text/plain",
    "text/csv",
)


class SSRFBlockedError(PermissionError):
    """Raised when a URL, DNS resolution, IP, port, redirect, or block rule fails safety checks."""


class DNSLookupUnavailable(SSRFBlockedError):
    """No resolution was possible. Never dial on failure, retry with fresh DNS later."""


class AccessRestrictedError(PermissionError):
    """Raised when robots.txt, login, paywall, CAPTCHA, or anti-bot protection restricts access."""


class BudgetExceededError(AccessRestrictedError):
    """Raised when a controlled batch exceeds its configured HTTP request or runtime budget."""


class ResponseLimitError(ValueError):
    """Raised when a response exceeds byte, timeout, or MIME limits."""


@dataclass(frozen=True)
class SafeResponse:
    url: str
    final_url: str
    status_code: int
    content_type: str
    headers: dict[str, str]
    body: bytes

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


class PinnedNetworkBackend(httpcore.AsyncNetworkBackend):
    """Connect TCP exclusively to pre-validated public IPs while keeping original host for TLS SNI."""

    def __init__(self, pinned_ips: dict[str, list[str]]) -> None:
        self._pinned = pinned_ips
        self._inner = AnyIOBackend()

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[tuple[int, int, int]] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        if port != 443:
            raise httpcore.ConnectError(f"Blocked non-443 port {port}")
        clean_host = host.lower().rstrip(".")
        # Never connect directly to an IP literal or unpinned host.
        try:
            ipaddress.ip_address(clean_host)
            raise httpcore.ConnectError("IP literal connections are blocked")
        except ValueError:
            pass

        candidates = self._pinned.get(clean_host)
        if not candidates:
            raise httpcore.ConnectError(f"No pinned public IP for {clean_host}")

        last_exc: Exception | None = None
        for ip_str in candidates:
            if not is_public_ip(ip_str):
                raise httpcore.ConnectError(f"Blocked non-public IP {ip_str}")
            try:
                return await self._inner.connect_tcp(
                    ip_str,
                    port,
                    timeout=timeout,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except Exception as exc:
                last_exc = exc
        raise httpcore.ConnectError(f"Failed connecting to pinned IP for {clean_host}: {last_exc}")

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Iterable[tuple[int, int, int]] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise httpcore.ConnectError("Unix socket egress is blocked")

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


class PinnedAsyncTransport(httpx.AsyncHTTPTransport):
    """HTTPX AsyncTransport wired to PinnedNetworkBackend with proxy disabled."""

    def __init__(self, pinned_ips: dict[str, list[str]], **kwargs) -> None:
        super().__init__(trust_env=False, proxy=None, http2=False, retries=0, **kwargs)
        ssl_context = httpx.create_ssl_context(verify=True, trust_env=False)
        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=ssl_context,
            max_connections=8,
            max_keepalive_connections=4,
            keepalive_expiry=15.0,
            http1=True,
            http2=False,
            retries=0,
            network_backend=PinnedNetworkBackend(pinned_ips),
        )


class HostRateLimiter:
    """In-process per-host rate limiter respecting RPM limits without hammering targets."""

    def __init__(self) -> None:
        self._last_request: dict[str, float] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    async def wait(self, host: str, rpm: int = 10) -> None:
        clean = host.lower()
        lock = self._locks.setdefault(clean, asyncio.Lock())
        interval = 60.0 / min(rpm, 120) if rpm > 0 else 60.0
        async with lock:
            now_mono = time.monotonic()
            prev = self._last_request.get(clean)
            if prev is not None:
                delay = interval - (now_mono - prev)
                if delay > 0:
                    await asyncio.sleep(delay)
            self._last_request[clean] = time.monotonic()


rate_limiter = HostRateLimiter()
# Shared by scheduled work, admin requests, browser subrequests and probes.
HTTP_CAPACITY = asyncio.Semaphore(4)



def detect_access_restriction(status_code: int, final_url: str, headers: dict[str, str], body: bytes) -> str | None:
    """Detect login walls, paywalls, CAPTCHAs, or anti-bot protections without bypassing them."""
    lower_headers = {k.lower(): v.lower() for k, v in headers.items()}
    if status_code in (401, 402, 403, 429, 451):
        if lower_headers.get("cf-mitigated") == "challenge":
            return f"HTTP {status_code}: Cloudflare anti-bot challenge"
        if "x-datadome" in lower_headers:
            return f"HTTP {status_code}: DataDome anti-bot protection"
        return f"HTTP {status_code}: Access denied or rate limited"
    path = urlsplit(final_url).path.lower()
    if any(seg in path for seg in ("/login", "/signin", "/sign-in", "/uas/login", "/auth/", "/captcha")):
        return f"Redirected to authentication/challenge page ({path})"
    sample = body[:16384].decode("utf-8", errors="ignore").lower()
    markers = (
        ("cf-turnstile", "Cloudflare Turnstile challenge"),
        ("g-recaptcha", "reCAPTCHA gate"),
        ("h-captcha", "hCaptcha gate"),
        ("verify you are human", "Human verification challenge"),
        ("enable javascript and cookies to continue", "Anti-bot JS/cookie challenge"),
        ("just a moment...", "Browser challenge interstitial"),
        ("/cdn-cgi/challenge-platform", "Cloudflare challenge platform"),
    )
    for token, reason in markers:
        if token in sample:
            return reason
    return None


@dataclass
class RobotsResult:
    status: str  # allowed | disallowed | partial | unreachable
    allowed: bool
    sitemaps: list[str]
    crawl_delay: float | None = None
    notes: str = ""


class SafeHttpClient:
    """SSRF-safe HTTPX client with DNS pinning, manual redirect checks, size caps and rate limits."""

    def __init__(
        self,
        *,
        db=None,
        transport: httpx.AsyncBaseTransport | None = None,
        resolver=resolve_public,
        enforce_rate_limit: bool = True,
        max_bytes: int = MAX_HTML_BYTES,
        timeout_seconds: float = 15.0,
        max_requests: int | None = None,
        on_request=None,
        before_request=None,
        robots_cache=None,
        redirect_edges: frozenset[tuple[str, str]] = frozenset(),
    ) -> None:
        self._redirect_edges = frozenset(redirect_edges)
        self._db = db
        self._transport = transport
        self._resolver = resolver
        self._enforce_rate_limit = enforce_rate_limit
        self._max_bytes = max_bytes
        self._timeout = httpx.Timeout(connect=8.0, read=timeout_seconds, write=10.0, pool=5.0)
        self._robots_cache: dict[str, tuple[float, RobotsResult, RobotFileParser | None]] = {} if robots_cache is None else robots_cache
        self._max_requests = max_requests
        self._on_request = on_request
        self._before_request = before_request
        self.retry_after = None
        self.request_count = 0
        self.request_log: list[dict] = []

    def _record_request(self, method: str, target_url: str, status_code: int | None, note: str) -> None:
        entry = {"method": method, "url": target_url, "status_code": status_code, "note": note[:200]}
        if len(self.request_log) < 500:
            self.request_log.append(entry)
        if self._on_request is not None:
            self._on_request(entry)

    def _validate_target(self, raw_url: str) -> tuple[str, str, set[str]]:
        try:
            clean_url = website(raw_url)
        except ValueError as exc:
            raise SSRFBlockedError(str(exc)) from exc
        host = urlsplit(clean_url).hostname or ""
        if self._db is not None:
            with Session(self._db.get_bind()) as check_db:
                blocked = is_host_blocked(check_db, host)
            if blocked:
                raise SSRFBlockedError(f"Domain {host} is in blocked_websites")
        if self._transport is None:
            try:
                ips = self._resolver(clean_url)
            except ValueError as exc:
                raise SSRFBlockedError(str(exc)) from exc
            except OSError as exc:
                raise DNSLookupUnavailable("DNS lookup unavailable") from exc
        else:
            ips = {"93.184.216.34"}
        return clean_url, host, ips

    async def fetch(
        self,
        url: str,
        *,
        method: str = "GET",
        json_body: dict | None = None,
        extra_headers: dict[str, str] | None = None,
        rpm: int = 10,
        max_bytes: int | None = None,
        allow_any_status: bool = False,
        check_restriction: bool = True,
        same_host: bool = True,
        allowed_content_types: tuple[str, ...] = ALLOWED_CONTENT_TYPES,
    ) -> SafeResponse:
        byte_limit = max_bytes or self._max_bytes
        current_url = url
        pinned: dict[str, list[str]] = {}
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/json,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "identity",
        }
        if extra_headers:
            headers.update(extra_headers)

        # An exception is a single exact, credential-free GET edge. A subsequent
        # redirect (even back to the original host) is outside the reviewed route.
        crossed = False
        plain_get = method == "GET" and not extra_headers and json_body is None
        for hop in range(MAX_REDIRECTS + 1):
            if hop and same_host and urlsplit(current_url).hostname != urlsplit(url).hostname:
                if not (plain_get and hop == 1 and (url, current_url) in self._redirect_edges):
                    raise SSRFBlockedError("Cross-host redirect outside approved scope")
                crossed = True
            clean_url, host, ips = self._validate_target(current_url)
            if same_host and not crossed and host != urlsplit(url).hostname:
                raise SSRFBlockedError(f"Cross-host redirect outside approved scope to {host}")
            if hop and urlsplit(url).path != "/robots.txt":
                robots = await self.check_robots(clean_url, rpm=rpm)
                if not robots.allowed:
                    raise AccessRestrictedError("Redirect disallowed by destination policy")
            pinned[host] = sorted(ips)
            if self._enforce_rate_limit and self._transport is None:
                cached = self._robots_cache.get(host)
                delay = cached[1].crawl_delay if cached else None
                if delay:
                    rpm = min(rpm, 60 / delay)
                await rate_limiter.wait(host, rpm=rpm)

            transport = self._transport or PinnedAsyncTransport(pinned)
            owns_transport = self._transport is None
            try:
                if self._max_requests is not None and self.request_count >= self._max_requests:
                    raise BudgetExceededError(f"HTTP request budget exceeded ({self._max_requests} max)")
                if self._before_request:
                    self._before_request(clean_url)
                self.request_count += 1
                async with HTTP_CAPACITY, httpx.AsyncClient(
                    transport=transport,
                    trust_env=False,
                    follow_redirects=False,
                    timeout=self._timeout,
                ) as client:
                    req_kwargs: dict = {"headers": headers}
                    if json_body is not None:
                        req_kwargs["json"] = json_body
                    async with client.stream(method, clean_url, **req_kwargs) as resp:
                        if resp.status_code in (429, 503):
                            self.retry_after = resp.headers.get("retry-after")
                        if resp.is_redirect and "Authorization-Key" in headers:
                            raise SSRFBlockedError("No redirects for authenticated API requests")
                        if resp.status_code in (301, 302, 303, 307, 308):
                            self._record_request(method, clean_url, resp.status_code, "redirect")
                            loc = resp.headers.get("location")
                            if not loc:
                                raise ResponseLimitError(f"Redirect {resp.status_code} missing Location header")
                            if crossed:
                                raise SSRFBlockedError("Additional redirect outside reviewed edge")
                            if hop >= MAX_REDIRECTS:
                                raise SSRFBlockedError("Exceeded maximum redirect hops")
                            current_url = urljoin(clean_url, loc)
                            method = "GET" if resp.status_code in (301, 302, 303) else method
                            json_body = None if method == "GET" else json_body
                            continue

                        ct = resp.headers.get("content-type", "").split(";")[0].strip().lower()
                        if ct and allowed_content_types and not any(ct == a or ct.endswith("+xml") or ct.endswith("+json") for a in allowed_content_types):
                            if resp.status_code < 400:
                                self._record_request(method, clean_url, resp.status_code, f"disallowed_ct:{ct}")
                                raise ResponseLimitError(f"Disallowed content type: {ct}")

                        cl_header = resp.headers.get("content-length")
                        if cl_header and cl_header.isdigit() and int(cl_header) > byte_limit:
                            self._record_request(method, clean_url, resp.status_code, "content_length_limit")
                            raise ResponseLimitError(f"Response Content-Length {cl_header} exceeds limit {byte_limit}")

                        chunks: list[bytes] = []
                        total = 0
                        async for chunk in resp.aiter_bytes(chunk_size=32768):
                            total += len(chunk)
                            if total > byte_limit:
                                self._record_request(method, clean_url, resp.status_code, "byte_limit")
                                raise ResponseLimitError(f"Response exceeded byte limit ({byte_limit} bytes)")
                            chunks.append(chunk)
                        body = b"".join(chunks)
                        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                        if check_restriction:
                            restricted = detect_access_restriction(resp.status_code, clean_url, resp_headers, body)
                            if restricted:
                                self._record_request(method, clean_url, resp.status_code, restricted)
                                raise AccessRestrictedError(restricted)
                        if not allow_any_status and resp.status_code >= 400:
                            self._record_request(method, clean_url, resp.status_code, f"http_{resp.status_code}")
                            raise httpx.HTTPStatusError(
                                f"HTTP {resp.status_code}",
                                request=resp.request,
                                response=httpx.Response(resp.status_code, headers=resp.headers),
                            )
                        self._record_request(method, clean_url, resp.status_code, ct or "ok")
                        return SafeResponse(
                            url=url,
                            final_url=clean_url,
                            status_code=resp.status_code,
                            content_type=ct,
                            headers=resp_headers,
                            body=body,
                        )
            except BudgetExceededError:
                raise
            except Exception as exc:
                self._record_request(method, clean_url, None, f"error:{type(exc).__name__}")
                raise
            finally:
                if owns_transport:
                    await transport.aclose()

        raise SSRFBlockedError("Exceeded redirect limit")

    async def check_robots(self, target_url: str, *, rpm: int = 10) -> RobotsResult:
        clean_url = website(target_url)
        parts = urlsplit(clean_url)
        host = parts.hostname or ""
        cached = self._robots_cache.get(host)
        now_mono = time.monotonic()
        if cached and (now_mono - cached[0]) < 300.0:
            _, base_res, parser = cached
            allowed = base_res.allowed if parser is None else parser.can_fetch(USER_AGENT, clean_url)
            return RobotsResult(
                status=base_res.status if allowed else "disallowed",
                allowed=allowed,
                sitemaps=list(base_res.sitemaps),
                crawl_delay=base_res.crawl_delay,
                notes=base_res.notes,
            )

        robots_url = f"https://{host}/robots.txt"
        sitemaps: list[str] = []
        try:
            resp = await self.fetch(
                robots_url,
                rpm=rpm,
                max_bytes=MAX_ROBOTS_BYTES,
                allow_any_status=True,
                check_restriction=False,
                same_host=True,
                allowed_content_types=("text/plain", "text/html", "application/octet-stream"),
            )
        except SSRFBlockedError:
            raise
        except Exception as exc:
            res = RobotsResult(status="unreachable", allowed=False, sitemaps=[], notes=f"robots.txt error: {exc}")
            self._robots_cache[host] = (now_mono, res, None)
            return res

        if resp.status_code == 404:
            res = RobotsResult(status="allowed", allowed=True, sitemaps=[], notes="No robots.txt (404)")
            self._robots_cache[host] = (now_mono, res, None)
            return res

        if resp.status_code in (401, 403):
            res = RobotsResult(
                status="disallowed",
                allowed=False,
                sitemaps=[],
                notes=f"robots.txt returned HTTP {resp.status_code}",
            )
            self._robots_cache[host] = (now_mono, res, None)
            return res

        if resp.status_code >= 400 or detect_access_restriction(resp.status_code, resp.final_url, resp.headers, resp.body):
            res = RobotsResult(
                status="unreachable",
                allowed=False,
                sitemaps=[],
                notes=f"robots.txt unavailable (HTTP {resp.status_code})",
            )
            self._robots_cache[host] = (now_mono, res, None)
            return res

        lines = resp.text.splitlines()
        for line in lines:
            if line.lower().startswith("sitemap:"):
                sm = line.split(":", 1)[1].strip()
                try:
                    sitemaps.append(website(sm))
                except ValueError:
                    pass

        parser = RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(lines)
        can_root = parser.can_fetch(USER_AGENT, f"https://{host}/")
        can_target = parser.can_fetch(USER_AGENT, clean_url)
        crawl_delay = parser.crawl_delay(USER_AGENT)
        has_disallow = any(line.strip().lower().startswith("disallow:") and line.split(":", 1)[1].strip() for line in lines)
        if not can_root and not can_target:
            status = "disallowed"
        elif has_disallow:
            status = "partial" if can_target else "disallowed"
        else:
            status = "allowed"
        base_res = RobotsResult(
            status=status,
            allowed=can_target,
            sitemaps=sitemaps,
            crawl_delay=float(crawl_delay) if crawl_delay is not None else None,
            notes=f"robots.txt HTTP {resp.status_code}",
        )
        self._robots_cache[host] = (now_mono, base_res, parser)
        return base_res


def validate_public_domain(host: str) -> str:
    return domain(host)
