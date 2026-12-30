# Generated from opendle-lib, src/opendle/sdk/runtime. Do not edit this copy.
"""Keep secrets and security problems out of public text and search addresses."""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlsplit

from .product import PRODUCT


def _public_pages() -> re.Pattern[str]:
    site = re.escape(urlsplit(PRODUCT.site_url).netloc)
    app = re.escape(urlsplit(PRODUCT.app_url).netloc)
    board = re.escape(f"github.com/{PRODUCT.repository}")
    return re.compile(
        rf"https://(?:{site}|{board}|{app}/settings)"
        r"(?:/[\w./#-]*+)?+(?!\.?[\w?&=%@:-])"
    )


# Public pages that a report can name.
PUBLIC = _public_pages()
# A backstop for common copy/paste accidents. The agent still reads the text.
SENSITIVE = re.compile(
    r"(?i)(?:\b(?:bearer|basic)\s+\S+"
    r"|(?:api[_ -]?key|credential|token|secret|password|signature)\s*[:=]\s*\S+"
    r"|(?:gh[pousr]_|github_pat_|sk-|AKIA|ASIA)[A-Za-z0-9_-]{10,}"
    r"|-----BEGIN .*PRIVATE KEY"
    r"|[a-z][a-z0-9+.-]*://|(?:/Users/|/home/|[A-Z]:\\Users\\)|\b[a-f0-9]{32,}\b"
    # Session and API secrets use 32 random bytes encoded as URL-safe text.
    r"|[a-z0-9_-]{43,}"
    r"|[\w.+-]+@[\w.-]+\.[a-z]{2,}|!\[|<img\b|[\x00-\x08\x0b-\x1f\x7f])"
)
_SECURITY = re.compile(
    r"\b(?:security (?:problem|report|issue|bug|incident|flaw|breach|concern)|"
    r"vulnerab(?:le|ility|ilities)|data (?:leak|exposure|breach)|"
    r"(?:authentication|auth|login) bypass|privilege escalation|"
    r"cross.site scripting|sql injection|remote code execution|"
    r"cve-\d+|xss|ssrf|csrf)\b",
    re.IGNORECASE,
)


def looks_like_security(text: str) -> bool:
    """Catch obvious security disclosures before a search or public preview."""
    normalized = " ".join(unicodedata.normalize("NFKC", text).split())
    return bool(_SECURITY.search(normalized))
