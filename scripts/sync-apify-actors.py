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
        'title': 'Health Canada NOC & Clinical Trials Scraper (DIN API)',
        'description': (
            'Extract & cross-link Health Canada Notice of Compliance (NOC) drug approvals, DINs, '
            'generics, and biosimilars with CTDB Clinical Trials protocols, sponsors, and status '
            'changes. Zero API key required; outputs clean JSON, CSV, Excel & MCP with daily delta alerts.'
        ),
        'seo_title': 'Health Canada NOC, DIN & Clinical Trials Scraper API',
        'seo_description': (
            'Scrape Health Canada NOC drug approvals, DINs, ingredients & CTDB Clinical Trials as '
            'JSON, CSV or MCP. No API key, daily delta alerts.'
        ),
        'categories': ['BUSINESS', 'AUTOMATION', 'AI'],
        'example_input': {
            'mode': 'joined_noc_approvals',
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.005,
        'result_event_title': 'Joined NOC or Clinical Trial record',
        'result_event_description': 'Charged per verified Health Canada NOC approval or Clinical Trial protocol pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0040,
            'BRONZE': 0.0036,
            'SILVER': 0.0032,
            'GOLD': 0.0028,
            'PLATINUM': 0.0028,
            'DIAMOND': 0.0028,
        },
    },
    {
        'slug': 'ca-municipal-bids-tenders',
        'default_memory_mbytes': 256,
        'title': 'bids&tenders Canadian Municipal RFP Scraper (55+)',
        'description': (
            'Scrape open, closed & awarded RFPs, RFQs, and tenders across 55+ Canadian municipal, '
            'regional, and school-board *.bidsandtenders.ca portals (Oakville, Hamilton, York, Peel, '
            'Mississauga, London, Halifax, Saskatoon, BC). No API key; Buy Ontario tags, JSON/CSV/MCP & addendum delta alerts.'
        ),
        'seo_title': 'bids&tenders Scraper — Canadian Municipal RFP API',
        'seo_description': (
            'Extract live RFPs & addendums from 55+ Canadian *.bidsandtenders.ca municipal & '
            'school-board portals as JSON, CSV, n8n or MCP.'
        ),
        'categories': ['BUSINESS', 'LEAD_GENERATION', 'AUTOMATION'],
        'example_input': {
            'subdomains': ['oakville', 'hamilton', 'york', 'mississauga', 'london'],
            'status': 'Open',
            'maxItemsPerPortal': 15,
            'maxItems': 25,
        },
        'start_price_usd': 0.005,
        'result_event_title': 'Municipal bid / tender opportunity',
        'result_event_description': 'Charged per verified municipal RFP, RFQ, RFT, or tender record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0040,
            'BRONZE': 0.0036,
            'SILVER': 0.0032,
            'GOLD': 0.0028,
            'PLATINUM': 0.0028,
            'DIAMOND': 0.0028,
        },
    },
    {
        'slug': 'ca-business-grants',
        'default_memory_mbytes': 256,
        'title': 'Canadian Business Grants & Subsidies Scraper (1,600+)',
        'description': (
            'Scrape 1,600+ active Canadian federal and provincial business grants, wage subsidies, '
            'loans, and tax credits from Ontario Funding Opportunities, Agriculture Canada & ISED '
            'Business Benefits Finder. Zero API key; parsed deadlines, 14-day closing alerts, JSON/CSV & MCP.'
        ),
        'seo_title': 'Canadian Business Grants & ISED Finder Scraper API',
        'seo_description': (
            'Extract 1,600+ Canadian business grants, wage subsidies, loans & tax credits across '
            'ISED, Ontario & AgCanada with 14-day alerts.'
        ),
        'categories': ['BUSINESS', 'LEAD_GENERATION', 'AUTOMATION'],
        'example_input': {
            'sources': ['ontario', 'agcanada', 'ised_catalog'],
            'onlyOpen': True,
            'maxItems': 25,
        },
        'start_price_usd': 0.005,
        'result_event_title': 'Active Canadian grant / funding program',
        'result_event_description': 'Charged per verified federal or provincial business grant/funding record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0040,
            'BRONZE': 0.0036,
            'SILVER': 0.0032,
            'GOLD': 0.0028,
            'PLATINUM': 0.0028,
            'DIAMOND': 0.0028,
        },
    },
    {
        'slug': 'ca-contractors-radar',
        'default_memory_mbytes': 256,
        'title': 'Canadian Contractors Scraper (RBQ, RENA, Toronto, BC)',
        'description': (
            'Scrape 50,000+ newly licensed, restricted, cancelled & debarred Canadian contractors '
            'across Quebec RBQ (with surety bonds), AMP RENA public debarments (NEQ cross-link), '
            'Toronto MLS, Calgary, Edmonton & Vancouver. Zero API key, PIPEDA-safe; JSON/CSV/Clay/MCP & daily delta alerts.'
        ),
        'seo_title': 'Quebec RBQ, RENA & Canadian Contractors Scraper API',
        'seo_description': (
            'Extract Quebec RBQ licences & surety bonds, RENA debarments, Toronto, Calgary, '
            'Edmonton & Vancouver contractors as CSV, JSON or MCP.'
        ),
        'categories': ['LEAD_GENERATION', 'BUSINESS', 'AUTOMATION'],
        'example_input': {
            'mode': 'all_signals',
            'sources': ['qc_rbq', 'qc_rena', 'on_toronto', 'ab_calgary', 'ab_edmonton', 'bc_vancouver'],
            'maxItemsPerSource': 25,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.005,
        'result_event_title': 'Verified contractor licence / enforcement signal',
        'result_event_description': 'Charged per verified newly licensed, restricted, cancelled, or debarred Canadian contractor record.',
        'result_tiers_usd': {
            'FREE': 0.0050,
            'BRONZE': 0.0045,
            'SILVER': 0.0040,
            'GOLD': 0.0035,
            'PLATINUM': 0.0035,
            'DIAMOND': 0.0035,
        },
    },
    {
        'slug': 'na-building-permits-radar',
        'default_memory_mbytes': 256,
        'title': 'US & Canada Building Permits Scraper & API (9 Metros)',
        'description': (
            'Scrape newly issued commercial, residential, multifamily, solar & EV building permits '
            'across 9 metros: Los Angeles (solar/EV flags), Austin (contractor phones), Seattle, '
            'Cincinnati, DC Metro MD, Toronto, Calgary, Edmonton & Vancouver. No API key; valuation tiers, JSON/CSV/Clay/n8n & MCP.'
        ),
        'seo_title': 'US & Canada Building Permits Scraper — CSV & API',
        'seo_description': (
            'Extract high-value US & Canada building permits in LA, Austin, Seattle, Cincinnati, '
            'MD, Toronto, Calgary, Edmonton & Vancouver as CSV/API.'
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
        'start_price_usd': 0.005,
        'result_event_title': 'Verified building permit record',
        'result_event_description': 'Charged per verified US or Canadian municipal building permit pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0040,
            'BRONZE': 0.0036,
            'SILVER': 0.0032,
            'GOLD': 0.0028,
            'PLATINUM': 0.0028,
            'DIAMOND': 0.0028,
        },
    },
    {
        'slug': 'us-contractors-license-radar',
        'default_memory_mbytes': 256,
        'title': 'US Licensed Contractors Scraper (WA L&I, OR CCB, TX, CT)',
        'description': (
            'Scrape 350,000+ US licensed, bonded, insured, expiring & suspended contractors across '
            'Washington L&I (live surety bond cross-link + cancelled bonds), Oregon CCB (bond + $1M '
            'GL insurance), Texas TDLR (HVAC/electrical/elevator) & Connecticut DCP. Zero API key; JSON/CSV/Clay/n8n & MCP.'
        ),
        'seo_title': 'WA L&I, OR CCB, TX TDLR & CT Contractors Scraper API',
        'seo_description': (
            'Extract 350k+ US licensed, bonded & suspended contractors from WA L&I, OR CCB (GL '
            'insurance), TX TDLR & CT DCP. JSON, CSV, n8n & MCP.'
        ),
        'categories': ['LEAD_GENERATION', 'BUSINESS', 'AUTOMATION'],
        'example_input': {
            'mode': 'all_signals',
            'sources': ['us_wa_lni', 'us_wa_bond_alerts', 'us_or_ccb', 'us_tx_tdlr', 'us_ct_dcp'],
            'maxItemsPerSource': 25,
            'maxItems': 25,
            'onlyNewSinceLastRun': False,
        },
        'start_price_usd': 0.005,
        'result_event_title': 'Verified US contractor / bond signal',
        'result_event_description': 'Charged per verified US state contractor licence or surety bond alert pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0050,
            'BRONZE': 0.0045,
            'SILVER': 0.0040,
            'GOLD': 0.0035,
            'PLATINUM': 0.0035,
            'DIAMOND': 0.0035,
        },
    },
    {
        'slug': 'global-regulatory-recalls-watch',
        'default_memory_mbytes': 256,
        'title': 'FDA, CPSC, USDA & CFIA Recalls Scraper & API',
        'description': (
            'Scrape 92,000+ official product recalls, safety alerts & debarments across US openFDA '
            '(Food, Drug & Device Class I–III), US CPSC, USDA FSIS, CFIA Canada live RSS & Quebec '
            'AMP RENA (corporate-only). Zero API key; normalized severity tiers, JSON/CSV/n8n & MCP compliance alerts.'
        ),
        'seo_title': 'openFDA, CPSC, USDA & CFIA Recalls API Scraper',
        'seo_description': (
            'Extract openFDA food/drug/device Class I-III recalls, CPSC, USDA FSIS, CFIA Canada & '
            'RENA debarments as JSON, CSV, webhook or MCP.'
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
        'start_price_usd': 0.005,
        'result_event_title': 'Verified recall / debarment record',
        'result_event_description': 'Charged per verified regulatory recall, safety alert, or debarment record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0040,
            'BRONZE': 0.0036,
            'SILVER': 0.0032,
            'GOLD': 0.0028,
            'PLATINUM': 0.0028,
            'DIAMOND': 0.0028,
        },
    },
    {
        'slug': 'us-federal-contract-awards-radar',
        'default_memory_mbytes': 256,
        'title': 'USAspending Federal Contracts & Recompetes Scraper',
        'description': (
            'Scrape US federal contract awards & IDVs/GWACs/BPAs via USAspending.gov API v2, Texas '
            'DIR active IT contracts (with emails) & NY State Authority awards. Zero API key; '
            'expiring recompete countdowns, NAICS, SAM UEI, 8(a)/SDVOSB/WOSB set-aside filters, JSON/CSV/n8n & MCP.'
        ),
        'seo_title': 'USAspending Scraper — Expiring Federal Contracts API',
        'seo_description': (
            'Extract USAspending federal contracts, IDVs, Texas DIR & NY State awards with expiring '
            'recompete countdowns, NAICS, UEI & set-asides.'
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
        'start_price_usd': 0.005,
        'result_event_title': 'Verified federal / state contract award',
        'result_event_description': 'Charged per verified US federal or state contract award / recompete record pushed to the dataset.',
        'result_tiers_usd': {
            'FREE': 0.0040,
            'BRONZE': 0.0036,
            'SILVER': 0.0032,
            'GOLD': 0.0028,
            'PLATINUM': 0.0028,
            'DIAMOND': 0.0028,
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


def _load_apify_token() -> str:
    """Resolve APIFY_TOKEN from the environment or a gitignored repo-root .env file."""
    token = os.getenv('APIFY_TOKEN', '').strip()
    if token:
        return token
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    if os.path.isfile(env_path):
        with open(env_path, encoding='utf-8') as fh:
            for raw_line in fh:
                line = raw_line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                k, v = line.split('=', 1)
                if k.strip() == 'APIFY_TOKEN':
                    return v.strip().strip('"').strip("'")
    return ''


def _pricing_matches_latest(existing_pricing_dicts: list[dict[str, Any]], cfg: dict[str, Any]) -> bool:
    """Return True if the latest pricingInfos entry already matches cfg's start & tiered item prices."""
    if not existing_pricing_dicts:
        return False
    latest = existing_pricing_dicts[-1]
    events = (latest.get('pricingPerEvent') or {}).get('actorChargeEvents') or {}
    start_ev = events.get('apify-actor-start') or {}
    item_ev = events.get('result-item') or {}
    if abs(float(start_ev.get('eventPriceUsd', -1)) - float(cfg['start_price_usd'])) > 1e-6:
        return False
    tiered = item_ev.get('eventTieredPricingUsd') or {}
    for tier in ('FREE', 'BRONZE', 'SILVER', 'GOLD'):
        cur = float((tiered.get(tier) or {}).get('tieredEventPriceUsd', -1))
        want = float(cfg['result_tiers_usd'][tier])
        if abs(cur - want) > 1e-6:
            return False
    return True


def _is_price_decrease_or_equal(existing_pricing_dicts: list[dict[str, Any]], cfg: dict[str, Any]) -> bool:
    """Return True if every new price is <= the latest existing price (Apify non-significant change)."""
    if not existing_pricing_dicts:
        return True
    latest = existing_pricing_dicts[-1]
    events = (latest.get('pricingPerEvent') or {}).get('actorChargeEvents') or {}
    start_cur = float((events.get('apify-actor-start') or {}).get('eventPriceUsd', 999))
    if float(cfg['start_price_usd']) > start_cur + 1e-9:
        return False
    tiered = (events.get('result-item') or {}).get('eventTieredPricingUsd') or {}
    for tier in ('FREE', 'BRONZE', 'SILVER', 'GOLD'):
        cur = float((tiered.get(tier) or {}).get('tieredEventPriceUsd', 999))
        if float(cfg['result_tiers_usd'][tier]) > cur + 1e-9:
            return False
    return True


def build_ppe_pricing_entry(
    cfg: dict[str, Any],
    *,
    is_already_public: bool = False,
    immediate: bool = False,
) -> dict[str, Any]:
    """Build and Pydantic-validate the 6-tier Pay-Per-Event pricingInfos entry.

    Explicitly defines `apify-actor-start` + tiered `result-item` (`FREE`..`DIAMOND`),
    omits `apify-default-dataset-item` (preventing synthetic double-billing), and keeps
    `isPPEPlatformUsagePaidByUser: False` for top Store Quality Score.

    Per Apify's monetization rules, price decreases (or any change on an Actor with 0 paying
    users) are non-significant and take effect immediately (`immediate=True`).
    """
    now = datetime.now(UTC)
    started_at = now if (immediate or not is_already_public) else (now + timedelta(days=14))
    mem_mb = int(cfg.get('default_memory_mbytes', 256))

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
                    'eventDescription': f'Flat fee for starting the lightweight {mem_mb} MB Actor container.',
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


def sync_actors(
    *,
    dry_run: bool,
    only_slug: str | None,
    trigger_build: bool,
    apply_pricing: bool,
    immediate_pricing: bool = False,
    check_status: bool = False,
) -> None:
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
            pricing = build_ppe_pricing_entry(cfg, is_already_public=False, immediate=True)
            assert 'apify-default-dataset-item' not in pricing['pricingPerEvent']['actorChargeEvents']
            assert pricing['isPPEPlatformUsagePaidByUser'] is False
            tiers = pricing['pricingPerEvent']['actorChargeEvents']['result-item']['eventTieredPricingUsd']
            assert set(tiers.keys()) == {'FREE', 'BRONZE', 'SILVER', 'GOLD', 'PLATINUM', 'DIAMOND'}
            print(
                f"  VALID {cfg['slug']:32s} | git={ver['gitRepoUrl']} | "
                f"start=${cfg['start_price_usd']:.3f} | "
                f"FREE=${cfg['result_tiers_usd']['FREE']:.4f} -> GOLD+=${cfg['result_tiers_usd']['GOLD']:.4f}"
            )
        print(f'DRY-RUN PASSED: All {len(selected)} Actor manifests & 6-tier PPE payloads match Apify OpenAPI models!')
        return

    token = _load_apify_token()
    if not token:
        print(
            'ERROR: Set $env:APIFY_TOKEN = "apify_api_..." (or add APIFY_TOKEN=... to .env) '
            'before running without --dry-run.',
            file=sys.stderr,
        )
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

    if check_status:
        print(f'\n=== LIVE APIFY ACTOR STATUS ({username}) ===')
        for cfg in selected:
            slug = cfg['slug']
            aid = existing_by_name.get(slug)
            if not aid:
                print(f'  {slug:34s} | NOT CREATED YET')
                continue
            raw = client.actor(aid).get()
            ad = raw.model_dump(by_alias=True, mode='json') if hasattr(raw, 'model_dump') else dict(raw)
            st = ad.get('stats') or {}
            tb = (ad.get('taggedBuilds') or {}).get('latest') or {}
            pis = ad.get('pricingInfos') or []
            cur_p = pis[-1] if pis else {}
            evs = (cur_p.get('pricingPerEvent') or {}).get('actorChargeEvents') or {}
            sp = (evs.get('apify-actor-start') or {}).get('eventPriceUsd')
            fp = (((evs.get('result-item') or {}).get('eventTieredPricingUsd') or {}).get('FREE') or {}).get('tieredEventPriceUsd')
            synced_p = _pricing_matches_latest(pis, cfg)
            print(
                f"  {slug:34s} | pub={str(ad.get('isPublic')):5s} | build={tb.get('buildNumber','-'):6s} | "
                f"runs={st.get('totalRuns',0):3d} users={st.get('totalUsers',0):3d} (30d={st.get('totalUsers30Days',0):2d}) | "
                f"start=${sp} free=${fp} (synced={synced_p})"
            )
        return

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
            if _pricing_matches_latest(existing_pricing_dicts, cfg):
                print('  Pricing already up to date (skipping duplicate pricingInfos entry).')
            else:
                apply_now = immediate_pricing or _is_price_decrease_or_equal(existing_pricing_dicts, cfg)
                new_entry = build_ppe_pricing_entry(cfg, is_already_public=is_public, immediate=apply_now)
                try:
                    client.actor(actor_id).update(pricing_infos=[*existing_pricing_dicts, new_entry])
                    mode_lbl = 'IMMEDIATELY' if (apply_now or not is_public) else 'scheduled (+14 days)'
                    print(
                        f'  Applied 6-tier PPE pricing {mode_lbl}: '
                        f'start=${cfg["start_price_usd"]:.3f}, '
                        f'FREE=${cfg["result_tiers_usd"]["FREE"]*1000:.2f}/1k -> '
                        f'GOLD+=${cfg["result_tiers_usd"]["GOLD"]*1000:.2f}/1k.'
                    )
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
    parser.add_argument(
        '--immediate-pricing',
        action='store_true',
        help='Activate pricingInfos immediately (allowed by Apify for price decreases or 0-paying-user Actors).',
    )
    parser.add_argument('--status', action='store_true', help='Print live Apify build, run, user & pricing status for all Actors.')
    args = parser.parse_args()
    sync_actors(
        dry_run=args.dry_run,
        only_slug=args.only,
        trigger_build=args.build,
        apply_pricing=args.apply_pricing,
        immediate_pricing=args.immediate_pricing,
        check_status=args.status,
    )


if __name__ == '__main__':
    main()
