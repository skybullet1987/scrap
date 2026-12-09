# Health Canada NOC & Clinical Trials Joined Monitor

Cross-links **Health Canada Notice of Compliance (NOC)** drug approvals (DINs, brand names, medicinal ingredients, generics, biosimilars, and NOC/c conditions) with **Health Canada Clinical Trials Database (CTDB)** protocols, sponsors, medical conditions, and trial status transitions (`PENDING → ONGOING → CLOSED`) in a single lightweight `256 MB` pure-HTTP Actor.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/health-canada-noc-trials
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "health-canada-noc-trials": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/health-canada-noc-trials"
    }
  }
}
```

## Pricing (All-Inclusive Pay-Per-Event)

- **`apify-actor-start`**: Flat start event (no hidden compute/proxy pass-through).
- **`result-item`**: Recommended **\$6.00 / 1,000** joined regulatory records (with tiered Bronze/Silver/Gold discounts).
- Zero `result-item` charges on unchanged delta runs or `selfCheck` health runs.

## Daily Pharma Regulatory Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "hc-noc-trials-delta"`** (optionally filter by `manufacturerFilter` or `query`).
2. Schedule daily in **Apify Schedules**.
3. Wire **Make.com / n8n**:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (instant alert on new NOCs, biosimilars, generics, or trial status changes)

## Output Schema & Open Government Attribution

All fields match `.actor/dataset_schema.json` (`recordId`, `recordType`, `title`, `status`, `organization`, `nocNumber`, `nocDate`, `submissionType`, `approvalCategory`, `statusWithConditions`, `brandNames`, `dins`, `medicinalIngredients`, `protocolId`, `protocolNo`, `nolDate`, `medicalConditions`, `matchedCrossLinkCount`, `matchedCrossLinks`, `sourceUrl`, `updatedAt`, `extractedAt`, and `dataLicense`).

Contains information licensed under the **Open Government Licence – Canada**.
