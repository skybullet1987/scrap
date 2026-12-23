# North American & Regulatory Public-Data APIs for Apify, n8n, Clay & AI Agents (MCP)

[![QA & Schema CI](https://github.com/skybullet1987/scrap/actions/workflows/qa.yml/badge.svg)](https://github.com/skybullet1987/scrap/actions/workflows/qa.yml)
[![Live Open-Data Health](https://github.com/skybullet1987/scrap/actions/workflows/live-health.yml/badge.svg)](https://github.com/skybullet1987/scrap/actions/workflows/live-health.yml)
[![Apify Store — 8 Actors](https://img.shields.io/badge/Apify%20Store-8%20Live%20Actors-00B16A?style=flat)](https://apify.com/skybullet)
[![Live Dataset Catalog](https://img.shields.io/badge/Live%20Catalog-GitHub%20Pages-0969DA?style=flat)](https://skybullet1987.github.io/scrap/)

Eight lightweight (`256 MB`–`512 MB` RAM), pure-HTTP, **zero-API-key**, **Pay-Per-Event (PPE)** Python Actors pulling live B2B trigger data directly from official US, Canadian, and municipal open-data registries — with **1:1 billing parity**, **scheduled delta alerts** (`$0` on unchanged rows), **PIPEDA-safe business-email scrubbing**, and instant **MCP server** support (`mcp.apify.com`).

> **Live Auto-Updated Dataset Catalog & Previews:** [skybullet1987.github.io/scrap](https://skybullet1987.github.io/scrap/) · [`llms.txt`](https://skybullet1987.github.io/scrap/llms.txt) · [`sitemap.xml`](https://skybullet1987.github.io/scrap/sitemap.xml) · [`feed.xml`](https://skybullet1987.github.io/scrap/feed.xml) · [`mcp.json`](./mcp.json) *(refreshed automatically every Mon & Thu via GitHub Actions)*

## Production Apify Store Actors (`skybullet/*`)

| # | Actor (Apify Store) | Official Registries Covered | PPE Price (`Free → Gold+` / 1k + start) | Live Sample CSV |
|---|---|---|---|---|
| **1** | [**Health Canada NOC & Clinical Trials Scraper (DIN API)**](https://apify.com/skybullet/health-canada-noc-trials) | Health Canada NOC drug approvals, DINs, generics/biosimilars cross-linked with CTDB Clinical Trials (`38k+` NOCs) | `$4.00 → $2.80` (`+$0.005`) | [CSV](./examples/samples/health-canada-noc-trials-sample.csv) |
| **2** | [**bids&tenders Canadian Municipal RFP Scraper (55+)**](https://apify.com/skybullet/ca-municipal-bids-tenders) | 55+ `*.bidsandtenders.ca` municipalities, regions & school boards with Buy Ontario tagging & addendum tracking | `$4.00 → $2.80` (`+$0.005`) | [CSV](./examples/samples/ca-municipal-bids-sample.csv) |
| **3** | [**Canadian Business Grants & Subsidies Scraper (1,600+)**](https://apify.com/skybullet/ca-business-grants) | Ontario Funding Opportunities, Agriculture Canada & `1,600+` program ISED Business Benefits Finder + 14-day deadlines | `$4.00 → $2.80` (`+$0.005`) | [CSV](./examples/samples/ca-business-grants-sample.csv) |
| **4** | [**Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)**](https://apify.com/skybullet/ca-contractors-radar) | Quebec RBQ (`937k+` rows, surety bonds) × AMP RENA debarments (NEQ cross-link), Toronto MLS, Calgary, Edmonton & Vancouver | `$5.00 → $3.50` (`+$0.005`) | [CSV](./examples/samples/ca-contractors-sample.csv) |
| **5** | [**US & Canada Building Permits Scraper & API (9 Metros)**](https://apify.com/skybullet/na-building-permits-radar) | **9 metros:** Los Angeles *(native `solar`/`ev` flags)*, Austin *(contractor phones)*, Seattle, Cincinnati, DC Metro MD, Toronto, Calgary, Edmonton & Vancouver | `$4.00 → $2.80` (`+$0.005`) | [CSV](./examples/samples/na-building-permits-sample.csv) |
| **6** | [**US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)**](https://apify.com/skybullet/us-contractors-license-radar) | **350k+ contractors:** Washington L&I (live surety bond cross-link), WA cancelled/impaired bond alerts, Oregon CCB (bond + `$1M` GL insurance), Texas TDLR & Connecticut DCP | `$5.00 → $3.50` (`+$0.005`) | [CSV](./examples/samples/us-contractors-sample.csv) |
| **7** | [**FDA, CPSC, USDA & CFIA Recalls Scraper & API**](https://apify.com/skybullet/global-regulatory-recalls-watch) | **92k+ records:** openFDA Food/Drug/Device (`Class I–III`), US CPSC, USDA FSIS, CFIA Canada live RSS & Quebec AMP RENA *(corporate-only)* | `$4.00 → $2.80` (`+$0.005`) | [CSV](./examples/samples/regulatory-recalls-sample.csv) |
| **8** | [**USAspending Federal Contracts & Recompetes Scraper**](https://apify.com/skybullet/us-federal-contract-awards-radar) | USAspending.gov API v2 Contracts (`A–D`) & IDVs (`IDV_A–E`), Texas DIR active IT cooperative contracts & NY State Authority awards with recompete countdowns | `$4.00 → $2.80` (`+$0.005`) | [CSV](./examples/samples/us-federal-contracts-sample.csv) |

> **Built for Lead-Gen Agencies (Clay.com / Apollo), Insurance & Surety Brokers, GovCon Capture Teams, Automation Builders (n8n / Make.com), and AI Agents (Claude / Cursor MCP).**

## 1-Click Pre-Configured Apify Store Tasks (40 Live Workflows)

Try pre-filtered city, state, and agency feeds directly on Apify Store with zero JSON setup:
- **Building Permits:** [LA Solar & EV](https://apify.com/skybullet/na-building-permits-radar/examples/los-angeles-solar-ev-permits) · [LA ADU & Multifamily](https://apify.com/skybullet/na-building-permits-radar/examples/los-angeles-adu-multifamily-permits) · [Austin + Contractor Phones](https://apify.com/skybullet/na-building-permits-radar/examples/austin-construction-permits-phones) · [Seattle Commercial/ADU](https://apify.com/skybullet/na-building-permits-radar/examples/seattle-high-value-building-permits) · [Cincinnati Commercial](https://apify.com/skybullet/na-building-permits-radar/examples/cincinnati-commercial-building-permits) · [Montgomery County MD](https://apify.com/skybullet/na-building-permits-radar/examples/montgomery-county-md-building-permits) · [Toronto](https://apify.com/skybullet/na-building-permits-radar/examples/toronto-active-building-permits) · [Calgary & Edmonton](https://apify.com/skybullet/na-building-permits-radar/examples/calgary-edmonton-building-permits) · [Vancouver](https://apify.com/skybullet/na-building-permits-radar/examples/vancouver-commercial-building-permits)
- **US Contractors & Bonds:** [WA Cancelled Surety Bonds](https://apify.com/skybullet/us-contractors-license-radar/examples/wa-cancelled-surety-bond-alerts) · [WA & OR Expiring Bonds (60d)](https://apify.com/skybullet/us-contractors-license-radar/examples/wa-or-expiring-contractor-bonds) · [WA Newly Licensed](https://apify.com/skybullet/us-contractors-license-radar/examples/wa-newly-licensed-contractors) · [Oregon CCB Bond + GL](https://apify.com/skybullet/us-contractors-license-radar/examples/oregon-ccb-bonded-insured-contractors) · [Texas TDLR HVAC/Electrical](https://apify.com/skybullet/us-contractors-license-radar/examples/texas-tdlr-hvac-electrical-contractors) · [Connecticut HIC](https://apify.com/skybullet/us-contractors-license-radar/examples/connecticut-hic-suspended-contractors)
- **GovCon & Municipal RFPs:** [USAspending Expiring IT Recompetes](https://apify.com/skybullet/us-federal-contract-awards-radar/examples/usaspending-expiring-it-recompetes) · [USAspending DoD/Defense Recompetes](https://apify.com/skybullet/us-federal-contract-awards-radar/examples/usaspending-dod-defense-recompetes) · [USAspending 8(a)/Small Business](https://apify.com/skybullet/us-federal-contract-awards-radar/examples/usaspending-8a-small-business-contracts) · [Texas DIR IT + Emails](https://apify.com/skybullet/us-federal-contract-awards-radar/examples/texas-dir-active-it-contracts) · [NY State Authorities](https://apify.com/skybullet/us-federal-contract-awards-radar/examples/ny-state-authority-contracts) · [Ontario 47-Portal bids&tenders](https://apify.com/skybullet/ca-municipal-bids-tenders/examples/ontario-municipal-bidsandtenders-rfps) · [Buy Ontario RFPs](https://apify.com/skybullet/ca-municipal-bids-tenders/examples/buy-ontario-public-tenders) · [School Board RFPs](https://apify.com/skybullet/ca-municipal-bids-tenders/examples/canada-school-board-bidsandtenders-rfps) · [BC/AB/SK/NS/NB Tenders](https://apify.com/skybullet/ca-municipal-bids-tenders/examples/western-atlantic-canada-municipal-tenders)
- **Compliance, Contractors, Pharma & Grants:** [FDA Class I Ongoing Recalls](https://apify.com/skybullet/global-regulatory-recalls-watch/examples/fda-class-1-ongoing-recalls) · [CPSC/USDA/CFIA Combined](https://apify.com/skybullet/global-regulatory-recalls-watch/examples/cpsc-usda-cfia-product-recalls) · [CPSC Consumer Recalls](https://apify.com/skybullet/global-regulatory-recalls-watch/examples/cpsc-consumer-product-safety-recalls) · [USDA FSIS Meat/Poultry](https://apify.com/skybullet/global-regulatory-recalls-watch/examples/usda-fsis-meat-poultry-recalls) · [CFIA Canada Food Recalls](https://apify.com/skybullet/global-regulatory-recalls-watch/examples/cfia-canada-food-recalls-alerts) · [Quebec RBQ & Bonds](https://apify.com/skybullet/ca-contractors-radar/examples/quebec-rbq-licences-surety-bonds) · [Quebec RBQ Restricted/Cancelled](https://apify.com/skybullet/ca-contractors-radar/examples/quebec-rbq-restricted-cancelled-licences) · [Quebec RENA Debarments](https://apify.com/skybullet/ca-contractors-radar/examples/quebec-rena-debarred-contractors) · [Toronto & Vancouver Contractors](https://apify.com/skybullet/ca-contractors-radar/examples/toronto-vancouver-licensed-contractors) · [Calgary & Edmonton Contractors](https://apify.com/skybullet/ca-contractors-radar/examples/calgary-edmonton-licensed-contractors) · [Health Canada NOCs](https://apify.com/skybullet/health-canada-noc-trials/examples/health-canada-generic-biosimilar-noc) · [Health Canada CTDB](https://apify.com/skybullet/health-canada-noc-trials/examples/health-canada-clinical-trials-ctdb) · [14-Day Closing Grants](https://apify.com/skybullet/ca-business-grants/examples/canada-grants-closing-within-14-days) · [Ontario & ISED Grants](https://apify.com/skybullet/ca-business-grants/examples/ontario-ised-business-grants) · [Agriculture Canada Open Grants](https://apify.com/skybullet/ca-business-grants/examples/agriculture-canada-open-farm-grants) · [BC & Alberta Grants](https://apify.com/skybullet/ca-business-grants/examples/bc-alberta-non-repayable-business-grants)

## Ready-to-Import n8n Workflow Blueprints ([`examples/n8n/`](./examples/n8n/README.md))

Eight zero-dependency n8n workflows covering all 8 Actors using built-in nodes (`Schedule Trigger`, `HTTP Request`, `IF`, `Google Sheets`) with delta mode pre-enabled:
- **Daily `$250k+` Building Permits → Sheets & `$1M+` Slack Alerts** ([JSON](./examples/n8n/high-value-building-permits-to-slack-sheets.json))
- **Daily US Contractor Bond Cancellation & Suspension Alerts → Slack** ([JSON](./examples/n8n/us-contractor-bond-cancellation-alerts.json))
- **Weekly US Federal Expiring Recompetes (180d, `NAICS 541512`) → Sheets & Slack** ([JSON](./examples/n8n/us-federal-expiring-recompetes-tracker.json))
- **Daily FDA Class I & CPSC Fire/Safety Recalls → Sheets & Slack** ([JSON](./examples/n8n/fda-cpsc-class1-recall-alerts.json))
- **Daily Canadian Municipal RFPs & Addendums (55 Portals) → Sheets & Slack** ([JSON](./examples/n8n/ca-municipal-rfp-addendum-alerts.json))
- **Daily Health Canada NOC Drug Approvals & CTDB Matches → Sheets & Slack** ([JSON](./examples/n8n/health-canada-noc-approval-alerts.json))
- **Weekly Canadian Business Grants Closing in 14 Days → Sheets & Slack** ([JSON](./examples/n8n/ca-business-grants-closing-alerts.json))
- **Daily Quebec RBQ, RENA Debarments & Toronto Contractor Alerts → Sheets & Slack** ([JSON](./examples/n8n/ca-contractors-rbq-rena-alerts.json))

## Connect All Actors via Apify MCP (Claude, Cursor, Windsurf)

```json
{
  "mcpServers": {
    "north-america-public-data": {
      "url": "https://mcp.apify.com/?tools=fetch-actor-details,skybullet/na-building-permits-radar,skybullet/us-contractors-license-radar,skybullet/ca-contractors-radar,skybullet/us-federal-contract-awards-radar,skybullet/ca-municipal-bids-tenders,skybullet/global-regulatory-recalls-watch,skybullet/health-canada-noc-trials,skybullet/ca-business-grants"
    }
  }
}
```

## Direct Maintainer Tooling & Repository Structure

```text
.
├── .github/workflows/qa.yml            # CI: static contracts, unit/edge-case QA, pricing dry-run & Apify CLI schema validation
├── .github/workflows/live-health.yml   # Scheduled Mon/Thu 08:00 UTC live open-data QA across all 8 Actors (emails on failure only)
├── .github/workflows/pages-seo.yml     # GitHub Pages SEO dataset catalog build, deployment & IndexNow submission
├── actors/                             # 8 standalone Python 3.12 async HTTP PPE Actors (256-512 MB RAM)
│   ├── health-canada-noc-trials/
│   ├── ca-municipal-bids-tenders/
│   ├── ca-business-grants/
│   ├── ca-contractors-radar/
│   ├── na-building-permits-radar/
│   ├── us-contractors-license-radar/
│   ├── global-regulatory-recalls-watch/
│   └── us-federal-contract-awards-radar/
├── assets/icons/                       # Matching 512x512 PNG Apify Store icons for all 8 Actors
├── examples/
│   ├── n8n/                            # 8 ready-to-import n8n delta-alert workflow JSON blueprints
│   └── samples/                        # Fresh sanitized 25-row sample CSV exports from live open-data APIs
├── mcp.json                            # MCP discovery manifest exposing all 8 mcp.apify.com server tools
├── scripts/
│   ├── build-site.py                   # Generates static GitHub Pages SEO dataset catalog, sitemap.xml & llms.txt
│   ├── deploy-actor.ps1                # Safe single-Actor idempotent deploy + cloud smoke test helper
│   ├── new-actor.ps1                   # Scaffolds a new Actor from templates/python-ppe-master
│   ├── publish-apify-tasks.py          # Creates & publishes 40 SEO-targeted Public Actor Tasks on Apify Store
│   ├── qa-all.py                       # Static, unit, malformed-input & live end-to-end QA suite
│   ├── refresh-samples.py              # Refreshes sanitized 25-row sample CSVs across all 8 Actors
│   ├── sync-apify-actors.py            # Apify create/update, Cloud build & 6-tier PPE pricing sync (FREE..DIAMOND)
│   └── test-ppe.ps1                    # Local $0 4-gate PPE billing verification script
└── templates/python-ppe-master/        # Reusable Python 3.12 HTTP PPE master template (Apify SDK v4.3+)
```

### Quick Local Verification & Rebuild Commands

```powershell
# Offline CI checks + OpenAPI pricing payload dry-run (no token needed):
.\.venv\Scripts\python.exe .\scripts\qa-all.py --fast
.\.venv\Scripts\python.exe .\scripts\sync-apify-actors.py --dry-run

# Local $0 4-gate PPE billing test (1:1 parity, delta dedupe, PIPEDA, budget-cap shutdown):
powershell -ExecutionPolicy Bypass -File .\scripts\test-ppe.ps1 -ActorDir "actors/na-building-permits-radar"

# Rebuild existing Actors on Apify Cloud after docs/code updates (without touching existing pricing):
$env:APIFY_TOKEN = "apify_api_..."
.\.venv\Scripts\python.exe .\scripts\sync-apify-actors.py --build
```
