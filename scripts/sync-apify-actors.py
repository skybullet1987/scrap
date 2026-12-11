"""Automated Apify Actor Provisioner, Cloud Builder & 6-Tier PPE Pricing Sync.

Creates or updates all Canadian PPE Actors in Apify Console directly from
https://github.com/skybullet1987/scrap.git, sets LIMITED_PERMISSIONS, 256 MB RAM,
Store SEO metadata, categories, example inputs, and all 6 tiered PPE pricing levels
(FREE, BRONZE, SILVER, GOLD, PLATINUM, DIAMOND) while omitting apify-default-dataset-item.

Usage:
    # 1. Validate all API payloads offline (no token needed):
    .\\.venv\\Scripts\\python.exe .\\scripts\\sync-apify-actors.py --dry-run

    # 2. Create/update all 3 Actors + trigger Cloud builds (unlocks KYC after Actor #1):
    $env:APIFY_TOKEN = "apify_api_..."
    .\\.venv\\Scripts\\python.exe .\\scripts\\sync-apify-actors.py --build

    # 3. Apply 6-tier PPE pricing (run with --build or right after KYC completes):
    .\\.venv\\Scripts\\python.exe .\\scripts\\sync-apify-actors.py --apply-pricing
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from typing import Any

from apify_client import ApifyClient
from apify_client._models import ActVersion, PayPerEventActorPricingInfo

GITHUB_REPO_BASE = 'https://github.com/skybullet1987/scrap.git'

ACTOR_CATALOG: list[dict[str, Any]] = [
    {
        'slug': 'health-canada-noc-trials',
        'default_memory_mbytes': 512,
        'title': 'Health Canada NOC & Clinical Trials Monitor',
        'description': (
            'Cross-links Health Canada Notice of Compliance (NOC) drug approvals, DINs, generics, '
            'and biosimilars with Health Canada Clinical Trials (CTDB) protocols, sponsors, and status '
            'transitions (PENDING -> ONGOING -> CLOSED). Built for pharma CI, CROs, and daily delta alerts.'
        ),
        'seo_title': 'Health Canada NOC & Clinical Trials API Scraper',
        'seo_description': (
            'Extract & cross-link Health Canada NOC drug approvals, DINs, medicinal ingredients & '
            'Clinical Trials with daily delta alerts and MCP.'
        ),
        'categories': ['BUSINESS', 'AUTOMATION', 'AI'],
        'example_input': {
            'mode': 'joined_noc_approvals',
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.012,
        'result_event_title': 'Joined NOC or Clinical Trial record',
        'result_event_description': 'Charged per verified Health Canada NOC approval or Clinical Trial protocol pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0060,
            'BRONZE': 0.0054,
            'SILVER': 0.0048,
            'GOLD': 0.0042,
            'PLATINUM': 0.0042,
            'DIAMOND': 0.0042,
        },
    },
    {
        'slug': 'ca-municipal-bids-tenders',
        'default_memory_mbytes': 256,
        'title': 'Canadian Municipal Bids & Tenders (55+ Portals)',
        'description': (
            'Aggregates live open RFPs, RFQs, and tenders across 55+ Canadian municipal, regional, and '
            'school-board *.bidsandtenders.ca portals (Oakville, Hamilton, York, Peel, Mississauga, London, '
            'Halifax, Saskatoon, BC & more) with Buy Ontario detection and daily new-addendum delta alerts.'
        ),
        'seo_title': 'Canadian Municipal bids&tenders RFP Aggregator API',
        'seo_description': (
            'Scrape open Canadian municipal tenders across 55+ *.bidsandtenders.ca portals with Buy Ontario '
            'detection, deadlines & addendum alerts.'
        ),
        'categories': ['BUSINESS', 'LEAD_GENERATION', 'AUTOMATION'],
        'example_input': {
            'subdomains': ['oakville', 'hamilton', 'york', 'mississauga', 'london'],
            'status': 'Open',
            'maxItemsPerPortal': 15,
            'maxItems': 25,
        },
        'start_price_usd': 0.015,
        'result_event_title': 'Municipal bid / tender opportunity',
        'result_event_description': 'Charged per verified municipal RFP, RFQ, RFT, or tender record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0080,
            'BRONZE': 0.0072,
            'SILVER': 0.0068,
            'GOLD': 0.0060,
            'PLATINUM': 0.0060,
            'DIAMOND': 0.0060,
        },
    },
    {
        'slug': 'ca-business-grants',
        'default_memory_mbytes': 256,
        'title': 'Canadian Federal & Provincial Business Grants',
        'description': (
            'Extracts active Canadian federal and provincial business grants, wage subsidies, loans, and '
            'tax credits from Ontario Funding Opportunities, Agriculture Canada, and the 1,600+ program '
            'ISED Business Benefits Finder catalog—with closing-within-14-days deadline alerts.'
        ),
        'seo_title': 'Canadian Federal & Provincial Business Grants API',
        'seo_description': (
            'Track active Canadian business grants, tax credits, loans & 14-day closing deadlines '
            'across Ontario, Agriculture Canada & ISED.'
        ),
        'categories': ['BUSINESS', 'LEAD_GENERATION', 'AUTOMATION'],
        'example_input': {
            'sources': ['ontario', 'agcanada', 'ised_catalog'],
            'onlyOpen': True,
            'maxItems': 25,
        },
        'start_price_usd': 0.015,
        'result_event_title': 'Active Canadian grant / funding program',
        'result_event_description': 'Charged per verified federal or provincial business grant/funding record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0100,
            'BRONZE': 0.0090,
            'SILVER': 0.0080,
            'GOLD': 0.0070,
            'PLATINUM': 0.0070,
            'DIAMOND': 0.0070,
        },
    },
    {
        'slug': 'ca-contractors-radar',
        'default_memory_mbytes': 256,
        'title': 'Canadian Contractors License & Suspension Radar',
        'description': (
            'Tracks newly licensed, restricted, cancelled, inactive, and publicly debarred Canadian '
            'construction & trade contractors across Quebec (RBQ + surety bonds + RENA NEQ cross-link), '
            'Toronto, Calgary, Edmonton, and Vancouver with daily status-flip delta alerts.'
        ),
        'seo_title': 'Canadian Contractors License & Suspension API',
        'seo_description': (
            'Monitor newly licensed, restricted, cancelled & debarred Canadian contractors across '
            'Quebec RBQ, RENA, Toronto, Calgary, Edmonton & Vancouver.'
        ),
        'categories': ['LEAD_GENERATION', 'BUSINESS', 'AUTOMATION'],
        'example_input': {
            'mode': 'all_signals',
            'sources': ['qc_rbq', 'qc_rena', 'on_toronto', 'ab_calgary', 'ab_edmonton', 'bc_vancouver'],
            'maxItemsPerSource': 25,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.015,
        'result_event_title': 'Verified contractor licence / enforcement signal',
        'result_event_description': 'Charged per verified newly licensed, restricted, cancelled, or debarred Canadian contractor record.',
        'result_tiers_usd': {
            'FREE': 0.0150,
            'BRONZE': 0.0135,
            'SILVER': 0.0120,
            'GOLD': 0.0105,
            'PLATINUM': 0.0105,
            'DIAMOND': 0.0105,
        },
    },
    {
        'slug': 'na-building-permits-radar',
        'default_memory_mbytes': 256,
        'title': 'US & Canada High-Value Building Permits Radar',
        'description': (
            'Extracts newly issued commercial, residential, multifamily, solar & EV building permits '
            'across 9 North American metros (LA, Austin, Seattle, Cincinnati, DC Metro MD, Toronto, '
            'Calgary, Edmonton & Vancouver) with valuation tiers, contractor phones & delta alerts.'
        ),
        'seo_title': 'US & Canada Building Permits API Scraper',
        'seo_description': (
            'Scrape high-value US & Canada building permits across LA, Austin, Seattle, Cincinnati, '
            'Toronto, Calgary, Edmonton & Vancouver with valuation & solar/EV tags.'
        ),
        'categories': ['LEAD_GENERATION', 'REAL_ESTATE', 'BUSINESS'],
        'example_input': {
            'sources': [
                'us_los_angeles',
                'us_austin',
                'us_seattle',
                'us_cincinnati',
                'us_montgomery_md',
                'ca_toronto',
                'ca_calgary',
                'ca_edmonton',
                'ca_vancouver',
            ],
            'minValuation': 50000,
            'maxItemsPerSource': 15,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.015,
        'result_event_title': 'Verified building permit record',
        'result_event_description': 'Charged per verified US or Canadian municipal building permit pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0120,
            'BRONZE': 0.0108,
            'SILVER': 0.0096,
            'GOLD': 0.0084,
            'PLATINUM': 0.0084,
            'DIAMOND': 0.0084,
        },
    },
    {
        'slug': 'us-contractors-license-radar',
        'default_memory_mbytes': 256,
        'title': 'US State Licensed & Bonded Contractors Radar',
        'description': (
            'Monitors 350,000+ licensed, bonded, insured, expiring & suspended US contractors across '
            'Washington L&I (plus live cancelled/impaired surety bond alerts), Oregon CCB (bond + GL '
            'insurance), Texas TDLR (HVAC/electrical/elevator) & Connecticut DCP.'
        ),
        'seo_title': 'US State Licensed Contractors & Bond API',
        'seo_description': (
            'Extract 350k+ US licensed, bonded, insured & suspended contractors across WA L&I, '
            'OR CCB, TX TDLR & CT DCP with bond cancellation and expiry alerts.'
        ),
        'categories': ['LEAD_GENERATION', 'BUSINESS', 'AUTOMATION'],
        'example_input': {
            'mode': 'all_signals',
            'sources': ['us_wa_lni', 'us_wa_bond_alerts', 'us_or_ccb', 'us_tx_tdlr', 'us_ct_dcp'],
            'maxItemsPerSource': 25,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.015,
        'result_event_title': 'Verified US contractor / bond signal',
        'result_event_description': 'Charged per verified US state contractor licence or surety bond alert pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0150,
            'BRONZE': 0.0135,
            'SILVER': 0.0120,
            'GOLD': 0.0105,
            'PLATINUM': 0.0105,
            'DIAMOND': 0.0105,
        },
    },
    {
        'slug': 'global-regulatory-recalls-watch',
        'default_memory_mbytes': 256,
        'title': 'US & Global Regulatory Recalls & Debarment Watch',
        'description': (
            'Unifies 92,000+ official recalls, enforcement alerts & debarments across US openFDA '
            '(Food, Drug & Medical Device Class I/II/III), US CPSC, USDA FSIS, CFIA Canada live RSS '
            '& Quebec AMP RENA debarments with normalized severity & MCP delta alerts.'
        ),
        'seo_title': 'FDA, CPSC, USDA, CFIA Recalls & Debarment API',
        'seo_description': (
            'Monitor US openFDA food/drug/device recalls, CPSC, USDA FSIS, CFIA Canada & RENA '
            'debarments with normalized Class I severity tiers & MCP integration.'
        ),
        'categories': ['BUSINESS', 'AUTOMATION', 'AI'],
        'example_input': {
            'sources': [
                'us_fda_food',
                'us_fda_drug',
                'us_fda_device',
                'us_cpsc',
                'us_usda_fsis',
                'ca_cfia_recalls',
                'ca_qc_rena',
            ],
            'maxItemsPerSource': 20,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.075,
        'result_event_title': 'Verified recall / debarment record',
        'result_event_description': 'Charged per verified regulatory recall, safety alert, or debarment record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0150,
            'BRONZE': 0.0135,
            'SILVER': 0.0120,
            'GOLD': 0.0105,
            'PLATINUM': 0.0105,
            'DIAMOND': 0.0105,
        },
    },
    {
        'slug': 'us-federal-contract-awards-radar',
        'default_memory_mbytes': 256,
        'title': 'US Federal & Expiring Contract Awards Radar',
        'description': (
            'Tracks US federal contract awards & IDVs/GWACs/BPAs (USAspending.gov API v2), Texas DIR '
            'IT cooperative contracts & NY State Authority awards—with an Expiring / Recompete radar '
            '(daysUntilExpiration), NAICS, SAM UEI & small-business set-aside filters.'
        ),
        'seo_title': 'USAspending Federal Awards & Recompete API',
        'seo_description': (
            'Search US federal contract awards, IDVs, Texas DIR & NY State contracts with expiring '
            'recompete countdowns, NAICS codes, SAM UEI & set-aside filters.'
        ),
        'categories': ['LEAD_GENERATION', 'BUSINESS', 'AUTOMATION'],
        'example_input': {
            'mode': 'all_signals',
            'sources': ['us_federal_contracts', 'us_federal_idvs', 'us_tx_dir', 'us_ny_state'],
            'minAwardAmountUsd': 0,
            'maxItemsPerSource': 25,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.075,
        'result_event_title': 'Verified federal / state contract award',
        'result_event_description': 'Charged per verified US federal or state contract award / recompete record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0120,
            'BRONZE': 0.0108,
            'SILVER': 0.0096,
            'GOLD': 0.0084,
            'PLATINUM': 0.0084,
            'DIAMOND': 0.0084,
        },
    },
]


def build_git_version_spec(slug: str) -> dict[str, Any]:
    """Build and schema-validate the Apify GIT_REPO Actor version object."""
    spec = {
        'versionNumber': '0.1',
        'sourceType': 'GIT_REPO',
        'buildTag': 'latest',
        'gitRepoUrl': f'{GITHUB_REPO_BASE}#main:actors/{slug}',
    }
    ActVersion.model_validate(spec)
    return spec


def build_ppe_pricing_entry(cfg: dict[str, Any], *, is_already_public: bool = False) -> dict[str, Any]:
    """Build and Pydantic-validate the 6-tier Pay-Per-Event pricingInfos entry.

    Explicitly defines `apify-actor-start` + tiered `result-item` (`FREE`..`DIAMOND`),
    omits `apify-default-dataset-item` (preventing synthetic double-billing), and keeps
    `isPPEPlatformUsagePaidByUser: False` for top Store Quality Score.
    """
    now = datetime.now(UTC)
    started_at = (now + timedelta(days=14)) if is_already_public else now

    tiered_map = {
        tier: {'tieredEventPriceUsd': float(price)}
        for tier, price in cfg['result_tiers_usd'].items()
    }

    entry: dict[str, Any] = {
        'pricingModel': 'PAY_PER_EVENT',
        'createdAt': now.isoformat(),
        'startedAt': started_at.isoformat(),
        'apifyMarginPercentage': 0.2,
        'minimalMaxTotalChargeUsd': round(max(0.05, float(cfg['start_price_usd'])), 3),
        'isPPEPlatformUsagePaidByUser': False,
        'pricingPerEvent': {
            'actorChargeEvents': {
                'apify-actor-start': {
                    'eventTitle': 'Actor start',
                    'eventDescription': 'Flat fee for starting the lightweight 256 MB Actor container.',
                    'eventPriceUsd': float(cfg['start_price_usd']),
                    'isOneTimeEvent': True,
                },
                'result-item': {
                    'eventTitle': cfg['result_event_title'],
                    'eventDescription': cfg['result_event_description'],
                    'eventTieredPricingUsd': tiered_map,
                    'isPrimaryEvent': True,
                },
            }
        },
    }

    # Validate payload strictly against Apify's official generated Pydantic model
    PayPerEventActorPricingInfo.model_validate(entry)
    return entry


def sync_actors(*, dry_run: bool, only_slug: str | None, trigger_build: bool, apply_pricing: bool) -> None:
    selected = [c for c in ACTOR_CATALOG if not only_slug or c['slug'] == only_slug]
    if not selected:
        raise ValueError(f'Unknown actor slug: {only_slug}')

    if dry_run:
        print('=== DRY-RUN: VALIDATING APIFY CREATE/UPDATE & 6-TIER PRICING PAYLOADS ===')
        for cfg in selected:
            assert len(cfg['title']) <= 60, f"title too long ({len(cfg['title'])}): {cfg['title']}"
            assert len(cfg['seo_title']) <= 60, f"seo_title too long ({len(cfg['seo_title'])}): {cfg['seo_title']}"
            assert len(cfg['seo_description']) <= 160, f"seo_description too long ({len(cfg['seo_description'])})"
            assert len(cfg['description']) <= 300, f"description too long ({len(cfg['description'])})"
            ver = build_git_version_spec(cfg['slug'])
            pricing = build_ppe_pricing_entry(cfg, is_already_public=False)
            assert 'apify-default-dataset-item' not in pricing['pricingPerEvent']['actorChargeEvents']
            assert pricing['isPPEPlatformUsagePaidByUser'] is False
            tiers = pricing['pricingPerEvent']['actorChargeEvents']['result-item']['eventTieredPricingUsd']
            assert set(tiers.keys()) == {'FREE', 'BRONZE', 'SILVER', 'GOLD', 'PLATINUM', 'DIAMOND'}
            print(
                f"  VALID {cfg['slug']:28s} | git={ver['gitRepoUrl']} | "
                f"start=${cfg['start_price_usd']:.3f} | "
                f"FREE=${cfg['result_tiers_usd']['FREE']:.4f} -> GOLD+=${cfg['result_tiers_usd']['GOLD']:.4f}"
            )
        print(f'DRY-RUN PASSED: All {len(selected)} Actor manifests & 6-tier PPE payloads match Apify OpenAPI models!')
        return

    token = os.getenv('APIFY_TOKEN', '').strip()
    if not token:
        print('ERROR: Set $env:APIFY_TOKEN = "apify_api_..." before running without --dry-run.', file=sys.stderr)
        sys.exit(1)

    client = ApifyClient(token)
    me = client.user().get()
    username = me.get('username') if isinstance(me, dict) else getattr(me, 'username', None)
    print(f'Authenticated on Apify as: {username}')

    existing_items = client.actors().list().items
    existing_by_name = {
        (item['name'] if isinstance(item, dict) else item.name): (item['id'] if isinstance(item, dict) else item.id)
        for item in existing_items
    }

    for cfg in selected:
        slug = cfg['slug']
        ver_spec = build_git_version_spec(slug)
        example_body = json.dumps(cfg['example_input'], indent=2)

        common_kwargs: dict[str, Any] = {
            'title': cfg['title'],
            'description': cfg['description'],
            'seo_title': cfg['seo_title'],
            'seo_description': cfg['seo_description'],
            'categories': cfg['categories'],
            'versions': [ver_spec],
            'default_run_build': 'latest',
            'default_run_memory_mbytes': int(cfg.get('default_memory_mbytes', 256)),
            'default_run_timeout': timedelta(minutes=5),
            'actor_permission_level': 'LIMITED_PERMISSIONS',
            'example_run_input_body': example_body,
            'example_run_input_content_type': 'application/json; charset=utf-8',
        }

        if slug in existing_by_name:
            actor_id = existing_by_name[slug]
            print(f'\nUpdating existing Actor "{slug}" ({actor_id})...')
            actor_res = client.actor(actor_id).update(**common_kwargs)
        else:
            print(f'\nCreating new Actor "{slug}" linked to {ver_spec["gitRepoUrl"]}...')
            actor_res = client.actors().create(name=slug, **common_kwargs)
            actor_id = actor_res['id'] if isinstance(actor_res, dict) else actor_res.id
            print(f'  Created Actor ID: {actor_id}')

        if apply_pricing:
            is_public = bool(actor_res['isPublic'] if isinstance(actor_res, dict) else getattr(actor_res, 'is_public', False))
            raw_existing_pricing = (
                actor_res.get('pricingInfos')
                if isinstance(actor_res, dict)
                else getattr(actor_res, 'pricing_infos', None)
            ) or []
            existing_pricing_dicts = [
                p.model_dump(by_alias=True, exclude_none=True, mode='json') if hasattr(p, 'model_dump') else p
                for p in raw_existing_pricing
            ]
            new_entry = build_ppe_pricing_entry(cfg, is_already_public=is_public)
            try:
                client.actor(actor_id).update(pricing_infos=[*existing_pricing_dicts, new_entry])
                print('  Applied 6-tier PPE pricing (FREE/BRONZE/SILVER/GOLD/PLATINUM/DIAMOND) with usage pass-through OFF.')
            except Exception as exc:
                print(
                    f'  NOTE: Pricing update deferred ({exc}). '
                    'Complete KYC under Development -> Insights -> Payouts, then re-run with --apply-pricing.'
                )

        if trigger_build:
            print(f'  Triggering Apify Cloud build for "{slug}" (version 0.1)...')
            build = client.actor(actor_id).build(version_number='0.1', tag='latest', wait_for_finish=180)
            b_status = build['status'] if isinstance(build, dict) else getattr(build, 'status', 'UNKNOWN')
            print(f'  Cloud build finished with status: {b_status}')
            if b_status != 'SUCCEEDED':
                raise RuntimeError(f'Cloud build for {slug} did not succeed: {b_status}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Provision & sync Apify PPE Actors and 6-tier pricing.')
    parser.add_argument('--dry-run', action='store_true', help='Validate all payloads locally without calling Apify API.')
    parser.add_argument('--only', type=str, default=None, help='Sync only a single Actor slug.')
    parser.add_argument('--build', action='store_true', help='Trigger and wait for Apify Cloud builds after syncing.')
    parser.add_argument('--apply-pricing', action='store_true', help='Apply 6-tier PPE pricingInfos via Apify API.')
    args = parser.parse_args()
    sync_actors(
        dry_run=args.dry_run,
        only_slug=args.only,
        trigger_build=args.build,
        apply_pricing=args.apply_pricing,
    )


if __name__ == '__main__':
    main()
