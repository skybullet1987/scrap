# Ready-to-Import n8n Workflow Templates (8 Blueprints)

Drop-in automation blueprints covering all 8 Apify Actors using built-in n8n nodes (`Schedule Trigger`, `HTTP Request`, `IF`, `Google Sheets`) — no community node install required. Every template runs in delta mode (`onlyNewSinceLastRun: true`) so scheduled checks bill **zero `result-item` charges** when nothing has changed.

| Template | Apify Actor | What It Automates |
|---|---|---|
| [`high-value-building-permits-to-slack-sheets.json`](./high-value-building-permits-to-slack-sheets.json) | [US & Canada Building Permits Scraper & API (9 Metros)](https://apify.com/skybullet/na-building-permits-radar) | Daily 8 AM check for new `$250k+` permits across 9 metros → Google Sheets + instant Slack alerts for `$1M+` (`MEGA_1M_PLUS`) projects. |
| [`us-contractor-bond-cancellation-alerts.json`](./us-contractor-bond-cancellation-alerts.json) | [US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)](https://apify.com/skybullet/us-contractors-license-radar) | Daily 9 AM Slack alert on cancelled/impaired WA surety bonds and suspended WA/CT contractor licences. |
| [`us-federal-expiring-recompetes-tracker.json`](./us-federal-expiring-recompetes-tracker.json) | [USAspending Federal Contracts & Recompetes Scraper](https://apify.com/skybullet/us-federal-contract-awards-radar) | Weekly Monday 8 AM tracker for federal IT (`NAICS 541512`, `$250k+`) contracts expiring within 180 days → Google Sheets + Slack. |
| [`fda-cpsc-class1-recall-alerts.json`](./fda-cpsc-class1-recall-alerts.json) | [FDA, CPSC, USDA & CFIA Recalls Scraper & API](https://apify.com/skybullet/global-regulatory-recalls-watch) | Daily 8 AM ongoing Class I recall & debarment monitor across openFDA, CPSC, USDA FSIS, CFIA Canada & RENA → Google Sheets + Slack. |
| [`ca-municipal-rfp-addendum-alerts.json`](./ca-municipal-rfp-addendum-alerts.json) | [bids&tenders Canadian Municipal RFP Scraper (55+)](https://apify.com/skybullet/ca-municipal-bids-tenders) | Daily 7 AM sweep across 55 Canadian `*.bidsandtenders.ca` portals for new open RFPs and addendums → Google Sheets + Slack. |
| [`health-canada-noc-approval-alerts.json`](./health-canada-noc-approval-alerts.json) | [Health Canada NOC & Clinical Trials Scraper (DIN API)](https://apify.com/skybullet/health-canada-noc-trials) | Daily 8 AM monitor for new Health Canada NOC drug approvals cross-linked with CTDB Clinical Trials → Google Sheets (`HealthCanadaNOC`) + Slack. |
| [`ca-business-grants-closing-alerts.json`](./ca-business-grants-closing-alerts.json) | [Canadian Business Grants & Subsidies Scraper (1,600+)](https://apify.com/skybullet/ca-business-grants) | Weekly Monday 8 AM tracker for open Ontario, AgCanada & ISED business grants closing within 14 days → Google Sheets (`ClosingGrants`) + Slack. |
| [`ca-contractors-rbq-rena-alerts.json`](./ca-contractors-rbq-rena-alerts.json) | [Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)](https://apify.com/skybullet/ca-contractors-radar) | Daily 8 AM enforcement watch for flagged Quebec RBQ licences, AMP RENA debarments & Toronto MLS contractors → Google Sheets (`ContractorAlerts`) + Slack. |

## Quick Setup (2 Minutes)

1. Open **n8n → Workflows → Import from File** and choose any `.json` file above.
2. Replace `YOUR_APIFY_TOKEN` in the `HTTP Request` node's `Authorization: Bearer ...` header with your token from [Apify Console → Settings → API & Integrations](https://console.apify.com/settings/integrations).
3. Replace `https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK` (and `YOUR_GOOGLE_SHEET_ID` where used), click **Test workflow**, and switch **Active** on.
