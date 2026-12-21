// Source for pre-call-brief.workflow.json, written with the n8n Workflow SDK.
// Checked with n8n's validate_workflow on 2026-12-17. Never deployed.
// The two Code node bodies are identical to the jsCode in the JSON; tests run them under node.
import { workflow, node, trigger, ifElse, newCredential, expr } from '@n8n/workflow-sdk';

const VERIFY_JS = `// Verify the sender's HMAC-SHA256 over \`\${timestamp}.\${rawBody}\`.
// Constant-time compare, 5-minute window both ways, secret of at least 32 characters.
// timingSafeEqual throws on unequal lengths, so lengths are compared first.
// Needs the webhook's Raw Body option on, and NODE_FUNCTION_ALLOW_BUILTIN to include crypto.
const crypto = require('crypto');
const WINDOW_SECONDS = 300;
const reject = (reason) => [{ json: { valid: false, reason } }];

const secret = String($env.BRIEF_SIGNING_SECRET || '');
if (secret.length < 32) return reject('signing secret unset or under 32 characters');
// Rotation overlap: while BRIEF_SIGNING_SECRET_PREVIOUS is set, the old secret is accepted too.
const previous = String($env.BRIEF_SIGNING_SECRET_PREVIOUS || '');
if (previous && previous.length < 32) return reject('previous signing secret under 32 characters');

const headers = $input.first().json.headers || {};
const ts = String(headers['x-brief-timestamp'] || '');
const sig = String(headers['x-brief-signature'] || '').toLowerCase();
if (!/^\\d{1,12}$/.test(ts)) return reject('missing or malformed timestamp');
const age = Math.floor(Date.now() / 1000) - Number(ts);
if (age > WINDOW_SECONDS) return reject('stale timestamp');
if (age < -WINDOW_SECONDS) return reject('timestamp in the future');

let raw;
try {
  raw = (await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8');
} catch (e) {
  return reject('raw body missing; turn on the webhook Raw Body option');
}

const given = Buffer.from(sig);
const signedWith = (key) => {
  const expected = Buffer.from(crypto.createHmac('sha256', key).update(\`\${ts}.\${raw}\`).digest('hex'));
  return given.length === expected.length && crypto.timingSafeEqual(given, expected);
};
if (!signedWith(secret) && !(previous && signedWith(previous))) {
  return reject('bad signature');
}

let body;
try {
  body = JSON.parse(raw);
} catch (e) {
  return reject('body is not JSON');
}
if (!body || typeof body.meeting_id !== 'string' || typeof body.contact_email !== 'string') {
  return reject('meeting_id and contact_email are required');
}
return [{
  json: {
    valid: true,
    meeting_id: body.meeting_id,
    meeting_title: String(body.meeting_title || ''),
    contact_email: body.contact_email,
    start_time: String(body.start_time || ''),
  },
}];`;

const SHAPE_JS = `// Keep only allowlisted CRM fields and escape &, <, > so Slack can't be fed links or mentions.
const ALLOWED = [
  'account_name', 'segment', 'employee_count', 'owner_name',
  'open_opportunity_stage', 'last_activity_date', 'score_reasons',
];
const esc = (v) => String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const meeting = $('Verify Signature (constant-time)').first().json;
const record = $input.all().map((i) => i.json).find((j) => j && j.account_name) || null;
const out = {
  matched: Boolean(record),
  meeting_id: meeting.meeting_id,
  meeting_title: esc(meeting.meeting_title),
};
for (const f of ALLOWED) out[f] = record ? esc(record[f]) : '';
return [{ json: out }];`;

const webhook = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.3,
  config: {
    name: 'Meeting Booked Webhook',
    parameters: {
      httpMethod: 'POST',
      path: 'pre-call-brief',
      authentication: 'headerAuth',
      responseMode: 'responseNode',
      options: { rawBody: true }
    },
    credentials: { httpHeaderAuth: newCredential('Brief Webhook Header') }
  }
});

const verify = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Verify Signature (constant-time)',
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: VERIFY_JS }
  }
});

const checkSignature = ifElse({
  version: 2.2,
  config: {
    name: 'Signature Valid?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' },
        conditions: [
          { leftValue: expr('{{ $json.valid === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }
        ],
        combinator: 'and'
      }
    }
  }
});

const accept = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond 202', parameters: { respondWith: 'noData', options: { responseCode: 202 } } }
});

const reject = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: { name: 'Respond 401', parameters: { respondWith: 'noData', options: { responseCode: 401 } } }
});

const dedupe = node({
  type: 'n8n-nodes-base.removeDuplicates',
  version: 2,
  config: {
    name: 'Drop Repeat Meetings (meeting_id)',
    parameters: {
      operation: 'removeItemsSeenInPreviousExecutions',
      logic: 'removeItemsWithAlreadySeenKeyValues',
      dedupeValue: expr('{{ $json.meeting_id }}'),
      options: { scope: 'node', historySize: 10000 }
    }
  }
});

const getContext = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Read CRM Context (GET only)',
    alwaysOutputData: true,
    parameters: {
      method: 'GET',
      url: expr('{{ $env.CRM_READ_BASE_URL }}/accounts/by-email'),
      authentication: 'genericCredentialType',
      genericAuthType: 'httpHeaderAuth',
      sendQuery: true,
      specifyQuery: 'keypair',
      queryParameters: { parameters: [{ name: 'email', value: expr('{{ $("Verify Signature (constant-time)").first().json.contact_email }}') }] },
      options: { timeout: 10000 }
    },
    credentials: { httpHeaderAuth: newCredential('CRM Read-Only Token') }
  }
});

const shape = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Shape CRM Fields (allowlist + Slack escape)',
    parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: SHAPE_JS }
  }
});

const crmMatch = ifElse({
  version: 2.2,
  config: {
    name: 'CRM Match?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' },
        conditions: [
          { leftValue: expr('{{ $json.matched === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }
        ],
        combinator: 'and'
      }
    }
  }
});

const buildBrief = node({
  type: 'n8n-nodes-base.set',
  version: 3.4,
  config: {
    name: 'Build Brief (allowlisted fields)',
    parameters: {
      mode: 'manual',
      includeOtherFields: false,
      assignments: {
        assignments: [
          { id: 'b1', name: 'brief', type: 'string', value: expr('*Pre-call brief* for {{ $json.meeting_title }}\nAccount: {{ $json.account_name }} ({{ $json.segment }}, {{ $json.employee_count }} employees)\nOwner: {{ $json.owner_name }} | Stage: {{ $json.open_opportunity_stage || "no open opp" }}\nLast touch: {{ $json.last_activity_date }}\nWhy now: {{ $json.score_reasons }}\nInternal only. Do not forward.') }
        ]
      }
    }
  }
});

const buildNote = node({
  type: 'n8n-nodes-base.set',
  version: 3.4,
  config: {
    name: 'Build No-Match Note',
    parameters: {
      mode: 'manual',
      includeOtherFields: false,
      assignments: {
        assignments: [
          { id: 'n1', name: 'brief', type: 'string', value: expr('*Pre-call brief* for {{ $json.meeting_title }}\nNo CRM record for this attendee. Look them up before the call.\nInternal only. Do not forward.') }
        ]
      }
    }
  }
});

const postSlack = node({
  type: 'n8n-nodes-base.slack',
  version: 2.7,
  config: {
    name: 'Post Brief To Internal Channel',
    parameters: {
      resource: 'message',
      operation: 'post',
      select: 'channel',
      channelId: { __rl: true, mode: 'id', value: expr('{{ $env.BRIEF_SLACK_CHANNEL_ID }}') },
      messageType: 'text',
      text: expr('{{ $json.brief }}'),
      otherOptions: { includeLinkToWorkflow: false, unfurl_links: false }
    },
    credentials: { slackApi: newCredential('Slack Bot (chat:write only)') }
  }
});

export default workflow('mgg-pre-call-brief', 'Pre-call brief (reference, read-only)')
  .add(webhook)
  .to(verify)
  .to(checkSignature
    .onTrue(accept.to(dedupe.to(getContext.to(shape.to(crmMatch
      .onTrue(buildBrief.to(postSlack))
      .onFalse(buildNote.to(postSlack)))))))
    .onFalse(reject));
