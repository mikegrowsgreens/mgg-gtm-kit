"""Safety invariants for the pre-call brief n8n reference.

It reads the CRM, posts one message to an internal Slack channel, and nothing else.
No node may email, text or message a prospect."""

import hashlib
import hmac
import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / "modules" / "pre-call-brief" / "n8n" / "pre-call-brief.workflow.json"

ALLOWED_TYPES = {
    "n8n-nodes-base.webhook",
    "n8n-nodes-base.code",
    "n8n-nodes-base.if",
    "n8n-nodes-base.removeDuplicates",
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


def by_name():
    return {n["name"]: n for n in nodes()}


def downstream(name):
    out = []
    for branch in load()["connections"].get(name, {}).get("main", []):
        for c in branch or []:
            out.append(c["node"])
    return out


def branches(name):
    return [[c["node"] for c in (b or [])] for b in load()["connections"][name]["main"]]


VERIFY = "Verify Signature (constant-time)"
SHAPE = "Shape CRM Fields (allowlist + Slack escape)"


def test_signature_is_checked_before_any_read():
    names = by_name()
    hook = next(n["name"] for n in nodes() if n["type"] == "n8n-nodes-base.webhook")
    assert downstream(hook) == [VERIFY]
    assert names[VERIFY]["type"] == "n8n-nodes-base.code"
    gate = downstream(VERIFY)
    assert [names[x]["type"] for x in gate] == ["n8n-nodes-base.if"]
    assert "$json.valid" in json.dumps(names[gate[0]]["parameters"]["conditions"])
    true_branch, false_branch = branches(gate[0])
    assert names[false_branch[0]]["parameters"]["options"]["responseCode"] == 401
    assert names[true_branch[0]]["parameters"]["options"]["responseCode"] == 202


def test_webhook_keeps_raw_body_for_the_signature():
    hook = next(n for n in nodes() if n["type"] == "n8n-nodes-base.webhook")
    assert hook["parameters"]["options"]["rawBody"] is True


def test_dedupe_on_meeting_id_before_crm_read():
    names = by_name()
    accept = next(n for n in nodes() if n["parameters"].get("options", {}).get("responseCode") == 202)
    (dedupe,) = downstream(accept["name"])
    p = names[dedupe]["parameters"]
    assert names[dedupe]["type"] == "n8n-nodes-base.removeDuplicates"
    assert p["operation"] == "removeItemsSeenInPreviousExecutions"
    assert "meeting_id" in p["dedupeValue"]
    assert [names[x]["type"] for x in downstream(dedupe)] == ["n8n-nodes-base.httpRequest"]


def test_no_crm_match_posts_a_short_note_not_a_blank_brief():
    names = by_name()
    crm = next(n for n in nodes() if n["type"] == "n8n-nodes-base.httpRequest")
    assert crm.get("alwaysOutputData") is True  # an empty response still reaches the match check
    assert downstream(crm["name"]) == [SHAPE]
    (match,) = downstream(SHAPE)
    assert "$json.matched" in json.dumps(names[match]["parameters"]["conditions"])
    (brief,), (note,) = branches(match)
    note_text = json.dumps(names[note]["parameters"])
    assert "No CRM record" in note_text
    assert "account_name" not in note_text
    slack = next(n["name"] for n in nodes() if n["type"] == "n8n-nodes-base.slack")
    assert downstream(brief) == [slack] and downstream(note) == [slack]


def test_brief_reads_only_shaped_fields():
    brief = by_name()["Build Brief (allowlisted fields)"]
    assert "Meeting Booked Webhook" not in json.dumps(brief)  # raw, unescaped input never reaches Slack


def test_no_hardcoded_secrets_or_ids():
    text = WF.read_text()
    for n in nodes():
        for cred in n.get("credentials", {}).values():
            assert cred.get("id", "") in ("", None), "credential ids must be blank in the export"
    assert "$env.BRIEF_SIGNING_SECRET" in text


def test_workflow_ships_inactive():
    assert load().get("active") is False


def test_verify_code_is_constant_time_and_replay_bounded():
    code = by_name()[VERIFY]["parameters"]["jsCode"]
    assert "timingSafeEqual" in code
    assert "given.length === expected.length &&" in code  # timingSafeEqual throws on unequal lengths
    assert "`${ts}.${raw}`" in code
    assert "WINDOW_SECONDS = 300" in code
    assert "BRIEF_SIGNING_SECRET" in code and "< 32" in code


# --- run the Code nodes for real (needs node; CI has it) --------------------

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")
SECRET = "s" * 40
HARNESS = r"""
const fs = require('fs');
const { code, env, json, raw, nodes } = JSON.parse(fs.readFileSync(0, 'utf8'));
const items = Array.isArray(json) ? json.map((j) => ({ json: j })) : [{ json }];
const $input = { first: () => items[0], all: () => items };
const $ = (name) => ({ first: () => ({ json: nodes[name] }) });
const helpers = {
  getBinaryDataBuffer: async () => {
    if (raw === null) throw new Error('no binary');
    return Buffer.from(raw, 'utf8');
  },
};
const fn = new Function('$input', '$env', '$', 'require', `return (async function () {${code}}).call(this);`);
fn.call({ helpers }, $input, env, $, require).then((out) => process.stdout.write(JSON.stringify(out)));
"""


def run_code(name, json_in, raw=None, env=None, nodes_=None):
    payload = {
        "code": by_name()[name]["parameters"]["jsCode"],
        "env": env if env is not None else {"BRIEF_SIGNING_SECRET": SECRET},
        "json": json_in,
        "raw": raw,
        "nodes": nodes_ or {},
    }
    r = subprocess.run(
        [NODE, "-e", HARNESS], input=json.dumps(payload), capture_output=True, text=True, check=True
    )
    return [i["json"] for i in json.loads(r.stdout)]


def signed(body, ts=None, secret=SECRET, sig=None):
    raw = json.dumps(body)
    ts = str(int(time.time()) if ts is None else ts)
    good = hmac.new(secret.encode(), f"{ts}.{raw}".encode(), hashlib.sha256).hexdigest()
    headers = {"x-brief-timestamp": ts, "x-brief-signature": good if sig is None else sig}
    return {"headers": headers, "body": body}, raw


BODY = {"meeting_id": "m-1", "meeting_title": "Intro", "contact_email": "ana@demo.example"}


@needs_node
def test_valid_signature_passes():
    (out,) = run_code(VERIFY, *signed(BODY))
    assert out["valid"] is True
    assert out["meeting_id"] == "m-1"


@needs_node
@pytest.mark.parametrize(
    "case",
    ["tampered", "wrong_secret", "short_sig", "stale", "future", "no_ts", "short_secret", "no_raw"],
)
def test_bad_requests_are_rejected(case):
    now = int(time.time())
    req, raw = signed(BODY)
    env = None
    if case == "tampered":
        raw = raw.replace("Intro", "Intr0")
    elif case == "wrong_secret":
        req, raw = signed(BODY, secret="x" * 40)
    elif case == "short_sig":
        req, raw = signed(BODY, sig="abc")
    elif case == "stale":
        req, raw = signed(BODY, ts=now - 301)
    elif case == "future":
        req, raw = signed(BODY, ts=now + 301)
    elif case == "no_ts":
        del req["headers"]["x-brief-timestamp"]
    elif case == "short_secret":
        env = {"BRIEF_SIGNING_SECRET": "short"}
    elif case == "no_raw":
        raw = None
    (out,) = run_code(VERIFY, req, raw, env=env)
    assert out["valid"] is False, case


OLD = "o" * 40


@needs_node
@pytest.mark.parametrize(
    "signed_with,previous,ok",
    [
        (OLD, OLD, True),  # mid-rotation: sender still on the old secret
        (SECRET, OLD, True),  # sender already switched
        (OLD, "", False),  # rotation finished: old secret refused
        ("x" * 40, OLD, False),  # a third secret is never accepted
        (SECRET, "short", False),  # a short previous secret refuses everything, so it gets noticed
    ],
    ids=["old-during-overlap", "new-during-overlap", "old-after-overlap", "other-secret", "short-previous"],
)
def test_rotation_overlap_with_previous_secret(signed_with, previous, ok):
    env = {"BRIEF_SIGNING_SECRET": SECRET, "BRIEF_SIGNING_SECRET_PREVIOUS": previous}
    (out,) = run_code(VERIFY, *signed(BODY, secret=signed_with), env=env)
    assert out["valid"] is ok


@needs_node
def test_crm_fields_are_escaped_and_allowlisted():
    meeting = {"meeting_title": "Q&A <b>", "meeting_id": "m-1"}
    crm = {"account_name": "A&B <script>", "segment": "smb", "secret_field": "x"}
    (out,) = run_code(SHAPE, crm, nodes_={VERIFY: meeting})
    assert out["matched"] is True
    assert out["account_name"] == "A&amp;B &lt;script&gt;"
    assert out["meeting_title"] == "Q&amp;A &lt;b&gt;"
    assert "secret_field" not in out


@needs_node
def test_empty_crm_response_is_no_match():
    (out,) = run_code(SHAPE, {}, nodes_={VERIFY: {"meeting_title": "Intro", "meeting_id": "m-1"}})
    assert out["matched"] is False
