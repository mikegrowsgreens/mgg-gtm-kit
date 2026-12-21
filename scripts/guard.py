#!/usr/bin/env python3
"""Repo guard. Fails if anything that must never be public lands in this kit:

- secrets (cloud keys, chat tokens, private keys, key=value secrets)
- Google Doc/Sheet/Drive IDs
- real email addresses (only .example / example.com domains pass), including spelled-out "at"/"dot" forms
- phone numbers: separated, bare 10/11-digit NANP, and international +CC formats
- blocked organization names (stored as SHA-256 hashes so the names never appear here), after
  NFKD + casefold + lookalike folding, so accents, fullwidth, Cyrillic lookalikes and zero-width
  characters don't slip past
- files it cannot read (over 2 MB, binary, non-UTF-8) outside BINARY_OK_DIRS are reported "unscanned"
- any company/ file other than _template and the synthetic demo profiles (filled profiles are private)

Usage: python scripts/guard.py [root]   exit 0 clean, 1 findings
"""

from __future__ import annotations

import hashlib
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}
ALLOWED_COMPANY_FILES = {
    "company/_template/profile.yaml",
    "company/demo/profile.yaml",
    "company/demo-sf-workato/profile.yaml",  # synthetic, used in the demo video
    "company/demo-hubspot-n8n/profile.yaml",  # synthetic, used in the demo video
}
BINARY_OK_DIRS = {"assets"}  # images I made; everything else must be text the guard can read
MAX_BYTES = 2_000_000

# sha256 of lowercase names (single words, or two words joined with no space).
BLOCKED_NAME_HASHES = frozenset(
    {
        "dc730ae651aec5de7c632d31a7aa74acd7c67b8ed9a2f243158d41ba668107b3",
        "1f6bc2d1c36c2733a983939474eafbeca20ed8ba9bee99863459ad5239c9390c",
        "f344a3efa4668566d6fc2b09c5f6bfcc5b89d45cf426ab2560c2c6803e0201eb",
        "d1068beeb96a6a79937661d5cc9f290dddaa5730e64b7ab2b238078a1194c614",
        "65e89b784e6235814081cb17ced2358937c95714c8e9d07e80e665992bbcaad8",
        "7957bdf8ea97bea330a7e03361617f09d58f59a9db836ecac295571e45a6314e",
        "18356f2ba555c78df8c339d49dcd91cbf1e46ad22ea5093b1d4f8dc777dc4b8a",
        "5d418e9331819ef02e2d3abda411e76798022691fc59229b5827c75c5c1788a3",
        "46c4c923178acf98a9335791af273d4afd2d13e130e24672a753704ed854409f",
        "5427e53f96f464d1b90c816295b63ac9734eb86c7f7281d530890f125239ef31",
        "298294ca120f1d03e4774e2a601d398f9ecdf22775b97c614306aa3982e287a6",
    }
)

SECRET_PATTERNS = [
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*[\"'][^\"'\s$]{16,}[\"']"),
]
GOOGLE_ID = re.compile(
    r"(?:docs\.google\.com/(?:spreadsheets|document|presentation|forms)/d/|drive\.google\.com/"
    r"(?:file/d/|drive/folders/|open\?id=))[A-Za-z0-9_\-]{15,}"
)
EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+\-]{1,64}@([A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24})\b"
)
EMAIL_OK_DOMAINS = {"example.com", "example.org", "example.net"}
PHONE = re.compile(r"(?<![\d.])(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}(?![\d.])")
# Bare NANP: area code and exchange start 2-9, so unix timestamps (1...) and 0-padded IDs don't match.
# Not glued to letters, digits, #, /, -, _, a dot, or a bare ":"/"=" (CSS, minified code), so hashes,
# IDs, versions and big constants don't match either. "phone: 303..." (with a space) still does.
PHONE_BARE = re.compile(r"(?<![\w.#/\-:=])1?[2-9]\d{2}[2-9]\d{6}(?![\w.\-])")
INT_CONSTANTS = {"2147483647", "2147483648", "4294967295", "4294967296"}  # 2^31 and 2^32 edges
# International: + then 8-15 digits with optional single separators.
PHONE_INTL = re.compile(r"(?<![\w+])\+[1-9](?:[\s.\-]?\(?\d\)?){7,14}(?![\w.\-])")
OBF_AT = r"(?:\s*[\[({]\s*at\s*[\])}]\s*|\s+at\s+)"
OBF_DOT = r"(?:\s*[\[({]\s*dot\s*[\])}]\s*|\s+dot\s+|\.)"
OBFUSCATED_EMAIL = re.compile(
    rf"(?i)\b[a-z0-9._%+\-]{{1,64}}{OBF_AT}((?:[a-z0-9\-]{{1,63}}{OBF_DOT}){{1,8}}[a-z]{{2,24}})\b"
)
TLDS = {"com", "net", "org", "io", "co", "ai", "dev", "app", "us", "uk", "me", "info", "biz", "edu", "gov"}
WORD = re.compile(r"[a-z0-9]+")
INVISIBLE = dict.fromkeys(map(ord, "\u00ad\u200b\u200c\u200d\u2060\ufeff"))
# Common Cyrillic/Greek/Latin-extended letters that look like ASCII. NFKD doesn't fold these.
LOOKALIKES = str.maketrans(
    "\u0430\u0435\u043e\u0440\u0441\u0443\u0445\u0456\u0458\u0455\u0501\u04bb\u0261\u0251"
    "\u03bf\u03b1\u03bd\u03b9\u03ba\u03c1\u03c4\u0131",
    "aeopcyxijsdhgaoavikpti",
)


@dataclass(frozen=True)
class Finding:
    kind: str
    path: str
    line: int
    detail: str

    def __str__(self) -> str:
        return f"{self.kind:<15} {self.path}:{self.line}  {self.detail}"


def _email_ok(domain: str) -> bool:
    d = domain.lower()
    return d in EMAIL_OK_DOMAINS or d.endswith(".example") or d.endswith("users.noreply.github.com")


def _obfuscated_email_bad(m: re.Match) -> bool:
    raw = m.group(0).lower()
    if not re.search(r"\bdot\b|[\[({]\s*at\s*[\])}]", raw):
        return False  # plain "at example.com" is prose about a website, not an address
    labels = re.split(OBF_DOT, m.group(1).lower())
    if labels[-1] not in TLDS and labels[-1] != "example":
        return False
    return not _email_ok(".".join(labels))


def _phone_digits_ok(m: re.Match) -> bool:
    return 8 <= sum(c.isdigit() for c in m.group(0)) <= 15


def normalize(text: str) -> str:
    """Fold a line so lookalike spellings hash the same as the plain name."""
    text = unicodedata.normalize("NFKD", text.translate(INVISIBLE))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.casefold().translate(LOOKALIKES)


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _files(root: Path):
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.is_file():
            yield p, rel


def _profile_problem(rel: Path) -> str | None:
    posix = rel.as_posix()
    if posix.startswith("company/") and posix not in ALLOWED_COMPANY_FILES and rel.name != ".DS_Store":
        return "only company/_template and company/demo profiles may live here"
    if (
        rel.name.startswith("profile")
        and rel.suffix in (".yaml", ".yml")
        and posix not in ALLOWED_COMPANY_FILES
    ):
        return "filled company profiles belong in a private repo"
    return None


def scan(root: str | Path, blocked_hashes: frozenset[str] | set[str] = BLOCKED_NAME_HASHES):
    root = Path(root)
    findings: list[Finding] = []

    for path, rel in _files(root):
        problem = _profile_problem(rel)
        if problem:
            findings.append(Finding("company-folder", rel.as_posix(), 0, problem))
        binary_ok = rel.parts[0] in BINARY_OK_DIRS
        if path.stat().st_size > MAX_BYTES:
            if not binary_ok:
                findings.append(Finding("unscanned", rel.as_posix(), 0, "file over 2 MB"))
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            if not binary_ok:
                findings.append(Finding("unscanned", rel.as_posix(), 0, "binary or non-UTF-8 file"))
            continue
        for n, line in enumerate(text.splitlines(), 1):
            where = str(rel)
            for pat in SECRET_PATTERNS:
                if pat.search(line):
                    findings.append(Finding("secret", where, n, pat.pattern[:40]))
            if GOOGLE_ID.search(line):
                findings.append(Finding("google-id", where, n, "Google file ID"))
            for m in EMAIL.finditer(line):
                if not _email_ok(m.group(1)):
                    findings.append(Finding("email", where, n, "non-example email domain"))
            if any(_obfuscated_email_bad(m) for m in OBFUSCATED_EMAIL.finditer(line)):
                findings.append(Finding("email", where, n, "obfuscated non-example email"))
            if (
                PHONE.search(line)
                or any(m.group(0)[-10:] not in INT_CONSTANTS for m in PHONE_BARE.finditer(line))
                or any(_phone_digits_ok(m) for m in PHONE_INTL.finditer(line))
            ):
                findings.append(Finding("phone", where, n, "phone number"))
            words = WORD.findall(normalize(line))
            grams = words + [a + b for a, b in zip(words, words[1:], strict=False)]
            if any(_sha(g) in blocked_hashes for g in grams):
                findings.append(Finding("name", where, n, "blocked organization name"))
    return findings


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    findings = scan(root)
    for f in findings:
        print(f)
    print(f"guard: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
