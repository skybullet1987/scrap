# Canadian Federal & Provincial Business Grants Watch

Extracts active **Canadian federal and provincial business grants, non-repayable funding, wage subsidies, loans, and tax credits** from official Government of Canada and provincial grant boards (**Ontario Funding Opportunities**, **Agriculture and Agri-Food Canada**, and the **1,600+ program Open Canada ISED Business Benefits Finder** catalog) in a single lightweight `256 MB` pure-HTTP Actor with parsed **`closingWithin14Days`** urgency alerts.

## Why Use This Actor?

- **Three Official Government Sources Unified:** Combines real-time provincial intake pages (Ontario.ca live `OPEN` / `RESTRICTED` badges and deadlines), live federal agri-business grants (Agriculture and Agri-Food Canada), and the full 1,600+ program federal/provincial/territorial ISED Business Benefits Finder open-data catalog.
- **Urgency & Classification Built In:** Automatically classifies `jurisdiction` (`Federal`, `ON`, `BC`, `AB`, `QC`, `SK`, etc.), `fundingType` (`Grant / Non-Repayable`, `Loan / Financing`, `Tax Credit`, `Wage Subsidy`, `Advisory / Support`), extracts funding caps (`fundingCapSummary`), and flags **`closingWithin14Days: true`** on upcoming deadlines.
- **Built for Fractional CFOs, Grant Writers & SMB AI Assistants:** Schedule weekly in delta mode to receive only newly opened intakes and closing-soon deadlines.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/ca-business-grants
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "ca-business-grants": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/ca-business-grants"
    }
  }
}
```

## Pricing (Transparent Pay-Per-Event, Zero Hidden Usage Fees)

| Event | Description | Free | Bronze (Starter) | Silver (Scale) | Gold+ (Business / Enterprise) |
|---|---|---:|---:|---:|---:|
| `apify-actor-start` | Flat run start event | `$0.015` | `$0.015` | `$0.015` | `$0.015` |
| `result-item` | Per verified active grant / funding program | `$10.00 / 1k` (`$0.0100`) | `$9.00 / 1k` (`$0.0090`) | `$8.00 / 1k` (`$0.0080`) | `$7.00 / 1k` (`$0.0070`) |

- **Zero `result-item` charges** on unchanged weekly delta runs or `selfCheck: true` health checks.
- On Apify's **$5 Free plan credit**, you can pull **~495 grants** (~19 default 25-item runs) to validate data quality before upgrading.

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

## Compliance & Attribution

- Outputs strictly public business funding records (PIPEDA-safe, zero personal consumer PII).
- Contains information licensed under the **Open Government Licence – Canada** and **Open Government Licence – Ontario**.
