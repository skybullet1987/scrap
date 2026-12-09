# Apify Pay-Per-Event (PPE) Actor Monorepo (`scrap`)

Monorepo for building, testing, and deploying lightweight (`256 MB`–`512 MB` RAM), high-margin **Apify Pay-Per-Event (PPE)** Python Actors using **Google Antigravity**.

## Live Production Actors (`actors/`)

| Actor | Apify Console Git URL (`Source → Git repository`) | RAM Cap | Recommended PPE Pricing |
|---|---|---|---|
| **1. Health Canada NOC & Clinical Trials Joined Monitor** | `https://github.com/skybullet1987/scrap.git#main:actors/health-canada-noc-trials` | `256 MB` | **\$6.00 / 1,000** (`+\$0.012` start) |
| **2. Canadian Municipal `*.bidsandtenders.ca` Aggregator (55 Portals)** | `https://github.com/skybullet1987/scrap.git#main:actors/ca-municipal-bids-tenders` | `256 MB` | **\$8.00 / 1,000** Base / **\$6.00 / 1,000** Gold (`+\$0.015` start) |
| **3. Canadian Federal & Provincial Business Grants Watch** | `https://github.com/skybullet1987/scrap.git#main:actors/ca-business-grants` | `256 MB` | **\$10.00 / 1,000** (`+\$0.015` start) |

## Repository Structure

```text
.
├── actors/
│   ├── health-canada-noc-trials/       # Actor #1: Health Canada NOC + Clinical Trials Joined Monitor
│   ├── ca-municipal-bids-tenders/      # Actor #2: 55-Portal Canadian *.bidsandtenders.ca Aggregator
│   └── ca-business-grants/             # Actor #3: Federal & Provincial Canadian Business Grants Watch
├── scripts/
│   ├── new-actor.ps1                   # Scaffolds a new Actor in actors/<slug> from the master PPE template
│   └── test-ppe.ps1                    # Local $0 4-gate PPE billing verification script
└── templates/
    └── python-ppe-master/              # Reusable Python 3.12 HTTP PPE master template (Apify SDK v4.3+)
```

## Creating a New Actor (Actors 4–10) From the Master Template

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\new-actor.ps1 -Slug "your-new-actor" -Title "Your New Actor Title"
```

## Running the Local \$0 PPE Billing Verification Gate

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
