# Canadian Federal & Provincial Business Grants Watch

Extracts active **Canadian federal and provincial business grants, non-repayable funding, wage subsidies, loans, and tax credits** from official Government of Canada and provincial grant boards (**Ontario Funding Opportunities**, **Agriculture and Agri-Food Canada**, and **ISED Business Benefits Finder — 1,600+ federal & provincial programs**) in a single lightweight `256 MB` pure-HTTP Actor with parsed **`closingWithin14Days`** deadline alerts.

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

## Pricing (All-Inclusive Pay-Per-Event)

- **`apify-actor-start`**: Flat start event (recommended `\$0.015`, zero hidden compute/proxy pass-through).
- **`result-item`**: Recommended **\$10.00 / 1,000** active grant records (with tiered Bronze/Silver/Gold discounts).
- Zero `result-item` charges on empty delta runs or `selfCheck` runs.

## Weekly Newly Opened & Closing-Soon Grant Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "ca-business-grants-delta"`** (or set **`onlyClosingWithin14Days: true`** for urgent deadline digests).
2. Schedule weekly in **Apify Schedules**.
3. Wire **Make.com / n8n**:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (deliver fresh grants & upcoming deadlines to fractional CFOs, founders, or grant-writing teams)

## Output Schema & Open Government Attribution

All fields match `.actor/dataset_schema.json` (`recordId`, `sourceBoard`, `title`, `status`, `organization`, `jurisdiction`, `fundingType`, `fundingCapSummary`, `deadlineText`, `deadlineDate`, `daysUntilDeadline`, `closingWithin14Days`, `summary`, `eligibilitySummary`, `sourceUrl`, `updatedAt`, `extractedAt`, and `dataLicense`).

Contains information licensed under the **Open Government Licence – Canada** and **Open Government Licence – Ontario**.
