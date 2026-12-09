# Apify Pay-Per-Event (PPE) Actor Monorepo (`scrap`)

Monorepo for building, testing, and deploying lightweight, high-margin **Apify Pay-Per-Event (PPE)** Python Actors using **Google Antigravity**.

## Repository Structure

```text
.
├── actors/                          # Production Actors (each subfolder deploys independently to Apify)
├── scripts/
│   ├── new-actor.ps1                # Scaffolds a new Actor in actors/<slug> from the master PPE template
│   └── test-ppe.ps1                 # Local $0 PPE billing verification gate (default, delta, budget-cap)
└── templates/
    └── python-ppe-master/           # Reusable Python 3.12 HTTP PPE master template (Apify SDK v3.4+)
```

## Deploying Any Subdirectory Actor Directly From GitHub to Apify

In Apify Console (**Actors → Create new → Link Git Repository**, or inside an Actor under **Source → Git repository**), set **Git URL** using Apify's `#branch:subdirectory` syntax:

```text
https://github.com/skybullet1987/scrap.git#main:actors/<your-actor-slug>
```

*(To test-deploy the master template itself, use `https://github.com/skybullet1987/scrap.git#main:templates/python-ppe-master`.)*

## Creating a New Actor From the Master Template

```powershell
.\scripts\new-actor.ps1 -Slug "health-canada-noc-trials" -Title "Health Canada NOC & Clinical Trials Monitor"
```

## Running the Local \$0 PPE Billing Verification Gate

Before pushing changes to `main`, run the automated local PPE test suite against your Actor directory:

```powershell
.\scripts\test-ppe.ps1 -ActorDir "templates/python-ppe-master"
```

This runs the Actor locally with `ACTOR_TEST_PAY_PER_EVENT=true` and `ACTOR_USE_CHARGING_LOG_DATASET=true` and asserts:
1. Default `prefill` input finishes in `<60s` and charges `result-item` strictly 1:1 with emitted dataset rows (zero duplicates).
2. Re-running with `onlyNewSinceLastRun=true` skips already-seen records and emits **zero** duplicate `result-item` charges.
3. Running with `selfCheck=true` validates upstream connectivity without charging `result-item`.

## Apify Console Production Checklist (Per Actor)

- **Permissions:** Set to **Limited permissions** (required for top Quality Score, `mcp.apify.com` discovery, and `x402` / `MPP` / `Apify AGI` agentic payments).
- **Memory limit:** Cap at `256 MB` or `512 MB` for pure-HTTP Actors.
- **Pay per event + usage:** Keep **OFF** in production.
- **Events:** Keep `apify-actor-start`, add `result-item`, and **remove/unprice `apify-default-dataset-item`** to prevent double-billing.
- **Tiered Pricing:** Configure `eventTieredPricingUsd` discounts (20%–30% off for Bronze/Silver/Gold+ plans).
