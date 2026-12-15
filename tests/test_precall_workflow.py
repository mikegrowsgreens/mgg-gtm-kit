"""Safety invariants for the pre-call brief n8n reference.

It reads the CRM, posts one message to an internal Slack channel, and nothing else.
No node may email, text or message a prospect."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / "modules" / "pre-call-brief" / "n8n" / "pre-call-brief.workflow.json"

ALLOWED_TYPES = {
    "n8n-nodes-base.webhook",
    "n8n-nodes-base.crypto",
    "n8n-nodes-base.if",
    "n8n-nodes-base.respondToWebhook",
    "n8n-nodes-base.httpRequest",
    "n8n-nodes-base.set",
    "n8n-nodes-base.slack",
    "n8n-nodes-base.stickyNote",
}

# Anything that can reach a person outside the company.
OUTBOUND_MARKERS = (
    "email",
    "gmail",
    "outlook",
    "smtp",
    "sendgrid",
    "mailgun",
    "mailchimp",
    "twilio",
    "whatsapp",
    "telegram",
    "sms",
    "linkedin",
    "hubspot",
    "salesforce",
    "outreach",
    "salesloft",
    "apollo",
    "lemlist",
    "intercom",
    "discord",
    "teams",
    "agent",
    "tool",
)


def load():
    return json.loads(WF.read_text())


def nodes():
    return load()["nodes"]


def test_only_allowed_node_types():
    types = {n["type"] for n in nodes()}
    assert types <= ALLOWED_TYPES, types - ALLOWED_TYPES


def test_no_send_to_prospect_node():
    for n in nodes():
        t = n["type"].lower().removeprefix("n8n-nodes-base.")
        assert not any(m in t for m in OUTBOUND_MARKERS), n["type"]


def test_slack_only_posts_to_a_channel():
    slack = [n for n in nodes() if n["type"] == "n8n-nodes-base.slack"]
    assert len(slack) == 1
    p = slack[0]["parameters"]
    assert p["resource"] == "message"
    assert p["operation"] == "post"
    assert p["select"] == "channel"  # never a DM to a user id
    assert "user" not in p


def test_http_requests_are_read_only():
    for n in nodes():
        if n["type"] == "n8n-nodes-base.httpRequest":
            assert n["parameters"].get("method", "GET") == "GET", n["name"]
            assert not n["parameters"].get("sendBody"), n["name"]


def test_webhook_uses_header_auth_and_response_node():
    hook = next(n for n in nodes() if n["type"] == "n8n-nodes-base.webhook")
    assert hook["parameters"]["authentication"] == "headerAuth"
    assert hook["parameters"]["responseMode"] == "responseNode"
    assert "httpHeaderAuth" in hook["credentials"]


def test_signature_is_checked_before_any_read():
    wf = load()
    conns = wf["connections"]
    by_name = {n["name"]: n for n in nodes()}

    def downstream(name):
        out = []
        for branch in conns.get(name, {}).get("main", []):
            for c in branch or []:
                out.append(c["node"])
        return out

    hook = next(n["name"] for n in nodes() if n["type"] == "n8n-nodes-base.webhook")
    first = downstream(hook)
    assert [by_name[x]["type"] for x in first] == ["n8n-nodes-base.crypto"]
    gate = downstream(first[0])
    assert [by_name[x]["type"] for x in gate] == ["n8n-nodes-base.if"]
    true_branch, false_branch = conns[gate[0]]["main"]
    assert by_name[false_branch[0]["node"]]["parameters"]["options"]["responseCode"] == 401
    assert by_name[true_branch[0]["node"]]["type"] == "n8n-nodes-base.respondToWebhook"


def test_no_hardcoded_secrets_or_ids():
    text = WF.read_text()
    for n in nodes():
        for cred in n.get("credentials", {}).values():
            assert cred.get("id", "") in ("", None), "credential ids must be blank in the export"
    assert "$env.BRIEF_SIGNING_SECRET" in text


def test_workflow_ships_inactive():
    assert load().get("active") is False


def test_short_or_missing_signing_secret_rejects():
    gate = next(n for n in nodes() if n["type"] == "n8n-nodes-base.if")
    conds = json.dumps(gate["parameters"]["conditions"])
    assert "BRIEF_SIGNING_SECRET" in conds and ">= 32" in conds


def test_signature_covers_every_posted_input_field():
    crypto = next(n for n in nodes() if n["type"] == "n8n-nodes-base.crypto")
    value = crypto["parameters"]["value"]
    for field in ("meeting_id", "contact_email", "meeting_title", "x-brief-timestamp"):
        assert field in value
    assert 'join("\\n")' in value
