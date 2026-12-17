"""Validate a company profile, list what is still unanswered, and say for each module
whether to configure something the company already owns or build it.

Order of preference is always: native CRM feature, then a tool the company already
owns, then build on the company's automation platform, then a reference build."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

TODO = "TODO"

MODULES = ("speed-to-lead-routing", "enrich-and-score", "pre-call-brief")

ENUMS: dict[str, set[str]] = {
    "company.motion": {"inbound", "outbound", "plg", "mixed"},
    "stack.crm": {"salesforce", "hubspot", "other"},
    "stack.automation": {"workato", "tray", "zapier", "n8n", "salesforce_flow", "clay", "none"},
    "stack.routing_tool": {"leandata", "chili_piper", "crm_native", "none"},
    "stack.enrichment_tool": {"clay", "zoominfo", "apollo", "clearbit", "none"},
    "stack.conversation_intel": {"gong", "chorus", "none"},
    "stack.crm_ai": {"agentforce", "hubspot_breeze", "none"},
    "stack.chat": {"slack", "teams"},
    "pilot.module": set(MODULES),
}
NUMBERS = {"company.headcount", "ai.retention_days", "pilot.baseline_weeks"}
BOOLS = {"ai.dpa_signed", "ai.no_training", "pilot.holdout_agreed"}
LISTS = {
    "stack.automation",
    "icp.segments",
    "icp.regions",
    "icp.target_titles",
    "ai.field_allowlist",
}
SECTIONS = ("company", "stack", "icp", "owners", "approvers", "ai", "pilot")
# Every question in company/_template/profile.yaml. A test keeps the two in sync.
FIELDS = (
    "company.name", "company.headcount", "company.motion",
    "stack.crm", "stack.automation", "stack.routing_tool", "stack.enrichment_tool",
    "stack.conversation_intel", "stack.crm_ai", "stack.chat",
    "icp.segments", "icp.regions", "icp.target_titles",
    "owners.revops", "owners.sales_leader", "owners.it_security", "owners.data_owner",
    "approvers.automation_changes", "approvers.ai_vendor",
    "ai.approved_vendor", "ai.dpa_signed", "ai.no_training", "ai.field_allowlist",
    "ai.retention_days",
    "pilot.module", "pilot.baseline_weeks", "pilot.holdout_agreed",
)  # fmt: skip

PRETTY = {
    "workato": "Workato",
    "tray": "Tray",
    "zapier": "Zapier",
    "n8n": "n8n",
    "salesforce_flow": "Salesforce Flow",
    "clay": "Clay",
    "leandata": "LeanData",
    "chili_piper": "Chili Piper",
    "zoominfo": "ZoomInfo",
    "apollo": "Apollo",
    "clearbit": "Clearbit",
    "gong": "Gong",
    "chorus": "Chorus",
    "agentforce": "Agentforce",
    "hubspot_breeze": "HubSpot Breeze",
}

ROUTING_REF = "github.com/mikegrowsgreens/lead-routing-crm-sync"
ENRICH_REF = "github.com/mikegrowsgreens/gtm-enrichment-demo"
BRIEF_REF = "modules/pre-call-brief/n8n/pre-call-brief.workflow.json"


@dataclass
class Module:
    name: str
    path: str  # native | build | unknown
    how: str
    reference: str = ""
    notes: str = ""


@dataclass
class Report:
    todos: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)  # contradictions; shown, never block
    modules: list[Module] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.todos and not self.errors


def load_profile(path: str | Path) -> dict:
    data = yaml.safe_load(Path(path).read_text())
    if not isinstance(data, dict):
        raise ValueError(f"{path}: a profile must be a YAML mapping")
    return data


def _unanswered(value) -> bool:
    return value is None or value == TODO or value == []


def _walk(node: dict, prefix: str = ""):
    for key, value in node.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            yield from _walk(value, path + ".")
        else:
            yield path, value


def _get(profile: dict, dotted: str):
    node = profile
    for key in dotted.split("."):
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def _validate(profile: dict, report: Report) -> None:
    for section in SECTIONS:
        if not isinstance(profile.get(section), dict):
            report.errors.append(f"{section}: missing section")
    present = dict(_walk(profile))
    for path in FIELDS:
        section = path.split(".")[0]
        if path not in present and isinstance(profile.get(section), dict):
            report.errors.append(f"{path}: missing (copy it from the template)")
    for path in present:
        if path not in FIELDS and path.split(".")[0] in SECTIONS:
            report.errors.append(f"{path}: unknown field (typo?)")
    for path, value in present.items():
        if _unanswered(value):
            report.todos.append(path)
            continue
        if path in LISTS:
            if not isinstance(value, list):
                report.errors.append(f"{path}: must be a list")
                continue
            allowed = ENUMS.get(path)
            if allowed:
                bad = [v for v in value if v not in allowed]
                if bad:
                    report.errors.append(f"{path}: unknown value(s) {bad}; allowed {sorted(allowed)}")
        elif path in ENUMS and value not in ENUMS[path]:
            report.errors.append(f"{path}: unknown value {value!r}; allowed {sorted(ENUMS[path])}")
        elif path in NUMBERS and (isinstance(value, bool) or not isinstance(value, int)):
            report.errors.append(f"{path}: must be a number")
        elif path in BOOLS and not isinstance(value, bool):
            report.errors.append(f"{path}: must be true or false")


def _automation(profile: dict) -> list[str]:
    tools = _get(profile, "stack.automation") or []
    if not isinstance(tools, list):
        return []
    return [t for t in tools if t != "none" and t in ENUMS["stack.automation"]]


def _build_on(profile: dict, crm: str, reference: str) -> str:
    tools = _automation(profile)
    if tools:
        return f"Build on {PRETTY[tools[0]]} from the SPEC (the company already owns it)."
    if crm == "other":
        return "Spec only: no reference build for this CRM. Implement the SPEC on whatever IT approves."
    return (
        f"Reference build ({reference}). Needs IT sign-off on where it runs, "
        "a service account and a kill switch before it touches the CRM."
    )


def _routing(profile: dict) -> Module:
    name = "speed-to-lead-routing"
    tool = _get(profile, "stack.routing_tool")
    crm = _get(profile, "stack.crm")
    if _unanswered(tool) or _unanswered(crm):
        return Module(name, "unknown", "Answer stack.routing_tool and stack.crm first.")
    if tool in ("leandata", "chili_piper"):
        return Module(name, "native", f"Configure {PRETTY[tool]} routing. Build nothing.")
    if tool == "crm_native":
        return Module(
            name,
            "native",
            "Configure CRM assignment rules first. Build only the gaps "
            "(account matching, dedupe) and only after the baseline.",
        )
    return Module(name, "build", _build_on(profile, crm, "lead-routing-crm-sync"), ROUTING_REF)


def _enrich(profile: dict) -> Module:
    name = "enrich-and-score"
    tool = _get(profile, "stack.enrichment_tool")
    crm = _get(profile, "stack.crm")
    if _unanswered(tool) or _unanswered(crm):
        return Module(name, "unknown", "Answer stack.enrichment_tool and stack.crm first.")
    if tool == "clay":
        return Module(
            name,
            "native",
            "Configure a Clay table from modules/enrich-and-score/clay-recipe.md.",
            ENRICH_REF,
        )
    if tool != "none":
        return Module(
            name,
            "native",
            f"Use {PRETTY[tool]} for firmographics; score in the CRM with a reason field.",
            ENRICH_REF,
        )
    return Module(name, "build", _build_on(profile, crm, "gtm-enrichment-demo"), ENRICH_REF)


def _ai_note(profile: dict, native: bool) -> str:
    vendor = _get(profile, "ai.approved_vendor")
    ready = (
        not _unanswered(vendor)
        and vendor != "none"
        and _get(profile, "ai.dpa_signed") is True
        and _get(profile, "ai.no_training") is True
        and bool(_get(profile, "ai.field_allowlist"))
    )
    if ready:
        return "AI summary: allowed, on the field allowlist only."
    tail = "That includes the vendor's built-in AI features." if native else "Brief stays template-only."
    return f"AI summary: off until the legal-and-security AI checklist passes. {tail}"


def _brief(profile: dict) -> Module:
    name = "pre-call-brief"
    crm_ai = _get(profile, "stack.crm_ai")
    ci = _get(profile, "stack.conversation_intel")
    chat = _get(profile, "stack.chat")
    if _unanswered(crm_ai) or _unanswered(ci) or _unanswered(chat):
        return Module(name, "unknown", "Answer stack.crm_ai, stack.conversation_intel and stack.chat.")
    native = crm_ai != "none" or ci != "none"
    notes = [_ai_note(profile, native)]
    if chat == "teams":
        notes.append("Post to a Teams channel instead of Slack; same read-only rule.")
    if crm_ai != "none":
        return Module(name, "native", f"Turn on {PRETTY[crm_ai]} meeting prep.", notes=" ".join(notes))
    if ci != "none":
        return Module(name, "native", f"Use {PRETTY[ci]} meeting prep.", notes=" ".join(notes))
    how = _build_on(profile, _get(profile, "stack.crm"), "the n8n reference")
    return Module(name, "build", how, BRIEF_REF, " ".join(notes))


CRM_AI_FOR = {"agentforce": "salesforce", "hubspot_breeze": "hubspot"}


def _contradictions(profile: dict, modules: list[Module]) -> list[str]:
    """Answers that are each valid but can't all be true together."""
    out = []
    crm = _get(profile, "stack.crm")
    tools = _get(profile, "stack.automation")
    tools = tools if isinstance(tools, list) else []
    if "none" in tools and len(tools) > 1:
        out.append("stack.automation: lists 'none' alongside a tool; pick one")
    if "salesforce_flow" in tools and crm in ("hubspot", "other"):
        out.append(f"stack.automation: salesforce_flow needs Salesforce, but stack.crm is {crm}")
    crm_ai = _get(profile, "stack.crm_ai")
    if crm_ai in CRM_AI_FOR and crm in ENUMS["stack.crm"] and CRM_AI_FOR[crm_ai] != crm:
        out.append(f"stack.crm_ai: {crm_ai} runs inside {CRM_AI_FOR[crm_ai]}, but stack.crm is {crm}")
    pilot = _get(profile, "pilot.module")
    chosen = next((m for m in modules if m.name == pilot), None)
    if chosen and chosen.path == "build" and tools and not _automation(profile):
        out.append(
            f"pilot.module: {pilot} needs a build, but stack.automation is none; "
            "agree hosting with IT before the pilot, or pick a native module"
        )
    if _get(profile, "ai.approved_vendor") == "none":
        claimed = [f for f in ("ai.dpa_signed", "ai.no_training") if _get(profile, f) is True]
        if claimed:
            out.append(f"{', '.join(claimed)}: true, but ai.approved_vendor is none")
    return out


def check(profile: dict) -> Report:
    report = Report()
    _validate(profile, report)
    report.modules = [_routing(profile), _enrich(profile), _brief(profile)]
    report.warnings = _contradictions(profile, report.modules)
    return report
