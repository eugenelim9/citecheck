"""Deterministic citation evidence checks; not a truth detector."""
import difflib
import html
import io
import ipaddress
import re
import socket
import unicodedata
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from functools import lru_cache

MAX_BYTES = 1_000_000
MAX_PDF_PAGES = 200  # untrusted PDFs: refuse (fail closed) above this page count
TIMEOUT = 8
USER_AGENT = "citecheck/0.1 (+evidence verification; robots-aware)"
_ROBOTS_LIMIT = 500 * 1024
MIN_HOST_INTERVAL = 1.0  # seconds between page requests to the same host
_clock = time.monotonic
_sleep = time.sleep


def _product_token(value):
    """RFC 9309 product token: the token before '/' or whitespace, casefolded."""
    text = (value or "").strip()
    if not text:
        return ""
    return text.split()[0].split("/", 1)[0].casefold()


_PRODUCT = _product_token(USER_AGENT)

class RobotsBlocked(Exception):
    """A redirect target's robots.txt disallows citecheck."""

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, allow_private=False, check_robots=False):
        self.check_robots = check_robots
        self.allow_private = allow_private
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not self.allow_private:
            validate_url(newurl)
        if self.check_robots and _robots_blocked(newurl, self.allow_private):
            raise RobotsBlocked(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def validate_url(url):
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("Only credential-free HTTP(S) URLs are allowed")
    try:
        addresses = {ipaddress.ip_address(p.hostname)}
    except ValueError:
        addresses = {ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))}
    if any(not _is_public(x) for x in addresses):
        raise ValueError("private or non-public network address blocked")

def _is_public(addr):
    """Global address, and no IPv4 hidden inside it that is not global.

    ``is_global`` for 2002::/16 (6to4) differs between Python versions, so the
    embedded IPv4 is checked explicitly.
    """
    if not addr.is_global:
        return False
    if addr.version == 6:
        for embedded in (addr.ipv4_mapped, addr.sixtofour):
            if embedded is not None and not embedded.is_global:
                return False
    return True

_CJK_PUNCT = {0x3002: ".", 0xff61: ".", 0x3001: ",", 0xff64: ",", 0xff0e: ".", 0xff0c: ","}

def normalize(text):
    text = html.unescape(text)
    # NFKC folds full-width forms (． ， －, digits, ideographic space); the map covers CJK marks NFKC leaves.
    text = unicodedata.normalize("NFKC", text).translate(_CJK_PUNCT)
    text = text.translate({0x2019: "'", 0x02bc: "'", 0x2018: "'", 0x2212: "-"})
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", text))
    # Inline tags become spaces; drop the gap they leave next to punctuation.
    text = re.sub(r"\s+([)\]}.,;:!?])", r"\1", text)
    text = re.sub(r"([(\[{])\s+", r"\1", text)
    return text.strip().casefold()

SIMILARITY_THRESHOLD = 0.92
_PAYWALL_RE = re.compile(r"subscribe to continue|(?:class|id)\s*=\s*[\"'][^\"']*paywall", re.I)

_NEGATIONS = {"not", "no", "never", "none", "nor", "cannot", "without", "neither"}

_NUMBER_WORDS = set(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety "
    "hundred thousand million billion trillion dozen half double triple "
    "first second third fourth fifth sixth seventh eighth ninth tenth once twice thrice".split())

def _guard_tokens(text):
    """Numbers, number words and negations: fuzzy matching must never paper over a change in these."""
    toks = re.findall(r"(?<![\w.,])-?\d+(?:[.,]\d+)*|[^\W\d_]+(?:'t)?", text)
    return Counter(t for t in toks if t.lstrip('-')[:1].isdigit() or t in _NEGATIONS or t in _NUMBER_WORDS or t.endswith("n't"))

def _window_similarity(needle, haystack):
    """Ratio of needle against the haystack window aligned on its longest common block."""
    m = difflib.SequenceMatcher(None, needle, haystack, autojunk=False).find_longest_match(0, len(needle), 0, len(haystack))
    if m.size < 5: return 0.0
    start = max(0, m.b - m.a)
    window = haystack[start:start + len(needle)]
    if _guard_tokens(needle) != _guard_tokens(window): return 0.0
    return difflib.SequenceMatcher(None, needle, window, autojunk=False).ratio()

def _pattern_matches(pattern, path):
    """Prefix match from the start of the path. '*' is any run; a final '$' anchors the end."""
    if pattern == "":
        return False
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    parts = body.split("*")
    if len(parts) == 1:
        return path == parts[0] if anchored else path.startswith(parts[0])
    pos = 0
    for index, part in enumerate(parts):
        last = index == len(parts) - 1
        if index == 0:
            if not path.startswith(part):
                return False
            pos = len(part)
            continue
        if last and anchored:
            return path.endswith(part) and len(path) - len(part) >= pos
        found = path.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    return True


def _parse_robots(text):
    """Map product token -> Allow/Disallow rules. Same-token groups are merged. '*' is separate."""
    groups = {}
    agents = []
    rules = []
    saw_rule = False

    def flush():
        nonlocal agents, rules, saw_rule
        for agent in agents:
            groups.setdefault(agent, []).extend(rules)
        agents = []
        rules = []
        saw_rule = False

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip().casefold(), value.strip()
        if key == "user-agent":
            if saw_rule:
                flush()
            token = _product_token(value)
            if token:
                agents.append(token)
        elif key in ("allow", "disallow") and agents:
            saw_rule = True
            rules.append((key == "allow", value))
    flush()
    return groups


def _robots_allows(groups, url):
    parts = urllib.parse.urlsplit(url)
    path = parts.path or "/"
    if parts.query:
        path = path + "?" + parts.query
    if path.split("?", 1)[0] == "/robots.txt":
        return True
    if _PRODUCT in groups:
        rules = groups[_PRODUCT]
    elif "*" in groups:
        rules = groups["*"]
    else:
        return True
    best_len = -1
    best_allow = True
    for allow, pattern in rules:
        if not _pattern_matches(pattern, path):
            continue
        length = len(pattern[:-1].encode("utf-8") if pattern.endswith("$") else pattern.encode("utf-8"))
        if length > best_len or (length == best_len and allow):
            best_len = length
            best_allow = allow
    return True if best_len < 0 else best_allow


@lru_cache(maxsize=256)
def _robots_policy(origin, allow_private):
    """Return 'allow', 'disallow', or parsed groups. 4xx allows; 5xx and network errors disallow."""
    robots_url = origin + "/robots.txt"
    try:
        if not allow_private:
            validate_url(robots_url)
        opener = urllib.request.build_opener(SafeRedirect(allow_private=allow_private))
        request = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
        with opener.open(request, timeout=TIMEOUT) as response:
            status = response.status
            body = response.read(_ROBOTS_LIMIT).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = ""
        exc.close()
    except Exception:
        return ("disallow", None)
    if 500 <= status < 600:
        return ("disallow", None)
    if not 200 <= status < 300:
        return ("allow", None)
    return ("rules", _parse_robots(body))


def _robots_blocked(url, allow_private):
    parts = urllib.parse.urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    kind, groups = _robots_policy(origin, allow_private)
    if kind == "disallow":
        return True
    if kind == "allow":
        return False
    return not _robots_allows(groups, url)

CONTEXT_CAP = 240

def _snippet(text, center, cap=CONTEXT_CAP):
    """Up to cap characters of text around center, with ellipses where truncated."""
    if len(text) <= cap: return text
    start = max(0, min(center - cap // 2, len(text) - cap))
    end = start + cap
    pre, post = "…" if start > 0 else "", "…" if end < len(text) else ""
    body = text[start + len(pre) : end - len(post)]
    return pre + body + post

def _closest_context(needle, haystack):
    """Context around the best-aligned window for needle, or None if nothing resembles it."""
    m = difflib.SequenceMatcher(None, needle, haystack, autojunk=False).find_longest_match(0, len(needle), 0, len(haystack))
    if m.size < 5: return None
    start = m.b - m.a
    return _snippet(haystack, start + len(needle) // 2)

class _Unreadable(Exception):
    """The page was fetched but its text cannot be read (e.g. a corrupt PDF or missing PDF extra)."""
    def __init__(self, message, http_status=None, content_type=None):
        super().__init__(message)
        self.http_status, self.content_type = http_status, content_type

PDF_INSTALL_HINT = "PDF support needs the optional extra: pip install 'astropunch-citecheck[pdf]'"

def pdf_to_text(data):
    """Extract text from PDF bytes with pypdf (optional dependency). Raises _Unreadable on failure."""
    try:
        import pypdf
    except ImportError:
        raise _Unreadable(PDF_INSTALL_HINT) from None
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise _Unreadable("PDF is encrypted; text not extracted")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise _Unreadable(f"PDF has more than {MAX_PDF_PAGES} pages; not parsed")
        text = " ".join((page.extract_text() or "") for page in reader.pages)
    except _Unreadable:
        raise
    except Exception as exc:
        raise _Unreadable(f"could not extract text from PDF: {type(exc).__name__}") from None
    if not text.strip():
        raise _Unreadable("PDF has no extractable text (scanned image? OCR is not supported)")
    return text

def _is_pdf(ctype, data):
    return (ctype or "").split(";")[0].strip().lower() == "application/pdf" or data[:5] == b"%PDF-"

class _Blocked(Exception):
    http_status = None
    def __init__(self, code):
        super().__init__(f"blocked or rate-limited (HTTP {code})")
        self.http_status = code

def _fetch(url, timeout, max_bytes, allow_private, pace, cache):
    """Fetch url once per run (success or failure); pace requests per host."""
    if url in cache:
        hit = cache[url]
        if isinstance(hit, BaseException): raise hit
        return hit
    try:
        if not allow_private: validate_url(url)
        if _robots_blocked(url, allow_private): raise RobotsBlocked()
        host = urllib.parse.urlsplit(url).netloc.lower()
        last = pace["last"].get(host)
        if last is not None and pace["interval"] > 0:
            wait = pace["interval"] - (_clock() - last)
            if wait > 0: _sleep(wait)
        pace["last"][host] = _clock()
        opener = urllib.request.build_opener(SafeRedirect(allow_private=allow_private, check_robots=True))
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with opener.open(req, timeout=timeout) as response:
                status, ctype, final = response.status, response.headers.get("Content-Type"), response.geturl()
                if status >= 400: raise urllib.error.HTTPError(url, status, "HTTP error", response.headers, None)
                data = response.read(max_bytes + 1)
        finally:
            pace["last"][host] = _clock()
        if len(data) > max_bytes: raise ValueError("response exceeds size cap")
        try:
            text = pdf_to_text(data) if _is_pdf(ctype, data) else data.decode("utf-8", errors="replace")
        except _Unreadable as exc:
            exc.http_status, exc.content_type = status, ctype
            raise
        result = (status, ctype, [final] if final != url else [], text)
    except urllib.error.HTTPError as exc:
        err = _Blocked(exc.code) if exc.code in (403, 429) else exc
        cache[url] = err
        raise err
    except BaseException as exc:
        cache[url] = exc
        raise
    cache[url] = result
    return result

def verify_citations(citations, *, timeout=TIMEOUT, max_bytes=MAX_BYTES, allow_private=False, min_host_interval=None):
    """Return per-URL status and excerpt evidence. allow_private exists for local tests only.

    Each URL is fetched once per call; page requests to one host are spaced >= min_host_interval seconds (default MIN_HOST_INTERVAL)."""
    output = []
    cache = {}
    pace = {"last": {}, "interval": MIN_HOST_INTERVAL if min_host_interval is None else min_host_interval}
    for entry in citations:
        url, excerpt = entry.get("url", ""), entry.get("excerpt") or entry.get("quote")
        row = {"url": url, "verdict": "unreachable", "http_status": None, "redirects": [], "content_type": None, "excerpt_match": None, "excerpt_context": None, "error": None}
        try:
            status, ctype, redirects, text = _fetch(url, timeout, max_bytes, allow_private, pace, cache)
            row["http_status"], row["content_type"], row["redirects"] = status, ctype, list(redirects)
            if not excerpt:
                row["verdict"] = "unverifiable"
            else:
                needle, haystack = normalize(excerpt), normalize(text)
                pos = haystack.find(needle)
                match = pos >= 0 or _window_similarity(needle, haystack) >= SIMILARITY_THRESHOLD
                if not match and _PAYWALL_RE.search(text):
                    row["verdict"] = "unverifiable"
                    output.append(row)
                    continue
                if pos >= 0: row["excerpt_context"] = _snippet(haystack, pos + len(needle) // 2)
                else: row["excerpt_context"] = _closest_context(needle, haystack)
                row["excerpt_match"] = bool(match)
                row["verdict"] = "supported" if match else "unsupported"
        except RobotsBlocked:
            row["verdict"] = "unverifiable: blocked by robots.txt"
        except _Unreadable as exc:
            row["http_status"], row["content_type"], row["error"] = exc.http_status, exc.content_type, str(exc)
            row["verdict"] = "unverifiable"
        except _Blocked as exc:
            row["http_status"], row["error"] = exc.http_status, str(exc)
        except Exception as exc:
            row["error"] = str(exc)
        output.append(row)
    return {"citations": output, "limits": ["Excerpt presence is not claim truth.", "Unsupported means excerpt was not found, not that the claim is false.", "Robots policy is checked before retrieval; server-side DNS rebinding remains a residual risk."]}
