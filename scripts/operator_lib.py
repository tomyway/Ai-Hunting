#!/usr/bin/env python3
"""operator_lib.py — shared helpers for the operator CLIs.

Pure, offline, dependency-free: HTTP message parsing, noise normalization
(timestamps / CSRF tokens / cache headers / session ids), and redaction of
secrets and PII. Used by response_diff.py, fp_hash.py and evidence_pack.py.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --- Noise patterns ---------------------------------------------------------
# Header names whose values are volatile and must not count as a real diff.
NOISE_HEADERS = {
    "date", "age", "etag", "last-modified", "expires", "set-cookie",
    "x-cache", "x-request-id", "x-amz-cf-id", "x-amz-request-id",
    "cf-ray", "x-served-by", "x-timer", "report-to", "nel",
}

_ISO_TS = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?")
_HTTP_DATE = re.compile(
    r"[A-Z][a-z]{2}, \d{2} [A-Z][a-z]{2} \d{4} \d{2}:\d{2}:\d{2} GMT"
)
_EPOCH = re.compile(r"\b\d{10,13}\b")
_CSRF = re.compile(
    r'((?:csrf|xsrf|authenticity|_token|nonce)[\w-]*["\']?\s*[:=]\s*["\']?)'
    r'[A-Za-z0-9._\-+/=]{6,}',
    re.IGNORECASE,
)
_HIDDEN_TOKEN = re.compile(
    r'(<input[^>]*name=["\'](?:csrf|_token|authenticity_token|nonce)[^>]*value=["\'])'
    r'[^"\']+',
    re.IGNORECASE,
)
_SESSION = re.compile(
    r"((?:session|sess|sid|phpsessid|jsessionid)[\w-]*=)[A-Za-z0-9._\-]+",
    re.IGNORECASE,
)

# --- Redaction patterns -----------------------------------------------------
_REDACT_HEADERS = ("authorization", "cookie", "set-cookie", "x-api-key",
                   "x-auth-token", "proxy-authorization")
_BEARER = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.IGNORECASE)
_JWT = re.compile(r"\beyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+")
_QUERY_SECRET = re.compile(
    r"((?:token|api[_-]?key|access[_-]?token|secret|password|passwd|pwd)"
    r'=)[^&\s"\']+',
    re.IGNORECASE,
)
_LONG_HEX = re.compile(r"\b[0-9a-fA-F]{32,}\b")
REDACTION = "[REDACTED]"


@dataclass
class HttpMessage:
    start_line: str
    headers: list[tuple[str, str]]
    body: str

    @property
    def status(self) -> int | None:
        m = re.search(r"\b(\d{3})\b", self.start_line)
        return int(m.group(1)) if m else None

    def header(self, name: str) -> str | None:
        name = name.lower()
        for k, v in self.headers:
            if k.lower() == name:
                return v
        return None


def parse_http(text: str) -> HttpMessage:
    """Parse a raw HTTP request or response. If there is no header/body split
    and no recognizable start line, treat the whole text as the body."""
    text = text.replace("\r\n", "\n")
    if "\n\n" in text:
        head, _, body = text.partition("\n\n")
    else:
        head, body = text, ""
    lines = head.split("\n")
    start = lines[0] if lines else ""
    headers: list[tuple[str, str]] = []
    looks_http = bool(re.match(r"^(HTTP/\d|[A-Z]+\s+\S+\s+HTTP/\d)", start))
    for line in lines[1:]:
        if ":" in line:
            k, _, v = line.partition(":")
            headers.append((k.strip(), v.strip()))
    if not looks_http and not headers:
        # No HTTP framing — the input is a bare body.
        return HttpMessage(start_line="", headers=[], body=text)
    return HttpMessage(start_line=start, headers=headers, body=body)


def normalize_noise(text: str) -> str:
    """Strip volatile tokens so two captures of the same logical content match."""
    out = text
    out = _HTTP_DATE.sub("<DATE>", out)
    out = _ISO_TS.sub("<TS>", out)
    out = _CSRF.sub(r"\1<CSRF>", out)
    out = _HIDDEN_TOKEN.sub(r"\1<CSRF>", out)
    out = _SESSION.sub(r"\1<SID>", out)
    out = _EPOCH.sub("<EPOCH>", out)
    return out


def normalized_body(msg: HttpMessage) -> str:
    return normalize_noise(msg.body)


def stable_substring(body: str, length: int = 64) -> str:
    """A stable substring from the middle of the (noise-normalized) body."""
    norm = normalize_noise(body).strip()
    if len(norm) <= length:
        return norm
    mid = len(norm) // 2
    start = max(0, mid - length // 2)
    return norm[start:start + length]


def redact(text: str) -> str:
    """Redact secrets/PII: auth & cookie headers, bearer/JWT, query secrets,
    long hex blobs. Structure is preserved so the evidence stays reproducible."""
    lines = text.replace("\r\n", "\n").split("\n")
    out_lines = []
    for line in lines:
        low = line.split(":", 1)[0].strip().lower() if ":" in line else ""
        if low in _REDACT_HEADERS:
            name = line.split(":", 1)[0]
            out_lines.append(f"{name}: {REDACTION}")
            continue
        out_lines.append(line)
    text = "\n".join(out_lines)
    text = _BEARER.sub(r"\1" + REDACTION, text)
    text = _JWT.sub(REDACTION, text)
    text = _QUERY_SECRET.sub(r"\1" + REDACTION, text)
    text = _LONG_HEX.sub(REDACTION, text)
    return text
