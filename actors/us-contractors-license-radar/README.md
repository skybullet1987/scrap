# US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)

Extracts **350,000+ licensed, bonded, insured, expiring, suspended, and revoked US construction and trade contractors**—plus **cancelled and impaired surety bond alerts**—from **5 live official US state open-data registries** (**Washington L&I**, **Washington L&I Surety Bond Registry**, **Oregon CCB**, **Texas TDLR**, and **Connecticut DCP**) in a single lightweight `256 MB` pure-HTTP Pay-Per-Event Actor.

## Why Use This Actor?

- **Five Official State Datasets Unified (Zero Proxies, Zero API Keys):**
  - **`us_wa_lni`** — Washington State Dept. of Labor & Industries (`161,000+` contractors: `76,000+` Active, `61,000+` Expired, `9,600+` **Suspended**, `4,600+` Out of Business), **cross-linked live** by licence number with Washington's Surety Bond registry.
  - **`us_wa_bond_alerts`** — Direct feed of Washington State **cancelled, impaired, or expiring-soon surety bonds** (carrier name, USD bond amount, cancellation/expiration dates).
  - **`us_or_ccb`** — Oregon Construction Contractors Board active licences with **both surety bond carrier/USD amount AND General Liability insurance carrier/USD coverage + expiry dates**.
  - **`us_tx_tdlr`** — Texas Dept. of Licensing & Regulation (`36,400+` A/C HVAC, Electrical, Appliance Installation, Electrical Sign, and Elevator Contractors).
  - **`us_ct_dcp`** — Connecticut Dept. of Consumer Protection (`136,000+` Home Improvement Contractors: `24,700+` Active, plus Suspended, Revoked, Denied, and Active Under Review).
- **Built for Commercial Insurance, Surety Underwriters, Lenders & B2B Lead Gen:** Target newly licensed LLCs needing first-year policies (`newly_licensed`), policies/licences renewing within 60 days (`expiring_soon`), or suspended licences and cancelled surety bonds for vendor-risk compliance (`flagged_enforcement`).
- **Business-Focused Privacy Controls:** Intentionally omits individual principal / RMI / owner personal-name columns and scrubs consumer webmail addresses if encountered.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/us-contractors-license-radar
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "us-contractors-license-radar": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/us-contractors-license-radar"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified US contractor / bond signal record | `$5.00 / 1k` (`$0.0050`) | `$4.50 / 1k` (`$0.0045`) | `$4.00 / 1k` (`$0.0040`) | `$3.50 / 1k` (`$0.0035`) |

- **Zero `result-item` charges** on unchanged delta runs or `selfCheck: true` checks.
- On Apify's **$5 Free plan credit**, you can pull **~995 verified US contractor / bond records** (~38 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "mode": "all_signals",
  "sources": ["us_wa_lni", "us_wa_bond_alerts", "us_or_ccb", "us_tx_tdlr", "us_ct_dcp"],
  "states": [],
  "tradeCategory": [],
  "query": "",
  "newlyLicensedDays": 90,
  "expiringWithinDays": 60,
  "minBondAmountUsd": 0,
  "maxItemsPerSource": 25,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "us-contractors-license-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"all_signals"` | `"all_signals"`, `"newly_licensed"`, `"flagged_enforcement"` (suspended, revoked, denied, under review, cancelled/impaired bond), or `"expiring_soon"` (licence/bond/insurance renewals). |
| `sources` | array | All 5 sources | Official state APIs: `us_wa_lni`, `us_wa_bond_alerts`, `us_or_ccb`, `us_tx_tdlr`, `us_ct_dcp`. |
| `states` | array | `[]` | Optional 2-letter US state filter (matches `state` or `licensingState`). |
| `tradeCategory` | array | `[]` | Filter by normalized trade (`General / Home Improvement`, `Electrical`, `HVAC / Air Conditioning`, `Plumbing & Mechanical`, `Roofing & Exterior`, `Painting & Finishing`, `Elevator / Industrial`, `Specialty Trade`). |
| `query` | string | `""` | Keyword filter across business name, licence number, WA UBI, city, county, specialty, bond carrier, or GL insurer. |
| `newlyLicensedDays` | integer | `90` | Lookback window in days (`1`–`3650`) for `isNewlyLicensed` and `newly_licensed` mode. |
| `expiringWithinDays` | integer | `60` | Lookahead window in days (`1`–`730`) for `expiring_soon` mode. |
| `minBondAmountUsd` | integer | `0` | Minimum USD surety bond filter (`us_wa_lni`, `us_wa_bond_alerts`, `us_or_ccb`). |
| `maxItemsPerSource` | integer | `25` | Candidate cap per state registry before interleaving (`1`–`1000`). |
| `maxItems` | integer | `25` | Max billable `result-item` records emitted per run (`1`–`5000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Delta mode emitting only newly licensed contractors, bond cancellations, or status/expiration transitions. |
| `stateKey` | string | `"us-contractors-license-delta"` | Named Key-Value Store for scheduled delta tracking. |
| `selfCheck` | boolean | `false` | Unbilled live reachability check across selected state registries. |

## Sample Output

```json
{
  "recordId": "US-OR-238289",
  "sourceRegistry": "us_or_ccb",
  "registryName": "Oregon Construction Contractors Board (CCB)",
  "licensingState": "OR",
  "companyName": "RESPECT THE SIGN LLC",
  "licenceNumber": "238289",
  "entityType": "Nonexempt",
  "tradeCategory": "Specialty Trade",
  "rawLicenseType": "Residential Specialty Contractor",
  "normalizedStatus": "ACTIVE",
  "rawStatus": "Active (Bonded & Insured)",
  "signalType": "ACTIVE_LICENSED",
  "isFlagged": false,
  "isNewlyLicensed": false,
  "bondImpairedOrCancelled": false,
  "issueDate": "2021-11-01",
  "expirationDate": "2027-11-01",
  "daysUntilExpiration": 326,
  "eventDate": "2021-11-01",
  "bondCompany": "WESTERN SURETY COMPANY",
  "bondAmountUsd": 20000,
  "bondExpirationDate": "2027-11-01",
  "insuranceCompany": "RED SHIELD INS CO",
  "insuranceAmountUsd": 1000000,
  "insuranceExpirationDate": "2027-08-13",
  "address": "5901 NE 91ST AVE",
  "city": "Vancouver",
  "state": "WA",
  "zipCode": "98662",
  "businessPhone": "360-241-2100",
  "sourceUrl": "https://search.ccb.state.or.us/search/",
  "extractedAt": "2026-12-10T21:45:00+00:00",
  "dataLicense": "Public state open data — Oregon Construction Contractors Board (data.oregon.gov)."
}
```

## Example AI Agent / MCP Prompts (Claude, Cursor & Windsurf)

Once connected via `mcp.apify.com`, ask your agent:
- *"List newly licensed Washington and Oregon contractors from the past 30 days with at least a `$25,000` surety bond."*
- *"Pull the latest cancelled or impaired Washington L&I surety bonds so our underwriting team can follow up."*
- *"Find active Texas HVAC (`A/C Contractor`) and Oregon CCB licences expiring within the next 60 days."*

## API Quickstart (Python, JavaScript & cURL / Clay HTTP API)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/us-contractors-license-radar").call(
    run_input={
        "mode": "flagged_enforcement",
        "sources": ["us_wa_lni", "us_wa_bond_alerts", "us_ct_dcp"],
        "maxItems": 50,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Found {len(items)} flagged US contractors & bond cancellation alerts")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/us-contractors-license-radar').call({
    mode: 'expiring_soon',
    sources: ['us_wa_lni', 'us_or_ccb', 'us_tx_tdlr'],
    expiringWithinDays: 60,
    maxItems: 100,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Found ${items.length} contractors expiring within 60 days`);
```

### cURL / Clay.com / Make.com Direct HTTP

```bash
curl -X POST "https://api.apify.com/v2/acts/skybullet~us-contractors-license-radar/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mode": "newly_licensed", "newlyLicensedDays": 30, "minBondAmountUsd": 20000, "maxItems": 100}'
```

## Frequently Asked Questions (FAQ)

- **Which registries include surety bond and general liability insurance details?** Washington (`us_wa_lni` and `us_wa_bond_alerts`) includes `bondCompany`, `bondAmountUsd`, `bondExpirationDate`, `bondCancelDate`, and `bondImpairedOrCancelled` cross-linked live from L&I's bond registry. Oregon (`us_or_ccb`) includes both surety bond fields **and** `insuranceCompany`, `insuranceAmountUsd` (commonly `$500k–$2M`), and `insuranceExpirationDate`.
- **How are newly licensed Oregon contractors sorted?** Records are filtered to bonded numeric CCB licences and sorted numerically descending (`license_number::number DESC`), surfacing the freshest registrations with complete bond and insurance details.
- **How does delta mode avoid duplicate charges?** Enable `onlyNewSinceLastRun: true`—each record stores `normalizedStatus|expirationDate|bondImpairedOrCancelled` in `stateKey`, skipping unchanged firms for `$0` and re-emitting only when a contractor gets newly licensed, flips status, or has a bond cancelled/impaired.
- **Can I export a real sample CSV before running a large batch?** Yes—run the default 25-item preview or pick any state workflow under [Example Tasks on Apify Store](https://apify.com/skybullet/us-contractors-license-radar/examples) and download CSV, Excel, or JSON directly from the Apify Console dataset tab.
- **Are personal principal or owner names exported?** No. Individual principal / RMI / owner personal-name columns are intentionally omitted for cleaner B2B privacy compliance.

## Compliance & Source Coverage Notes

- `us_or_ccb` publishes currently active bonded/insured licences only (skipped in `flagged_enforcement`).
- `us_tx_tdlr` publishes active contractor licences with expiration dates only (skipped in `newly_licensed` and `flagged_enforcement`).
- Every record carries explicit `dataLicense` attribution to Washington L&I (`data.wa.gov`), Oregon CCB (`data.oregon.gov`), Texas TDLR (`data.texas.gov`), or Connecticut DCP (`data.ct.gov`).

## Typical Bulk Run Costs & Export Formats

Raise `maxItems` (up to `5000`) and `maxItemsPerSource` (up to `1000`) for commercial insurance renewal campaigns, surety prospecting, or **Clay / HubSpot / Salesforce / CSV / Excel / JSON** pipelines:

- **500 licensed, expiring, or bond-alert contractors:** `~$1.76–$2.51` depending on plan tier (Gold+ → Free)
- **2,000 state-licensed trade contractors:** `~$7.01–$10.01`
- **5,000 multi-state bonded contractor leads:** `~$17.51–$25.01`

> **Ready-to-run automation:** Start from our [pre-configured state & bond Example Tasks on Apify Store](https://apify.com/skybullet/us-contractors-license-radar/examples) or connect the Apify REST API (`run-sync-get-dataset-items`) in **Apify Schedules, n8n, or Make** to send daily Slack alerts whenever WA surety bonds are cancelled/impaired or WA/CT contractor licences are suspended.

Common searches solved: *Washington L&I contractor list CSV*, *WA L&I cancelled surety bond API*, *Oregon CCB active licensed contractors scraper*, *Oregon contractor general liability insurance expiration leads*, *Texas TDLR A/C HVAC and electrical contractor database*, *Connecticut home improvement contractor HIC lookup API*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)** | Same unified radar schema across Canada: Quebec RBQ (surety bonds + RENA debarments), Toronto, Calgary, Edmonton & Vancouver | [apify.com/skybullet/ca-contractors-radar](https://apify.com/skybullet/ca-contractors-radar) |
| **US & Canada Building Permits Scraper & API (9 Metros)** | Spot active `$50k–$1M+` residential, commercial, solar & EV projects across LA, Austin, Seattle, Cincinnati, DC Metro & Canada | [apify.com/skybullet/na-building-permits-radar](https://apify.com/skybullet/na-building-permits-radar) |
| **FDA, CPSC, USDA & CFIA Recalls Scraper & API** | Screen suppliers and vendors against live public enforcement, safety recall & debarment feeds | [apify.com/skybullet/global-regulatory-recalls-watch](https://apify.com/skybullet/global-regulatory-recalls-watch) |
