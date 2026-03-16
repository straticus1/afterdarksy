"""Common helper functions"""

import hashlib
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, List, Optional


def utc_now_iso() -> str:
    """Get current UTC time in ISO format"""
    return datetime.now(tz=timezone.utc).isoformat()


def sha256_file(path: str) -> str:
    """Calculate SHA256 hash of a file"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_string(s: str) -> str:
    """Calculate SHA256 hash of a string"""
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def norm_ws(s: str) -> str:
    """Normalize whitespace"""
    return re.sub(r"\s+", " ", (s or "").strip())


def digits_only(s: str) -> str:
    """Extract only digits from string"""
    return re.sub(r"\D+", "", s or "")


def safe_filename(s: str, max_length: int = 200) -> str:
    """Convert string to safe filename"""
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", s)
    s = s.strip("_") or "item"
    return s[:max_length]


def is_url(s: str) -> bool:
    """Check if string is a valid HTTP(S) URL"""
    try:
        p = urllib.parse.urlparse(s)
        return p.scheme in {"http", "https"} and bool(p.netloc)
    except Exception:
        return False


def tokenize(s: str) -> List[str]:
    """Tokenize string into alphanumeric tokens"""
    s = (s or "").lower()
    toks = re.findall(r"[a-z0-9]+", s)
    return [t for t in toks if len(t) >= 2]


def guess_extension(url: str) -> str:
    """Guess file extension from URL"""
    parsed = urllib.parse.urlparse(url)
    base = os.path.basename(parsed.path)
    _, ext = os.path.splitext(base)
    return ext.lower()[:16]


def download_url(url: str, dest_path: str, timeout: int = 15, user_agent: Optional[str] = None) -> None:
    """Download URL to file"""
    if user_agent is None:
        user_agent = "osinttool-enhanced/0.2 (+https://github.com/yourusername/osinttool)"

    req = urllib.request.Request(url, headers={"User-Agent": user_agent})

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()

    with open(dest_path, "wb") as f:
        f.write(data)


def fetch_url(url: str, timeout: int = 15, user_agent: Optional[str] = None) -> bytes:
    """Fetch URL content"""
    if user_agent is None:
        user_agent = "osinttool-enhanced/0.2 (+https://github.com/yourusername/osinttool)"

    req = urllib.request.Request(url, headers={"User-Agent": user_agent})

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_url_text(url: str, timeout: int = 15, user_agent: Optional[str] = None) -> str:
    """Fetch URL content as text"""
    raw = fetch_url(url, timeout, user_agent)

    # Try multiple encodings
    for encoding in ('utf-8', 'latin-1', 'cp1252'):
        try:
            return raw.decode(encoding)
        except Exception:
            continue

    # Fallback: ignore errors
    return raw.decode('utf-8', errors='ignore')


class RateLimiter:
    """Rate limiter for API requests"""

    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.last_call = 0.0

    def wait(self) -> None:
        """Wait if necessary to respect rate limit"""
        elapsed = time.time() - self.last_call
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self.last_call = time.time()

    def __call__(self, func):
        """Decorator for rate limiting"""
        def wrapper(*args, **kwargs):
            self.wait()
            return func(*args, **kwargs)
        return wrapper


def extract_emails(text: str) -> List[str]:
    """Extract email addresses from text"""
    emails = re.findall(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text, flags=re.IGNORECASE)
    return sorted({e.lower() for e in emails})


def extract_phones(text: str) -> List[str]:
    """Extract phone numbers from text"""
    candidates = re.findall(r"(?:\+?\d[\d\s().-]{7,}\d)", text)
    out: List[str] = []
    for c in candidates:
        d = digits_only(c)
        if 10 <= len(d) <= 15:
            out.append(d)
    return sorted(set(out))


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text"""
    pattern = r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b[-a-zA-Z0-9()@:%_\+.~#?&/=]*'
    urls = re.findall(pattern, text)
    return sorted(set(urls))


def redact_email(email: str) -> str:
    """Redact email address"""
    parts = email.split('@', 1)
    if len(parts) == 2:
        local, domain = parts
        return f"{local[:1]}***@{domain}"
    return "***@***"


def redact_phone(phone: str) -> str:
    """Redact phone number"""
    d = digits_only(phone)
    if len(d) >= 7:
        return f"***{d[-4:]}"
    return "***"


def ensure_dir(path: str) -> None:
    """Ensure directory exists"""
    os.makedirs(path, exist_ok=True)
