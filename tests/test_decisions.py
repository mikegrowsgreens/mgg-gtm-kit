"""kit export-decisions: the JSON must say exactly what `kit check` says, for every stack."""

import copy
import itertools
import json
import random
from pathlib import Path

import pytest

from kit import check as kc
from kit import decisions as kd
from kit.cli import main

ROOT = Path(__file__).resolve().parent.parent
BASE = kc.load_profile(kd.DEMO)
SINGLE = [f for f in kd.STACK if f != "stack.automation"]
AUTOMATION = sorted(kc.ENUMS["stack.automation"])


@pytest.fixture(scope="module")
def export():
    # Round-trip through JSON text so the test reads what the site reads.
    return json.loads(kd.dumps(kd.build()))


def expected(profile):
    report = kc.check(profile)
    return {
        "modules": {
            m.name: {"decision": m.path, "how": m.how, "reference": m.reference, "notes": m.notes}
            for m in report.modules
        },
        "warnings": [w for w in report.warnings if w.startswith("stack.")],
    }


def assert_parity(export, profile):
    got = kd.resolve(export, kd.derive(profile))
    want = expected(profile)
    assert got == want, (profile["stack"], profile["ai"])


def stack_profiles(automation_lists):
    """Every combination of the single-value stack fields and AI readiness, for each automation list."""
    p = copy.deepcopy(BASE)
    for automation in automation_lists:
        p["stack"]["automation"] = list(automation)
        for combo in itertools.product(*(sorted(kc.ENUMS[f]) for f in SINGLE)):
            for f, v in zip(SINGLE, combo, strict=True):
                p["stack"][f.split(".")[1]] = v
            for ready in (False, True):
                kd.set_ai_ready(p, ready)
                yield p


def test_parity_every_stack(export):
    # All 2160 single-field and AI combinations x all 128 automation subsets (in template order).
    subsets = [s for n in range(len(AUTOMATION) + 1) for s in itertools.combinations(AUTOMATION, n)]
    n = 0
    for p in stack_profiles(subsets):
        assert_parity(export, p)
        n += 1
    assert n == 2160 * 128


def test_parity_automation_order_and_duplicates(export):
    # Order decides which tool gets built on; a seeded sample of orderings, repeats and 'none' placement.
    rng = random.Random(20261221)
    p = copy.deepcopy(BASE)
    for _ in range(20000):
        p["stack"]["automation"] = [rng.choice(AUTOMATION) for _ in range(rng.randint(0, 5))]
        for f in SINGLE:
            p["stack"][f.split(".")[1]] = rng.choice(sorted(kc.ENUMS[f]))
        kd.set_ai_ready(p, rng.random() < 0.5)
        assert_parity(export, p)


@pytest.mark.parametrize(
    "automation",
    [[], ["none"], ["none", "none"], ["none", "n8n"], ["n8n", "none"], ["zapier", "workato"],
     ["workato", "zapier"], ["salesforce_flow"], ["clay"], AUTOMATION, AUTOMATION[::-1]],
)  # fmt: skip
@pytest.mark.parametrize("crm", ["salesforce", "hubspot", "other"])
def test_parity_edge_cases(export, automation, crm):
    for p in stack_profiles([automation]):
        p["stack"]["crm"] = crm
        assert_parity(export, p)


@pytest.mark.parametrize(
    "ai",
    [
        {"approved_vendor": "none", "dpa_signed": True, "no_training": True},
        {"approved_vendor": "approved-vendor", "dpa_signed": False, "no_training": True},
        {"approved_vendor": "approved-vendor", "dpa_signed": True, "no_training": False},
        {
            "approved_vendor": "approved-vendor",
            "dpa_signed": True,
            "no_training": True,
            "field_allowlist": [],
        },
        {"approved_vendor": "TODO", "dpa_signed": True, "no_training": True},
        {"approved_vendor": "approved-vendor", "dpa_signed": "yes", "no_training": True},
    ],
)
def test_parity_ai_readiness_edges(export, ai):
    p = copy.deepcopy(BASE)
    kd.set_ai_ready(p, True)
    p["ai"].update(ai)
    grid = itertools.product(["gong", "none"], ["agentforce", "none"], ["salesforce", "other"])
    for ci, crm_ai, crm in grid:
        p["stack"].update(conversation_intel=ci, crm_ai=crm_ai, crm=crm, automation=[])
        assert_parity(export, p)


def test_demo_profile_matches_readme_example(export):
    got = kd.resolve(export, kd.derive(BASE))["modules"]
    assert got["speed-to-lead-routing"]["how"].startswith("Build on Workato")
    assert got["pre-call-brief"]["how"] == "Use Gong meeting prep."


def test_export_is_deterministic():
    assert kd.dumps(kd.build()) == kd.dumps(kd.build())


def test_every_outcome_and_branch_is_reachable(export):
    used = set()

    def walk(node):
        if isinstance(node, int):
            used.add(node)
            return
        assert node["on"] in kd.DOMAIN
        assert set(node["branches"]) == {kd._key(v) for v in kd.DOMAIN[node["on"]]}
        for b in node["branches"].values():
            walk(b)

    for m in export["modules"]:
        walk(m["decide"])
    assert used == set(range(len(export["outcomes"])))
    assert {o["decision"] for o in export["outcomes"]} <= {"native", "build"}


# --- statuses and paths come from the kit's own documents -------------------------------


def test_module_metadata(export):
    assert [m["name"] for m in export["modules"]] == list(kc.MODULES)
    assert export["statuses"] == ["Live-tested on a dev org", "Tested", "Syntax-checked", "Spec"]
    for m in export["modules"]:
        assert (ROOT / m["spec"]).is_file()
        assert m["status"] in kd.STATUSES
        assert m["status_line"]
        for a in m["artifacts"]:
            assert a["status"] in kd.STATUSES
            if "path" in a:
                assert (ROOT / a["path"]).is_file()
        assert set(m["metrics"]) == set(kc.ENUMS["stack.crm"])
        assert m["metrics"]["other"] == []
        for crm in ("salesforce", "hubspot"):
            assert m["metrics"][crm], (m["name"], crm)
            for q in m["metrics"][crm]:
                assert (ROOT / q["path"]).is_file(), q
                assert q["path"].startswith(f"playbook/metrics/{crm}/")
                assert q["status"] == kd.METRICS_STATUS[crm]


def test_status_labels_match_the_docs_they_summarize():
    routing = kd.spec_status_line("speed-to-lead-routing")
    assert "Salesforce writer also ran against a Developer Edition org" in routing
    assert "HubSpot writer has not run against a live account" in routing
    assert "mocked CRM responses" in routing
    enrich = kd.spec_status_line("enrich-and-score")
    assert "tested on synthetic data" in enrich
    assert "Clay recipe has not been built" in enrich
    brief = kd.spec_status_line("pre-call-brief")
    assert "passed n8n's workflow validator and the safety tests" in brief
    assert "never been deployed" in brief
    metrics = (ROOT / kd.METRICS_STATUS_SOURCE).read_text()
    assert "the Salesforce queries ran against a Salesforce Developer Edition org" in metrics
    assert "The HubSpot bodies are syntax-checked only" in metrics


# --- CLI ----------------------------------------------------------------------------------


def test_cli_writes_file(tmp_path, capsys):
    out = tmp_path / "decisions.json"
    assert main(["export-decisions", "-o", str(out)]) == 0
    assert json.loads(out.read_text())["schema_version"] == kd.SCHEMA_VERSION


def test_cli_stdout(capsys):
    assert main(["export-decisions"]) == 0
    assert json.loads(capsys.readouterr().out)["modules"][0]["name"] == "speed-to-lead-routing"
