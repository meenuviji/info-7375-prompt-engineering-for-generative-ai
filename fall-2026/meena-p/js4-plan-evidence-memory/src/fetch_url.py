"""Posting-URL GET with manual redirect following (PLAN §1 step 5a; REVIEW R6, R7, follow-up 3).

- GET only, no credentials: the default transport is src/fetch.RequestsTransport, which
  sends GET with allow_redirects=False and the no-op auth that stops ~/.netrc lookup.
  Tests pass a fake transport with the same get(url, timeout) -> Response interface.
- The timeout comes from config/run.json (request_timeout_seconds), shortened by the caller
  to the wall-clock seconds left if smaller.
- Redirects (301, 302, 303, 307, 308 with a Location header) are followed by hand, at most
  MAX_REDIRECTS hops. Every URL, the first one included, is checked against the allow-list
  in config/run.json (plus HTTPS, port 443) BEFORE it is requested; a URL that fails stops
  the fetch with POLICY_DENIED and no request is sent to it.
- Never retried (REVIEW R6): a 429, a timeout or any other failure ends the fetch.
- Each request is counted through on_request() before it is sent; on_request may raise
  BudgetExceeded, which ends the fetch with BUDGET_EXCEEDED.

The result records the full redirect chain, the final URL, the final status, the final
response's Date header and the request time (UTC) of every hop. Classifying the result as
open / closed / not_checked is src/checks.url_status's job, not this module's.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from .fetch import RequestsTransport, TransportError

MAX_REDIRECTS = 5
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


class BudgetExceeded(Exception):
    pass


@dataclass
class UrlFetchResult:
    requested_url: str
    chain: list = field(default_factory=list)   # one dict per request sent, plus a denied hop if any
    final_url: str | None = None
    final_status: int | None = None
    date_header: str | None = None
    request_time: str | None = None              # time the first request was sent (UTC)
    body: bytes | None = None                    # final response body
    reason_code: str | None = None               # set when the fetch did not end in a response
    detail: str | None = None

    def to_record(self) -> dict:
        """Everything except the body, for checks.jsonl."""
        return {"requested_url": self.requested_url, "redirect_chain": self.chain, "final_url": self.final_url,
                "final_status": self.final_status, "date_header": self.date_header,
                "request_time": self.request_time, "reason_code": self.reason_code, "detail": self.detail}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def policy_problem(url: str, allowed_hosts) -> str | None:
    """None if the URL may be requested; otherwise why not."""
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as e:
        return f"unparseable URL: {e}"
    if parts.scheme != "https":
        return f"scheme {parts.scheme!r} is not https"
    if host not in allowed_hosts:
        return f"host {host!r} is not on the allow-list in config/run.json"
    if port not in (None, 443):
        return f"port {port} is not 443"
    return None


def _header(headers: dict, name: str) -> str | None:
    for k, v in (headers or {}).items():
        if k.lower() == name.lower():
            return v
    return None


def fetch_url(url: str, run_config, transport=None, timeout: float | None = None,
              on_request=None, clock=_utc_now) -> UrlFetchResult:
    transport = transport or RequestsTransport()
    timeout = run_config.request_timeout_seconds if timeout is None else timeout
    result = UrlFetchResult(requested_url=url)
    current = url
    redirects = 0
    while True:
        problem = policy_problem(current, run_config.allowed_hosts)
        if problem:
            result.chain.append({"url": current, "status": None, "request_time": None, "denied": problem})
            result.reason_code, result.detail = "POLICY_DENIED", problem
            return result
        try:
            if on_request is not None:
                on_request(current)
        except BudgetExceeded as e:
            result.reason_code, result.detail = "BUDGET_EXCEEDED", str(e)
            return result
        sent_at = clock()
        result.request_time = result.request_time or sent_at
        try:
            resp = transport.get(current, timeout)
        except TransportError as e:
            result.chain.append({"url": current, "status": None, "request_time": sent_at, "error": e.kind})
            result.reason_code = "TIMEOUT_EXHAUSTED" if e.kind == "TIMEOUT" else "NETWORK_ERROR"
            result.detail = e.detail
            return result
        location = _header(resp.headers, "Location")
        result.chain.append({"url": current, "status": resp.status, "request_time": sent_at,
                             "location": location, "date_header": _header(resp.headers, "Date")})
        if resp.status in REDIRECT_STATUSES and location:
            if redirects == MAX_REDIRECTS:
                result.reason_code = "TOO_MANY_REDIRECTS"
                result.detail = f"more than {MAX_REDIRECTS} redirects"
                return result
            redirects += 1
            current = urljoin(current, location)
            continue
        result.final_url, result.final_status = current, resp.status
        result.date_header, result.body = _header(resp.headers, "Date"), resp.body
        return result
