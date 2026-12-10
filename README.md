# Apify Pay-Per-Event (PPE) Actor Monorepo (`scrap`)

Monorepo for building, testing, and deploying lightweight (`256 MB`–`512 MB` RAM), high-margin **Apify Pay-Per-Event (PPE)** Python Actors using **Google Antigravity**.

## Live Production Actors (`actors/`)

| Actor | Apify Console Git URL (`Source → Git repository`) | RAM Cap | Recommended PPE Pricing |
|---|---|---|---|
| **1. Health Canada NOC & Clinical Trials Joined Monitor** | `https://github.com/skybullet1987/scrap.git#main:actors/health-canada-noc-trials` | `512 MB` | **$6.00 / 1,000** (`+$0.012` start) |
| **2. Canadian Municipal `*.bidsandtenders.ca` Aggregator (55 Portals)** | `https://github.com/skybullet1987/scrap.git#main:actors/ca-municipal-bids-tenders` | `256 MB` | **$8.00 / 1,000** Base / **$6.00 / 1,000** Gold (`+$0.015` start) |
| **3. Canadian Federal & Provincial Business Grants Watch** | `https://github.com/skybullet1987/scrap.git#main:actors/ca-business-grants` | `256 MB` | **$10.00 / 1,000** (`+$0.015` start) |
| **4. Canadian Contractors License & Suspension Radar** | `https://github.com/skybullet1987/scrap.git#main:actors/ca-contractors-radar` | `256 MB` | **$15.00 / 1,000** Base / **$10.50 / 1,000** Gold+ (`+$0.015` start) |
| **5. US & Canada High-Value Building Permits Radar (9 Metros)** | `https://github.com/skybullet1987/scrap.git#main:actors/na-building-permits-radar` | `256 MB` | **$12.00 / 1,000** Base / **$8.40 / 1,000** Gold+ (`+$0.015` start) |
| **6. US State Licensed & Bonded Contractors Radar (WA/OR/TX/CT)** | `https://github.com/skybullet1987/scrap.git#main:actors/us-contractors-license-radar` | `256 MB` | **$15.00 / 1,000** Base / **$10.50 / 1,000** Gold+ (`+$0.015` start) |
| **7. US & Global Regulatory Recalls & Debarment Watch (7 Feeds)** | `https://github.com/skybullet1987/scrap.git#main:actors/global-regulatory-recalls-watch` | `256 MB` | **$15.00 / 1,000** Base / **$10.50 / 1,000** Gold+ (`+$0.015` start) |
| **8. US Federal & Expiring Contract Awards Radar** | `https://github.com/skybullet1987/scrap.git#main:actors/us-federal-contract-awards-radar` | `256 MB` | **$12.00 / 1,000** Base / **$8.40 / 1,000** Gold+ (`+$0.015` start) |

## Repository Structure

```text
.
├── .github/workflows/qa.yml            # CI: static contracts, unit/edge-case QA, pricing dry-run & Apify CLI schema validation
├── .github/workflows/live-health.yml   # Scheduled Mon/Thu live open-data QA across all 8 Actors (emails on failure only)
├── actors/
│   ├── health-canada-noc-trials/       # Actor #1: Health Canada NOC + Clinical Trials Joined Monitor
│   ├── ca-municipal-bids-tenders/      # Actor #2: 55-Portal Canadian *.bidsandtenders.ca Aggregator
│   ├── ca-business-grants/             # Actor #3: Federal & Provincial Canadian Business Grants Watch
│   ├── ca-contractors-radar/           # Actor #4: Newly Licensed, Restricted & Debarred Canadian Contractors Radar
│   ├── na-building-permits-radar/      # Actor #5: US & Canada High-Value Building Permits Radar (9 Metros)
│   ├── us-contractors-license-radar/   # Actor #6: US State Licensed, Bonded & Suspended Contractors (WA/OR/TX/CT)
│   ├── global-regulatory-recalls-watch/# Actor #7: US & Global Regulatory Recalls & Debarment Watch (7 Feeds)
│   └── us-federal-contract-awards-radar/# Actor #8: US Federal (USAspending) & SLED Contract Awards / Recompete Radar
├── scripts/
│   ├── new-actor.ps1                   # Scaffolds a new Actor in actors/<slug> from the master PPE template
│   ├── sync-apify-actors.py            # 1-command Apify deploy, Cloud build & 6-tier PPE pricing sync (FREE..DIAMOND)
│   ├── qa-all.py                       # Full static, unit, malformed-input, 55-portal & live integration QA suite
│   └── test-ppe.ps1                    # Local $0 4-gate PPE billing verification script
└── templates/
    └── python-ppe-master/              # Reusable Python 3.12 HTTP PPE master template (Apify SDK v4.3+)
```

## 1-Command Automated Apify Provisioning, Build & 6-Tier Pricing Sync

```powershell
# 1. Validate all API & 6-tier PPE payloads locally (no token needed):
.\.venv\Scripts\python.exe .\scripts\sync-apify-actors.py --dry-run

# 2. Create/update all 3 Actors on Apify from GitHub + run Cloud builds (unlocks KYC after Actor #1):
$env:APIFY_TOKEN = "apify_api_..."
.\.venv\Scripts\python.exe .\scripts\sync-apify-actors.py --build

# 3. Push 6-tier PPE pricing (FREE/BRONZE/SILVER/GOLD/PLATINUM/DIAMOND) + remove apify-default-dataset-item:
.\.venv\Scripts\python.exe .\scripts\sync-apify-actors.py --apply-pricing
```

## Creating a New Actor (Actors 4–10) From the Master Template

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\new-actor.ps1 -Slug "your-new-actor" -Title "Your New Actor Title"
```

## Running the Local $0 PPE Billing Verification Gate

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\test-ppe.ps1 -ActorDir "actors/health-canada-noc-trials"
```

Verifies all four mandatory PPE invariants locally before every push:
1. Default run emits items with exact 1:1 `result-item` charging and PIPEDA consumer-email scrubbing.
2. Repeat run with `onlyNewSinceLastRun=true` emits **0** duplicate items and **0** duplicate charges.
3. Unbilled `selfCheck=true` validates upstream reachability with **0** `result-item` charges.
4. `ACTOR_MAX_TOTAL_CHARGE_USD` triggers immediate graceful budget-cap shutdown.

## Apify Console Production Checklist (Configure on Every Actor Before Publishing)

- **Permissions:** Set strictly to **Limited permissions** (required for top Quality Score, `mcp.apify.com` discovery, and `x402` / `MPP` / `Apify AGI` agentic payments).
- **Memory limit:** Cap default/max RAM at `256 MB`–`512 MB`.
- **Pay per event + usage:** Keep **OFF** in production.
- **Events:** Keep `apify-actor-start`, add `result-item`, and **remove/unprice `apify-default-dataset-item`** to prevent synthetic double-billing.
- **Tiered Pricing:** Configure `eventTieredPricingUsd` (20%–30% off for Bronze/Silver/Gold+ plans).
