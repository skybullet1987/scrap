# FDA, CPSC, USDA & CFIA Recalls Scraper & API

Unifies **92,000+ official product recalls, enforcement actions, safety alerts, and public-contract debarments** across **7 live government sources** (**openFDA Food, Drug & Medical Device Enforcement**, **US CPSC Consumer Product Recalls**, **USDA FSIS Meat/Poultry/Egg Recalls**, **CFIA Canada Live Food Recall RSS**, and **Quebec AMP RENA Debarments**) in a single `256 MB` pure-HTTP Pay-Per-Event Actor with normalized severity tiers (`CRITICAL_CLASS_I` → `DEBARMENT`).

## Why Use This Actor?

- **Seven Official Feeds, One Schema (Zero API Keys, Zero Browsers):**
  - **`us_fda_food`** — openFDA Food Enforcement (`29,600+` Class I/II/III recalls).
  - **`us_fda_drug`** — openFDA Drug Enforcement (`18,200+` recalls).
  - **`us_fda_device`** — openFDA Medical Device Enforcement (`40,700+` recalls).
  - **`us_cpsc`** — U.S. Consumer Product Safety Commission recalls (`saferproducts.gov`) with fire/choking/burn severity elevation and quantity affected.
  - **`us_usda_fsis`** — USDA FSIS active & archived recalls and Public Health Alerts (`2,000+` records).
  - **`ca_cfia_recalls`** — Canadian Food Inspection Agency live RSS recall alerts (`recalls-rappels.canada.ca`).
  - **`ca_qc_rena`** — Quebec AMP RENA public-contract debarment registry (`1,780+` barred entities; omits individual-owner/shareholder fields).
- **Built for Supply-Chain Risk, QA, Legal Intake & AI Compliance Agents:** Screen vendors, ingredients, devices, or consumer SKUs via REST API or MCP, or schedule daily delta runs for new Class I recalls and debarments.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/global-regulatory-recalls-watch
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "global-regulatory-recalls-watch": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/global-regulatory-recalls-watch"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified recall, safety alert, or debarment record | `$4.00 / 1k` (`$0.0040`) | `$3.60 / 1k` (`$0.0036`) | `$3.20 / 1k` (`$0.0032`) | `$2.80 / 1k` (`$0.0028`) |

- **Zero `result-item` charges** on unchanged delta runs or `selfCheck: true` probes.
- On Apify's **$5 Free plan credit**, you can pull **~1,240 recall & debarment records** (~47 default 25-item runs) to validate data quality before upgrading.

## Sample Input

```json
{
  "sources": ["us_fda_food", "us_fda_drug", "us_fda_device", "us_cpsc", "us_usda_fsis", "ca_cfia_recalls", "ca_qc_rena"],
  "severities": [],
  "sectors": [],
  "onlyOngoing": false,
  "query": "",
  "sinceDate": "",
  "maxItemsPerSource": 20,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "global-regulatory-recalls-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `sources` | array | All 7 feeds | Sources to fetch: `us_fda_food`, `us_fda_drug`, `us_fda_device`, `us_cpsc`, `us_usda_fsis`, `ca_cfia_recalls`, `ca_qc_rena`. |
| `severities` | array | `[]` | Filter by `CRITICAL_CLASS_I`, `HIGH_CLASS_II`, `MODERATE_CLASS_III`, `SAFETY_ALERT`, or `DEBARMENT`. |
| `sectors` | array | `[]` | Filter by `Food & Beverage`, `Pharmaceuticals`, `Medical Devices`, `Consumer Products`, `Meat / Poultry / Egg`, or `Public Procurement Debarment`. |
| `onlyOngoing` | boolean | `false` | Exclude recalls explicitly marked Terminated, Completed, Closed, or Archived. |
| `query` | string | `""` | Keyword/entity/hazard search across firm name, title, hazard/reason, reference number, business ID, and distribution pattern. |
| `sinceDate` | string | `""` | Minimum ISO report/publish date (`YYYY-MM-DD`). |
| `maxItemsPerSource` | integer | `20` | Candidate cap per agency before interleaving (`1`–`500`). |
| `maxItems` | integer | `25` | Maximum billable `result-item` records emitted per run (`1`–`5000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Delta alerts delivering only newly published notices or status/severity escalations. |
| `stateKey` | string | `"global-regulatory-recalls-delta"` | Named Key-Value Store for scheduled delta state. |
| `selfCheck` | boolean | `false` | Unbilled upstream feed health check. |

## Sample Output

```json
{
  "recordId": "US-FDA-FOOD-H-0232-2027",
  "sourceFeed": "us_fda_food",
  "agency": "US FDA (Food)",
  "jurisdiction": "US",
  "actionType": "RECALL",
  "sector": "Food & Beverage",
  "severity": "CRITICAL_CLASS_I",
  "rawClassification": "Class I",
  "status": "ONGOING",
  "rawStatus": "Ongoing",
  "referenceNumber": "H-0232-2027",
  "entityName": "NATURAL FOOD INGREDIENTS INC",
  "title": "Organic Fine Date Powder; Bulk packaging generic brown cardboard box",
  "hazardOrReason": "Organic Date Powder positive for Salmonella",
  "distributionPattern": "North Carolina, California, Illinois, and Minnesota",
  "productQuantity": "1,030 boxes",
  "voluntaryOrMandated": "Voluntary: Firm initiated",
  "city": "Corona",
  "stateOrProvince": "CA",
  "country": "United States",
  "reportDate": "2026-12-02",
  "initiationDate": "2026-10-10",
  "sourceUrl": "https://www.accessdata.fda.gov/scripts/ires/index.cfm",
  "extractedAt": "2026-12-10T21:45:00+00:00",
  "dataLicense": "Public domain US federal open data — openFDA Enforcement API (CC0 1.0). Do not rely on openFDA to make clinical decisions."
}
```

## Example AI Agent / MCP Prompts (Claude, Cursor & Windsurf)

Once connected via `mcp.apify.com`, ask your agent:
- *"Check whether any supplier named 'Natural Food' or 'Diversatek' has an active FDA, CPSC, USDA, or CFIA recall."*
- *"Summarize all ongoing `CRITICAL_CLASS_I` food and medical-device recalls reported this month."*
- *"Screen `9502-0335 Québec inc.` against Quebec's AMP RENA public-contract debarment registry."*

## API Quickstart (Python, JavaScript & cURL / Clay HTTP API)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/global-regulatory-recalls-watch").call(
    run_input={
        "severities": ["CRITICAL_CLASS_I"],
        "onlyOngoing": True,
        "maxItems": 25,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Fetched {len(items)} ongoing Class I recalls")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/global-regulatory-recalls-watch').call({
    query: 'lithium',
    onlyOngoing: true,
    maxItems: 50,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Found ${items.length} matching safety recalls`);
```

### cURL / Clay.com / Make.com Direct HTTP

```bash
curl -X POST "https://api.apify.com/v2/acts/skybullet~global-regulatory-recalls-watch/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"severities": ["CRITICAL_CLASS_I", "DEBARMENT"], "onlyOngoing": true, "maxItems": 50, "onlyNewSinceLastRun": true}'
```

## Frequently Asked Questions (FAQ)

- **How are severity levels normalized across 7 agencies?** FDA and USDA `Class I` recalls (plus CPSC recalls citing death, fire, choking, burn, electrocution, or carbon monoxide hazards, and CFIA alerts citing Salmonella/Listeria/E. coli/botulinum/undeclared allergens/metal/glass) map to `CRITICAL_CLASS_I`; `Class II` maps to `HIGH_CLASS_II`; `Class III` maps to `MODERATE_CLASS_III`; advisories map to `SAFETY_ALERT`; RENA listings map to `DEBARMENT`.
- **Does `ca_qc_rena` expose individual sole proprietors?** No. Entries with `NEQ` starting with `22` or matching `Nom_personne_physique`, along with individual shareholder/residence columns, are excluded so output contains corporate entities only.
- **How much does a daily Class I alert workflow cost?** With `onlyNewSinceLastRun: true`, unchanged recalls and debarments are skipped for `$0`—only brand-new actions or status/severity changes trigger a `result-item` event.
- **Where can I preview sample output?** Check the sample JSON above or run any of the [pre-configured Example Tasks on Apify Store](https://apify.com/skybullet/global-regulatory-recalls-watch/examples) to inspect and export live CSV, Excel, or JSON datasets directly in Apify Console.

## Compliance & Attribution

- Publishes strictly official public safety recall and corporate debarment notices; scrubs personal consumer email domains and omits RENA personal-owner/shareholder fields.
- openFDA disclaimer: *Do not rely on openFDA to make decisions regarding medical care.*

## Typical Bulk Run Costs & Export Formats

Raise `maxItems` (up to `5000`) and `maxItemsPerSource` (up to `500`) for backtesting, vendor KYB databases, legal intake triage, or **JSON / CSV / Excel / Slack / MCP** pipelines:

- **500 recall, safety alert & debarment notices:** `~$1.41–$2.01` depending on plan tier (Gold+ → Free)
- **2,000 multi-agency enforcement records:** `~$5.61–$8.01`

> **Ready-to-run automation:** Start from our [pre-configured Apify Example Tasks](https://apify.com/skybullet/global-regulatory-recalls-watch/examples) or connect the Apify REST API (`run-sync-get-dataset-items`) in **Apify Schedules, n8n, or Make** to monitor ongoing Class I recalls and debarments daily into Google Sheets and Slack.

Common searches solved: *openFDA recalls API webhook*, *FDA Class I food drug device recall scraper*, *CPSC product safety recall JSON feed*, *USDA FSIS meat recall API*, *CFIA Canada food recall alerts RSS to JSON*, *Quebec RENA debarment KYB check*, *supply-chain risk MCP server*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **Health Canada NOC & Clinical Trials Scraper (DIN API)** | Pair FDA/CFIA drug recalls with live Health Canada Notice of Compliance (NOC) approvals, DINs & clinical trial status transitions | [apify.com/skybullet/health-canada-noc-trials](https://apify.com/skybullet/health-canada-noc-trials) |
| **US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)** | Add contractor suspension & cancelled surety bond risk monitoring across WA, OR, TX & CT | [apify.com/skybullet/us-contractors-license-radar](https://apify.com/skybullet/us-contractors-license-radar) |
| **Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)** | Cross-check Quebec RBQ licences directly against RENA public-contract debarments plus Toronto & Vancouver cancellations | [apify.com/skybullet/ca-contractors-radar](https://apify.com/skybullet/ca-contractors-radar) |
