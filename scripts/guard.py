#!/usr/bin/env python3
"""Repo guard. Fails if anything that must never be public lands in this kit:

- secrets (cloud keys, chat tokens, private keys, key=value secrets)
- Google Doc/Sheet/Drive IDs
- real email addresses (only .example / example.com domains pass) and phone numbers
- blocked organization names (stored as SHA-256 hashes so the names never appear here)
- any company/ folder other than _template and demo (filled profiles live in a private repo)

Usage: python scripts/guard.py [root]   exit 0 clean, 1 findings
"""

from __future__ import annotations

import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}
ALLOWED_COMPANY_FILES = {"company/_template/profile.yaml", "company/demo/profile.yaml"}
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
WORD = re.compile(r"[a-z0-9]+")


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
            if PHONE.search(line):
                findings.append(Finding("phone", where, n, "phone number"))
            words = WORD.findall(line.lower())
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
