# Python Pay-Per-Event (PPE) Master Actor Template

Lightweight (`256 MB`–`512 MB` RAM), pure-HTTP Apify Pay-Per-Event Actor built for fast scheduled delta monitoring, AI agent / MCP execution, and transparent per-record pricing.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

Use the hosted Apify MCP endpoint to expose this Actor directly to **Google Antigravity**, **Claude Desktop**, **Claude Code**, **Cursor**, or **OpenAI Agents SDK**:

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/python-ppe-master
```

Example `.mcp.json` snippet:

```json
{
  "mcpServers": {
    "apify-actor": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/python-ppe-master"
    }
  }
}
```

## Pricing (All-Inclusive Pay-Per-Event)

- **`apify-actor-start`**: Flat container start event (no hidden platform usage pass-through).
- **`result-item`**: Charged **only** when a verified, deduplicated record (`recordId`, `title`, `status`, `organization`, `sourceUrl`, `updatedAt`, `extractedAt`, `dataLicense`) is written to the default dataset.
- Zero `result-item` charges on empty delta runs or `selfCheck` runs.

## Daily Automated Alerts (Make.com / n8n / Apify Schedules)

1. Enable **`onlyNewSinceLastRun: true`** and set **`stateKey`** (e.g., `"morning-b2b-alerts"`).
2. Schedule the Actor daily in **Apify Schedules** (or trigger from **Make.com / n8n**).
3. Wire **Make.com / n8n** in 3 steps:
   - **Step 1:** *Apify — Watch Actor Runs* (trigger on `SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items* (skip if empty)
   - **Step 3:** *Slack / Google Sheets / HubSpot* (deliver fresh leads or tenders)

## Output Fields & Compliance

Every emitted dataset item matches `.actor/dataset_schema.json`:
- `recordId`, `title`, `status`, `organization`, `sourceUrl`, `updatedAt`, `extractedAt`, and `dataLicense`.
- **PIPEDA & Open Government Compliance:** Outputs strictly commercial/organizational public records (personal consumer PII stripped) with explicit source licence attribution in `dataLicense`.
