"""Deterministic citation evidence checks; not a truth detector."""
import difflib
import ipaddress
import re
import socket
import urllib.robotparser
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache

MAX_BYTES = 1_000_000
TIMEOUT = 8

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, allow_private=False):
        self.allow_private = allow_private
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not self.allow_private:
            validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def validate_url(url):
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("Only credential-free HTTP(S) URLs are allowed")
    try:
        addresses = {ipaddress.ip_address(p.hostname)}
    except ValueError:
        addresses = {ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))}
    if any(not x.is_global for x in addresses):
        raise ValueError("private or non-public network address blocked")

def normalize(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", text)).strip().casefold()

@lru_cache(maxsize=256)
def _robots_parser(origin, allow_private):
    parser = urllib.robotparser.RobotFileParser(origin + "/robots.txt")
    try:
        robots_url = origin + "/robots.txt"
        if not allow_private:
            validate_url(robots_url)
        opener = urllib.request.build_opener(SafeRedirect(allow_private=allow_private))
        request = urllib.request.Request(robots_url, headers={"User-Agent": "citecheck/0.1 (+evidence verification; robots-aware)"})
        with opener.open(request, timeout=TIMEOUT) as response:
            parser.parse(response.read(256_000).decode("utf-8", errors="replace").splitlines())
    except Exception:
        parser.parse([])
    return parser

def _robots_blocked(url, allow_private):
    parts = urllib.parse.urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    return not _robots_parser(origin, allow_private).can_fetch("citecheck/0.1", url)

def verify_citations(citations, *, timeout=TIMEOUT, max_bytes=MAX_BYTES, allow_private=False):
    """Return per-URL status and excerpt evidence. allow_private exists for local tests only."""
    output = []
    for entry in citations:
        url, excerpt = entry.get("url", ""), entry.get("excerpt") or entry.get("quote")
        row = {"url": url, "verdict": "unreachable", "http_status": None, "redirects": [], "content_type": None, "excerpt_match": None, "error": None}
        try:
            if not allow_private: validate_url(url)
            if _robots_blocked(url, allow_private):
                row["verdict"] = "unverifiable: blocked by robots.txt"
                output.append(row)
                continue
            opener = urllib.request.build_opener(SafeRedirect(allow_private=allow_private))
            req = urllib.request.Request(url, headers={"User-Agent": "citecheck/0.1 (+evidence verification; robots-aware)"})
            with opener.open(req, timeout=timeout) as response:
                row["http_status"] = response.status
                row["content_type"] = response.headers.get("Content-Type")
                row["redirects"] = [x for x in response.geturl().split() if False]
                final = response.geturl()
                if final != url: row["redirects"] = [final]
                if response.status >= 400: raise urllib.error.HTTPError(url, response.status, "HTTP error", response.headers, None)
                data = response.read(max_bytes + 1)
            if len(data) > max_bytes: raise ValueError("response exceeds size cap")
            text = data.decode("utf-8", errors="replace")
            if not excerpt:
                row["verdict"] = "unverifiable"
            elif "subscribe to continue" in text.casefold() or "paywall" in text.casefold():
                row["verdict"] = "unverifiable"
            else:
                needle, haystack = normalize(excerpt), normalize(text)
                match = needle in haystack or difflib.SequenceMatcher(None, needle, haystack).ratio() >= 0.92
                row["excerpt_match"] = bool(match)
                row["verdict"] = "supported" if match else "unsupported"
        except Exception as exc:
            row["error"] = str(exc)
        output.append(row)
    return {"citations": output, "limits": ["Excerpt presence is not claim truth.", "Unsupported means excerpt was not found, not that the claim is false.", "Robots policy is checked before retrieval; server-side DNS rebinding remains a residual risk."]}
