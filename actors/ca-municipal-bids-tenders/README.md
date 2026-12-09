# Canadian Municipal `*.bidsandtenders.ca` Multi-Portal Aggregator

Aggregates live public RFPs, RFQs, RFTs, and municipal tenders across **55 verified Canadian municipal, regional, and school-board `*.bidsandtenders.ca` portals** (plus any custom subdomain) in a single lightweight `256 MB` pure-HTTP XHR Actor—no headless browsers, no residential proxies, and built-in **Buy Ontario / Canadian domestic-content detection** + **new-addendum delta alerts**.

## Connect Instantly via Apify MCP Server (AI Agents & IDEs)

```text
https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/ca-municipal-bids-tenders
```

Example `.mcp.json`:

```json
{
  "mcpServers": {
    "ca-municipal-bids-tenders": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet1987/ca-municipal-bids-tenders"
    }
  }
}
```

## Pricing (All-Inclusive Pay-Per-Event)

- **`apify-actor-start`**: Flat start event (recommended `\$0.015`, zero hidden compute pass-through).
- **`result-item`**: Recommended **\$8.00 / 1,000** Base / **\$6.00 / 1,000** Gold for deduplicated municipal bid opportunities.
- Zero `result-item` charges on empty delta runs or `selfCheck` runs.

## Daily Municipal RFP & Addendum Alerts (Make.com / n8n / Apify Schedules)

1. Set **`onlyNewSinceLastRun: true`** and **`stateKey: "ca-bids-tenders-delta"`** (tracks new bids **and** addendum count or closing-date changes).
2. Schedule every morning in **Apify Schedules**.
3. Wire **Make.com / n8n**:
   - **Step 1:** *Apify — Watch Actor Runs* (`SUCCEEDED`)
   - **Step 2:** *Apify — Get Dataset Items*
   - **Step 3:** *Slack / HubSpot / Google Sheets* (daily RFP & addendum digest for your bid team)

## Coverage

Includes 55 verified Canadian portals across **Ontario** (Oakville, Hamilton, Mississauga, Brampton, London, Vaughan, Markham, Burlington, Kitchener, Waterloo, Guelph, Barrie, Oshawa, York Region, Peel Region, Durham Region, Niagara Region, Waterloo Region, 7 major school boards, and more), **Nova Scotia** (Halifax), **New Brunswick** (Moncton), **Saskatchewan** (Saskatoon), **Alberta** (Lethbridge, Red Deer), and **British Columbia** (Surrey, Burnaby, Abbotsford), plus any custom `*.bidsandtenders.ca` subdomain.
