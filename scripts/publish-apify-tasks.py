"""Create, update, and publish 40 SEO-targeted Public Actor Tasks on Apify Store.

Each published task gets its own standalone Google-indexed & AI-agent-readable (.md)
landing page at:
    https://apify.com/skybullet/<actor-slug>/examples/<task-name>
and appears in the parent Actor's "Example tasks" tab with a 1-click "Try for free" button
that routes runs straight to your monetized Pay-Per-Event Actor.

Usage:
    # 1. Offline validation against all Actor input_schema.json files & Apify field limits:
    .\\.venv\\Scripts\\python.exe .\\scripts\\publish-apify-tasks.py --dry-run

    # 2. Create/update and publish all 40 tasks on Apify Store:
    $env:APIFY_TOKEN = "apify_api_..."
    .\\.venv\\Scripts\\python.exe .\\scripts\\publish-apify-tasks.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
API_BASE = 'https://api.apify.com/v2'

TASK_SPECS: list[dict[str, Any]] = [
    # ── Actor #5: US & Canada Building Permits (6 high-demand tasks) ──────────────
    {
        'actor': 'na-building-permits-radar',
        'name': 'los-angeles-solar-ev-permits',
        'title': 'Scrape Los Angeles solar and EV building permits',
        'seoTitle': 'Los Angeles Solar & EV Building Permits Scraper (LADBS)',
        'description': (
            'Extract newly issued Los Angeles (LADBS) building permits flagged for solar PV '
            'and EV charger installations with declared project valuation, property class, '
            'address, coordinates, and direct portal links. Zero API key required; export as CSV, JSON, or Clay.'
        ),
        'seoDescription': (
            'Scrape Los Angeles LADBS building permits with native solar & EV charger flags, '
            'valuation tiers, and daily delta alerts as CSV, JSON, or API.'
        ),
        'input': {
            'sources': ['us_los_angeles'],
            'signalTags': ['Solar / EV'],
            'minValuation': 0,
            'maxItemsPerSource': 500,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'signalTags', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What fields does the Los Angeles solar and EV permits task return?',
                'answer': 'The Los Angeles solar and EV permits task returns permit number, issue date, USD valuation, valuationTier, propertyClass, solar and EV signal tags, address, coordinates, and official LADBS links.',
            },
            {
                'question': 'How much does it cost to extract Los Angeles solar permits?',
                'answer': 'The Los Angeles solar and EV permits task uses all-inclusive Pay-Per-Event pricing at $0.005 per run start plus $4.00 per 1,000 permits on Free down to $2.80 per 1,000 on Gold+, with zero proxy fees.',
            },
            {
                'question': 'Can I schedule daily Los Angeles permit alerts without duplicate charges?',
                'answer': 'The Los Angeles solar and EV permits task supports onlyNewSinceLastRun delta mode so daily schedules skip unchanged permits at $0 per item and bill only for newly issued filings.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'austin-construction-permits-phones',
        'title': 'Extract Austin building permits with contractor phones',
        'seoTitle': 'Austin Building Permits & Contractor Phones Scraper CSV',
        'description': (
            'Pull newly issued Austin, TX commercial and residential construction permits from '
            'City of Austin Open Data complete with declared USD valuation, contractor company '
            'names, phone numbers, property classes, and direct permit URLs for B2B outreach.'
        ),
        'seoDescription': (
            'Extract live Austin, TX construction permits with valuations, contractor names, '
            'and phone numbers as CSV, JSON, Clay, or n8n leads.'
        ),
        'input': {
            'sources': ['us_austin'],
            'minValuation': 100000,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Does the Austin building permits task include contractor phone numbers?',
                'answer': 'The Austin construction permits task extracts contractorName and contractorPhone directly from official City of Austin issued permit records alongside project valuation and address.',
            },
            {
                'question': 'Can I filter Austin permits strictly to commercial projects over $250k?',
                'answer': 'The Austin construction permits task lets you set minValuation to 250000 and pass propertyClasses such as Commercial or Multifamily before exporting to CSV, HubSpot, or Clay.',
            },
            {
                'question': 'How many Austin permits can I pull on Apify Free credit?',
                'answer': 'The Austin construction permits task costs $0.005 per start plus $4.00 per 1,000 permits on Free, allowing roughly 1,240 verified Austin permit records within Apify $5 Free credit.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'seattle-high-value-building-permits',
        'title': 'Scrape Seattle commercial and ADU building permits',
        'seoTitle': 'Seattle SDCI Building Permits Scraper — Commercial & ADU',
        'description': (
            'Extract live Seattle SDCI building permits over $100,000 with estimated USD '
            'construction value, housing units added, contractor names, project descriptions, '
            'and direct City of Seattle portal links ready for CSV, Excel, or webhook sync.'
        ),
        'seoDescription': (
            'Scrape live Seattle SDCI commercial, multifamily, and ADU building permits with '
            'valuations and contractor names as JSON, CSV, or API.'
        ),
        'input': {
            'sources': ['us_seattle'],
            'minValuation': 100000,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Where does the Seattle building permits task pull its data?',
                'answer': 'The Seattle commercial and ADU building permits task queries the official City of Seattle SDCI open-data API directly with zero API key or proxy overhead.',
            },
            {
                'question': 'What valuation tiers are calculated for Seattle permits?',
                'answer': 'The Seattle building permits task classifies every record into valuationTier buckets including MEGA_1M_PLUS, HIGH_250K_TO_1M, and MID_50K_TO_250K for fast B2B lead routing.',
            },
            {
                'question': 'How do I automate daily Seattle permit feeds into Google Sheets or Slack?',
                'answer': 'The Seattle building permits task supports onlyNewSinceLastRun delta tracking and connects directly to Apify Schedules, n8n, Make.com, or Clay via REST API.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'toronto-active-building-permits',
        'title': 'Extract Toronto active building permits and builders',
        'seoTitle': 'Toronto Active Building Permits Scraper — Builders CSV',
        'description': (
            'Query live City of Toronto active building permits over $100,000 CAD directly from '
            'Toronto Open Data with declared construction cost, builder names, dwelling units '
            'created, property class, and automated daily delta deduplication.'
        ),
        'seoDescription': (
            'Extract City of Toronto active building permits with CAD construction cost, '
            'builder names, and property classes as CSV, JSON, or MCP.'
        ),
        'input': {
            'sources': ['ca_toronto'],
            'minValuation': 100000,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Does the Toronto building permits task include builder names and costs?',
                'answer': 'The Toronto active building permits task returns declared CAD estimatedValuation, builder or contractor names when listed, work description, propertyClass, and issue date.',
            },
            {
                'question': 'Are Toronto permit amounts kept in CAD without currency distortion?',
                'answer': 'The Toronto active building permits task preserves native CAD amounts with currency set to CAD so financial filtering and exports remain exact.',
            },
            {
                'question': 'How can I export up to 5,000 Toronto permits at once?',
                'answer': 'The Toronto active building permits task lets you raise maxItems up to 5000 and download clean CSV, Excel, or JSON directly from Apify or via API.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'calgary-edmonton-building-permits',
        'title': 'Scrape Calgary and Edmonton building permits',
        'seoTitle': 'Calgary & Edmonton Building Permits Scraper — Alberta CSV',
        'description': (
            'Extract newly issued high-value building permits across Calgary and Edmonton, '
            'Alberta with CAD project valuation, contractor or applicant names, property class, '
            'neighbourhoods, and coordinates directly from official municipal open-data APIs.'
        ),
        'seoDescription': (
            'Scrape live Calgary and Edmonton, Alberta building permits with CAD project values '
            'and builder names as CSV, JSON, or automated alerts.'
        ),
        'input': {
            'sources': ['ca_calgary', 'ca_edmonton'],
            'minValuation': 100000,
            'maxItemsPerSource': 30,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Which Alberta cities are covered in the Calgary and Edmonton permits task?',
                'answer': 'The Calgary and Edmonton building permits task pulls live permits from both City of Calgary Open Data and City of Edmonton Open Data in one unified schema.',
            },
            {
                'question': 'Can I filter Alberta permits for new construction or commercial builds?',
                'answer': 'The Calgary and Edmonton building permits task supports propertyClasses and signalTags filters such as Commercial, Multifamily, New Construction, and Commercial TI.',
            },
            {
                'question': 'How much does it cost to pull 1,000 Alberta building permits?',
                'answer': 'The Calgary and Edmonton building permits task costs $2.81 to $4.01 per 1,000 verified permits depending on Apify plan tier, with no proxy or usage surcharges.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'vancouver-commercial-building-permits',
        'title': 'Extract Vancouver issued building permits',
        'seoTitle': 'Vancouver Issued Building Permits Scraper — BC Open Data',
        'description': (
            'Scrape live City of Vancouver issued building permits over $100,000 CAD with '
            'project valuation, commercial tenant-improvement tags, builder or applicant names, '
            'addresses, and coordinates via official Opendatasoft v2.1 APIs.'
        ),
        'seoDescription': (
            'Extract City of Vancouver issued building permits with CAD valuation, contractor '
            'names, and commercial TI tags as CSV, JSON, or API.'
        ),
        'input': {
            'sources': ['ca_vancouver'],
            'minValuation': 100000,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What records are included in the Vancouver issued building permits task?',
                'answer': 'The Vancouver issued building permits task extracts official City of Vancouver permits with CAD estimatedValuation, propertyClass, signalTags, contractor or applicant names, and addresses.',
            },
            {
                'question': 'Does the Vancouver permits task require an API key or proxies?',
                'answer': 'The Vancouver issued building permits task runs over pure HTTP at 256 MB RAM with zero API keys and zero proxy surcharges.',
            },
            {
                'question': 'Can I monitor Vancouver $1M+ permits daily?',
                'answer': 'The Vancouver issued building permits task supports setting minValuation to 1000000 and enabling onlyNewSinceLastRun for zero-duplicate daily Slack or Sheets alerts.',
            },
        ],
    },

    # ── Actor #6: US Licensed Contractors (5 high-demand tasks) ──────────────────
    {
        'actor': 'us-contractors-license-radar',
        'name': 'wa-cancelled-surety-bond-alerts',
        'title': 'Track Washington L&I cancelled contractor surety bonds',
        'seoTitle': 'Washington L&I Cancelled Contractor Surety Bonds Feed',
        'description': (
            'Monitor same-day cancelled, impaired, and expiring Washington State contractor '
            'surety bonds from WA L&I Open Data—complete with carrier name, USD bond amount, '
            'licence number, status, and cancellation dates for surety brokers and risk teams.'
        ),
        'seoDescription': (
            'Track cancelled and impaired Washington L&I contractor surety bonds with carrier, '
            'USD bond amount, and licence status as CSV or Slack alerts.'
        ),
        'input': {
            'mode': 'flagged_enforcement',
            'sources': ['us_wa_bond_alerts'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What surety bond fields does the Washington cancelled bonds task export?',
                'answer': 'The Washington L&I cancelled surety bonds task returns companyName, licenseNumber, bondCompany, bondAmountUsd, bondCancelDate, bondExpirationDate, and bondImpairedOrCancelled.',
            },
            {
                'question': 'Who uses the Washington cancelled contractor surety bonds feed?',
                'answer': 'Surety brokers, commercial insurance agencies, and general contractors use the Washington cancelled surety bonds task to win replacement bond business and flag non-compliant subs.',
            },
            {
                'question': 'How much does daily Washington bond-cancellation monitoring cost?',
                'answer': 'The Washington cancelled surety bonds task charges $0.005 per run start plus $5.00 per 1,000 alerts on Free down to $3.50 on Gold+, skipping unchanged bonds at $0 in delta mode.',
            },
        ],
    },
    {
        'actor': 'us-contractors-license-radar',
        'name': 'wa-newly-licensed-contractors',
        'title': 'Extract newly licensed Washington L&I contractors',
        'seoTitle': 'Washington L&I Newly Licensed Contractors Scraper CSV',
        'description': (
            'Pull newly licensed Washington State L&I construction and trade contractors from '
            'the last 30 days, cross-linked live against WA L&I Surety Bond records with carrier, '
            'USD bond amount, trade category, city, and business phone.'
        ),
        'seoDescription': (
            'Extract newly licensed Washington L&I contractors cross-linked with surety bond '
            'carriers and amounts as CSV, JSON, Clay, or API leads.'
        ),
        'input': {
            'mode': 'newly_licensed',
            'sources': ['us_wa_lni'],
            'newlyLicensedDays': 30,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'newlyLicensedDays', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How fresh is the newly licensed Washington contractors list?',
                'answer': 'The newly licensed Washington L&I contractors task queries WA L&I live open data and filters registrations issued within the last 30 days (adjustable via newlyLicensedDays).',
            },
            {
                'question': 'Does the Washington contractors task include surety bond data?',
                'answer': 'The newly licensed Washington L&I contractors task batch cross-links each licence against the WA L&I Surety Bond Registry to include bondCompany, bondAmountUsd, and expiry date.',
            },
            {
                'question': 'Can I filter Washington contractors by minimum bond amount or trade?',
                'answer': 'The newly licensed Washington L&I contractors task lets you filter by minBondAmountUsd and tradeCategory before exporting directly to CSV, Excel, HubSpot, or Clay.',
            },
        ],
    },
    {
        'actor': 'us-contractors-license-radar',
        'name': 'oregon-ccb-bonded-insured-contractors',
        'title': 'Scrape Oregon CCB bonded and GL insured contractors',
        'seoTitle': 'Oregon CCB Bonded & GL Insured Contractors Scraper CSV',
        'description': (
            'Download active Oregon Construction Contractors Board (CCB) registrations sorted '
            'newest-first with both surety bond AND General Liability insurance carrier, USD '
            'coverage limits ($500k–$2M), policy expiration dates, and business phone numbers.'
        ),
        'seoDescription': (
            'Scrape Oregon CCB licensed contractors with surety bond and $1M GL insurance '
            'carrier, coverage USD, and expiration dates as CSV or JSON.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['us_or_ccb'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Does the Oregon CCB contractors task include GL insurance policy limits?',
                'answer': 'The Oregon CCB bonded and insured contractors task extracts insuranceCompany, insuranceAmountUsd (commonly $500k to $2M), insuranceExpirationDate, and surety bond details.',
            },
            {
                'question': 'Can insurance brokers find Oregon policies expiring in 60 days?',
                'answer': 'The Oregon CCB contractors task supports setting mode to expiring_soon and expiringWithinDays to 60 to pull upcoming surety bond and GL policy renewal leads.',
            },
            {
                'question': 'How many Oregon CCB contractors can I test on the Free plan?',
                'answer': 'The Oregon CCB contractors task costs $0.005 per start plus $5.00 per 1,000 records on Free, letting you extract roughly 995 bonded Oregon contractors inside $5 Free credit.',
            },
        ],
    },
    {
        'actor': 'us-contractors-license-radar',
        'name': 'texas-tdlr-hvac-electrical-contractors',
        'title': 'Extract Texas TDLR HVAC and electrical contractors',
        'seoTitle': 'Texas TDLR HVAC & Electrical Contractors Scraper CSV',
        'description': (
            'Export active Texas Dept. of Licensing & Regulation (TDLR) A/C (HVAC), Electrical, '
            'Electrical Sign, Appliance Installation, and Elevator contractor licences with '
            'licence numbers, counties, expiration dates, and trade classifications.'
        ),
        'seoDescription': (
            'Scrape 36,400+ Texas TDLR licensed HVAC, electrical, and elevator contractors '
            'with expiration dates and counties as CSV, JSON, or API.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['us_tx_tdlr'],
            'tradeCategory': ['HVAC / Air Conditioning', 'Electrical'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'tradeCategory', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Which Texas TDLR contractor trades are included in this task?',
                'answer': 'The Texas TDLR HVAC and electrical contractors task covers Texas A/C (HVAC) and Electrical licences by default, and can include Elevator and Appliance contractors by clearing tradeCategory.',
            },
            {
                'question': 'Can I export expiring Texas HVAC and electrical licences for renewal campaigns?',
                'answer': 'The Texas TDLR contractors task lets you switch mode to expiring_soon and set expiringWithinDays to isolate licences entering renewal across Texas counties.',
            },
            {
                'question': 'How fast and affordable is the Texas TDLR contractors task?',
                'answer': 'The Texas TDLR contractors task queries data.texas.gov directly over HTTP at 256 MB RAM for $3.50 to $5.00 per 1,000 records depending on Apify plan tier.',
            },
        ],
    },
    {
        'actor': 'us-contractors-license-radar',
        'name': 'connecticut-hic-suspended-contractors',
        'title': 'Track Connecticut DCP home improvement contractors',
        'seoTitle': 'Connecticut DCP HIC Contractors Scraper — Active & Suspended',
        'description': (
            'Query 136,000+ Connecticut Dept. of Consumer Protection (DCP) Home Improvement '
            'Contractor credentials across active, newly registered, expiring, suspended, and '
            'revoked statuses directly from data.ct.gov with zero API keys.'
        ),
        'seoDescription': (
            'Extract Connecticut DCP Home Improvement Contractors (HIC) including active, '
            'expiring, suspended, and revoked credentials as CSV or JSON.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['us_ct_dcp'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What contractor statuses does the Connecticut DCP HIC task cover?',
                'answer': 'The Connecticut DCP home improvement contractors task normalizes active, newly licensed, expiring, suspended, revoked, and under-review credentials from data.ct.gov.',
            },
            {
                'question': 'Can I isolate only suspended or revoked Connecticut contractors?',
                'answer': 'The Connecticut DCP HIC task lets you switch mode to flagged_enforcement to emit strictly suspended, revoked, or flagged contractor records.',
            },
            {
                'question': 'Does the Connecticut contractors task support Clay and CRM CSV export?',
                'answer': 'The Connecticut DCP HIC task exports clean structured JSON, CSV, and Excel datasets compatible with Clay.com, HubSpot, Salesforce, and n8n.',
            },
        ],
    },

    # ── Actor #8: USAspending Federal & State Contracts (3 high-demand tasks) ───
    {
        'actor': 'us-federal-contract-awards-radar',
        'name': 'usaspending-expiring-it-recompetes',
        'title': 'Find expiring US federal IT contracts for recompete',
        'seoTitle': 'USAspending Expiring Federal IT Contracts Recompete API',
        'description': (
            'Extract active US federal IT contracts and IDVs (NAICS 541512) from USAspending.gov '
            'API v2 expiring within the next 180 days—complete with daysUntilExpiration, '
            'recompeteWindow buckets, incumbent SAM UEI, awarding agency, and USD value.'
        ),
        'seoDescription': (
            'Find expiring US federal IT contracts (NAICS 541512) up for recompete via '
            'USAspending.gov API v2 with SAM UEI and countdowns as CSV/JSON.'
        ),
        'input': {
            'mode': 'expiring_recompetes',
            'sources': ['us_federal_contracts', 'us_federal_idvs'],
            'naicsCodes': ['541512'],
            'recompeteWithinDays': 180,
            'minAwardAmountUsd': 100000,
            'maxItemsPerSource': 25,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'naicsCodes', 'recompeteWithinDays', 'minAwardAmountUsd', 'maxItems'],
        'faq': [
            {
                'question': 'How does the expiring US federal IT contracts task identify recompetes?',
                'answer': 'The expiring US federal IT contracts task computes daysUntilExpiration and recompeteWindow buckets (<=90d, 91-180d, 181-365d) directly from USAspending.gov end dates.',
            },
            {
                'question': 'Can I change NAICS codes or filter by 8(a), SDVOSB, or WOSB set-asides?',
                'answer': 'The expiring US federal IT contracts task accepts any list of naicsCodes plus setAsideTypes (8A, SDVOSBC, WOSB, SBA, HZC) and state filters.',
            },
            {
                'question': 'Do I need a SAM.gov or USAspending API key to run this task?',
                'answer': 'The expiring US federal IT contracts task connects directly to USAspending.gov API v2 with zero API keys, priced at $0.005 per start plus $2.80 to $4.00 per 1,000 awards.',
            },
        ],
    },
    {
        'actor': 'us-federal-contract-awards-radar',
        'name': 'texas-dir-active-it-contracts',
        'title': 'Extract Texas DIR active IT contracts with emails',
        'seoTitle': 'Texas DIR Active IT Contracts & Vendor Emails Scraper CSV',
        'description': (
            'Scrape active Texas Dept. of Information Resources (DIR) IT, cloud, cybersecurity, '
            'and staffing cooperative contracts with RFO numbers, exact termination dates, '
            'recompete countdowns, and sanitized vendor and DIR agency contract emails.'
        ),
        'seoDescription': (
            'Export active Texas DIR IT cooperative contracts with termination dates, RFOs, '
            'and vendor/agency business emails as CSV, JSON, or API.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['us_tx_dir'],
            'minAwardAmountUsd': 0,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'minAwardAmountUsd', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Does the Texas DIR IT contracts task include vendor and agency emails?',
                'answer': 'The Texas DIR active IT contracts task extracts sanitized corporate vendor contact emails and DIR agency contract manager emails alongside RFO numbers and termination dates.',
            },
            {
                'question': 'Why should minAwardAmountUsd stay 0 for Texas DIR cooperative contracts?',
                'answer': 'The Texas DIR active IT contracts task keeps minAwardAmountUsd at 0 because state cooperative schedules do not carry a fixed ceiling dollar amount on the source registry.',
            },
            {
                'question': 'Can I filter Texas DIR contracts expiring in the next 180 days?',
                'answer': 'The Texas DIR active IT contracts task lets you set mode to expiring_recompetes and recompeteWithinDays to 180 to surface upcoming Texas IT contract renewals.',
            },
        ],
    },
    {
        'actor': 'us-federal-contract-awards-radar',
        'name': 'ny-state-authority-contracts',
        'title': 'Scrape New York State Authority procurement awards',
        'seoTitle': 'New York State Authority Procurement Contracts Scraper CSV',
        'description': (
            'Extract open New York State Authorities Budget Office procurement contracts '
            'across MTA, state universities, and healthcare authorities with USD amounts, '
            'vendor names, MWBE certification tags, and expiration countdowns.'
        ),
        'seoDescription': (
            'Extract open New York State Authority procurement contracts (MTA, SUNY, healthcare) '
            'with USD amounts and MWBE tags as CSV or JSON.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['us_ny_state'],
            'minAwardAmountUsd': 50000,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'minAwardAmountUsd', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Which public entities appear in the New York State Authority contracts task?',
                'answer': 'The New York State Authority procurement task pulls open contracts from data.ny.gov covering transit authorities like MTA, state university entities, and public benefit corporations.',
            },
            {
                'question': 'Does the New York procurement task include MWBE certification tags?',
                'answer': 'The New York State Authority procurement task outputs MWBE certification indicators, USD award amounts, vendor names, and contract end dates in a normalized schema.',
            },
            {
                'question': 'How much does it cost to export 1,000 NY State procurement records?',
                'answer': 'The New York State Authority procurement task costs $2.81 to $4.01 per 1,000 records depending on your Apify tier, with zero proxy or platform usage surcharges.',
            },
        ],
    },

    # ── Actor #2: Canadian Municipal bids&tenders RFPs (2 tasks) ────────────────
    {
        'actor': 'ca-municipal-bids-tenders',
        'name': 'ontario-municipal-bidsandtenders-rfps',
        'title': 'Monitor Ontario municipal and school board RFPs',
        'seoTitle': 'Ontario bids&tenders Municipal & School RFP Scraper (47+)',
        'description': (
            'Scrape open RFPs, RFQs, RFTs, and tender addendums across 47 Ontario municipal, '
            'regional, and school-board *.bidsandtenders.ca portals (Oakville, Hamilton, York, '
            'Peel, Mississauga, London, and more) with zero API keys or proxies.'
        ),
        'seoDescription': (
            'Monitor open RFPs, RFQs, and addendums across 47 Ontario *.bidsandtenders.ca '
            'municipal and school-board portals as CSV, JSON, or Slack alerts.'
        ),
        'input': {
            'provinces': ['ON'],
            'status': 'Open',
            'maxItemsPerPortal': 15,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['provinces', 'status', 'maxItemsPerPortal', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How many Ontario portals does the Ontario municipal RFP task sweep?',
                'answer': 'The Ontario municipal and school board RFP task concurrently queries 47 built-in Ontario *.bidsandtenders.ca municipalities, regions, counties, and school boards.',
            },
            {
                'question': 'Does the Ontario bids&tenders task catch new addendums and deadline changes?',
                'answer': 'The Ontario municipal RFP task tracks status, addendumsCount, and closingAt in delta mode so daily schedules re-emit tenders whenever a new addendum posts.',
            },
            {
                'question': 'How much does a daily Ontario municipal RFP alert schedule cost?',
                'answer': 'The Ontario municipal RFP task costs $0.005 per start plus $2.80 to $4.00 per 1,000 bids, so a typical daily delta run of 15 to 30 fresh RFPs costs $0.05 to $0.13.',
            },
        ],
    },
    {
        'actor': 'ca-municipal-bids-tenders',
        'name': 'buy-ontario-public-tenders',
        'title': 'Track Buy Ontario tagged municipal bids and RFPs',
        'seoTitle': 'Buy Ontario Municipal Tenders & RFP Scraper API',
        'description': (
            'Filter Canadian municipal and regional *.bidsandtenders.ca opportunities specifically '
            'for Buy Ontario and Canadian domestic-content procurement tags, returning bid numbers, '
            'closing countdowns, addendum counts, and direct tender links.'
        ),
        'seoDescription': (
            'Extract Canadian municipal RFPs and tenders flagged with Buy Ontario and domestic '
            'content preferences as CSV, JSON, or automated Slack alerts.'
        ),
        'input': {
            'provinces': ['ON'],
            'status': 'Open',
            'onlyBuyOntario': True,
            'maxItemsPerPortal': 25,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['provinces', 'status', 'onlyBuyOntario', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How does the Buy Ontario tenders task detect domestic-content bids?',
                'answer': 'The Buy Ontario municipal tenders task scans bid titles and descriptions across Ontario bidsandtenders portals for explicit Buy Ontario and Canadian-content procurement signals.',
            },
            {
                'question': 'Can I also pull closed or awarded Buy Ontario contracts for bid research?',
                'answer': 'The Buy Ontario municipal tenders task lets you switch status from Open to Closed, Awarded, or All to export historical procurement awards as CSV or Excel.',
            },
            {
                'question': 'Does the Buy Ontario tenders task work with n8n, Make, and Apify MCP?',
                'answer': 'The Buy Ontario municipal tenders task exposes clean JSON via Apify REST API, connects to n8n or Make webhooks, and works directly inside Claude or Cursor via MCP.',
            },
        ],
    },

    # ── Actor #4: Canadian Contractors (3 tasks) ────────────────────────────────
    {
        'actor': 'ca-contractors-radar',
        'name': 'quebec-rbq-licences-surety-bonds',
        'title': 'Extract Quebec RBQ contractor licences and bonds',
        'seoTitle': 'Quebec RBQ Contractor Licences & Surety Bonds Scraper CSV',
        'description': (
            'Pull newly licensed and restricted Quebec RBQ construction contractors (937k+ '
            'rows grouped by licence) with CAD surety bond provider/amount, NEQ, trade categories, '
            'and live AMP RENA debarment cross-links in one PIPEDA-safe dataset.'
        ),
        'seoDescription': (
            'Scrape Quebec RBQ contractor licences with CAD surety bonds, NEQ numbers, and live '
            'RENA debarment cross-links as CSV, JSON, or API.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['qc_rbq'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Does the Quebec RBQ licences task include surety bond amounts and NEQ?',
                'answer': 'The Quebec RBQ contractor licences task exports licence number, NEQ, suretyBondAmountCad, surety provider, trade categories, and a live isDebarredOnRena cross-link flag.',
            },
            {
                'question': 'Is the Quebec RBQ licences task PIPEDA-compliant?',
                'answer': 'The Quebec RBQ contractor licences task scrubs personal consumer webmail addresses and masks home-based residential addresses to keep B2B exports PIPEDA-friendly.',
            },
            {
                'question': 'How many Quebec RBQ records can I test using Apify Free credit?',
                'answer': 'The Quebec RBQ licences task costs $0.005 per start plus $5.00 per 1,000 records on Free ($3.50 on Gold+), covering roughly 995 contractors inside $5 Free credit.',
            },
        ],
    },
    {
        'actor': 'ca-contractors-radar',
        'name': 'quebec-rena-debarred-contractors',
        'title': 'Monitor Quebec AMP RENA debarred construction firms',
        'seoTitle': 'Quebec AMP RENA Debarred Contractors Registry Scraper API',
        'description': (
            'Track Quebec construction companies barred from public contracts on the official '
            'AMP RENA register with NEQ, registration and expiry dates, statutory infractions, '
            'and corporate-only PIPEDA-safe filtering.'
        ),
        'seoDescription': (
            'Monitor Quebec AMP RENA publicly debarred construction contractors with NEQ, '
            'expiry dates, and infractions as JSON, CSV, or Slack alerts.'
        ),
        'input': {
            'mode': 'flagged_enforcement',
            'sources': ['qc_rena'],
            'constructionOnlyRena': True,
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'constructionOnlyRena', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What compliance fields does the Quebec RENA debarred firms task return?',
                'answer': 'The Quebec AMP RENA debarred firms task returns corporate entity name, 10-digit NEQ, city, debarment start and end dates, statutory infraction details, and official source links.',
            },
            {
                'question': 'Does the Quebec RENA task exclude individual shareholders and sole proprietors?',
                'answer': 'The Quebec AMP RENA debarred firms task omits personal owner and shareholder columns to deliver strictly corporate procurement compliance records.',
            },
            {
                'question': 'Can compliance teams schedule weekly Quebec RENA debarment alerts?',
                'answer': 'The Quebec AMP RENA debarred firms task supports onlyNewSinceLastRun delta mode so weekly schedules bill $0 per item when no new debarments occur.',
            },
        ],
    },
    {
        'actor': 'ca-contractors-radar',
        'name': 'toronto-vancouver-licensed-contractors',
        'title': 'Scrape Toronto and Vancouver licensed contractors',
        'seoTitle': 'Toronto & Vancouver Licensed Contractors Scraper CSV',
        'description': (
            'Extract licensed and recently cancelled building renovators, plumbers, HVAC, '
            'paving, and general contractors from official City of Toronto MLS and City of '
            'Vancouver open-data registries in one clean B2B lead list.'
        ),
        'seoDescription': (
            'Scrape Toronto MLS and Vancouver licensed and cancelled trade contractors as CSV, '
            'JSON, or Clay leads with zero API keys.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['on_toronto', 'bc_vancouver'],
            'maxItemsPerSource': 30,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Which contractor registries power the Toronto and Vancouver task?',
                'answer': 'The Toronto and Vancouver licensed contractors task queries City of Toronto MLS (13,200+ trade licences) and City of Vancouver Open Data (23,000+ general and trade contractors).',
            },
            {
                'question': 'Can I isolate newly licensed contractors in Toronto and Vancouver?',
                'answer': 'The Toronto and Vancouver licensed contractors task supports switching mode to newly_licensed and setting newlyLicensedDays to target freshly licensed trades.',
            },
            {
                'question': 'What export formats does the Toronto and Vancouver contractors task support?',
                'answer': 'The Toronto and Vancouver licensed contractors task outputs JSON, CSV, and Excel directly for Clay, HubSpot, Salesforce, or n8n workflows.',
            },
        ],
    },

    # ── Actor #7: Regulatory Recalls & Debarments (2 tasks) ─────────────────────
    {
        'actor': 'global-regulatory-recalls-watch',
        'name': 'fda-class-1-ongoing-recalls',
        'title': 'Monitor ongoing FDA Class I food, drug & device recalls',
        'seoTitle': 'openFDA Class I Food, Drug & Device Recalls Scraper API',
        'description': (
            'Track ongoing US FDA Class I enforcement recalls across Food, Drugs, and Medical '
            'Devices directly from openFDA—normalized into a single schema with recalling firm, '
            'product description, lot quantity, reason for recall, and delta alerts.'
        ),
        'seoDescription': (
            'Monitor ongoing US openFDA Class I food, drug, and medical device recalls as '
            'normalized JSON, CSV, Slack alerts, or MCP tool.'
        ),
        'input': {
            'sources': ['us_fda_food', 'us_fda_drug', 'us_fda_device'],
            'severities': ['CRITICAL_CLASS_I'],
            'onlyOngoing': True,
            'maxItemsPerSource': 20,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'severities', 'onlyOngoing', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Which openFDA feeds are unified in the FDA Class I recalls task?',
                'answer': 'The ongoing FDA Class I recalls task unifies openFDA Food, Drug, and Medical Device Enforcement endpoints (88,000+ records) filtered strictly to ongoing Class I hazards.',
            },
            {
                'question': 'Does the FDA Class I recalls task require an openFDA API key?',
                'answer': 'The ongoing FDA Class I recalls task queries official openFDA endpoints directly over pure HTTP at 256 MB RAM with zero API keys or proxy fees.',
            },
            {
                'question': 'How much does a daily FDA Class I Slack alert workflow cost?',
                'answer': 'The ongoing FDA Class I recalls task charges $0.005 per start plus $2.80 to $4.00 per 1,000 new recalls, skipping unchanged actions for $0 in delta mode.',
            },
        ],
    },
    {
        'actor': 'global-regulatory-recalls-watch',
        'name': 'cpsc-usda-cfia-product-recalls',
        'title': 'Track CPSC, USDA FSIS and CFIA Canada product recalls',
        'seoTitle': 'CPSC, USDA FSIS & CFIA Canada Product Recalls API',
        'description': (
            'Combine US CPSC consumer product recalls (fire, choking, burn hazards), USDA FSIS '
            'meat and poultry alerts, and live CFIA Canada food recall RSS notices into one '
            'severity-ranked JSON, CSV, or MCP compliance feed.'
        ),
        'seoDescription': (
            'Track US CPSC, USDA FSIS, and CFIA Canada product safety recalls in one unified '
            'severity-ranked JSON, CSV, or webhook feed.'
        ),
        'input': {
            'sources': ['us_cpsc', 'us_usda_fsis', 'ca_cfia_recalls'],
            'maxItemsPerSource': 20,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How are hazards ranked across CPSC, USDA FSIS, and CFIA Canada?',
                'answer': 'The CPSC, USDA FSIS, and CFIA product recalls task normalizes life-threatening hazards (fire, choking, death, Class I pathogens/allergens) to CRITICAL_CLASS_I across all 3 agencies.',
            },
            {
                'question': 'Can supply-chain and legal teams screen a specific brand or ingredient?',
                'answer': 'The CPSC, USDA FSIS, and CFIA product recalls task accepts a query keyword filter and connects to Claude or Cursor via Apify MCP for instant supplier screening.',
            },
            {
                'question': 'How many recall records fit in Apify $5 Free credit?',
                'answer': 'The CPSC, USDA FSIS, and CFIA product recalls task costs $0.005 per start plus $4.00 per 1,000 records on Free, covering roughly 1,240 recall notices within $5 Free credit.',
            },
        ],
    },

    # ── Actor #1: Health Canada NOC & Clinical Trials (2 tasks) ─────────────────
    {
        'actor': 'health-canada-noc-trials',
        'name': 'health-canada-generic-biosimilar-noc',
        'title': 'Track Health Canada generic and biosimilar drug NOCs',
        'seoTitle': 'Health Canada NOC Drug Approvals & DIN Scraper API',
        'description': (
            'Extract live Health Canada Notice of Compliance (NOC) drug approvals, DINs, '
            'manufacturers, medicinal ingredients, generics, and biosimilars—cross-linked '
            'automatically against Health Canada CTDB Clinical Trials protocols.'
        ),
        'seoDescription': (
            'Extract Health Canada NOC drug approvals, DINs, generics, and biosimilars joined '
            'with CTDB clinical trials as JSON, CSV, or MCP.'
        ),
        'input': {
            'mode': 'joined_noc_approvals',
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How does the Health Canada NOC task link approvals to Clinical Trials?',
                'answer': 'The Health Canada NOC drug approvals task indexes 38,000+ NOCs and 96,000+ ingredients against 9,900+ CTDB drug records to attach matchedCrossLinkCount and trial links.',
            },
            {
                'question': 'Can I filter Health Canada NOC approvals by manufacturer or date?',
                'answer': 'The Health Canada NOC drug approvals task supports manufacturerFilter, query, nocDateFrom, and onlyWithJoinedMatch filters for pharma competitive intelligence.',
            },
            {
                'question': 'How much does daily Health Canada NOC monitoring cost?',
                'answer': 'The Health Canada NOC drug approvals task charges $0.005 per run start plus $2.80 to $4.00 per 1,000 new records, costing roughly $0.02 to $0.09 on typical daily delta runs.',
            },
        ],
    },
    {
        'actor': 'health-canada-noc-trials',
        'name': 'health-canada-clinical-trials-ctdb',
        'title': 'Extract Health Canada CTDB clinical trial protocols',
        'seoTitle': 'Health Canada Clinical Trials Database (CTDB) Scraper API',
        'description': (
            'Export live Canadian clinical trial protocols, sponsors, medical conditions, '
            'and PENDING or ONGOING trial statuses directly from Health Canada CTDB REST APIs '
            'with zero API keys—ideal for biotech and regulatory monitoring.'
        ),
        'seoDescription': (
            'Scrape Health Canada Clinical Trials Database (CTDB) protocols, sponsors, and '
            'ONGOING/PENDING statuses as CSV, JSON, or API.'
        ),
        'input': {
            'mode': 'clinical_trials',
            'trialStatusFilter': ['PENDING', 'ONGOING'],
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'trialStatusFilter', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What clinical trial statuses does the Health Canada CTDB task capture?',
                'answer': 'The Health Canada CTDB clinical trials task filters PENDING and ONGOING protocols by default and can include CLOSED trials via trialStatusFilter.',
            },
            {
                'question': 'Does the Health Canada CTDB task alert when trial statuses change?',
                'answer': 'The Health Canada CTDB clinical trials task supports onlyNewSinceLastRun delta tracking to re-emit trials whenever a protocol transitions status (such as PENDING to ONGOING).',
            },
            {
                'question': 'What license applies to Health Canada CTDB exports?',
                'answer': 'The Health Canada CTDB clinical trials task tags every record with explicit Open Government Licence – Canada attribution and outputs strictly public regulatory data.',
            },
        ],
    },

    # ── Actor #3: Canadian Business Grants (2 tasks) ────────────────────────────
    {
        'actor': 'ca-business-grants',
        'name': 'canada-grants-closing-within-14-days',
        'title': 'Find Canadian business grants closing within 14 days',
        'seoTitle': 'Canadian Business Grants Closing Soon — 14-Day Alert API',
        'description': (
            'Isolate open Canadian federal and provincial business grants, wage subsidies, '
            'loans, and tax credits whose parsed application deadline closes within 14 days '
            'across Ontario Funding Opportunities, AgCanada, and ISED.'
        ),
        'seoDescription': (
            'Track open Canadian business grants, wage subsidies, and tax credits closing '
            'within 14 days across ISED, Ontario, and AgCanada as CSV/JSON.'
        ),
        'input': {
            'sources': ['ontario', 'agcanada', 'ised_catalog'],
            'onlyOpen': True,
            'onlyClosingWithin14Days': True,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'onlyOpen', 'onlyClosingWithin14Days', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How does the 14-day Canadian grants task verify deadlines?',
                'answer': 'The Canadian business grants closing soon task parses explicit application deadlines, reclassifies past-due listings as EXPIRED, and emits only open programs closing within 14 days.',
            },
            {
                'question': 'Which Canadian funding sources are scanned in this task?',
                'answer': 'The Canadian business grants closing soon task scans live Ontario Funding Opportunities, Agriculture and Agri-Food Canada, and the 1,600+ program ISED Business Benefits Finder.',
            },
            {
                'question': 'Can grant consultants automate weekly closing-soon alerts?',
                'answer': 'The Canadian business grants closing soon task runs on Apify Schedules or n8n for $0.005 per start plus $2.80 to $4.00 per 1,000 grants, skipping unchanged programs at $0.',
            },
        ],
    },
    {
        'actor': 'ca-business-grants',
        'name': 'ontario-ised-business-grants',
        'title': 'Extract Ontario and ISED Canadian business grants',
        'seoTitle': 'Ontario & ISED Canadian Business Grants Scraper (1,600+)',
        'description': (
            'Export open Canadian non-repayable business grants, wage subsidies, loans, and '
            'tax credits from Ontario Funding Opportunities, Agriculture Canada, and the '
            '1,600+ program Open Canada ISED Business Benefits Finder catalog.'
        ),
        'seoDescription': (
            'Scrape 1,600+ open Ontario, federal, and ISED Canadian business grants, wage '
            'subsidies, and tax credits as CSV, JSON, or API.'
        ),
        'input': {
            'sources': ['ontario', 'agcanada', 'ised_catalog'],
            'onlyOpen': True,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'onlyOpen', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Can I filter Ontario and ISED grants strictly to non-repayable funding?',
                'answer': 'The Ontario and ISED Canadian business grants task lets you set fundingTypes to Grant / Non-Repayable, Wage Subsidy, Tax Credit, or Loan / Financing plus province filters.',
            },
            {
                'question': 'How much does it cost to export all ~1,700 Canadian funding programs?',
                'answer': 'The Ontario and ISED Canadian business grants task exports the full ~1,700-program snapshot for roughly $4.77 to $6.81 depending on Apify plan tier, with zero usage surcharges.',
            },
            {
                'question': 'Are funding caps and official application URLs included?',
                'answer': 'The Ontario and ISED Canadian business grants task extracts fundingType, fundingCapSummary, parsed deadlineDate, jurisdiction, organization, and official government URLs.',
            },
        ],
    },
    # ── Additional 15 High-Intent SEO Tasks (25 -> 40 total, <=10 per Actor) ───
    {
        'actor': 'na-building-permits-radar',
        'name': 'cincinnati-commercial-building-permits',
        'title': 'Scrape Cincinnati commercial building permits',
        'seoTitle': 'Cincinnati Commercial Building Permits Scraper (CSV & API)',
        'description': (
            'Extract newly issued Cincinnati, OH commercial, multifamily, and industrial '
            'building permits with declared construction valuations, general contractor names, '
            'parcel addresses, and official city portal links as JSON, CSV, or Clay.'
        ),
        'seoDescription': (
            'Scrape Cincinnati commercial, multifamily & industrial building permits with '
            'valuations, general contractor names & daily delta alerts as CSV or API.'
        ),
        'input': {
            'sources': ['us_cincinnati'],
            'propertyClasses': ['Commercial', 'Multifamily', 'Industrial'],
            'minValuation': 50000,
            'maxItemsPerSource': 200,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'propertyClasses', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What fields do Cincinnati commercial building permits include?',
                'answer': 'Each row includes permit number, issue date, declared USD valuation, valuationTier, propertyClass, general contractor name, address, and official Cincinnati portal URL.',
            },
            {
                'question': 'How much does it cost to pull Cincinnati building permits?',
                'answer': 'Pricing is Pay-Per-Event at $0.005 per run start plus $4.00 per 1,000 permits on Free down to $2.80 per 1,000 on Gold+, with zero proxy or API key fees.',
            },
            {
                'question': 'Can I run daily Cincinnati permit alerts without duplicates?',
                'answer': 'Enable onlyNewSinceLastRun with a named stateKey so scheduled runs skip unchanged permits at $0 per item and charge only for newly issued filings.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'montgomery-county-md-building-permits',
        'title': 'Scrape Montgomery County MD building permits',
        'seoTitle': 'Montgomery County MD Building Permits Scraper (DC Metro)',
        'description': (
            'Pull newly issued Bethesda, Rockville, and Silver Spring (Montgomery County, MD) '
            'building permits directly from official county open data with declared valuations, '
            'work types, property classes, addresses, and direct portal URLs.'
        ),
        'seoDescription': (
            'Extract Bethesda, Rockville & Silver Spring MD building permits with project '
            'valuations, property classes & daily delta alerts as CSV, JSON or API.'
        ),
        'input': {
            'sources': ['us_montgomery_md'],
            'minValuation': 50000,
            'maxItemsPerSource': 200,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Which cities are covered by Montgomery County MD permits?',
                'answer': 'Montgomery County Permitting Services covers Bethesda, Rockville, Silver Spring, Gaithersburg, Germantown, and surrounding DC Metro Maryland communities.',
            },
            {
                'question': 'How do I filter for larger commercial DC Metro projects?',
                'answer': 'Raise minValuation (for example 250000 or 1000000) and optionally set propertyClasses to Commercial, Multifamily, or Industrial.',
            },
            {
                'question': 'Do I need a county API key to run this task?',
                'answer': 'No API key or proxy is required. Data streams directly from official Montgomery County open data in JSON, CSV, Excel, Clay, or MCP formats.',
            },
        ],
    },
    {
        'actor': 'na-building-permits-radar',
        'name': 'los-angeles-adu-multifamily-permits',
        'title': 'Scrape Los Angeles ADU and multifamily permits',
        'seoTitle': 'Los Angeles ADU & Multifamily Building Permits Scraper',
        'description': (
            'Extract Los Angeles (LADBS) Accessory Dwelling Unit (ADU) and multifamily '
            'construction permits with declared USD valuation, valuation tier, coordinates, '
            'street addresses, and direct city records for lenders, builders, and suppliers.'
        ),
        'seoDescription': (
            'Scrape Los Angeles LADBS ADU & multifamily building permits with valuations, '
            'coordinates & daily delta monitoring in CSV, JSON, n8n or MCP.'
        ),
        'input': {
            'sources': ['us_los_angeles'],
            'signalTags': ['Multifamily / ADU'],
            'minValuation': 0,
            'maxItemsPerSource': 500,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'signalTags', 'minValuation', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How are ADU and multifamily permits detected in Los Angeles?',
                'answer': 'Records from LADBS open data are classified into native signalTags including Multifamily / ADU using permit subtype, use description, and work scope fields.',
            },
            {
                'question': 'Can I export LA ADU permits straight into Clay or Google Sheets?',
                'answer': 'Yes. Export CSV/JSON directly or call the Apify sync API endpoint from Clay HTTP API, n8n, or Make.com with zero setup.',
            },
            {
                'question': 'What is the cost per 1,000 Los Angeles ADU permits?',
                'answer': 'Pay-Per-Event pricing is $0.005 per run start plus $4.00 per 1,000 permits on Free down to $2.80 per 1,000 on Gold+, with zero hidden compute fees.',
            },
        ],
    },
    {
        'actor': 'us-contractors-license-radar',
        'name': 'wa-or-expiring-contractor-bonds',
        'title': 'Track WA and OR expiring contractor surety bonds',
        'seoTitle': 'WA L&I & OR CCB Expiring Contractor Bonds Scraper (60d)',
        'description': (
            'Monitor active Washington L&I and Oregon CCB licensed contractors whose surety '
            'bonds, GL insurance policies, or licences expire within 60 days — built for '
            'insurance brokers, surety agencies, and B2B renewal outreach teams.'
        ),
        'seoDescription': (
            'Track WA L&I & OR CCB contractors with surety bonds or GL policies expiring in '
            '60 days — carrier, USD amount & expiry date as CSV, JSON or API.'
        ),
        'input': {
            'mode': 'expiring_soon',
            'sources': ['us_wa_lni', 'us_or_ccb'],
            'expiringWithinDays': 60,
            'maxItemsPerSource': 100,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'expiringWithinDays', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'What bond and insurance details are returned for WA and OR?',
                'answer': 'WA L&I returns surety bond carrier, USD bond amount, and expiry. OR CCB includes both surety bond and General Liability insurer, USD coverage, and expiration date.',
            },
            {
                'question': 'Can I adjust the 60-day renewal window?',
                'answer': 'Yes. Change expiringWithinDays to 30, 45, 90, or any custom day window to target earlier or urgent insurance renewal leads.',
            },
            {
                'question': 'How much does this expiring-bond lead feed cost?',
                'answer': 'Pricing is $0.005 per run start plus $5.00 per 1,000 contractor records on Free down to $3.50 per 1,000 on Gold+, with $0 for unchanged delta rows.',
            },
        ],
    },
    {
        'actor': 'us-federal-contract-awards-radar',
        'name': 'usaspending-dod-defense-recompetes',
        'title': 'Track USAspending defense contract recompetes',
        'seoTitle': 'USAspending DoD & Defense Expiring Recompetes Scraper',
        'description': (
            'Extract US Department of Defense and defense-related federal contracts and IDVs '
            'valued at $250k+ expiring within 180 days from USAspending.gov API v2 — complete '
            'with incumbent UEI, NAICS, awarding agency, and recompete countdowns.'
        ),
        'seoDescription': (
            'Scrape USAspending DoD & defense federal contracts ($250k+) expiring within '
            '180 days — incumbent UEI, NAICS & daysUntilExpiration as CSV or API.'
        ),
        'input': {
            'mode': 'expiring_recompetes',
            'sources': ['us_federal_contracts', 'us_federal_idvs'],
            'query': 'defense',
            'minAwardAmountUsd': 250000,
            'recompeteWithinDays': 180,
            'maxItemsPerSource': 100,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'query', 'minAwardAmountUsd', 'recompeteWithinDays', 'maxItems'],
        'faq': [
            {
                'question': 'Do I need a USAspending or SAM.gov API key?',
                'answer': 'No. This task connects directly to the official USAspending.gov API v2 with zero API keys, zero login, and zero proxy configuration.',
            },
            {
                'question': 'Can I narrow defense recompetes to specific NAICS codes?',
                'answer': 'Yes. Pass naicsCodes such as ["541330", "541512"] or raise minAwardAmountUsd to focus capture teams on target contract sizes.',
            },
            {
                'question': 'What recompete timing fields are included?',
                'answer': 'Every award includes endDate, daysUntilExpiration, recompeteWindow bucket, incumbent recipientName, UEI, awardingAgency, and direct USAspending links.',
            },
        ],
    },
    {
        'actor': 'us-federal-contract-awards-radar',
        'name': 'usaspending-8a-small-business-contracts',
        'title': 'Scrape 8(a) and small business federal awards',
        'seoTitle': 'USAspending 8(a), SDVOSB & WOSB Federal Awards Scraper',
        'description': (
            'Pull newly awarded US federal contracts ($100k+) carrying SBA, 8(a), SDVOSB, or '
            'WOSB set-aside designations over the past 60 days directly from USAspending.gov '
            'with recipient details, NAICS codes, agencies, and official award URLs.'
        ),
        'seoDescription': (
            'Extract newly awarded USAspending 8(a), SBA, SDVOSB & WOSB small business '
            'federal contracts ($100k+) with NAICS, UEI & agency data as CSV or API.'
        ),
        'input': {
            'mode': 'newly_awarded',
            'sources': ['us_federal_contracts'],
            'setAsideTypes': ['8A', '8AN', 'SBA', 'SDVOSBC', 'WOSB'],
            'minAwardAmountUsd': 100000,
            'lookbackDays': 60,
            'maxItemsPerSource': 100,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'setAsideTypes', 'minAwardAmountUsd', 'lookbackDays', 'maxItems'],
        'faq': [
            {
                'question': 'Which small business set-asides are included by default?',
                'answer': 'This task filters for 8A, 8AN, SBA, SDVOSBC, and WOSB set-aside awards, and you can also add EDWOSB, HZC (HUBZone), or VSA.',
            },
            {
                'question': 'How is this useful for teaming and subcontracting outreach?',
                'answer': 'Capture teams can identify newly funded small-business primes ($100k+) immediately after award date for teaming, staffing, and supplier partnerships.',
            },
            {
                'question': 'What does it cost per 1,000 federal contract awards?',
                'answer': 'All-inclusive Pay-Per-Event pricing is $0.005 per run start plus $4.00 per 1,000 awards on Free down to $2.80 per 1,000 on Gold+.',
            },
        ],
    },
    {
        'actor': 'ca-municipal-bids-tenders',
        'name': 'canada-school-board-bidsandtenders-rfps',
        'title': 'Scrape Canadian school board bids&tenders RFPs',
        'seoTitle': 'Canadian School Board bids&tenders RFP Scraper (CSV)',
        'description': (
            'Aggregate live open RFPs, RFQs, and construction/service tenders exclusively from '
            'Canadian school board *.bidsandtenders.ca portals with closing dates, addendum '
            'counts, Buy Ontario tagging, and direct bid links.'
        ),
        'seoDescription': (
            'Extract open RFPs & addendums from Canadian school board *.bidsandtenders.ca '
            'portals with closing dates & daily delta alerts as CSV, JSON or API.'
        ),
        'input': {
            'agencyTypes': ['School Board'],
            'status': 'Open',
            'maxItemsPerPortal': 25,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['agencyTypes', 'status', 'maxItemsPerPortal', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Does this track newly posted school board addendums?',
                'answer': 'Yes. With onlyNewSinceLastRun enabled, delta fingerprinting detects status changes, closing date extensions, and incremented addendumsCount values.',
            },
            {
                'question': 'Can I pull closed or awarded school board tenders instead?',
                'answer': 'Change status from Open to Closed, Awarded, or All to audit historical winners, closing schedules, and past procurement volume.',
            },
            {
                'question': 'How much does it cost to scan school board bids?',
                'answer': 'Pricing is $0.005 per run start plus $4.00 per 1,000 bids on Free down to $2.80 per 1,000 on Gold+, with zero proxy fees.',
            },
        ],
    },
    {
        'actor': 'ca-municipal-bids-tenders',
        'name': 'western-atlantic-canada-municipal-tenders',
        'title': 'Scrape BC, AB, SK, NS and NB municipal tenders',
        'seoTitle': 'BC, AB, SK, NS & NB bids&tenders Municipal RFP Scraper',
        'description': (
            'Extract open municipal and regional RFPs, RFQs, and public tenders across British '
            'Columbia, Alberta, Saskatchewan, Nova Scotia, and New Brunswick *.bidsandtenders.ca '
            'portals with closing dates, addendum counts, and direct links.'
        ),
        'seoDescription': (
            'Scrape open municipal RFPs & tenders across BC, AB, SK, NS & NB '
            '*.bidsandtenders.ca portals with addendum tracking & CSV/JSON/MCP export.'
        ),
        'input': {
            'provinces': ['BC', 'AB', 'SK', 'NS', 'NB'],
            'status': 'Open',
            'maxItemsPerPortal': 25,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['provinces', 'status', 'maxItemsPerPortal', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Can I add a custom municipal *.bidsandtenders.ca subdomain?',
                'answer': 'Yes. Pass any additional municipality subdomains inside the subdomains array to expand beyond the 55 pre-verified Canadian portals.',
            },
            {
                'question': 'Are closing dates and addendum counts normalized?',
                'answer': 'Every tender includes organization, province, agencyType, bidNumber, bidType, closingAt, addendumsCount, and direct portal URL.',
            },
            {
                'question': 'Can I get Slack alerts via n8n when new bids appear?',
                'answer': 'Yes. Enable onlyNewSinceLastRun with a named stateKey and connect the Apify sync endpoint to n8n, Make.com, or Apify Schedules.',
            },
        ],
    },
    {
        'actor': 'ca-contractors-radar',
        'name': 'calgary-edmonton-licensed-contractors',
        'title': 'Scrape Calgary and Edmonton licensed contractors',
        'seoTitle': 'Calgary & Edmonton Licensed Contractors Scraper (CSV)',
        'description': (
            'Pull licensed general, trade, plumbing, HVAC, and renovation contractors directly '
            'from City of Calgary and City of Edmonton official open-data registries with '
            'normalized status, trade categories, issue dates, and PIPEDA-safe scrubbing.'
        ),
        'seoDescription': (
            'Extract Calgary & Edmonton licensed trade contractors from official Alberta '
            'open data with normalized statuses & trades as CSV, JSON or API.'
        ),
        'input': {
            'mode': 'all_signals',
            'sources': ['ab_calgary', 'ab_edmonton'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItemsPerSource', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Can I filter only newly licensed Alberta contractors?',
                'answer': 'Set mode to newly_licensed and newlyLicensedDays to 30 or 90 to isolate newly registered Calgary and Edmonton trade firms.',
            },
            {
                'question': 'Is the dataset scrubbed for PIPEDA compliance?',
                'answer': 'Yes. Personal consumer email domains (gmail, yahoo, hotmail, icloud, outlook) are scrubbed automatically and Open Government Licence attribution is attached.',
            },
            {
                'question': 'What is the cost per 1,000 Alberta contractor records?',
                'answer': 'Pay-Per-Event pricing is $0.005 per run start plus $5.00 per 1,000 contractors on Free down to $3.50 per 1,000 on Gold+.',
            },
        ],
    },
    {
        'actor': 'ca-contractors-radar',
        'name': 'quebec-rbq-restricted-cancelled-licences',
        'title': 'Track Quebec RBQ restricted and cancelled licences',
        'seoTitle': 'Quebec RBQ Restricted & Cancelled Licences Alert Scraper',
        'description': (
            'Monitor flagged Quebec RBQ construction licences — including restricted, suspended, '
            'and cancelled records cross-linked live by 10-digit NEQ to AMP RENA debarments — '
            'with CAD surety bond provider and bond amount details.'
        ),
        'seoDescription': (
            'Alert on restricted, suspended & cancelled Quebec RBQ contractor licences with '
            'NEQ RENA debarment cross-links & surety bond amounts as CSV/API.'
        ),
        'input': {
            'mode': 'flagged_enforcement',
            'sources': ['qc_rbq'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['mode', 'sources', 'maxItemsPerSource', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Are RBQ licences cross-linked against Quebec AMP RENA debarments?',
                'answer': 'Yes. Every RBQ licence is joined live via 10-digit NEQ against the official AMP RENA public debarment feed, flagging isDebarredOnRena.',
            },
            {
                'question': 'Does this feed include surety bond details?',
                'answer': 'Yes. Grouped RBQ rows preserve suretyBondAmountCad and surety bond issuer details directly from Données Québec open data (CC BY 4.0).',
            },
            {
                'question': 'How can compliance teams schedule daily alerts?',
                'answer': 'Set onlyNewSinceLastRun to true and run on Apify Schedules or n8n so unchanged records incur $0 per-item fees.',
            },
        ],
    },
    {
        'actor': 'global-regulatory-recalls-watch',
        'name': 'cpsc-consumer-product-safety-recalls',
        'title': 'Scrape US CPSC consumer product safety recalls',
        'seoTitle': 'US CPSC Consumer Product Recalls Scraper & JSON API',
        'description': (
            'Extract live US Consumer Product Safety Commission (CPSC) recalls covering fire, '
            'burn, choking, CO, electrocution, and injury hazards with normalized severity '
            'rankings, product titles, manufacturers, dates, and official SaferProducts links.'
        ),
        'seoDescription': (
            'Scrape US CPSC consumer product safety recalls with normalized hazard severity, '
            'manufacturers, dates & daily delta alerts as JSON, CSV or MCP.'
        ),
        'input': {
            'sources': ['us_cpsc'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'maxItemsPerSource', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'How are CPSC recall severities classified?',
                'answer': 'High-hazard CPSC notices (fire, death, choking, burn, CO, electrocution) map to CRITICAL_CLASS_I so alerting workflows can prioritize urgent consumer safety risks.',
            },
            {
                'question': 'Can I search for a specific brand, retailer, or product?',
                'answer': 'Yes. Set the query parameter to any brand, hazard, or product keyword to filter live CPSC notices without downloading the entire feed.',
            },
            {
                'question': 'How much does it cost to monitor CPSC recalls?',
                'answer': 'All-inclusive Pay-Per-Event pricing is $0.005 per run start plus $4.00 per 1,000 recalls on Free down to $2.80 per 1,000 on Gold+.',
            },
        ],
    },
    {
        'actor': 'global-regulatory-recalls-watch',
        'name': 'usda-fsis-meat-poultry-recalls',
        'title': 'Scrape USDA FSIS meat and poultry recalls',
        'seoTitle': 'USDA FSIS Meat, Poultry & Egg Recalls Scraper & API',
        'description': (
            'Pull live USDA Food Safety and Inspection Service (FSIS) meat, poultry, and egg '
            'product recalls and public health alerts with severity normalization, recalling '
            'establishments, report dates, and direct official USDA recall URLs.'
        ),
        'seoDescription': (
            'Extract live USDA FSIS meat, poultry & egg recalls and public health alerts '
            'with Class I-III severity & delta webhooks as JSON, CSV or MCP.'
        ),
        'input': {
            'sources': ['us_usda_fsis'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'maxItemsPerSource', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Are both recalls and public health alerts included?',
                'answer': 'Yes. USDA FSIS Class I, II, and III recalls map to CRITICAL_CLASS_I, HIGH_CLASS_II, and MODERATE_CLASS_III; advisories map to SAFETY_ALERT.',
            },
            {
                'question': 'Can I restrict alerts to Class I critical recalls only?',
                'answer': 'Pass severities: ["CRITICAL_CLASS_I"] to emit only high-risk pathogen or undeclared allergen meat/poultry recalls.',
            },
            {
                'question': 'Does this work with n8n or Slack webhooks?',
                'answer': 'Yes. Enable onlyNewSinceLastRun with a named stateKey and poll daily via Apify Schedules or n8n HTTP Request with zero duplicate charges.',
            },
        ],
    },
    {
        'actor': 'global-regulatory-recalls-watch',
        'name': 'cfia-canada-food-recalls-alerts',
        'title': 'Scrape CFIA Canada food recalls and safety alerts',
        'seoTitle': 'CFIA Canada Food Recalls RSS Scraper & JSON API',
        'description': (
            'Extract live Canadian Food Inspection Agency (CFIA) food recalls and allergen '
            'safety alerts normalized into clean JSON/CSV with severity rankings, recalling '
            'companies, publication dates, and direct official Government of Canada links.'
        ),
        'seoDescription': (
            'Scrape live CFIA Canada food recalls & allergen alerts as clean JSON, CSV, '
            'webhook or MCP with normalized severity & zero-duplicate delta alerts.'
        ),
        'input': {
            'sources': ['ca_cfia_recalls'],
            'maxItemsPerSource': 50,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'maxItemsPerSource', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Where do CFIA Canada recall alerts come from?',
                'answer': 'Records are pulled live from the official Canadian Food Inspection Agency (CFIA) RSS feed under Open Government Licence – Canada attribution.',
            },
            {
                'question': 'Can I combine CFIA with US openFDA and USDA recalls?',
                'answer': 'Yes. Add us_fda_food and us_usda_fsis to the sources array for unified North American food-safety monitoring in one schema.',
            },
            {
                'question': 'Is any API key needed for CFIA recalls?',
                'answer': 'No API key or proxy is required. Pay-Per-Event pricing is $0.005 per start plus $4.00 per 1,000 items on Free down to $2.80 per 1,000 on Gold+.',
            },
        ],
    },
    {
        'actor': 'ca-business-grants',
        'name': 'agriculture-canada-open-farm-grants',
        'title': 'Scrape open Agriculture Canada grants and programs',
        'seoTitle': 'Agriculture Canada Open Grants & Farm Programs Scraper',
        'description': (
            'Extract currently open Agriculture and Agri-Food Canada funding programs, grants, '
            'and agribusiness cost-share subsidies with parsed deadlines, funding types, '
            'cap summaries, sponsoring agencies, and official Canada.ca application links.'
        ),
        'seoDescription': (
            'Extract open Agriculture Canada farm grants, subsidies & cost-share programs '
            'with deadlines, funding caps & official links as CSV, JSON or API.'
        ),
        'input': {
            'sources': ['agcanada'],
            'onlyOpen': True,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'onlyOpen', 'maxItems', 'onlyNewSinceLastRun'],
        'faq': [
            {
                'question': 'Are closed Agriculture Canada programs filtered out?',
                'answer': 'Yes. Setting onlyOpen to true returns only OPEN, UPCOMING, or ACTIVE Agriculture and Agri-Food Canada funding streams.',
            },
            {
                'question': 'Can I watch only grants closing within 14 days?',
                'answer': 'Set onlyClosingWithin14Days to true to alert agribusiness advisors and farms on urgent upcoming application cutoffs.',
            },
            {
                'question': 'What formats can I export?',
                'answer': 'Export directly as CSV, JSON, Excel, or Parquet, connect to Google Sheets via n8n, or query interactively via mcp.apify.com.',
            },
        ],
    },
    {
        'actor': 'ca-business-grants',
        'name': 'bc-alberta-non-repayable-business-grants',
        'title': 'Scrape BC and Alberta non-repayable business grants',
        'seoTitle': 'BC & Alberta Business Grants & Wage Subsidies Scraper',
        'description': (
            'Pull open British Columbia and Alberta non-repayable grants and wage subsidies '
            'from the 1,600+ program Open Canada ISED Business Benefits Finder catalog with '
            'funding caps, sponsoring organizations, deadlines, and official URLs.'
        ),
        'seoDescription': (
            'Scrape open BC & Alberta non-repayable business grants & wage subsidies from '
            'Canada ISED Business Benefits Finder as CSV, JSON, n8n or MCP.'
        ),
        'input': {
            'sources': ['ised_catalog'],
            'jurisdictions': ['BC', 'AB'],
            'fundingTypes': ['Grant / Non-Repayable', 'Wage Subsidy'],
            'onlyOpen': True,
            'maxItems': 50,
            'onlyNewSinceLastRun': False,
        },
        'inputSchemaFields': ['sources', 'jurisdictions', 'fundingTypes', 'onlyOpen', 'maxItems'],
        'faq': [
            {
                'question': 'Can I include loans or tax credits alongside grants?',
                'answer': 'Yes. Add Loan / Financing or Tax Credit to fundingTypes, or expand jurisdictions to Federal and additional Canadian provinces.',
            },
            {
                'question': 'Can I filter by industry keyword such as AI or clean tech?',
                'answer': 'Use the query field (for example "manufacturing", "clean tech", or "export") to target matching BC and Alberta funding programs.',
            },
            {
                'question': 'How much does it cost per 1,000 grants extracted?',
                'answer': 'Pricing is $0.005 per run start plus $4.00 per 1,000 programs on Free down to $2.80 per 1,000 on Gold+, with zero usage surcharges.',
            },
        ],
    },
]


def _load_apify_token() -> str:
    token = os.getenv('APIFY_TOKEN', '').strip()
    if token:
        return token
    env_path = ROOT / '.env'
    if env_path.is_file():
        for raw_line in env_path.read_text(encoding='utf-8').splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            if k.strip() == 'APIFY_TOKEN':
                return v.strip().strip('"').strip("'")
    return ''


def _api_request(method: str, path: str, token: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = f'{API_BASE}{path}'
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/json',
    }
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'{method} {path} failed with HTTP {exc.code}: {err_body}') from exc


def validate_specs(specs: list[dict[str, Any]]) -> None:
    seen_names: set[str] = set()
    per_actor: dict[str, int] = {}
    schemas: dict[str, dict[str, Any]] = {}
    ds_views: dict[str, set[str]] = {}

    for spec in specs:
        actor = spec['actor']
        name = spec['name']
        assert name not in seen_names, f'Duplicate task name: {name}'
        seen_names.add(name)
        per_actor[actor] = per_actor.get(actor, 0) + 1
        assert per_actor[actor] <= 10, f'Actor {actor} exceeds Apify limit of 10 published tasks'

        if actor not in schemas:
            ad = ROOT / 'actors' / actor / '.actor'
            schemas[actor] = json.loads((ad / 'input_schema.json').read_text(encoding='utf-8')).get('properties', {})
            ds = json.loads((ad / 'dataset_schema.json').read_text(encoding='utf-8'))
            ds_views[actor] = set((ds.get('views') or {}).keys())

        assert 'overview' in ds_views[actor], f'{actor}: dataset_schema missing overview view'
        assert 3 <= len(spec['title']) <= 63, f'{name}: title len {len(spec["title"])} not in 3..63'
        assert 1 <= len(spec['description']) <= 400, f'{name}: description len {len(spec["description"])} > 400'
        assert 1 <= len(spec['seoTitle']) <= 60, f'{name}: seoTitle len {len(spec["seoTitle"])} > 60'
        assert 1 <= len(spec['seoDescription']) <= 160, f'{name}: seoDescription len {len(spec["seoDescription"])} > 160'
        assert spec['inputSchemaFields'], f'{name}: inputSchemaFields cannot be empty'

        for k, val in spec['input'].items():
            assert k in schemas[actor], f'{name}: input key {k!r} missing from {actor} input_schema.json'
            prop = schemas[actor][k]
            if 'enum' in prop:
                assert val in prop['enum'], f'{name}: {k}={val!r} not in enum {prop["enum"]}'
            if isinstance(prop.get('items'), dict) and 'enum' in prop['items']:
                allowed = set(prop['items']['enum'])
                for elem in val:
                    assert elem in allowed, f'{name}: {k} element {elem!r} not in {allowed}'

        for fkey in spec['inputSchemaFields']:
            assert fkey in spec['input'], f'{name}: inputSchemaField {fkey!r} not present in task input'

        faq = spec.get('faq') or []
        assert 1 <= len(faq) <= 10, f'{name}: faq count {len(faq)} must be 1..10'
        for item in faq:
            q, a = item['question'].strip(), item['answer'].strip()
            assert 1 <= len(q) <= 120, f'{name}: FAQ question len {len(q)} > 120: {q}'
            assert 1 <= len(a) <= 250, f'{name}: FAQ answer len {len(a)} > 250: {a}'

    print(f'VALIDATION PASSED: All {len(specs)} Public Actor Task specs match Apify limits & Actor input/dataset schemas!')


def publish_tasks(*, dry_run: bool, only_actor: str | None) -> None:
    selected = [s for s in TASK_SPECS if not only_actor or s['actor'] == only_actor]
    if not selected:
        raise ValueError(f'No tasks configured for actor: {only_actor}')

    validate_specs(selected)
    if dry_run:
        for s in selected:
            print(
                f"  VALID {s['actor']:34s} -> /examples/{s['name']:40s} "
                f"(title={len(s['title']):2d}c, seo={len(s['seoTitle']):2d}c, faq={len(s['faq'])})"
            )
        return

    token = _load_apify_token()
    if not token:
        print('ERROR: Set $env:APIFY_TOKEN (or add APIFY_TOKEN=... to .env) first.', file=sys.stderr)
        sys.exit(1)

    me = _api_request('GET', '/users/me', token)['data']
    username = me['username']
    print(f'Authenticated on Apify as: {username}')

    actors_resp = _api_request('GET', '/acts?my=true&limit=100', token)['data']['items']
    actor_ids = {a['name']: a['id'] for a in actors_resp}

    existing_tasks = _api_request('GET', '/actor-tasks?limit=1000', token)['data']['items']
    existing_by_name = {t['name']: t['id'] for t in existing_tasks}

    published_urls: list[str] = []
    for spec in selected:
        actor_slug = spec['actor']
        actor_id = actor_ids.get(actor_slug)
        if not actor_id:
            raise RuntimeError(f'Actor {actor_slug} not found in Apify account {username}')

        t_name = spec['name']
        if t_name in existing_by_name:
            task_id = existing_by_name[t_name]
            action = 'Updated'
        else:
            created = _api_request(
                'POST',
                '/actor-tasks',
                token,
                {
                    'actId': actor_id,
                    'name': t_name,
                    'title': spec['title'],
                    'description': spec['description'],
                    'input': spec['input'],
                },
            )['data']
            task_id = created['id']
            action = 'Created'

        updated = _api_request(
            'PUT',
            f'/actor-tasks/{task_id}',
            token,
            {
                'name': t_name,
                'title': spec['title'],
                'description': spec['description'],
                'input': spec['input'],
                'isPublic': True,
                'publicConfig': {
                    'seoTitle': spec['seoTitle'],
                    'seoDescription': spec['seoDescription'],
                    'inputSchemaFields': spec['inputSchemaFields'],
                    'datasetView': 'overview',
                    'faq': spec['faq'],
                },
            },
        )['data']
        is_pub = updated.get('isPublic')
        url = f'https://apify.com/{username}/{actor_slug}/examples/{t_name}'
        published_urls.append(url)
        print(f'  {action:7s} & Published={is_pub}: {url}')

    print(f'\nDONE: {len(published_urls)} Public Actor Task landing pages are live on apify.com!')


def main() -> None:
    parser = argparse.ArgumentParser(description='Create & publish SEO-targeted Public Actor Tasks on Apify Store.')
    parser.add_argument('--dry-run', action='store_true', help='Validate all task specs locally without calling Apify API.')
    parser.add_argument('--actor', type=str, default=None, help='Publish tasks only for a single Actor slug.')
    args = parser.parse_args()
    publish_tasks(dry_run=args.dry_run, only_actor=args.actor)


if __name__ == '__main__':
    main()
