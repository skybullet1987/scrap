# US & Global Regulatory Recalls & Debarment Watch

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
| `apify-actor-start` | Flat run start event | `$0.015` | `$0.015` | `$0.015` | `$0.015` |
| `result-item` | Per verified recall, safety alert, or debarment record | `$15.00 / 1k` (`$0.0150`) | `$13.50 / 1k` (`$0.0135`) | `$12.00 / 1k` (`$0.0120`) | `$10.50 / 1k` (`$0.0105`) |

- **Zero `result-item` charges** on unchanged delta runs or `selfCheck: true` probes.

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

## API Quickstart (Python)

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

## Compliance & Attribution

- Publishes strictly official public safety recall and corporate debarment notices; scrubs personal consumer email domains and omits RENA personal-owner/shareholder fields.
- openFDA disclaimer: *Do not rely on openFDA to make decisions regarding medical care.*
