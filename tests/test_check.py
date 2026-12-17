"""kit check: validate a company profile, list TODOs, recommend native vs build per module."""

from pathlib import Path

import pytest
import yaml

from kit.check import check, load_profile
from kit.cli import main

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "company" / "_template" / "profile.yaml"
DEMO = ROOT / "company" / "demo" / "profile.yaml"


def complete_profile(**overrides):
    """A fully answered synthetic profile. Overrides use dotted keys."""
    p = load_profile(DEMO)
    for dotted, value in overrides.items():
        node = p
        *parents, leaf = dotted.split(".")
        for key in parents:
            node = node[key]
        node[leaf] = value
    return p


def module(report, name):
    return next(m for m in report.modules if m.name == name)


# --- template and demo ------------------------------------------------------


def test_demo_profile_passes_clean():
    report = check(load_profile(DEMO))
    assert report.errors == []
    assert report.todos == []
    assert report.ok


def test_template_lists_every_todo():
    report = check(load_profile(TEMPLATE))
    assert report.errors == []
    # Every leaf in the template is unanswered, so every leaf path shows up.
    raw = yaml.safe_load(TEMPLATE.read_text())

    def leaves(node, prefix=""):
        for k, v in node.items():
            path = f"{prefix}{k}"
            if isinstance(v, dict):
                yield from leaves(v, path + ".")
            elif v == "TODO" or v == [] or v is None:
                yield path

    expected = set(leaves(raw))
    assert expected, "template should have TODOs"
    assert set(report.todos) == expected
    assert not report.ok


def test_template_still_reports_modules_as_unknown():
    report = check(load_profile(TEMPLATE))
    assert {m.name for m in report.modules} == {
        "speed-to-lead-routing",
        "enrich-and-score",
        "pre-call-brief",
    }
    assert all(m.path == "unknown" for m in report.modules)


# --- two different stacks give different answers ----------------------------


def test_salesforce_workato_stack():
    p = complete_profile(
        **{
            "stack.crm": "salesforce",
            "stack.automation": ["workato"],
            "stack.routing_tool": "none",
            "stack.enrichment_tool": "none",
            "stack.crm_ai": "none",
            "stack.conversation_intel": "none",
        }
    )
    report = check(p)
    assert report.ok
    routing = module(report, "speed-to-lead-routing")
    assert routing.path == "build"
    assert "workato" in routing.how.lower()
    assert "lead-routing-crm-sync" in routing.reference
    enrich = module(report, "enrich-and-score")
    assert enrich.path == "build"
    assert "workato" in enrich.how.lower()
    brief = module(report, "pre-call-brief")
    assert brief.path == "build"


def test_hubspot_native_stack():
    p = complete_profile(
        **{
            "stack.crm": "hubspot",
            "stack.automation": ["none"],
            "stack.routing_tool": "chili_piper",
            "stack.enrichment_tool": "clay",
            "stack.crm_ai": "hubspot_breeze",
            "stack.conversation_intel": "gong",
        }
    )
    report = check(p)
    assert report.ok
    assert module(report, "speed-to-lead-routing").path == "native"
    assert "chili piper" in module(report, "speed-to-lead-routing").how.lower()
    assert module(report, "enrich-and-score").path == "native"
    assert "clay" in module(report, "enrich-and-score").how.lower()
    brief = module(report, "pre-call-brief")
    assert brief.path == "native"
    assert "breeze" in brief.how.lower()


def test_crm_native_assignment_rules_is_native_first():
    p = complete_profile(**{"stack.routing_tool": "crm_native"})
    routing = module(check(p), "speed-to-lead-routing")
    assert routing.path == "native"
    assert "assignment rules" in routing.how.lower()


def test_no_automation_tool_falls_back_to_reference_build():
    p = complete_profile(
        **{"stack.automation": ["none"], "stack.routing_tool": "none", "stack.crm": "hubspot"}
    )
    routing = module(check(p), "speed-to-lead-routing")
    assert routing.path == "build"
    assert "reference build" in routing.how.lower()
    assert "it" in routing.how.lower()  # hosting needs IT sign-off


def test_unsupported_crm_is_spec_only():
    p = complete_profile(**{"stack.crm": "other", "stack.routing_tool": "none", "stack.automation": ["none"]})
    routing = module(check(p), "speed-to-lead-routing")
    assert routing.path == "build"
    assert "spec only" in routing.how.lower()


# --- AI gate on the pre-call brief ------------------------------------------


def test_ai_summary_off_until_legal_checklist_passes():
    p = complete_profile(**{"ai.dpa_signed": False})
    brief = module(check(p), "pre-call-brief")
    assert "ai summary: off" in brief.notes.lower()


def test_ai_summary_allowed_when_checklist_complete():
    p = complete_profile(
        **{
            "ai.approved_vendor": "approved-llm",
            "ai.dpa_signed": True,
            "ai.no_training": True,
            "ai.field_allowlist": ["account_name", "segment"],
        }
    )
    brief = module(check(p), "pre-call-brief")
    assert "ai summary: allowed" in brief.notes.lower()


def test_teams_chat_changes_brief_destination():
    p = complete_profile(**{"stack.chat": "teams"})
    brief = module(check(p), "pre-call-brief")
    assert "teams" in brief.notes.lower()


# --- validation errors ------------------------------------------------------


def test_unknown_enum_value_is_an_error():
    p = complete_profile(**{"stack.crm": "spreadsheet"})
    report = check(p)
    assert any("stack.crm" in e for e in report.errors)
    assert not report.ok


def test_headcount_must_be_a_number():
    p = complete_profile(**{"company.headcount": "lots"})
    assert any("company.headcount" in e for e in check(p).errors)


def test_missing_section_is_an_error():
    p = complete_profile()
    del p["ai"]
    assert any("ai" in e for e in check(p).errors)


def test_missing_field_is_an_error_not_complete():
    p = complete_profile()
    del p["stack"]["crm"]
    report = check(p)
    assert any("stack.crm" in e and "missing" in e for e in report.errors)
    assert not report.ok


def test_misspelled_field_is_flagged():
    p = complete_profile()
    p["stack"]["crn"] = p["stack"].pop("crm")
    errors = check(p).errors
    assert any("stack.crn" in e for e in errors)
    assert any("stack.crm" in e for e in errors)


def test_fields_list_matches_template():
    from kit.check import FIELDS, _walk

    assert set(FIELDS) == {path for path, _ in _walk(load_profile(TEMPLATE))}


def test_pilot_module_must_be_a_known_module():
    p = complete_profile(**{"pilot.module": "everything"})
    assert any("pilot.module" in e for e in check(p).errors)


# --- CLI --------------------------------------------------------------------


def test_cli_exit_codes(tmp_path, capsys):
    assert main(["check", str(DEMO)]) == 0
    assert main(["check", str(TEMPLATE)]) == 1
    out = capsys.readouterr().out
    assert "TODO" in out
    bad = tmp_path / "bad.yaml"
    bad.write_text("company: [unclosed\n")
    assert main(["check", str(bad)]) == 2


def test_cli_prints_module_table(capsys):
    main(["check", str(DEMO)])
    out = capsys.readouterr().out
    for name in ("speed-to-lead-routing", "enrich-and-score", "pre-call-brief"):
        assert name in out


def test_load_profile_rejects_non_mapping(tmp_path):
    f = tmp_path / "list.yaml"
    f.write_text("- a\n- b\n")
    with pytest.raises(ValueError):
        load_profile(f)


# --- contradictory stack combos (warnings, not errors) ----------------------


def warned(report, *needles):
    return any(all(n in w for n in needles) for w in report.warnings)


def test_demo_profile_has_no_warnings():
    assert check(load_profile(DEMO)).warnings == []


def test_automation_none_alongside_a_tool_warns():
    report = check(complete_profile(**{"stack.automation": ["none", "workato"]}))
    assert warned(report, "stack.automation", "none")
    assert report.ok  # a warning doesn't block


def test_salesforce_flow_without_salesforce_warns():
    report = check(complete_profile(**{"stack.crm": "hubspot", "stack.automation": ["salesforce_flow"]}))
    assert warned(report, "salesforce_flow", "stack.crm")


def test_crm_ai_for_the_other_crm_warns():
    report = check(complete_profile(**{"stack.crm": "hubspot", "stack.crm_ai": "agentforce"}))
    assert warned(report, "stack.crm_ai", "agentforce")
    report = check(complete_profile(**{"stack.crm": "salesforce", "stack.crm_ai": "hubspot_breeze"}))
    assert warned(report, "stack.crm_ai", "hubspot_breeze")


def test_pilot_build_with_no_automation_tool_warns():
    report = check(
        complete_profile(
            **{
                "stack.automation": ["none"],
                "stack.routing_tool": "none",
                "pilot.module": "speed-to-lead-routing",
            }
        )
    )
    assert warned(report, "pilot.module", "speed-to-lead-routing", "stack.automation")


def test_pilot_on_native_module_does_not_warn():
    report = check(complete_profile(**{"stack.automation": ["none"], "stack.routing_tool": "chili_piper"}))
    assert not warned(report, "pilot.module")


def test_ai_safeguards_claimed_without_a_vendor_warns():
    report = check(complete_profile(**{"ai.approved_vendor": "none", "ai.dpa_signed": True}))
    assert warned(report, "ai.dpa_signed", "ai.approved_vendor")


def test_cli_prints_warnings_without_changing_exit_code(tmp_path, capsys):
    p = complete_profile(**{"stack.automation": ["none", "zapier"]})
    f = tmp_path / "p.yaml"
    f.write_text(yaml.safe_dump(p))
    assert main(["check", str(f)]) == 0
    out = capsys.readouterr().out
    assert "WARNINGS" in out and "[!]" in out
