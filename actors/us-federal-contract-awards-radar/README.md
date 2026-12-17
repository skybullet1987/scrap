# USAspending Federal Contracts & Recompetes Scraper

Tracks **US federal contract awards, IDVs / GWACs / BPAs (via the official USAspending.gov API v2), Texas DIR active IT cooperative contracts, and New York State Authority procurements**—with a dedicated **Expiring / Recompete Contracts radar** computing exact `daysUntilExpiration` and `recompeteWindow` buckets (`<=90d`, `91-180d`, `181-365d`) in a lightweight `256 MB` pure-HTTP Pay-Per-Event Actor.

## Why Use This Actor?

- **Four Official Government Procurement APIs (Zero API Keys Required):**
  - **`us_federal_contracts`** — Official U.S. Treasury USAspending.gov API v2 definitive contracts, purchase orders, and delivery orders (`A`, `B`, `C`, `D`), including incumbent **SAM UEI**, obligated USD amount, NAICS code, awarding agency/sub-agency, and direct `usaspending.gov/award/...` link.
  - **`us_federal_idvs`** — Federal Indefinite Delivery Vehicles, GWACs, Federal Supply Schedules, and BPAs (`IDV_A`–`IDV_E`).
  - **`us_tx_dir`** — Texas Department of Information Resources active cooperative IT, cloud, cybersecurity, and staffing contracts with **exact termination dates**, RFO numbers, and sanitized vendor & DIR agency contract manager business emails.
  - **`us_ny_state`** — New York State Authorities Budget Office open authority procurement awards (MTA, state universities, healthcare authorities, etc.) with MWBE certification tags and award amounts.
- **Built for GovCon Capture Managers, Subcontractors & B2B Intelligence Agents:** Filter by `naicsCodes`, `states`, `setAsideTypes` (`SBA`, `8A`, `SDVOSBC`, `WOSB`, `HZC`, etc.), `minAwardAmountUsd`, and keyword (`cybersecurity`, `cloud`, `construction`, `AI`), then run `mode: "expiring_recompetes"` to catch incumbent contracts **6–12 months before expiration**.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/us-federal-contract-awards-radar
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "us-federal-contract-awards-radar": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/us-federal-contract-awards-radar"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified federal or state contract award record | `$4.00 / 1k` (`$0.0040`) | `$3.60 / 1k` (`$0.0036`) | `$3.20 / 1k` (`$0.0032`) | `$2.80 / 1k` (`$0.0028`) |

- **Zero `result-item` charges** on unchanged delta runs or `selfCheck: true` checks.
- On Apify's **$5 Free plan credit**, you can pull **~1,240 federal & state contract awards** (~47 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "mode": "all_signals",
  "sources": ["us_federal_contracts", "us_federal_idvs", "us_tx_dir", "us_ny_state"],
  "naicsCodes": [],
  "states": [],
  "setAsideTypes": [],
  "minAwardAmountUsd": 0,
  "query": "",
  "lookbackDays": 45,
  "recompeteWithinDays": 180,
  "maxItemsPerSource": 25,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "us-federal-contracts-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"all_signals"` | `"all_signals"` (new awards + expiring contracts), `"newly_awarded"`, or `"expiring_recompetes"`. |
| `sources` | array | All 4 sources | Portals to query: `us_federal_contracts`, `us_federal_idvs`, `us_tx_dir`, `us_ny_state`. |
| `naicsCodes` | array | `[]` | Optional 2–6 digit NAICS filter for federal USAspending awards (e.g., `["541511", "541512"]`). |
| `states` | array | `[]` | Optional 2-letter US state filter (e.g., `["VA", "MD", "TX", "NY"]`). |
| `setAsideTypes` | array | `[]` | Optional federal set-aside codes (`SBA`, `8A`, `8AN`, `SDVOSBC`, `WOSB`, `EDWOSB`, `HZC`, `VSA`). |
| `minAwardAmountUsd` | integer | `0` | Minimum USD award value (filters out sources without fixed contract ceilings when `> 0`). |
| `query` | string | `""` | Keyword filter across description, vendor name, awarding agency, or award ID. |
| `lookbackDays` | integer | `45` | Days back from today for recent federal awards (`1`–`1095`). |
| `recompeteWithinDays` | integer | `180` | Days ahead from today for expiring/recompete contracts (`7`–`1095`). |
| `maxItemsPerSource` | integer | `25` | Candidate cap per source before interleaving (`1`–`500`). |
| `maxItems` | integer | `25` | Max billable `result-item` records emitted per run (`1`–`5000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Weekly delta alerts emitting only new awards, value updates, or newly expiring recompete records. |
| `stateKey` | string | `"us-federal-contracts-delta"` | Named Key-Value Store for scheduled delta persistence. |
| `selfCheck` | boolean | `false` | Unbilled live reachability check across USAspending, TX DIR, and NY State. |

## Sample Output

```json
{
  "recordId": "US-TXDIR-DIR-CPO-5619",
  "sourcePortal": "us_tx_dir",
  "governmentLevel": "State",
  "awardId": "DIR-CPO-5619",
  "awardType": "DIR Cooperative (Services)",
  "signalType": "EXPIRING_RECOMPETE",
  "isExpiringRecompete": true,
  "recompeteWindow": "<=90d",
  "awardingAgency": "Texas Dept. of Information Resources (DIR)",
  "recipientName": "Mahantech Corp",
  "naicsDescription": "Services — IT Staffing Services",
  "description": "Information Technology Staff Augmentation Contract (ITSAC) (RFO: DIR-CPO-TMP-579)",
  "procurementProcess": "IT Staffing Services",
  "startDate": "2024-12-12",
  "endDate": "2026-12-12",
  "daysUntilExpiration": 2,
  "state": "TX",
  "contactEmail": "nithya@mahantech.com",
  "agencyContactEmail": "jesimarye.garcia@dir.texas.gov",
  "sourceUrl": "https://dir.texas.gov/contracts/dir-cpo-5619",
  "extractedAt": "2026-12-10T21:45:00+00:00",
  "dataLicense": "Public state open data — Texas Department of Information Resources (data.texas.gov)."
}
```

## Example AI Agent / MCP Prompts (Claude, Cursor & Windsurf)

Once connected via `mcp.apify.com`, ask your agent:
- *"Find US federal IT contracts (`NAICS 541512`) over `$500,000` expiring in the next 180 days and group them by awarding agency."*
- *"Pull recent `SDVOSBC` and `8A` set-aside cybersecurity awards in Virginia and Maryland with incumbent SAM UEIs."*
- *"List Texas DIR active IT staffing contracts terminating within 90 days along with contract manager and vendor emails."*

## API Quickstart (Python, JavaScript & cURL / Clay HTTP API)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/us-federal-contract-awards-radar").call(
    run_input={
        "mode": "expiring_recompetes",
        "naicsCodes": ["541512"],
        "minAwardAmountUsd": 500000,
        "recompeteWithinDays": 180,
        "maxItems": 50,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Found {len(items)} expiring federal IT contracts up for recompete")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/us-federal-contract-awards-radar').call({
    mode: 'newly_awarded',
    setAsideTypes: ['8A', 'SDVOSBC', 'WOSB'],
    states: ['VA', 'MD', 'TX'],
    minAwardAmountUsd: 100000,
    maxItems: 50,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Found ${items.length} small-business federal contract awards`);
```

### cURL / Clay.com / Make.com Direct HTTP

```bash
curl -X POST "https://api.apify.com/v2/acts/skybullet~us-federal-contract-awards-radar/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mode": "expiring_recompetes", "naicsCodes": ["541512"], "recompeteWithinDays": 180, "maxItems": 50}'
```

## Frequently Asked Questions (FAQ)

- **Do I need a SAM.gov or USAspending API key?** No. USAspending.gov API v2, Texas DIR (`data.texas.gov`), and NY State Authorities (`data.ny.gov`) are queried directly with zero user API keys required.
- **How does `expiring_recompetes` calculate countdown windows?** Every record with a valid period-of-performance end date computes `daysUntilExpiration` relative to today (UTC) and tags `recompeteWindow` as `<=90d`, `91-180d`, `181-365d`, or `>365d`.
- **Why are Texas DIR rows skipped when `minAwardAmountUsd > 0`?** Cooperative IT contracts on Texas DIR do not publish fixed ceiling values in the open-data table. Keep `minAwardAmountUsd: 0` (or run `sources: ["us_tx_dir"]` separately) to capture DIR termination dates and contact emails.
- **Can I inspect real output before running?** Check the sample JSON above or run any of the [pre-configured Example Tasks on Apify Store](https://apify.com/skybullet/us-federal-contract-awards-radar/examples) to preview and export live CSV, Excel, or JSON directly in Apify Console.

## Compliance & Attribution

- Strictly public government procurement contract awards (zero personal consumer PII; consumer webmail addresses scrubbed).
- Data attributed on every record to **USAspending.gov** (U.S. Dept. of the Treasury), **Texas DIR** (`data.texas.gov`), and **NY State Authorities Budget Office** (`data.ny.gov`).

## Typical Bulk Run Costs & Export Formats

Increase `maxItems` (up to `5000`) and `maxItemsPerSource` (up to `500`) for GovCon capture pipelines, incumbent tracking, market sizing, or **HubSpot / Salesforce / Clay / Google Sheets / CSV / Excel / JSON** syncs:

- **500 federal & state awards / expiring recompetes:** `~$1.41–$2.01` depending on plan tier (Gold+ → Free)
- **2,000 targeted NAICS / set-aside awards:** `~$5.61–$8.01`
- **5,000 multi-agency contract records:** `~$14.01–$20.01`

> **Ready-to-run automation:** Start from our [pre-configured GovCon Example Tasks on Apify Store](https://apify.com/skybullet/us-federal-contract-awards-radar/examples) or connect the Apify REST API (`run-sync-get-dataset-items`) in **Apify Schedules, n8n, or Make** to send a weekly Google Sheets + Slack digest of federal IT (`NAICS 541512`) and Texas DIR contracts expiring within 180 days.

Common searches solved: *USAspending scraper*, *expiring federal contracts recompete list*, *USAspending API v2 IDV GWAC export CSV*, *8(a) SDVOSB WOSB contract awards API*, *Texas DIR active IT contracts and vendor emails CSV*, *NY State Authority procurement contracts data*, *GovCon capture intelligence MCP*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **bids&tenders Canadian Municipal RFP Scraper (55+)** | Monitor live open Canadian municipal, regional & school-board RFPs with daily addendum delta tracking | [apify.com/skybullet/ca-municipal-bids-tenders](https://apify.com/skybullet/ca-municipal-bids-tenders) |
| **US & Canada Building Permits Scraper & API (9 Metros)** | Track private commercial & multifamily construction permits (`$50k–$1M+`) across 9 US & Canadian metros | [apify.com/skybullet/na-building-permits-radar](https://apify.com/skybullet/na-building-permits-radar) |
| **US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)** | Identify and vet bonded/insured US subcontractor partners in WA, OR, TX & CT for teaming agreements | [apify.com/skybullet/us-contractors-license-radar](https://apify.com/skybullet/us-contractors-license-radar) |
