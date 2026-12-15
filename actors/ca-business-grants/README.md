# Canadian Business Grants & Subsidies Scraper (1,600+)

Extracts active **Canadian federal and provincial business grants, non-repayable funding, wage subsidies, loans, and tax credits** from official Government of Canada and provincial grant boards (**Ontario Funding Opportunities**, **Agriculture and Agri-Food Canada**, and the **1,600+ program Open Canada ISED Business Benefits Finder** catalog) in a single lightweight `256 MB` pure-HTTP Actor with parsed **`closingWithin14Days`** urgency alerts.

## Why Use This Actor?

- **Three Official Government Sources Unified:** Combines real-time provincial intake pages (Ontario.ca live `OPEN` / `RESTRICTED` badges and deadlines), live federal agri-business grants (Agriculture and Agri-Food Canada), and the full 1,600+ program federal/provincial/territorial ISED Business Benefits Finder open-data catalog.
- **Urgency & Classification Built In:** Automatically classifies `jurisdiction` (`Federal`, `ON`, `BC`, `AB`, `QC`, `SK`, etc.), `fundingType` (`Grant / Non-Repayable`, `Loan / Financing`, `Tax Credit`, `Wage Subsidy`, `Advisory / Support`), extracts funding caps (`fundingCapSummary`), and flags **`closingWithin14Days: true`** on upcoming deadlines.
- **Built for Fractional CFOs, Grant Writers & SMB AI Assistants:** Schedule weekly in delta mode to receive only newly opened intakes and closing-soon deadlines.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/ca-business-grants
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "ca-business-grants": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/ca-business-grants"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified active grant / funding program | `$4.00 / 1k` (`$0.0040`) | `$3.60 / 1k` (`$0.0036`) | `$3.20 / 1k` (`$0.0032`) | `$2.80 / 1k` (`$0.0028`) |

- **Zero `result-item` charges** on unchanged weekly delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can pull **~1,240 grants** (~47 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "sources": ["ontario", "agcanada", "ised_catalog"],
  "jurisdictions": [],
  "fundingTypes": [],
  "query": "",
  "onlyOpen": true,
  "onlyClosingWithin14Days": false,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "ca-business-grants-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `sources` | array | `["ontario", "agcanada", "ised_catalog"]` | Grant sources to query (`ontario`, `agcanada`, `ised_catalog`). |
| `jurisdictions` | array | `[]` | Filter by `Federal` or Canadian province/territory (`ON`, `BC`, `AB`, `QC`, `SK`, `MB`, `NS`, `NB`, `NL`, `PE`, `YT`, `NT`, `NU`). |
| `fundingTypes` | array | `[]` | Filter by `Grant / Non-Repayable`, `Loan / Financing`, `Tax Credit`, `Wage Subsidy`, or `Advisory / Support`. |
| `query` | string | `""` | Keyword/sector filter across title, agency, summary, and eligibility (e.g., `"manufacturing"`, `"AI"`, `"export"`). |
| `onlyOpen` | boolean | `true` | Excludes programs explicitly marked `CLOSED`, `EXPIRED`, or `INACTIVE`. |
| `onlyClosingWithin14Days` | boolean | `false` | Emit only grants with a parsed upcoming deadline within the next 14 days. |
| `maxItems` | integer | `25` | Max billable `result-item` records emitted per run (`1`–`5000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Weekly delta alerts for newly opened grants, status changes, or deadline updates. |
| `stateKey` | string | `"ca-business-grants-delta"` | Named Key-Value Store for scheduled delta persistence. |
| `selfCheck` | boolean | `false` | Unbilled upstream grant portal health check. |

## Sample Output

```json
{
  "recordId": "ON-GRANT-6e0716fed88b",
  "sourceBoard": "ontario",
  "title": "Community Sport and Recreation Infrastructure Fund",
  "status": "OPEN",
  "organization": "Ministry of Sport",
  "jurisdiction": "ON",
  "fundingType": "Grant / Non-Repayable",
  "fundingCapSummary": "$500 million",
  "deadlineText": "Applications must be submitted by Tuesday, December 22, 2026, at 4 p.m. EST.",
  "deadlineDate": "2026-12-22",
  "daysUntilDeadline": 13,
  "closingWithin14Days": true,
  "summary": "The Community Sport and Recreation Infrastructure Fund (CSRIF) is a $500 million program that provides funding to Municipalities, Indigenous communities, Non-profit organizations, and For-profit organizations (new builds only).",
  "eligibilitySummary": "Eligible applicants include Ontario municipalities, Indigenous communities, non-profits, and for-profit organizations.",
  "sourceUrl": "https://www.ontario.ca/document/community-sport-and-recreation-infrastructure-fund/stream-1-repair-and-rehabilitation",
  "updatedAt": "2026-12-22",
  "extractedAt": "2026-12-09T12:16:24+00:00",
  "dataLicense": "Contains information licensed under the Open Government Licence – Ontario."
}
```

## Weekly Newly Opened & Closing-Soon Grant Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "ca-business-grants-delta"`** (or set **`onlyClosingWithin14Days: true`** for urgent deadline digests).
2. Schedule weekly in **Apify Schedules**.
3. Wire **Make.com / n8n**:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (deliver fresh grants & upcoming deadlines to CFOs, founders, or grant-writing teams)

## API Quickstart (Python & JavaScript)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/ca-business-grants").call(
    run_input={
        "sources": ["ontario", "agcanada", "ised_catalog"],
        "jurisdictions": ["Federal", "ON"],
        "onlyOpen": True,
        "query": "manufacturing",
        "maxItems": 25,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Fetched {len(items)} active Canadian funding programs")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/ca-business-grants').call({
    sources: ['ontario', 'agcanada'],
    onlyOpen: true,
    onlyClosingWithin14Days: true,
    maxItems: 25,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Found ${items.length} grants closing within 14 days`);
```

## Frequently Asked Questions (FAQ)

- **Which grant programs are covered?** Live Ontario provincial funding opportunities (`ontario.ca`), live federal agri-business & food-industry programs (`agriculture.canada.ca`), and the full `1,600+` program Open Canada ISED Business Benefits Finder catalog covering federal, provincial, and territorial grants, loans, tax credits, and wage subsidies.
- **How are `closingWithin14Days` alerts calculated?** Explicit deadline dates on live intake pages (and upcoming deadline clauses in descriptions) are parsed into ISO `deadlineDate` and `daysUntilDeadline`; historical program start dates are filtered out so only real upcoming deadlines trigger `closingWithin14Days: true`.
- **How much does a weekly alert schedule cost?** With `onlyNewSinceLastRun: true`, previously delivered grants with unchanged status/deadlines are skipped for `$0`—a typical weekly delta check emitting 3–10 newly opened or updated grants costs `$0.01–$0.05`.
- **Are there hidden compute or proxy costs?** No. All pricing is transparent Pay-Per-Event at `256 MB` RAM with `"Pay per event + usage"` disabled.
- **What licences apply to the extracted records?** Every record includes explicit `dataLicense` attribution under the Open Government Licence – Canada or Open Government Licence – Ontario, with zero personal consumer PII.

## Compliance & Attribution

- Outputs strictly public business funding records (PIPEDA-safe, zero personal consumer PII).
- Contains information licensed under the **Open Government Licence – Canada** and **Open Government Licence – Ontario**.

## Typical Bulk Run Costs & Export Formats

Raise `maxItems` beyond the 25-record preview to export the full cross-Canada funding catalog as **JSON, CSV, Excel, Airtable, Notion, or Google Sheets**:

- **500 filtered grants / subsidies / tax credits:** `~$1.41–$2.01` depending on plan tier (Gold+ → Free)
- **~1,700 programs (full ISED + Ontario + AgCanada snapshot):** `~$4.77–$6.81`

Common searches solved: *Canadian business grants API*, *ISED Business Benefits Finder scraper*, *Ontario funding opportunities CSV*, *Agriculture Canada grants tracker*, *Canadian wage subsidy and tax credit list*, *14-day grant deadline Slack alerts*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **bids&tenders Canadian Municipal RFP Scraper (55+)** | Pair non-dilutive Canadian grant discovery with open municipal, regional & school-board RFPs | [apify.com/skybullet/ca-municipal-bids-tenders](https://apify.com/skybullet/ca-municipal-bids-tenders) |
| **Health Canada NOC & Clinical Trials Scraper (DIN API)** | Track Canadian biotech/pharma drug approvals, DINs & clinical trials alongside R&D funding programs | [apify.com/skybullet/health-canada-noc-trials](https://apify.com/skybullet/health-canada-noc-trials) |
| **Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)** | Identify newly licensed Canadian construction & trade businesses eligible for hiring, equipment & green-retrofit incentives | [apify.com/skybullet/ca-contractors-radar](https://apify.com/skybullet/ca-contractors-radar) |
