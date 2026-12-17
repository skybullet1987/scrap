# US & Canada Building Permits Scraper & API (9 Metros)

Aggregates **newly issued high-value commercial, residential, multifamily, industrial, solar, and EV building permits** across **9 major North American metros** (**Los Angeles, Austin, Seattle, Cincinnati, DC Metro / Montgomery County MD, Toronto, Calgary, Edmonton, and Vancouver**) from official municipal open-data APIs in a single `256 MB` pure-HTTP Pay-Per-Event Actor.

## Why Use This Actor?

- **Nine Live Municipal Permit Portals (5 US + 4 Canada):**
  - **`us_los_angeles`** — LADBS Issued Building Permits (includes native **`solar`** & **`ev`** flags).
  - **`us_austin`** — Austin Issued Construction Permits (includes **contractor company name, business phone**, and direct permit link).
  - **`us_seattle`** — Seattle SDCI Building Permits (estimated project cost, housing units added, contractor name, direct portal link).
  - **`us_cincinnati`** — Cincinnati Building Permits (estimated project cost, general contractor name, direct portal link).
  - **`us_montgomery_md`** — Montgomery County MD (Bethesda / Rockville / Silver Spring — DC Metro) declared valuations & square footage.
  - **`ca_toronto`** — City of Toronto Active Building Permits (`EST_CONST_COST`, `BUILDER_NAME`, dwelling units created).
  - **`ca_calgary`** — City of Calgary Building Permits (estimated cost, contractor/applicant name, community, coordinates).
  - **`ca_edmonton`** — City of Edmonton General Building Permits (construction value, building type, neighbourhood).
  - **`ca_vancouver`** — City of Vancouver Issued Building Permits (`52,900+` permits with project value, contractor, and applicant).
- **High-Value Lead Filtering Out of the Box:** Defaults to `minValuation: 50000`, assigns `valuationTier` (`MEGA_1M_PLUS`, `HIGH_250K_TO_1M`, `MID_50K_TO_250K`, `STANDARD_UNDER_50K`), normalizes `propertyClass` (`Commercial`, `Multifamily`, `Residential`, `Industrial`), and auto-tags **`signalTags`** (`New Construction`, `Solar / EV`, `HVAC / Mechanical`, `Electrical`, `Plumbing`, `Roofing`, `Commercial TI`, `Multifamily / ADU`, `Demolition`).

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/na-building-permits-radar
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "na-building-permits-radar": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/na-building-permits-radar"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified building permit record | `$4.00 / 1k` (`$0.0040`) | `$3.60 / 1k` (`$0.0036`) | `$3.20 / 1k` (`$0.0032`) | `$2.80 / 1k` (`$0.0028`) |

- **Zero `result-item` charges** on unchanged daily delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can pull **~1,240 high-value building permits** (~47 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "sources": ["us_los_angeles", "us_austin", "us_seattle", "us_cincinnati", "us_montgomery_md", "ca_toronto", "ca_calgary", "ca_edmonton", "ca_vancouver"],
  "countries": [],
  "propertyClasses": [],
  "signalTags": [],
  "minValuation": 50000,
  "query": "",
  "sinceDate": "",
  "maxItemsPerSource": 15,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "na-building-permits-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `sources` | array | All 9 metros | Permit portals: `us_los_angeles`, `us_austin`, `us_seattle`, `us_cincinnati`, `us_montgomery_md`, `ca_toronto`, `ca_calgary`, `ca_edmonton`, `ca_vancouver`. |
| `countries` | array | `[]` | Restrict to `US` and/or `CA`. Leave empty for both. |
| `propertyClasses` | array | `[]` | Filter by `Commercial`, `Residential`, `Multifamily`, `Industrial`, or `Other`. |
| `signalTags` | array | `[]` | Filter by trade/project tags: `New Construction`, `Solar / EV`, `HVAC / Mechanical`, `Electrical`, `Plumbing`, `Roofing`, `Commercial TI`, `Multifamily / ADU`, `Demolition`. |
| `minValuation` | integer | `50000` | Minimum declared construction cost in local currency (`USD` for US metros, `CAD` for Canadian metros). |
| `query` | string | `""` | Keyword filter across scope description, contractor/builder name, address, permit type, neighborhood, and permit number. |
| `sinceDate` | string | `""` | Minimum ISO issued date (`YYYY-MM-DD`). |
| `maxItemsPerSource` | integer | `15` | Candidate cap per metro portal before interleaving (`1`–`500`). |
| `maxItems` | integer | `25` | Maximum billable `result-item` permit records emitted per run (`1`–`5000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Daily delta alerts emitting only newly issued permits or status/valuation revisions. |
| `stateKey` | string | `"na-building-permits-delta"` | Named Key-Value Store for delta tracking. |
| `selfCheck` | boolean | `false` | Unbilled live reachability check across selected metro APIs. |

## Sample Output

```json
{
  "recordId": "US-AUS-2022-034654-BP",
  "sourceMetro": "us_austin",
  "country": "US",
  "city": "Austin",
  "stateOrProvince": "TX",
  "address": "1806 W BRAKER LN BLDG 1",
  "postalOrZip": "78758",
  "permitNumber": "2022-034654 BP",
  "status": "Active",
  "propertyClass": "Commercial",
  "permitType": "Building Permit",
  "workClass": "New",
  "estimatedValuation": 1500000,
  "currency": "USD",
  "valuationTier": "MEGA_1M_PLUS",
  "signalTags": ["New Construction", "Commercial TI"],
  "isSolarOrEv": false,
  "contractorName": "Siegert Design And Construction",
  "contractorPhone": "512-626-7774",
  "description": "New Construction of a Restaurant (4706 sf) with Covered Patio (2040 sf.) total 6746 sf.",
  "appliedDate": "2022-01-03",
  "issueDate": "2026-12-07",
  "expirationDate": "2027-06-06",
  "sourceUrl": "https://abc.austintexas.gov/web/permit/public-search-other?t_detail=1&t_selected_folderrsn=12894338",
  "extractedAt": "2026-12-10T21:45:00+00:00",
  "dataLicense": "Public municipal open data — City of Austin Development Services (data.austintexas.gov)."
}
```

## Example AI Agent / MCP Prompts (Claude, Cursor & Windsurf)

Once connected via `mcp.apify.com`, prompt your agent directly:
- *"Pull the newest `$250k+` commercial and multifamily building permits in Austin, Seattle, and Toronto with contractor names."*
- *"Find recent Los Angeles and Vancouver building permits tagged `Solar / EV` issued this month."*
- *"Show all `$1M+` (`MEGA_1M_PLUS`) construction permits across the US and Canada and summarize top builders."*

## API Quickstart (Python, JavaScript & cURL / Clay HTTP API)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/na-building-permits-radar").call(
    run_input={
        "countries": ["US", "CA"],
        "propertyClasses": ["Commercial", "Multifamily"],
        "minValuation": 250000,
        "maxItems": 50,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Fetched {len(items)} $250k+ commercial/multifamily building permits")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/na-building-permits-radar').call({
    countries: ['US', 'CA'],
    signalTags: ['Solar / EV', 'New Construction'],
    minValuation: 100000,
    maxItems: 50,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Found ${items.length} high-value construction leads`);
```

### cURL / Clay.com / Make.com Direct HTTP

```bash
curl -X POST "https://api.apify.com/v2/acts/skybullet~na-building-permits-radar/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"minValuation": 250000, "maxItemsPerSource": 25, "maxItems": 100, "onlyNewSinceLastRun": true}'
```

## Frequently Asked Questions (FAQ)

- **Why are US and Canadian currencies kept separate?** Declared costs stay faithful to each city's official record (`USD` for US metros, `CAD` for Canadian metros) in `estimatedValuation` + `currency` so valuation audits never drift from FX rounding.
- **Which metros include contractor names and phone numbers?** Austin publishes both `contractorName` and `contractorPhone`; Seattle, Cincinnati, Toronto, Calgary, and Vancouver publish `contractorName` / builder / applicant fields whenever declared on the permit; Los Angeles and Montgomery County publish site-level permits (with LA adding native `solar` and `ev` booleans) ready to enrich in Clay or Apollo.
- **Can I get live daily permit alerts without paying twice for the same project?** Yes. Enable `onlyNewSinceLastRun: true` and schedule daily in Apify Schedules, Make.com, or n8n—previously emitted permits with unchanged status and valuation are skipped for `$0`.
- **Are there proxy fees or browser compute surcharges?** No. All 9 metros are fetched directly over official open-data APIs at `256 MB` RAM with `"Pay per event + usage"` turned off.
- **Where can I preview a real CSV export?** Run the default 25-item preview or open any city workflow under [Example Tasks on Apify Store](https://apify.com/skybullet/na-building-permits-radar/examples) to inspect and download live normalized CSV, Excel, or JSON output directly from Apify Console.

## Compliance & Attribution

- Outputs strictly official municipal open-data construction permits with explicit `dataLicense` attribution per city and consumer email sanitization.

## Typical Bulk Run Costs & Export Formats

Increase `maxItems` (up to `5000`) and `maxItemsPerSource` (up to `500`) beyond the 25-record preview for agency lead pipelines in **Clay, HubSpot, Salesforce, Google Sheets, n8n, Make.com, CSV, Excel, or JSON**:

- **500 high-value permits (`$50k+` / `$250k+`):** `~$1.41–$2.01` depending on plan tier (Gold+ → Free)
- **1,000 building permit leads:** `~$2.81–$4.01`
- **5,000 multi-metro construction permits:** `~$14.01–$20.01`

> **Ready-to-run automation:** Start from our [pre-configured city Example Tasks on Apify Store](https://apify.com/skybullet/na-building-permits-radar/examples) or connect the Apify REST API (`run-sync-get-dataset-items`) in **Apify Schedules, n8n, Make, or Clay** to append daily `$250k+` permits to Google Sheets and push instant Slack alerts on `$1M+` (`MEGA_1M_PLUS`) filings.

Common searches solved: *building permits API scraper*, *Los Angeles LADBS solar and EV permit data*, *Austin construction permits contractor phone CSV*, *Seattle SDCI building permits API*, *Toronto active building permits dataset*, *Calgary Edmonton Vancouver building permits leads*, *Clay Apify construction leads*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)** | Cross-reference permit builders or prospect `350,000+` bonded/insured US contractors in WA, OR, TX & CT | [apify.com/skybullet/us-contractors-license-radar](https://apify.com/skybullet/us-contractors-license-radar) |
| **Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)** | Prospect newly licensed contractors or check RBQ/RENA restrictions in Toronto, Calgary, Edmonton, Vancouver & Quebec | [apify.com/skybullet/ca-contractors-radar](https://apify.com/skybullet/ca-contractors-radar) |
| **USAspending Federal Contracts & Recompetes Scraper** | Add public-sector commercial construction awards (`NAICS 236220`) & expiring federal contracts | [apify.com/skybullet/us-federal-contract-awards-radar](https://apify.com/skybullet/us-federal-contract-awards-radar) |
