"""Every module spec has the same sections, a parseable JSON Schema, and pinned references."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODULES = sorted(p for p in (ROOT / "modules").iterdir() if p.is_dir())
SECTIONS = (
    "## Problem",
    "## Native first",
    "## Trigger",
    "## Inputs and outputs",
    "## Steps",
    "## Failure handling",
    "## How it's measured",
)


def test_three_modules():
    assert [m.name for m in MODULES] == [
        "enrich-and-score",
        "pre-call-brief",
        "speed-to-lead-routing",
    ]


@pytest.mark.parametrize("mod", MODULES, ids=lambda p: p.name)
def test_spec_sections(mod):
    spec = (mod / "SPEC.md").read_text()
    for s in SECTIONS:
        assert s in spec, f"{mod.name} SPEC.md missing {s}"
    assert re.search(r"^Status: ", spec, re.M)
    assert (mod / "SETUP.md").exists()


@pytest.mark.parametrize("mod", MODULES, ids=lambda p: p.name)
def test_schema(mod):
    schema = json.loads((mod / "schema.json").read_text())
    assert schema["$schema"].endswith("draft/2020-12/schema")
    assert {"input", "output"} <= set(schema["$defs"])


def test_reference_links_are_pinned_to_commits():
    for mod in MODULES:
        for doc in ("SPEC.md", "SETUP.md"):
            text = (mod / doc).read_text()
            for url in re.findall(r"github\.com/mikegrowsgreens/[\w\-]+/tree/(\w+)", text):
                assert re.fullmatch(r"[0-9a-f]{40}", url), f"{mod.name}/{doc}: unpinned {url}"


REFERENCE_REPOS = ("lead-routing-crm-sync", "gtm-enrichment-demo")


def _text_files():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in {".md", ".py", ".json", ".yaml", ".js"} and ".venv" not in p.parts:
            if ".git" not in p.parts and p.name != "test_specs.py":
                yield p


@pytest.mark.parametrize("repo", REFERENCE_REPOS)
def test_reference_repo_pins_agree(repo):
    """Every link to a reference repo pins the same commit, and every short hash shown next to it matches."""
    full, short = set(), set()
    for p in _text_files():
        text = p.read_text(errors="ignore")
        full |= set(re.findall(rf"{repo}/(?:tree|blob|commit)/([0-9a-f]{{40}})", text))
        for line in text.splitlines():
            if repo in line:
                short |= set(re.findall(r"`([0-9a-f]{7})`", line))
    assert len(full) == 1, f"{repo} is pinned at more than one commit: {sorted(full)}"
    (sha,) = full
    assert all(sha.startswith(s) for s in short), f"{repo}: {sorted(short)} don't match {sha[:7]}"
