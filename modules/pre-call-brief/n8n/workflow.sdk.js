// Source for pre-call-brief.workflow.json, written with the n8n Workflow SDK.
// Checked with n8n's validate_workflow (8 nodes, valid) on 2026-12-15. Never deployed.
import { workflow, node, trigger, ifElse, newCredential, expr } from '@n8n/workflow-sdk';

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
      options: {}
    },
    credentials: { httpHeaderAuth: newCredential('Brief Webhook Header') }
  }
});

const signPayload = node({
  type: 'n8n-nodes-base.crypto',
  version: 1,
  config: {
    name: 'Compute Expected Signature',
    parameters: {
      action: 'hmac',
      type: 'SHA256',
      value: expr('{{ [$json.headers["x-brief-timestamp"], $json.body.meeting_id, $json.body.contact_email, $json.body.meeting_title].join("\\n") }}'),
      secret: expr('{{ $env.BRIEF_SIGNING_SECRET }}'),
      dataPropertyName: 'expected_signature',
      encoding: 'hex'
    }
  }
});

const checkSignature = ifElse({
  version: 2.2,
  config: {
    name: 'Signature Valid And Fresh?',
    parameters: {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' },
        conditions: [
          { leftValue: expr('{{ $json.headers["x-brief-signature"] || "missing" }}'), operator: { type: 'string', operation: 'equals' }, rightValue: expr('{{ $json.expected_signature }}') },
          { leftValue: expr('{{ Math.abs($now.toSeconds() - Number($json.headers["x-brief-timestamp"])) < 300 }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } },
          { leftValue: expr('{{ String($env.BRIEF_SIGNING_SECRET || "").length >= 32 }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }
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

const getContext = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Read CRM Context (GET only)',
    parameters: {
      method: 'GET',
      url: expr('{{ $env.CRM_READ_BASE_URL }}/accounts/by-email'),
      authentication: 'genericCredentialType',
      genericAuthType: 'httpHeaderAuth',
      sendQuery: true,
      specifyQuery: 'keypair',
      queryParameters: { parameters: [{ name: 'email', value: expr('{{ $("Meeting Booked Webhook").item.json.body.contact_email }}') }] },
      options: { timeout: 10000 }
    },
    credentials: { httpHeaderAuth: newCredential('CRM Read-Only Token') }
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
          { id: 'brief-text', name: 'brief', type: 'string', value: expr('*Pre-call brief* for {{ $("Meeting Booked Webhook").item.json.body.meeting_title }}\nAccount: {{ $json.account_name }} ({{ $json.segment }}, {{ $json.employee_count }} employees)\nOwner: {{ $json.owner_name }} | Stage: {{ $json.open_opportunity_stage || "no open opp" }}\nLast touch: {{ $json.last_activity_date }}\nWhy now: {{ $json.score_reasons }}\nInternal only. Do not forward.') }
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
  .to(signPayload)
  .to(checkSignature
    .onTrue(accept.to(getContext.to(buildBrief.to(postSlack))))
    .onFalse(reject));
