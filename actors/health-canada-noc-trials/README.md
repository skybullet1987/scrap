# Health Canada Drug Approvals (NOC) & Clinical Trials Joined Monitor

Cross-links **Health Canada Notice of Compliance (NOC)** drug approvals (DINs, brand names, medicinal ingredients, generics, biosimilars, and NOC/c conditions) with **Health Canada Clinical Trials Database (CTDB)** protocols, sponsors, medical conditions, and trial status transitions (`PENDING → ONGOING → CLOSED`) in a single lightweight `256 MB` pure-HTTP Actor.

## Why Use This Actor?

- **Joined Regulatory Intelligence:** Existing Health Canada datasets separate NOC drug approvals from Clinical Trials. This Actor automatically cross-links NOCs and Clinical Trials by normalized brand name and active medicinal ingredient across all `38,000+` NOCs, `96,000+` medicinal ingredients, and `9,900+` CTDB drug entries.
- **Built for Pharma CI, CROs & Biotech Investors:** Track newly approved generics (ANDS), biosimilars, new drugs (NDS), NOC/c conditional approvals, and daily clinical trial status changes (`PENDING → ONGOING → CLOSED`).
- **Fast & Transparent All-Inclusive Pricing:** Runs in ~5 seconds at `256 MB` RAM with zero proxy fees and zero hidden platform usage pass-through.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

Expose this Actor directly to **Google Antigravity**, **Claude Desktop**, **Claude Code**, **Cursor**, **ChatGPT**, or **OpenAI Agents SDK**:

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/health-canada-noc-trials
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "health-canada-noc-trials": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/health-canada-noc-trials"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.012` | `$0.012` | `$0.012` | `$0.012` |
| `result-item` | Per verified joined NOC or Clinical Trial record | `$6.00 / 1k` (`$0.0060`) | `$5.40 / 1k` (`$0.0054`) | `$4.80 / 1k` (`$0.0048`) | `$4.20 / 1k` (`$0.0042`) |

- **Zero `result-item` charges** on unchanged daily delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can extract **~830 joined regulatory records** (~33 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "mode": "joined_noc_approvals",
  "query": "",
  "manufacturerFilter": "",
  "nocDateFrom": "2026-01-01",
  "onlyWithJoinedMatch": false,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "hc-noc-trials-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"joined_noc_approvals"` | `"joined_noc_approvals"`, `"clinical_trials"`, or `"both"`. |
| `query` | string | `""` | Keyword filter across brand name, medicinal ingredient, DIN, sponsor, protocol title, or condition. |
| `manufacturerFilter` | string | `""` | Substring filter on manufacturer or clinical trial sponsor (e.g., `"PFIZER"`, `"ASTRAZENECA"`). |
| `nocDateFrom` | string | `""` | Lower bound on NOC approval date (`YYYY-MM-DD`). |
| `trialStatusFilter` | array | `[]` | Filter clinical trials by `PENDING`, `ONGOING`, or `CLOSED`. |
| `onlyWithJoinedMatch` | boolean | `false` | Emit only records with a verified cross-link between NOC and Clinical Trials. |
| `maxItems` | integer | `25` | Maximum billable `result-item` records emitted per run (`1`–`50000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Enable delta tracking so scheduled runs emit only new NOCs or clinical trial status changes. |
| `stateKey` | string | `"hc-noc-trials-delta"` | Named Key-Value Store used to persist delta checkpoints across scheduled runs. |
| `selfCheck` | boolean | `false` | Unbilled upstream Health Canada API health check. |

## Sample Output

```json
{
  "recordId": "NOC-38800",
  "recordType": "NOC_APPROVAL",
  "title": "RIVA-IRBESARTAN",
  "status": "NOC_ISSUED",
  "organization": "LABORATOIRE RIVA INC",
  "nocNumber": 38800,
  "nocDate": "2026-12-08",
  "submissionType": "Supplement to an Abbreviated New Drug Submission (SANDS)",
  "approvalCategory": "Supplement (SANDS)",
  "statusWithConditions": false,
  "brandNames": ["RIVA-IRBESARTAN"],
  "dins": [],
  "medicinalIngredients": ["IRBESARTAN 75.0 MG", "IRBESARTAN 150.0 MG", "IRBESARTAN 300.0 MG"],
  "matchedCrossLinkCount": 2,
  "matchedCrossLinks": [
    {
      "protocolId": 58078,
      "protocolNo": "CTO-3212",
      "status": "CLOSED",
      "nolDate": "2020-10-16",
      "sponsor": "OTTAWA HEART INSTITUTE RESEARCH CORPORATION"
    }
  ],
  "sourceUrl": "https://health-products.canada.ca/noc-ac/nocInfo?no=38800",
  "updatedAt": "2026-12-08",
  "extractedAt": "2026-12-09T12:16:09+00:00",
  "dataLicense": "Contains information licensed under the Open Government Licence – Canada."
}
```

## Daily Pharma Regulatory Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "hc-noc-trials-delta"`**.
2. Schedule daily in **Apify Schedules** (a typical morning delta run checking 5–20 new records costs `$0.04–$0.13`).
3. Wire **Make.com / n8n** in 3 steps:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (instant alert on new NOC approvals, biosimilars, generics, or trial status changes)

## Compliance & Attribution

- Outputs strictly commercial regulatory records (PIPEDA-safe, zero personal consumer PII).
- Contains information licensed under the **Open Government Licence – Canada**.
