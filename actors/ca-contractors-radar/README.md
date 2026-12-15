# Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)

Tracks **newly licensed, restricted, cancelled, inactive, and publicly debarred Canadian construction and trade contractors** across **6 official provincial and municipal open-data registries** in **Quebec (RBQ + AMP RENA)**, **Ontario (Toronto MLS)**, **Alberta (Calgary & Edmonton)**, and **British Columbia (Vancouver)**—packaged in a single lightweight `256 MB` pure-HTTP Pay-Per-Event Actor.

## Why Use This Actor?

- **Six Official Canadian Registries Unified (50,000+ Trade Contractors):** Queries live, official open-data APIs—never fragile headless browsers—covering:
  - **`qc_rbq`** — Régie du bâtiment du Québec (RBQ) daily active & public-contract-restricted licences (`937,000+` licence-subcategory rows grouped by licence number, including **surety bond provider** and **CAD bond amount**).
  - **`qc_rena`** — Autorité des marchés publics (AMP) RENA register of enterprises **ineligible / debarred from Quebec public contracts** (`1,780+` entries).
  - **`on_toronto`** — City of Toronto Municipal Licensing & Standards (`13,300+` Building Renovator, Plumbing, Heating, Plumbing & Heating, Driveway Paving, and Drain Contractors—both **newly issued** and **cancelled**).
  - **`ab_calgary`** — City of Calgary Business Licenses (`2,700+` contractors, including newly licensed, `Pending Renewal`, `Renewal Invoiced`, and `Close in Progress`).
  - **`ab_edmonton`** — City of Edmonton Business Licences (`9,000+` Construction, Contracting, and Labour Service licences with original issue dates).
  - **`bc_vancouver`** — City of Vancouver Business Licences (`23,000+` General & Trade Contractors across `Issued`, `Pending`, `Cancelled`, `Inactive`, and `Gone Out of Business`, with reported employee count).
- **Live RBQ × RENA Cross-Link via NEQ:** Automatically cross-links Quebec RBQ licences by 10-digit **NEQ** against the official AMP RENA debarment list (`isDebarredOnRena: true`), attaching the statutory infraction summary and ineligibility dates directly onto restricted RBQ contractor profiles.
- **High-Intent B2B Radar Signals:** Every record is normalized with `normalizedStatus`, `signalType` (`NEWLY_LICENSED`, `RESTRICTED_PUBLIC_CONTRACTS`, `DEBARRED_INELIGIBLE`, `CANCELLED_REVOKED`, `INACTIVE_CLOSED`, `CLOSING_IN_PROGRESS`, `RENEWAL_AT_RISK`, `PENDING_APPLICATION`, `ACTIVE_LICENSED`), `isFlagged`, `isNewlyLicensed`, and `tradeCategory`—built for **commercial insurance brokers, surety underwriters, equipment lenders, building-supply sales teams, and vendor-risk compliance teams**.
- **PIPEDA-Safe by Design:** Automatically scrubs personal consumer webmail domains (`gmail.com`, `hotmail.com`, `yahoo.ca`, etc.), omits RENA individual-owner/shareholder/residence fields and Toronto free-form exam-taker notes, masks home-based business residential street addresses, and supports `excludeSoleProprietors: true` for strictly incorporated B2B feeds.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet/ca-contractors-radar
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "ca-contractors-radar": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/ca-contractors-radar"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.005` | `$0.005` | `$0.005` | `$0.005` |
| `result-item` | Per verified contractor licensing or enforcement record | `$5.00 / 1k` (`$0.0050`) | `$4.50 / 1k` (`$0.0045`) | `$4.00 / 1k` (`$0.0040`) | `$3.50 / 1k` (`$0.0035`) |

- **Zero `result-item` charges** on unchanged scheduled delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can pull **~995 verified contractor signals** (~38 default 25-item runs) before upgrading.

## Sample Input

```json
{
  "mode": "all_signals",
  "sources": ["qc_rbq", "qc_rena", "on_toronto", "ab_calgary", "ab_edmonton", "bc_vancouver"],
  "provinces": [],
  "tradeCategory": [],
  "query": "",
  "sinceDate": "",
  "newlyLicensedDays": 90,
  "constructionOnlyRena": true,
  "excludeSoleProprietors": false,
  "maxItemsPerSource": 25,
  "maxItems": 25,
  "onlyNewSinceLastRun": true,
  "stateKey": "ca-contractors-radar-delta"
}
```

### Input Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"all_signals"` | Signal mode: `"all_signals"` (balanced mix of newly licensed & flagged records), `"newly_licensed"` (freshly issued within `newlyLicensedDays`), or `"flagged_enforcement"` (restricted, debarred, cancelled, inactive, closing, or renewal-at-risk). |
| `sources` | array | All 6 sources | Registries to query: `qc_rbq`, `qc_rena`, `on_toronto`, `ab_calgary`, `ab_edmonton`, `bc_vancouver`. |
| `provinces` | array | `[]` | Optional province filter: `QC`, `ON`, `AB`, `BC`. Leave empty for all selected registries. |
| `tradeCategory` | array | `[]` | Optional normalized trade filter: `General / Renovation`, `Plumbing & Drain`, `HVAC / Heating`, `Paving & Exterior`, `Specialty Trade`, `Public Debarment / Integrity`. |
| `query` | string | `""` | Case-insensitive keyword/entity filter across company name, DBA, licence number, NEQ, city, region, trade category, surety bond provider, and enforcement reason. |
| `sinceDate` | string | `""` | Optional minimum ISO event date (`YYYY-MM-DD`) matching issue, restriction start, cancellation, or debarment registration date. |
| `newlyLicensedDays` | integer | `90` | Lookback window in calendar days (`1`–`3650`) defining `isNewlyLicensed: true` and `newly_licensed` mode. |
| `constructionOnlyRena` | boolean | `true` | Restricts standalone `qc_rena` debarment rows to construction-sector statutes (RBQ/CCQ) or trade/construction firm names. Set `false` for all RENA entries. |
| `excludeSoleProprietors` | boolean | `false` | Skips identifiable sole proprietorships (e.g., RBQ `Personne physique`, Quebec NEQ prefix `22`, parenthesized Vancouver natural-person filings with no trade name). |
| `maxItemsPerSource` | integer | `25` | Maximum candidate records fetched per selected registry before merging (`1`–`1000`). |
| `maxItems` | integer | `25` | Maximum billable `result-item` records emitted per run (`1`–`5000`). |
| `onlyNewSinceLastRun` | boolean | `false` | Persists `recordId -> normalizedStatus|eventDate|isDebarredOnRena` in `stateKey` so scheduled runs emit only new licences and status transitions. |
| `stateKey` | string | `"ca-contractors-radar-delta"` | Named Key-Value Store used for delta tracking across scheduled runs. |
| `selfCheck` | boolean | `false` | Validates live upstream API reachability with `0` billable `result-item` charges. |

## Sample Output

```json
{
  "recordId": "QC-RBQ-5727-2171-01",
  "sourceRegistry": "qc_rbq",
  "registryName": "Régie du bâtiment du Québec (RBQ)",
  "companyName": "Construction Bergeron Gagné inc.",
  "licenceNumber": "5727-2171-01",
  "businessNumber": "1172345678",
  "province": "QC",
  "city": "Québec",
  "region": "Capitale-Nationale",
  "normalizedStatus": "ACTIVE",
  "rawStatus": "Active (Restriction: Non)",
  "signalType": "NEWLY_LICENSED",
  "isFlagged": false,
  "isNewlyLicensed": true,
  "isDebarredOnRena": false,
  "tradeCategory": "General / Renovation",
  "rawCategories": "Generale, Specialisee: 1.2 | 1.3 | 2.5 | 2.7 | 3.2",
  "legalForm": "Personne morale",
  "issueDate": "2026-12-09",
  "expiryOrRenewalDate": "2027-12-09",
  "eventDate": "2026-12-09",
  "suretyBondProvider": "Association des professionnels de la construction et de l'habitation du Québec (APCHQ)",
  "suretyBondAmountCad": 40000,
  "contactEmail": "js.bergeron@bergerongagne.ca",
  "sourceUrl": "https://www.pes.rbq.gouv.qc.ca/RegistreLicences/Recherche",
  "extractedAt": "2026-12-10T17:50:00+00:00",
  "dataLicense": "Contains information licensed under CC BY 4.0 — Régie du bâtiment du Québec (Données Québec)."
}
```

## Daily Newly Licensed & Suspension Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "ca-contractors-radar-delta"`** (run separate schedules with `mode: "newly_licensed"` for outbound sales and `mode: "flagged_enforcement"` for subcontractor risk monitoring).
2. Schedule daily or weekly via **Apify Schedules**.
3. Connect **Make.com / n8n**:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** Route `isNewlyLicensed == true` to **HubSpot / Salesforce / Slack** (sales leads) and `isFlagged == true` to **Compliance / Risk Slack channel or ERP check**.

## API Quickstart (Python & JavaScript)

### Python (`apify-client`)

```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_TOKEN")
run = client.actor("skybullet/ca-contractors-radar").call(
    run_input={
        "mode": "flagged_enforcement",
        "sources": ["qc_rbq", "qc_rena", "on_toronto", "bc_vancouver"],
        "maxItems": 25,
    }
)
items = client.dataset(run["defaultDatasetId"]).list_items().items
print(f"Fetched {len(items)} flagged Canadian contractor signals")
```

### JavaScript / Node.js (`apify-client`)

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: 'YOUR_APIFY_TOKEN' });
const run = await client.actor('skybullet/ca-contractors-radar').call({
    mode: 'newly_licensed',
    provinces: ['QC', 'ON', 'AB', 'BC'],
    newlyLicensedDays: 30,
    maxItems: 25,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Found ${items.length} newly licensed contractors in the last 30 days`);
```

## Frequently Asked Questions (FAQ)

- **Why are Edmonton records excluded in `flagged_enforcement` mode?** The City of Edmonton's public open-data Business Licences dataset publishes valid active licences only (no cancelled or suspended records). Edmonton participates fully in `all_signals` and `newly_licensed` modes.
- **How does Quebec RBQ × RENA cross-linking work?** Whenever `qc_rbq` runs in `all_signals` or `flagged_enforcement` mode, the Actor loads Quebec's official AMP RENA debarment JSON feed and matches licences on their 10-digit `NEQ`. Matching contractors receive `isDebarredOnRena: true` along with the RENA statutory infraction text and ineligibility window in `enforcementReason`, `restrictionStartDate`, and `restrictionEndDate`.
- **Does this include personal consumer email addresses?** No. Every `contactEmail` is passed through a strict PIPEDA business-mailbox filter that discards consumer webmail domains (`gmail.com`, `yahoo.ca`, `hotmail.com`, `outlook.com`, etc.), keeping only commercial domain mailboxes published in official registries.
- **How are repeat scheduled runs billed?** With `onlyNewSinceLastRun: true`, previously delivered records whose status, event date, and RENA debarment flag have not changed are skipped for `$0`. Only new licences and status transitions generate a `result-item` charge.
- **Are there hidden compute or proxy costs?** No. Runs at `256 MB` RAM over direct official open-data APIs with `"Pay per event + usage"` turned off.

## Compliance & Attribution

- Publishes strictly official public business-licensing and public-contract ineligibility records with PIPEDA-oriented scrubbing of consumer emails, masked home-based addresses, individual shareholder/owner fields, and free-form exam-taker notes.
- Every record includes exact `dataLicense` attribution:
  - **CC BY 4.0** — Régie du bâtiment du Québec (RBQ) & Autorité des marchés publics (AMP / RENA) via Données Québec
  - **Open Government Licence – Toronto**
  - **Open Government Licence – City of Calgary**
  - **Open Data Terms of Use – City of Edmonton**
  - **Open Government Licence – Vancouver**

## Typical Bulk Run Costs & Export Formats

Set `maxItems` up to `5000` (and raise `maxItemsPerSource` up to `1000`) to build fresh B2B lead lists for **Clay, HubSpot, Salesforce, Apollo enrichment, CSV, Excel, or JSON**:

- **500 newly licensed / flagged contractors:** `~$1.76–$2.51` depending on plan tier (Gold+ → Free)
- **2,000 licensed Canadian contractors:** `~$7.01–$10.01`
- **5,000 licensed Canadian contractors:** `~$17.51–$25.01`

Common searches solved: *RBQ licence list scraper*, *Quebec RENA debarred contractors API*, *RBQ surety bond database CSV*, *Toronto building renovator licences open data*, *Calgary and Edmonton licensed contractors list*, *Vancouver general contractor directory API*.

## Related Official-Data Actors by `skybullet`

| Actor | Best Paired For | Link |
|---|---|---|
| **US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)** | Pull `350,000+` US licensed, bonded, insured & suspended contractors across WA L&I (plus cancelled bond alerts), OR CCB, TX TDLR & CT DCP | [apify.com/skybullet/us-contractors-license-radar](https://apify.com/skybullet/us-contractors-license-radar) |
| **US & Canada Building Permits Scraper & API (9 Metros)** | Pair newly licensed contractors with active `$50k–$1M+` permits in Toronto, Calgary, Edmonton, Vancouver & 5 US metros | [apify.com/skybullet/na-building-permits-radar](https://apify.com/skybullet/na-building-permits-radar) |
| **bids&tenders Canadian Municipal RFP Scraper (55+)** | Match licensed trades and check RENA/RBQ standing against live open municipal RFPs across Canada | [apify.com/skybullet/ca-municipal-bids-tenders](https://apify.com/skybullet/ca-municipal-bids-tenders) |
