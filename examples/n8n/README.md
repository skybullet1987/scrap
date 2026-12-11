# Ready-to-Import n8n Workflow Templates

Drop-in automation blueprints powered by built-in n8n nodes (`Schedule Trigger`, `HTTP Request`, `IF`, `Google Sheets`) — no community node install required. Each calls Apify's synchronous delta endpoint with `onlyNewSinceLastRun: true` so scheduled checks only bill for brand-new records or status transitions.

| Template | Actor | What It Automates |
|---|---|---|
| `high-value-building-permits-to-slack-sheets.json` | [skybullet/na-building-permits-radar](https://apify.com/skybullet/na-building-permits-radar) | Daily 8 AM check for new `$250k+` US & Canada permits → Google Sheets, with instant Slack alerts for `$1M+` (`MEGA_1M_PLUS`) projects. |
| `us-contractor-bond-cancellation-alerts.json` | [skybullet/us-contractors-license-radar](https://apify.com/skybullet/us-contractors-license-radar) | Daily 9 AM Slack alert on cancelled/impaired WA surety bonds and suspended WA/CT contractor licences. |
| `us-federal-expiring-recompetes-tracker.json` | [skybullet/us-federal-contract-awards-radar](https://apify.com/skybullet/us-federal-contract-awards-radar) | Weekly Monday 8 AM tracker for federal IT (`NAICS 541512`, `$250k+`) contracts expiring within 180 days → Google Sheets + Slack. |

## Quick Setup (2 Minutes)

1. Open n8n → **Workflows → Import from File** and pick any `.json` file above.
2. Replace `YOUR_APIFY_TOKEN` in the `HTTP Request` node's `Authorization: Bearer ...` header with your token from [Apify Console → Settings → API & Integrations](https://console.apify.com/settings/integrations).
3. Replace `https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK` (and `YOUR_GOOGLE_SHEET_ID` where used), test once manually, and toggle **Active**.
