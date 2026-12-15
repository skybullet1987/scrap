# Health Canada NOC & Clinical Trials Scraper (DIN API)

Cross-links **Health Canada Notice of Compliance (NOC)** drug approvals (DINs, brand names, medicinal ingredients, generics, biosimilars, and NOC/c conditions) with **Health Canada Clinical Trials Database (CTDB)** protocols, sponsors, medical conditions, and trial status transitions (`PENDING → ONGOING → CLOSED`) in a single lightweight `512 MB` pure-HTTP Actor.

## Why Use This Actor?

- **Joined Regulatory Intelligence:** Existing Health Canada datasets separate NOC drug approvals from Clinical Trials. This Actor automatically cross-links NOCs and Clinical Trials by normalized brand name and active medicinal ingredient across all `38,000+` NOCs, `96,000+` medicinal ingredients, and `9,900+` CTDB drug entries.
- **Built for Pharma CI, CROs & Biotech Investors:** Track newly approved generics (ANDS), biosimilars, new drugs (NDS), NOC/c conditional approvals, and daily clinical trial status changes (`PENDING → ONGOING → CLOSED`).
- **Fast & Transparent All-Inclusive Pricing:** Runs in ~7 seconds at `512 MB` RAM with zero proxy fees and zero hidden platform usage pass-through.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

Expose this Actor directly to **Google Antigravity**, **Claude Desktop**, **Claude Code**, **Cursor**, **ChatGPT**, or **OpenAI Agents SDK**:

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/health-canada-noc-trials
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "health-canada-noc-trials": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/health-canada-noc-trials"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified joined NOC or Clinical Trial record | `$4.00 / 1k` (`$0.0040`) | `$3.60 / 1k` (`$0.0036`) | `$3.20 / 1k` (`$0.0032`) | `$2.80 / 1k` (`$0.0028`) |

- **Zero `result-item` charges** on unchanged daily delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can extract **~1,240 joined regulatory records** (~47 default 25-item runs) to validate data quality before upgrading.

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
2. Schedule daily in **Apify Schedules** (a typical morning delta run checking 5–20 new records costs `$0.02–$0.09`).
3. Wire **Make.com / n8n** in 3 steps:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (instant alert on new NOC approvals, biosimilars, generics, or trial status changes)

## API Quickstart (Python & JavaScript)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/health-canada-noc-trials").call(
    run_input={
        "mode": "joined_noc_approvals",
        "nocDateFrom": "2026-01-01",
        "onlyWithJoinedMatch": True,
        "maxItems": 25,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Fetched {len(items)} joined Health Canada records")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/health-canada-noc-trials').call({
    mode: 'both',
    maxItems: 25,
    onlyNewSinceLastRun: true,
    stateKey: 'hc-noc-trials-delta',
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Fetched ${items.length} joined Health Canada records`);
```

## Frequently Asked Questions (FAQ)

- **How fresh is the Health Canada data?** Every run queries Health Canada's official live Notice of Compliance (NOC) and Clinical Trials Database (CTDB) REST endpoints in real time—new approvals and protocol status changes appear as soon as Health Canada publishes them.
- **How are NOC approvals and Clinical Trials cross-linked?** The Actor builds an in-memory normalized token index across all `38,000+` NOCs, `96,000+` medicinal ingredients, and `9,900+` CTDB drug entries, joining records by normalized brand name and active medicinal ingredient.
- **How much does a daily monitoring schedule cost?** With `onlyNewSinceLastRun: true`, unchanged records are skipped with zero `result-item` charges. On days with 0 new approvals you only pay the `$0.005` start fee (`~$0.15/month` for daily checks); on days with 10 new approvals you pay `~$0.03–$0.05` depending on your tier.
- **Are there any extra proxy or compute fees?** No. All pricing is all-inclusive Pay-Per-Event with `"Pay per event + usage"` turned off.
- **Is this compliant with Canadian licensing and PIPEDA?** Yes. Every dataset item carries explicit Open Government Licence – Canada attribution in `dataLicense` and contains strictly public regulatory entity records (zero consumer PII).

## Compliance & Attribution

- Outputs strictly commercial regulatory records (PIPEDA-safe, zero personal consumer PII).
- Contains information licensed under the **Open Government Licence – Canada**.

## Typical Bulk Run Costs & Export Formats

Raise `maxItems` beyond the 25-record default preview for historical backfills, pharma competitive-intelligence databases, or Clay / Snowflake / BigQuery syncs (exportable as **JSON, CSV, Excel, Parquet, or RSS**):

- **1,000 joined NOC / clinical trial records:** `~$2.81–$4.01` depending on plan tier (Gold+ → Free)
- **5,000 records (multi-year DIN / generic / biosimilar sync):** `~$14.01–$20.01`

Common searches solved: *Health Canada NOC database scraper*, *Health Canada DIN API*, *Health Canada Clinical Trials Database (CTDB) CSV export*, *Canadian generic and biosimilar drug approval webhook*, *pharma regulatory intelligence MCP tool*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **FDA, CPSC, USDA & CFIA Recalls Scraper & API** | Pair Health Canada drug approvals with live openFDA Food/Drug/Device Class I–III recalls, CPSC, USDA FSIS & CFIA Canada alerts | [apify.com/skybullet/global-regulatory-recalls-watch](https://apify.com/skybullet/global-regulatory-recalls-watch) |
| **Canadian Business Grants & Subsidies Scraper (1,600+)** | Track SR&ED tax credits, IRAP-adjacent life-sciences grants & closing-within-14-day Canadian funding intakes | [apify.com/skybullet/ca-business-grants](https://apify.com/skybullet/ca-business-grants) |
| **USAspending Federal Contracts & Recompetes Scraper** | Monitor HHS / FDA / VA federal pharmaceutical & medical research contracts and expiring recompetes | [apify.com/skybullet/us-federal-contract-awards-radar](https://apify.com/skybullet/us-federal-contract-awards-radar) |
