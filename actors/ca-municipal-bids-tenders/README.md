# bids&tenders Canadian Municipal RFP Scraper (55+)

Aggregates live public RFPs, RFQs, RFTs, and municipal tenders across **55 verified Canadian municipal, regional, and school-board `*.bidsandtenders.ca` portals** (plus any custom `*.bidsandtenders.ca` subdomain) in a single lightweight `256 MB` pure-HTTP XHR Actor—with **Buy Ontario / Canadian domestic-content detection** and **daily new-addendum delta alerts**.

## Why Use This Actor?

- **One Feed Instead of 55+ Separate City Portals:** Canadian cities, regional governments, and school boards run isolated `*.bidsandtenders.ca` portals with no unified provincial aggregator. Query all 55 verified portals (or filter by province, agency type, or custom subdomain list) in one run.
- **Buy Ontario & Domestic Content Tagging:** Automatically flags `buyOntarioMentioned` and `domesticContentSignals` (Buy Ontario, Building Ontario, Canadian content, CFTA/CETA).
- **New-Addendum & Closing-Date Alerts:** Delta mode tracks `status + addendumsCount + closingAt` so daily schedules alert your bid team not just on new RFPs, but also whenever a live tender posts a new addendum or extends its deadline.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/ca-municipal-bids-tenders
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "ca-municipal-bids-tenders": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/ca-municipal-bids-tenders"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified municipal bid / tender opportunity | `$4.00 / 1k` (`$0.0040`) | `$3.60 / 1k` (`$0.0036`) | `$3.20 / 1k` (`$0.0032`) | `$2.80 / 1k` (`$0.0028`) |

- **Zero `result-item` charges** on unchanged daily delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can pull **~1,240 live tenders** (~47 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "subdomains": ["oakville", "hamilton", "york", "mississauga", "london"],
  "status": "Open",
  "query": "",
  "onlyBuyOntario": false,
  "maxItemsPerPortal": 15,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "ca-bids-tenders-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `subdomains` | array | `["oakville", "hamilton", "york", "mississauga", "london"]` | Specific `*.bidsandtenders.ca` subdomains or full URLs. Leave empty `[]` to sweep all 55 verified Canadian portals. |
| `provinces` | array | `[]` | Province codes (`ON`, `BC`, `AB`, `SK`, `NS`, `NB`) used when `subdomains` is empty. |
| `agencyTypes` | array | `[]` | Filter by `Municipality`, `Regional Government`, or `School Board`. |
| `status` | string | `"Open"` | `"Open"`, `"Closed"`, `"Awarded"`, or `"All"`. |
| `query` | string | `""` | Keyword filter across bid number, title, municipality, and description. |
| `onlyBuyOntario` | boolean | `false` | Emit only tenders mentioning Buy Ontario or Canadian domestic-content preference. |
| `closingWithinDays` | integer | *(none)* | Optional upper bound on `daysLeft` (e.g., `14` for urgent closing-soon tenders). |
| `maxItemsPerPortal` | integer | `15` | Max bids fetched per portal with automatic multi-page pagination (`1`–`200`). |
| `maxItems` | integer | `25` | Max billable `result-item` rows emitted per run (`1`–`50000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Delta alerts for newly posted bids, new addendums, or closing-date changes. |
| `stateKey` | string | `"ca-bids-tenders-delta"` | Named Key-Value Store for scheduled delta persistence. |
| `selfCheck` | boolean | `false` | Unbilled upstream portal connectivity check. |

## Sample Output

```json
{
  "recordId": "hamilton:7d69ae0c-3978-41c7-8bb5-dcf360cf1c02",
  "bidNumber": "C11-67-26",
  "bidType": "RFP",
  "title": "C11-67-26 - Proposal for Supply, Delivery, Installation and Maintenance of New and Existing Water Meters for the City of Hamilton",
  "status": "Open",
  "organization": "City of Hamilton",
  "subdomain": "hamilton",
  "province": "ON",
  "agencyType": "Municipality",
  "scope": "Public",
  "publishedAt": "2026-11-04T15:00:59+00:00",
  "closingAt": "2026-12-10T20:00:59+00:00",
  "closingDisplay": "Thu Dec 10, 2026 3:00:59 PM (EST)",
  "daysLeft": 1,
  "documentsCount": 4,
  "addendumsCount": 2,
  "planTakersCount": 14,
  "buyOntarioMentioned": false,
  "domesticContentSignals": [],
  "sourceUrl": "https://hamilton.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/7d69ae0c-3978-41c7-8bb5-dcf360cf1c02",
  "documentsUrl": "https://hamilton.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/7d69ae0c-3978-41c7-8bb5-dcf360cf1c02/#Document",
  "addendumsUrl": "https://hamilton.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/7d69ae0c-3978-41c7-8bb5-dcf360cf1c02/#Addendum",
  "updatedAt": "2026-11-04T15:00:59+00:00",
  "extractedAt": "2026-12-09T12:16:22+00:00",
  "dataLicense": "Public municipal procurement notice aggregated from official Canadian *.bidsandtenders.ca portals."
}
```

## Built-In 55-Portal Coverage

- **Ontario Municipalities (33):** Oakville, Hamilton, Mississauga, Brampton, London, Vaughan, Markham, Burlington, Kitchener, Waterloo, Guelph, Barrie, Oshawa, Richmond Hill, Whitby, Ajax, Pickering, Newmarket, Aurora, Milton, Brantford, St. Catharines, Thunder Bay, Greater Sudbury, Halton Hills, Caledon, Clarington, Belleville, Cornwall, Sarnia, Chatham-Kent, Welland, Niagara Falls.
- **Ontario Regions & Counties (7):** York Region, Peel Region, Durham Region, Niagara Region, Region of Waterloo, Oxford County, Middlesex County.
- **Ontario School Boards (7):** YRDSB, HDSB, WRDSB, TVDSB, DDSB, OCDSB, UGDSB.
- **Atlantic, Prairies & Western Canada (8):** Halifax (NS), Moncton (NB), Saskatoon (SK), Lethbridge (AB), Red Deer (AB), Surrey (BC), Burnaby (BC), Abbotsford (BC).
- **Custom Subdomains:** Pass any additional `*.bidsandtenders.ca` subdomain in `subdomains` and the Actor resolves it automatically.

## Daily Municipal RFP & Addendum Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "ca-bids-tenders-delta"`** (leave `subdomains: []` to monitor all 55 portals nationwide).
2. Schedule every morning in **Apify Schedules** (a typical daily run emitting 15–30 fresh bids/addendums costs `$0.05–$0.13`).
3. Wire **Make.com / n8n**:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (deliver daily RFPs & addendums to your estimating team)

## API Quickstart (Python & JavaScript)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/ca-municipal-bids-tenders").call(
    run_input={
        "provinces": ["ON"],
        "status": "Open",
        "onlyBuyOntario": False,
        "closingWithinDays": 14,
        "maxItems": 50,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Fetched {len(items)} open Ontario municipal tenders")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/ca-municipal-bids-tenders').call({
    subdomains: [],
    status: 'Open',
    onlyNewSinceLastRun: true,
    stateKey: 'ca-bids-tenders-delta',
    maxItems: 100,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Fetched ${items.length} new municipal RFPs or addendums`);
```

## Frequently Asked Questions (FAQ)

- **Can I add municipalities outside the 55 built-in portals?** Yes! Pass any valid `*.bidsandtenders.ca` subdomain (or paste its full portal URL) into `subdomains`—the Actor resolves its agency search endpoint automatically.
- **How does addendum tracking work in delta mode?** Each bid's delta fingerprint includes `status + addendumsCount + closingAt`. If an open tender publishes a new addendum or extends its closing date, your scheduled run automatically re-emits it so your estimating team never misses an update.
- **Can I scrape historical `Closed` or `Awarded` bids?** Yes. Set `status` to `"Closed"`, `"Awarded"`, or `"All"` and increase `maxItemsPerPortal` (up to `200`); automatic multi-page pagination fetches across pages seamlessly.
- **Does this require residential proxies or a slow headless browser?** No. It queries each portal's live public JSON search XHR endpoint concurrently with isolated per-portal sessions at `256 MB` RAM—a full 55-portal sweep takes ~35–40 seconds with zero proxy surcharges.
- **Is this compliant with PIPEDA?** Yes. Only public municipal procurement notices and agency links are extracted (zero personal consumer PII).

## Typical Bulk Run Costs & Export Formats

Increase `maxItems` and `maxItemsPerPortal` past the 25-record preview to sweep all 55 portals or archive historical `Closed` / `Awarded` tenders into **JSON, CSV, Excel, Google Sheets, HubSpot, or Clay**:

- **500 municipal tenders across 55 portals:** `~$1.41–$2.01` depending on plan tier (Gold+ → Free)
- **2,000 historical closed / awarded bids:** `~$5.61–$8.01`

> **Ready-to-run automation:** Start from our [pre-configured Apify Example Tasks](https://apify.com/skybullet/ca-municipal-bids-tenders/examples) or connect the Apify REST API (`run-sync-get-dataset-items`) in **Apify Schedules, n8n, or Make** to sweep all 55 portals every morning and route new RFPs and addendums straight into Google Sheets and Slack.

Common searches solved: *bidsandtenders scraper*, *Canadian municipal RFP API*, *Ontario municipal tenders CSV*, *Buy Ontario procurement monitor*, *school board RFP aggregator Canada*, *automated tender addendum alerts n8n / Make*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **USAspending Federal Contracts & Recompetes Scraper** | Expand into US federal contracts, IDVs/GWACs (USAspending.gov), Texas DIR & NY State contracts with recompete countdowns | [apify.com/skybullet/us-federal-contract-awards-radar](https://apify.com/skybullet/us-federal-contract-awards-radar) |
| **Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)** | Vet subcontractors across Quebec RBQ (surety bonds + RENA debarments), Toronto, Calgary, Edmonton & Vancouver before bidding | [apify.com/skybullet/ca-contractors-radar](https://apify.com/skybullet/ca-contractors-radar) |
| **US & Canada Building Permits Scraper & API (9 Metros)** | Spot upcoming private commercial & multifamily construction projects (`$50k–$1M+`) across 9 North American metros | [apify.com/skybullet/na-building-permits-radar](https://apify.com/skybullet/na-building-permits-radar) |
