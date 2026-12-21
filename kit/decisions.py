"""kit export-decisions: what `kit check` decides for every stack, as JSON a website can read.

Nothing here decides anything. Every outcome comes from running `kit.check.check()` on a
synthetic profile for each combination of the answers a module looks at, then folding the
results into a small decision tree per module. A test resolves every allowed stack through
the JSON alone and compares it with `check()`, so the two can't drift.

Status labels, SPEC paths and metric query paths are the kit's own documents, listed below;
a test checks each label against the SPEC or metrics README wording it summarizes.
"""

from __future__ import annotations

import copy
import itertools
import json
from pathlib import Path

from kit import check as kc

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "company" / "demo" / "profile.yaml"
SCHEMA_VERSION = 1

STATUSES = ("Live-tested on a dev org", "Tested", "Syntax-checked", "Spec")

# Inputs a decision can depend on. Stack fields come straight from the profile; the rest are
# derived from it (definitions in DERIVED, implemented in derive()).
STACK = (
    "stack.crm",
    "stack.automation",
    "stack.routing_tool",
    "stack.enrichment_tool",
    "stack.conversation_intel",
    "stack.crm_ai",
    "stack.chat",
)
DERIVED = {
    "automation_first": (
        "First entry of stack.automation that is not 'none' (list order). 'none' if there is none, "
        "including an empty list. Only this tool is ever built on."
    ),
    "automation_none_with_tool": "true if stack.automation contains 'none' and has more than one entry.",
    "automation_has_salesforce_flow": "true if stack.automation contains 'salesforce_flow'.",
    "ai_ready": (
        "true if ai.approved_vendor is set and not 'none', ai.dpa_signed and ai.no_training are both "
        "true, and ai.field_allowlist is not empty. Only changes the pre-call brief's AI note."
    ),
}
AUTOMATION_TOOLS = sorted(kc.ENUMS["stack.automation"] - {"none"})
DOMAIN: dict[str, list] = {
    "stack.crm": sorted(kc.ENUMS["stack.crm"]),
    "stack.routing_tool": sorted(kc.ENUMS["stack.routing_tool"]),
    "stack.enrichment_tool": sorted(kc.ENUMS["stack.enrichment_tool"]),
    "stack.conversation_intel": sorted(kc.ENUMS["stack.conversation_intel"]),
    "stack.crm_ai": sorted(kc.ENUMS["stack.crm_ai"]),
    "stack.chat": sorted(kc.ENUMS["stack.chat"]),
    "automation_first": ["none", *AUTOMATION_TOOLS],
    "automation_none_with_tool": [False, True],
    "automation_has_salesforce_flow": [False, True],
    "ai_ready": [False, True],
}
# The inputs each module's decision can read, from kit/check.py (_routing, _enrich, _brief,
# _build_on, _ai_note). If check.py starts reading another field, the parity test fails.
DEPENDS = {
    "speed-to-lead-routing": ("stack.routing_tool", "stack.crm", "automation_first"),
    "enrich-and-score": ("stack.enrichment_tool", "stack.crm", "automation_first"),
    "pre-call-brief": (
        "stack.crm_ai",
        "stack.conversation_intel",
        "stack.chat",
        "stack.crm",
        "automation_first",
        "ai_ready",
    ),
}
# Warnings from _contradictions that depend on the stack alone (the pilot and ai.* ones don't).
WARNING_DEPENDS = ("stack.crm", "stack.crm_ai", "automation_none_with_tool", "automation_has_salesforce_flow")

SF = "playbook/metrics/salesforce/"
HS = "playbook/metrics/hubspot/"
METRICS_STATUS = {"salesforce": "Live-tested on a dev org", "hubspot": "Syntax-checked"}
METRICS_STATUS_SOURCE = "playbook/metrics/README.md"
# Per module, the queries for what its SPEC's "How it's measured" section counts.
METRICS = {
    "speed-to-lead-routing": {  # median minutes to first human touch, % under 5, never touched
        "salesforce": [
            SF + "01_leads_created.soql",
            SF + "02_first_human_touch.soql",
            SF + "02b_first_human_touch_converted.soql",
        ],
        "hubspot": [HS + "01_contacts_created.json"],
    },
    "enrich-and-score": {  # meetings and opportunities by tier
        "salesforce": [
            SF + "03_meetings_booked.soql",
            SF + "03b_meetings_booked_converted.soql",
            SF + "05_leads_to_opportunity.soql",
        ],
        "hubspot": [HS + "02_meetings.json", HS + "03_deals_created.json"],
    },
    "pre-call-brief": {  # held rate with a brief vs without
        "salesforce": [SF + "04_meetings_held.soql", SF + "04b_meetings_held_converted.soql"],
        "hubspot": [HS + "02_meetings.json"],
    },
}
# Status of what the kit ships for each module, from its SPEC status line (quoted in the export).
ARTIFACTS = {
    "speed-to-lead-routing": [
        {"name": "Reference build: Salesforce writer", "status": "Live-tested on a dev org"},
        {"name": "Reference build: HubSpot writer", "status": "Tested"},
    ],
    "enrich-and-score": [
        {"name": "Reference build", "status": "Tested"},
        {"name": "Clay recipe", "path": "modules/enrich-and-score/clay-recipe.md", "status": "Spec"},
    ],
    "pre-call-brief": [
        {"name": "n8n reference", "path": kc.BRIEF_REF, "status": "Tested"},
    ],
}
MODULE_STATUS = {
    "speed-to-lead-routing": "Live-tested on a dev org",
    "enrich-and-score": "Tested",
    "pre-call-brief": "Tested",
}


def spec_path(module: str) -> str:
    return f"modules/{module}/SPEC.md"


def spec_status_line(module: str) -> str:
    for line in (ROOT / spec_path(module)).read_text().splitlines():
        if line.startswith("Status:"):
            return line.removeprefix("Status:").replace("**", "").strip()
    raise ValueError(f"{spec_path(module)}: no Status line")


def derive(profile: dict) -> dict:
    """The resolver's view of a profile: stack fields plus the derived inputs."""
    tools = kc._get(profile, "stack.automation") or []
    tools = tools if isinstance(tools, list) else []
    vendor = kc._get(profile, "ai.approved_vendor")
    out = {f: kc._get(profile, f) for f in STACK}
    out["automation_first"] = next((t for t in tools if t != "none" and t in AUTOMATION_TOOLS), "none")
    out["automation_none_with_tool"] = "none" in tools and len(tools) > 1
    out["automation_has_salesforce_flow"] = "salesforce_flow" in tools
    out["ai_ready"] = (
        not kc._unanswered(vendor)
        and vendor != "none"
        and kc._get(profile, "ai.dpa_signed") is True
        and kc._get(profile, "ai.no_training") is True
        and bool(kc._get(profile, "ai.field_allowlist"))
    )
    return out


def set_ai_ready(profile: dict, ready: bool) -> None:
    ai = profile["ai"]
    if ready:
        ai.update(approved_vendor="approved-vendor", dpa_signed=True, no_training=True)
        ai["field_allowlist"] = ai["field_allowlist"] or ["account_name"]
    else:
        ai.update(approved_vendor="none", dpa_signed=False, no_training=False)


def _profile_for(values: dict, base: dict) -> dict:
    """A complete synthetic profile whose derived inputs equal `values` (for the given keys)."""
    p = copy.deepcopy(base)
    for k, v in values.items():
        if k.startswith("stack."):
            p["stack"][k.split(".")[1]] = v
    tools: list[str] = []
    if values.get("automation_first", "none") != "none":
        tools.append(values["automation_first"])
    if values.get("automation_has_salesforce_flow") and "salesforce_flow" not in tools:
        tools.append("salesforce_flow")
    if values.get("automation_none_with_tool"):
        tools = tools or ["none"]
        tools.append("none")
    p["stack"]["automation"] = tools
    set_ai_ready(p, values.get("ai_ready", False))
    return p


def _intern(table: list, value) -> int:
    if value not in table:
        table.append(value)
    return table.index(value)


def _tree(rows: list[tuple[dict, int]], order: tuple[str, ...]):
    leaves = {leaf for _, leaf in rows}
    if len(leaves) == 1:
        return leaves.pop()
    field, rest = order[0], order[1:]
    branches = {}
    for value in DOMAIN[field]:
        sub = [(r, leaf) for r, leaf in rows if r[field] == value]
        branches[_key(value)] = _tree(sub, rest)
    if len({json.dumps(b, sort_keys=True) for b in branches.values()}) == 1:
        return next(iter(branches.values()))  # field doesn't matter here
    return {"on": field, "branches": branches}


def _size(node) -> int:
    return 1 if isinstance(node, int) else 1 + sum(_size(b) for b in node["branches"].values())


def _smallest_tree(rows: list[tuple[dict, int]], fields: tuple[str, ...]):
    best = None
    for order in itertools.permutations(fields):
        t = _tree(rows, order)
        if best is None or _size(t) < _size(best):
            best = t
    return best


def _key(value) -> str:
    return json.dumps(value) if isinstance(value, bool) else str(value)


def _rows(fields: tuple[str, ...], base: dict):
    for combo in itertools.product(*(DOMAIN[f] for f in fields)):
        values = dict(zip(fields, combo, strict=True))
        profile = _profile_for(values, base)
        assert {k: derive(profile)[k] for k in fields} == values, values
        yield values, profile


def build(base: dict | None = None) -> dict:
    base = base or kc.load_profile(DEMO)
    outcomes: list[dict] = []
    modules = []
    for name in kc.MODULES:
        fields = DEPENDS[name]
        rows = []
        for values, profile in _rows(fields, base):
            m = next(m for m in kc.check(profile).modules if m.name == name)
            leaf = {"decision": m.path, "how": m.how, "reference": m.reference, "notes": m.notes}
            rows.append((values, _intern(outcomes, leaf)))
        modules.append(
            {
                "name": name,
                "spec": spec_path(name),
                "status": MODULE_STATUS[name],
                "status_line": spec_status_line(name),
                "artifacts": ARTIFACTS[name],
                "metrics": {
                    crm: [{"path": p, "status": METRICS_STATUS[crm]} for p in METRICS[name].get(crm, [])]
                    for crm in DOMAIN["stack.crm"]
                },
                "decide": _smallest_tree(rows, fields),
            }
        )
    warning_sets: list[list[str]] = []
    wrows = []
    for values, profile in _rows(WARNING_DEPENDS, base):
        warns = [w for w in kc.check(profile).warnings if w.startswith("stack.")]
        wrows.append((values, _intern(warning_sets, warns)))
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_by": "kit export-decisions (from kit/check.py)",
        "how_to_resolve": (
            "Compute the inputs for a stack (stack.* as answered, the rest per 'derived'). For a module, "
            "start at its 'decide' node: while it is an object, take branches[str(inputs[node.on])] "
            "(booleans as 'true'/'false'); the integer you reach indexes 'outcomes'. 'warnings.decide' "
            "works the same way and indexes 'warnings.sets'. Covers answered stacks only: an unanswered "
            "field makes kit check say 'unknown'."
        ),
        "statuses": list(STATUSES),
        "inputs": {
            "stack.crm": DOMAIN["stack.crm"],
            "stack.automation": {"list": True, "values": sorted(kc.ENUMS["stack.automation"])},
            **{f: DOMAIN[f] for f in STACK if f not in ("stack.crm", "stack.automation")},
        },
        "derived": DERIVED,
        "metrics_status_source": METRICS_STATUS_SOURCE,
        "modules": modules,
        "outcomes": outcomes,
        "warnings": {
            "note": "Contradictions kit check reports from the stack alone; they never change a decision.",
            "decide": _smallest_tree(wrows, WARNING_DEPENDS),
            "sets": warning_sets,
        },
    }


def resolve(export: dict, inputs: dict) -> dict:
    """Walk the JSON the way the site does. `inputs` is derive(profile)."""

    def walk(node):
        while isinstance(node, dict):
            node = node["branches"][_key(inputs[node["on"]])]
        return node

    return {
        "modules": {m["name"]: export["outcomes"][walk(m["decide"])] for m in export["modules"]},
        "warnings": export["warnings"]["sets"][walk(export["warnings"]["decide"])],
    }


def dumps(export: dict) -> str:
    return json.dumps(export, indent=2, ensure_ascii=False) + "\n"
