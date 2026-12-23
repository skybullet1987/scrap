"""Generate the zero-dependency static programmatic SEO catalog for GitHub Pages.

Outputs `_site/` containing:
  - `/`                          Catalog homepage with live client-side search & combined MCP snippet
  - `/actors/<slug>/`            8 dedicated Actor pages with live CSV tables, pricing, snippets & JSON-LD
  - `/datasets/<page-slug>/`     26 targeted long-tail city/state/registry landing pages with filtered inputs
  - `/samples/*.csv`             Direct DataDownload CSVs backing Schema.org Dataset distributions
  - `/icons/*.png`               512x512 portfolio icons
  - `/n8n/*.json`                5 ready-to-import n8n workflow blueprints
  - `/sitemap.xml`               Complete canonical XML sitemap
  - `/robots.txt`                Search & AI crawler directives
  - `/llms.txt`, `/llms-full.txt` llmstxt.org summaries for AI search and agent discovery
"""
from __future__ import annotations

import ast
import csv
import html
import json
import shutil
from datetime import UTC, datetime
from email.utils import format_datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / '_site'
SITE_BASE = 'https://skybullet1987.github.io/scrap'
GITHUB_BASE = 'https://github.com/skybullet1987/scrap'
APIFY_USER = 'skybullet'
INDEXNOW_KEY = '7c5e9f4a2b814d63a9e0f1c2d4b5a687'

ACTOR_META: dict[str, dict[str, Any]] = {
    'health-canada-noc-trials': {
        'num': 1,
        'region': 'Canada',
        'badge': 'Pharma & Biotech',
        'sample': 'health-canada-noc-trials-sample.csv',
        'n8n': 'health-canada-noc-approval-alerts.json',
        'license_url': 'https://open.canada.ca/en/open-government-licence-canada',
        'license_name': 'Open Government Licence – Canada',
        'preview_cols': ['title', 'status', 'organization', 'approvalCategory', 'dins', 'matchedCrossLinkCount', 'nocDate', 'sourceUrl'],
        'keywords': ['Health Canada NOC API', 'DIN lookup CSV', 'CTDB clinical trials scraper', 'Canadian generic biosimilar approvals'],
        'faqs': [
            ('Does this Health Canada NOC scraper require an API key?', 'No. It connects directly to Health Canada’s official Notice of Compliance (NOC) and Clinical Trials Database (CTDB) open REST endpoints with zero API keys or proxies.'),
            ('How are NOC drug approvals linked to Clinical Trials?', 'Normalized brand names and medicinal ingredient tokens are indexed across 38,000+ NOC approvals, 96,000+ ingredients, and 9,900+ CTDB drug records to expose matchedCrossLinkCount.'),
            ('How do daily delta alerts work?', 'Set onlyNewSinceLastRun to true with a named stateKey. Previously delivered approvals and unchanged protocols are skipped with zero result-item charges.'),
        ],
        'related': ['global-regulatory-recalls-watch', 'ca-business-grants', 'us-federal-contract-awards-radar'],
    },
    'ca-municipal-bids-tenders': {
        'num': 2,
        'region': 'Canada',
        'badge': 'Public Procurement',
        'sample': 'ca-municipal-bids-sample.csv',
        'n8n': 'ca-municipal-rfp-addendum-alerts.json',
        'license_url': 'https://apify.com/skybullet/ca-municipal-bids-tenders',
        'license_name': 'Public Municipal Procurement Notices (Canada)',
        'preview_cols': ['bidNumber', 'bidType', 'title', 'organization', 'province', 'closingDisplay', 'addendumsCount', 'sourceUrl'],
        'keywords': ['bidsandtenders scraper', 'Canadian municipal RFP API', 'Ontario tenders CSV', 'school board bids aggregator'],
        'faqs': [
            ('How many bidsandtenders.ca portals are built in?', '55 verified Canadian municipal, regional, county, and school-board portals across Ontario, NS, NB, SK, AB, and BC—plus support for any custom *.bidsandtenders.ca subdomain.'),
            ('Does it catch newly posted addendums and deadline extensions?', 'Yes. Delta fingerprinting tracks status, addendumsCount, and closingAt so updated tenders are automatically re-emitted on scheduled runs.'),
            ('Can I export closed or awarded municipal contracts?', 'Yes. Set status to Closed, Awarded, or All and increase maxItemsPerPortal for historical multi-page pagination.'),
        ],
        'related': ['us-federal-contract-awards-radar', 'ca-contractors-radar', 'na-building-permits-radar'],
    },
    'ca-business-grants': {
        'num': 3,
        'region': 'Canada',
        'badge': 'Grants & Tax Credits',
        'sample': 'ca-business-grants-sample.csv',
        'n8n': 'ca-business-grants-closing-alerts.json',
        'license_url': 'https://open.canada.ca/en/open-government-licence-canada',
        'license_name': 'Open Government Licence – Canada & Ontario',
        'preview_cols': ['title', 'jurisdiction', 'status', 'fundingType', 'fundingCapSummary', 'deadlineDate', 'organization', 'sourceUrl'],
        'keywords': ['Canadian business grants API', 'ISED Business Benefits Finder CSV', 'Ontario funding opportunities scraper', 'Canada wage subsidies'],
        'faqs': [
            ('Which Canadian grant sources are included?', 'Live Ontario Funding Opportunities (ontario.ca), live Agriculture and Agri-Food Canada programs, and the 1,600+ program Open Canada ISED Business Benefits Finder catalog.'),
            ('Are past-deadline Ontario listings excluded when onlyOpen is true?', 'Yes. Ontario grants whose parsed application deadline has already passed are reclassified as EXPIRED and filtered out whenever onlyOpen is enabled.'),
            ('How can I filter urgent deadlines?', 'Set onlyClosingWithin14Days to true to emit only open programs closing within the next 14 calendar days.'),
        ],
        'related': ['ca-municipal-bids-tenders', 'health-canada-noc-trials', 'ca-contractors-radar'],
    },
    'ca-contractors-radar': {
        'num': 4,
        'region': 'Canada',
        'badge': 'Contractors & Bonds',
        'sample': 'ca-contractors-sample.csv',
        'n8n': 'ca-contractors-rbq-rena-alerts.json',
        'license_url': 'https://creativecommons.org/licenses/by/4.0/',
        'license_name': 'CC BY 4.0 (Données Québec) & Canadian Municipal Open Government Licences',
        'preview_cols': ['companyName', 'province', 'city', 'signalType', 'normalizedStatus', 'tradeCategory', 'suretyBondAmountCad', 'eventDate', 'sourceUrl'],
        'keywords': ['Quebec RBQ licence scraper', 'RENA debarred contractors API', 'Toronto building renovator licences CSV', 'Vancouver contractors open data'],
        'faqs': [
            ('Which Canadian contractor registries are unified?', 'Six daily open-data APIs: Quebec RBQ (937,000+ rows grouped by licence number with surety bonds), Quebec AMP RENA public debarments, Toronto MLS, Calgary, Edmonton, and Vancouver.'),
            ('How does RBQ to RENA cross-linking work?', 'Quebec RBQ licences are joined live by 10-digit NEQ against the official AMP RENA debarment JSON feed, flagging isDebarredOnRena and attaching statutory infraction details.'),
            ('Is the output PIPEDA-friendly?', 'Yes. Consumer webmail domains (gmail, hotmail, yahoo, outlook, icloud) are scrubbed automatically, home-based addresses are masked, and RENA individual-owner columns are excluded.'),
        ],
        'related': ['us-contractors-license-radar', 'na-building-permits-radar', 'ca-municipal-bids-tenders'],
    },
    'na-building-permits-radar': {
        'num': 5,
        'region': 'US + Canada',
        'badge': 'Construction & Real Estate',
        'sample': 'na-building-permits-sample.csv',
        'n8n': 'high-value-building-permits-to-slack-sheets.json',
        'license_url': 'https://apify.com/skybullet/na-building-permits-radar',
        'license_name': 'US & Canadian Municipal Open-Data Licences',
        'preview_cols': ['country', 'city', 'stateOrProvince', 'estimatedValuation', 'currency', 'valuationTier', 'propertyClass', 'contractorName', 'issueDate', 'sourceUrl'],
        'keywords': ['building permits API scraper', 'Austin construction permits CSV', 'Los Angeles solar EV permits', 'Seattle Toronto Calgary Vancouver permits'],
        'faqs': [
            ('Which 9 metros are supported out of the box?', '5 US metros (Los Angeles, Austin, Seattle, Cincinnati, Montgomery County MD / DC Metro) and 4 Canadian metros (Toronto, Calgary, Edmonton, Vancouver), queried directly over official open-data APIs.'),
            ('Can I filter strictly for high-value commercial, solar, or EV projects?', 'Yes. Combine minValuation (default 50,000), propertyClasses (Commercial, Multifamily, Industrial, Residential), and signalTags (Solar / EV, New Construction, Commercial TI, HVAC / Mechanical, Roofing).'),
            ('Are contractor names and phones included?', 'Austin exports contractorName and contractorPhone; Seattle, Cincinnati, Toronto, Calgary, and Vancouver include contractor or builder/applicant names whenever declared on the permit.'),
        ],
        'related': ['us-contractors-license-radar', 'ca-contractors-radar', 'us-federal-contract-awards-radar'],
    },
    'us-contractors-license-radar': {
        'num': 6,
        'region': 'United States',
        'badge': 'Contractors & Surety Bonds',
        'sample': 'us-contractors-sample.csv',
        'n8n': 'us-contractor-bond-cancellation-alerts.json',
        'license_url': 'https://data.wa.gov/',
        'license_name': 'US State Public Open Data (WA L&I, OR CCB, TX TDLR, CT DCP)',
        'preview_cols': ['licensingState', 'companyName', 'signalType', 'normalizedStatus', 'tradeCategory', 'bondAmountUsd', 'insuranceAmountUsd', 'expirationDate', 'sourceUrl'],
        'keywords': ['Washington L&I contractor CSV', 'WA cancelled surety bonds API', 'Oregon CCB bonded insurance list', 'Texas TDLR HVAC electrical contractors', 'Connecticut HIC scraper'],
        'faqs': [
            ('How many US contractors are searchable?', 'Over 350,000 state records across Washington L&I (161,000+), Oregon CCB active bonded/insured licences, Texas TDLR (36,400+ HVAC, electrical, sign, appliance & elevator contractors), and Connecticut DCP (136,000+ HIC).'),
            ('Which states return surety bond and insurance amounts?', 'Washington L&I licences are batch cross-linked live against L&I’s Surety Bond Registry (carrier, USD bond amount, expiry, and cancellation/impairment alerts). Oregon CCB includes both surety bond and General Liability insurance carrier, coverage USD, and expiry dates.'),
            ('Can I track renewals expiring in the next 60 days?', 'Yes. Run mode="expiring_soon" with expiringWithinDays=60 to isolate active licences, bonds, and policies entering renewal.'),
        ],
        'related': ['ca-contractors-radar', 'na-building-permits-radar', 'global-regulatory-recalls-watch'],
    },
    'global-regulatory-recalls-watch': {
        'num': 7,
        'region': 'US + Canada',
        'badge': 'Compliance & Safety',
        'sample': 'regulatory-recalls-sample.csv',
        'n8n': 'fda-cpsc-class1-recall-alerts.json',
        'license_url': 'https://creativecommons.org/publicdomain/zero/1.0/',
        'license_name': 'CC0 / Public Domain (openFDA, CPSC, USDA FSIS), OGL-Canada (CFIA) & CC BY 4.0 (RENA)',
        'preview_cols': ['agency', 'jurisdiction', 'severity', 'status', 'sector', 'entityName', 'reportDate', 'title', 'sourceUrl'],
        'keywords': ['openFDA recalls API webhook', 'FDA Class I recall scraper', 'CPSC product recall JSON', 'USDA FSIS recall API', 'CFIA Canada recalls JSON'],
        'faqs': [
            ('Which regulatory agencies are covered?', 'Seven official live sources totaling 92,000+ records: openFDA Food, Drug, and Medical Device Enforcement, US CPSC SaferProducts, USDA FSIS meat/poultry/egg alerts, CFIA Canada live RSS, and Quebec AMP RENA corporate debarments.'),
            ('How is severity normalized across agencies?', 'Class I FDA/USDA recalls, high-hazard CPSC notices (fire, death, choking, burn, CO, electrocution), and severe CFIA allergen/pathogen alerts map to CRITICAL_CLASS_I; Class II to HIGH_CLASS_II; Class III to MODERATE_CLASS_III; advisories to SAFETY_ALERT; RENA rows to DEBARMENT.'),
            ('Can AI compliance agents query this via MCP?', 'Yes. Connect mcp.apify.com with skybullet/global-regulatory-recalls-watch to screen supplier names, ingredients, or products mid-conversation.'),
        ],
        'related': ['health-canada-noc-trials', 'us-contractors-license-radar', 'ca-contractors-radar'],
    },
    'us-federal-contract-awards-radar': {
        'num': 8,
        'region': 'United States',
        'badge': 'GovCon & Recompetes',
        'sample': 'us-federal-contracts-sample.csv',
        'n8n': 'us-federal-expiring-recompetes-tracker.json',
        'license_url': 'https://www.usaspending.gov/data-dictionary',
        'license_name': 'US Public Domain Open Data (USAspending.gov, Texas DIR, NY State ABO)',
        'preview_cols': ['governmentLevel', 'signalType', 'recipientName', 'awardingAgency', 'awardAmountUsd', 'state', 'endDate', 'daysUntilExpiration', 'sourceUrl'],
        'keywords': ['USAspending scraper API', 'expiring federal contracts recompetes', 'Texas DIR active IT contracts CSV', 'NY State procurement contracts', '8a SDVOSB WOSB awards'],
        'faqs': [
            ('How do I pull expiring federal contracts up for recompete?', 'Set mode to "expiring_recompetes" with recompeteWithinDays (e.g. 180 or 365) and pass naicsCodes such as ["541512"]. Each row includes daysUntilExpiration and a recompeteWindow bucket.'),
            ('Do I need a SAM.gov or USAspending API key?', 'No. All queries hit USAspending.gov API v2, Texas DIR (data.texas.gov), and NY State Authorities (data.ny.gov) directly with zero user keys.'),
            ('Does Texas DIR include contract emails?', 'Yes. Sanitized vendor contact emails and DIR agency contract manager emails are extracted alongside RFO numbers and exact termination dates (keep minAwardAmountUsd at 0 to retain cooperative contracts).'),
        ],
        'related': ['ca-municipal-bids-tenders', 'na-building-permits-radar', 'us-contractors-license-radar'],
    },
}

DATASET_PAGES: list[dict[str, Any]] = [
    # Actor #5 — 9 metro landing pages
    {'slug': 'los-angeles-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Los Angeles Building Permits API & CSV (Solar & EV Flags)', 'title': 'Los Angeles LADBS Building Permits Scraper, Solar & EV API', 'desc': 'Download newly issued Los Angeles (LADBS) building permits as JSON or CSV with valuation tiers, native solar & EV charger booleans, coordinates & daily delta alerts.', 'filter': ('city', 'eq', 'Los Angeles'), 'sample_input': {'sources': ['us_los_angeles'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'Los Angeles Dept. of Building and Safety (LADBS — data.lacity.org)'},
    {'slug': 'austin-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Austin Building Permits API & CSV (With Contractor Phones)', 'title': 'Austin Construction Permits Scraper — Valuations & Phones CSV', 'desc': 'Extract newly issued Austin, TX commercial & residential construction permits with total job valuation, contractor company names, phone numbers & direct portal links.', 'filter': ('city', 'eq', 'Austin'), 'sample_input': {'sources': ['us_austin'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'City of Austin Development Services (data.austintexas.gov)'},
    {'slug': 'seattle-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Seattle Building Permits API & CSV (SDCI Live Feed)', 'title': 'Seattle SDCI Building Permits Scraper — Commercial & ADU CSV', 'desc': 'Export live Seattle SDCI building permits with estimated project costs, housing units added, contractor names, direct portal URLs & daily delta monitoring.', 'filter': ('city', 'eq', 'Seattle'), 'sample_input': {'sources': ['us_seattle'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'Seattle Dept. of Construction & Inspections (data.seattle.gov)'},
    {'slug': 'cincinnati-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Cincinnati Building Permits API & CSV (General Contractors)', 'title': 'Cincinnati Building Permits Scraper — Valuations & GCs API', 'desc': 'Extract high-value Cincinnati, OH building permits with declared construction cost, general contractor names, parcel links & automated delta deduplication.', 'filter': ('city', 'eq', 'Cincinnati'), 'sample_input': {'sources': ['us_cincinnati'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'City of Cincinnati Dept. of Buildings & Inspections'},
    {'slug': 'montgomery-county-md-building-permits', 'actor': 'na-building-permits-radar', 'h1': 'Montgomery County MD Building Permits API (Bethesda & DC Metro)', 'title': 'Montgomery County MD / Bethesda Building Permits CSV & API', 'desc': 'Scrape issued Bethesda, Rockville, and Silver Spring (DC Metro MD) building permits with declared valuation, address, work type & daily delta alerts.', 'filter': ('stateOrProvince', 'eq', 'MD'), 'sample_input': {'sources': ['us_montgomery_md'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'Montgomery County MD Permitting Services'},
    {'slug': 'toronto-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Toronto Active Building Permits API & CSV Export', 'title': 'Toronto Active Building Permits Scraper — Costs & Builders CSV', 'desc': 'Query live City of Toronto active building permits with estimated CAD construction cost, builder names, dwelling units created & automated daily JSON/CSV exports.', 'filter': ('city', 'eq', 'Toronto'), 'sample_input': {'sources': ['ca_toronto'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'City of Toronto Open Data (CKAN Datastore)'},
    {'slug': 'calgary-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Calgary Building Permits API & CSV (Valuations & Builders)', 'title': 'Calgary Building Permits Scraper — Open Data CSV & JSON API', 'desc': 'Extract newly issued Calgary, AB residential, secondary-suite & commercial building permits with CAD project cost, contractor/applicant names & coordinates.', 'filter': ('city', 'eq', 'Calgary'), 'sample_input': {'sources': ['ca_calgary'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'City of Calgary Open Data (data.calgary.ca)'},
    {'slug': 'edmonton-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Edmonton General Building Permits API & CSV', 'title': 'Edmonton Building Permits Scraper — Construction Value API', 'desc': 'Export live City of Edmonton general building permits filtered by minimum CAD construction value, job category, neighbourhood & automated delta alerts.', 'filter': ('city', 'eq', 'Edmonton'), 'sample_input': {'sources': ['ca_edmonton'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'City of Edmonton Open Data (data.edmonton.ca)'},
    {'slug': 'vancouver-building-permits-api', 'actor': 'na-building-permits-radar', 'h1': 'Vancouver Issued Building Permits API & CSV (52,900+ Records)', 'title': 'Vancouver Issued Building Permits Scraper — CSV, JSON & MCP', 'desc': 'Scrape City of Vancouver issued building permits with CAD project value, contractor/applicant names, commercial tenant improvement tags & delta alerts.', 'filter': ('city', 'eq', 'Vancouver'), 'sample_input': {'sources': ['ca_vancouver'], 'minValuation': 50000, 'maxItems': 100}, 'authority': 'City of Vancouver Open Data (Opendatasoft v2.1)'},
    # Actor #6 — 5 US state contractor landing pages
    {'slug': 'washington-lni-contractors-list', 'actor': 'us-contractors-license-radar', 'h1': 'Washington State L&I Licensed Contractors List & Bond API', 'title': 'Washington L&I Contractor Scraper — 161k+ Licences & Bonds CSV', 'desc': 'Extract 161,000+ Washington L&I active, newly licensed, expired & suspended contractors cross-linked live with surety bond carriers, USD amounts & expirations.', 'filter': ('sourceRegistry', 'eq', 'us_wa_lni'), 'sample_input': {'sources': ['us_wa_lni'], 'mode': 'newly_licensed', 'newlyLicensedDays': 30, 'maxItems': 200}, 'authority': 'Washington State Dept. of Labor & Industries (data.wa.gov)'},
    {'slug': 'washington-cancelled-surety-bonds', 'actor': 'us-contractors-license-radar', 'h1': 'Washington State Cancelled & Impaired Surety Bonds Alert API', 'title': 'WA L&I Cancelled Contractor Surety Bonds Feed — CSV & Slack', 'desc': 'Monitor same-day cancelled, impaired, and expiring Washington contractor surety bonds with carrier name, USD bond amount, licence status & n8n Slack workflow.', 'filter': ('sourceRegistry', 'eq', 'us_wa_bond_alerts'), 'sample_input': {'sources': ['us_wa_bond_alerts'], 'mode': 'flagged_enforcement', 'maxItems': 100}, 'authority': 'Washington State L&I Contractor Bond Registry (data.wa.gov)'},
    {'slug': 'oregon-ccb-bonded-contractors', 'actor': 'us-contractors-license-radar', 'h1': 'Oregon CCB Bonded & Insured Contractors API (GL Policy Data)', 'title': 'Oregon CCB Contractor Scraper — Bond & $1M GL Insurance CSV', 'desc': 'Download fresh Oregon CCB active contractor registrations sorted newest-first, complete with surety bond AND General Liability insurer, USD coverage & expiry dates.', 'filter': ('sourceRegistry', 'eq', 'us_or_ccb'), 'sample_input': {'sources': ['us_or_ccb'], 'mode': 'newly_licensed', 'newlyLicensedDays': 60, 'maxItems': 200}, 'authority': 'Oregon Construction Contractors Board (data.oregon.gov)'},
    {'slug': 'texas-tdlr-hvac-electrical-contractors', 'actor': 'us-contractors-license-radar', 'h1': 'Texas TDLR HVAC, Electrical & Elevator Contractors CSV & API', 'title': 'Texas TDLR Contractor List Scraper — 36,400+ A/C & Electrical', 'desc': 'Export 36,400+ active Texas TDLR A/C (HVAC), Electrical, Electrical Sign, Appliance Installation & Elevator Contractor licences with expiry dates & county filters.', 'filter': ('sourceRegistry', 'eq', 'us_tx_tdlr'), 'sample_input': {'sources': ['us_tx_tdlr'], 'mode': 'all_signals', 'maxItems': 250}, 'authority': 'Texas Dept. of Licensing & Regulation (data.texas.gov)'},
    {'slug': 'connecticut-hic-contractors-list', 'actor': 'us-contractors-license-radar', 'h1': 'Connecticut Home Improvement Contractors (HIC) List & API', 'title': 'Connecticut DCP HIC Contractor Scraper — Active & Suspended', 'desc': 'Query 136,000+ Connecticut DCP Home Improvement Contractor credentials including active, newly licensed, expiring, suspended, revoked & under-review statuses.', 'filter': ('sourceRegistry', 'eq', 'us_ct_dcp'), 'sample_input': {'sources': ['us_ct_dcp'], 'mode': 'all_signals', 'maxItems': 200}, 'authority': 'Connecticut Dept. of Consumer Protection (data.ct.gov)'},
    # Actor #4 — 4 Canadian contractor landing pages
    {'slug': 'quebec-rbq-licences-api', 'actor': 'ca-contractors-radar', 'h1': 'Quebec RBQ Contractor Licences & Surety Bonds API (CSV)', 'title': 'Quebec RBQ Licence List Scraper — Bonds & NEQ Cross-Link API', 'desc': 'Extract newly issued and restricted Quebec RBQ construction licences (937k+ rows grouped by licence #) with CAD surety bond provider/amount & live RENA NEQ cross-link.', 'filter': ('sourceRegistry', 'eq', 'qc_rbq'), 'sample_input': {'sources': ['qc_rbq'], 'mode': 'all_signals', 'maxItems': 200}, 'authority': 'Régie du bâtiment du Québec (Données Québec CC BY 4.0)'},
    {'slug': 'quebec-rena-debarred-contractors', 'actor': 'ca-contractors-radar', 'h1': 'Quebec AMP RENA Debarred Contractors Registry API & CSV', 'title': 'Quebec RENA Public Contract Debarments Scraper (JSON & CSV)', 'desc': 'Monitor Quebec firms barred from public contracts on the official AMP RENA register with NEQ, registration & expiry dates, statutory infractions & PIPEDA guards.', 'filter': ('sourceRegistry', 'eq', 'qc_rena'), 'sample_input': {'sources': ['qc_rena'], 'mode': 'flagged_enforcement', 'constructionOnlyRena': True, 'maxItems': 100}, 'authority': 'Autorité des marchés publics — RENA (Données Québec)'},
    {'slug': 'toronto-licensed-contractors-list', 'actor': 'ca-contractors-radar', 'h1': 'Toronto Licensed Trade & Renovator Contractors API (MLS)', 'title': 'Toronto Licensed Contractors Scraper — Issued & Cancelled CSV', 'desc': 'Export 13,200+ City of Toronto MLS Building Renovator, Plumbing, Heating, Paving & Drain Contractors—filtering freshly issued or recently cancelled licences.', 'filter': ('sourceRegistry', 'eq', 'on_toronto'), 'sample_input': {'sources': ['on_toronto'], 'mode': 'all_signals', 'maxItems': 200}, 'authority': 'City of Toronto Municipal Licensing & Standards'},
    {'slug': 'vancouver-licensed-contractors-list', 'actor': 'ca-contractors-radar', 'h1': 'Vancouver General & Trade Contractors Licence API (23,000+)', 'title': 'Vancouver Licensed Contractors Scraper — Active & Cancelled', 'desc': 'Scrape 23,000+ City of Vancouver General & Trade Contractor business licences across Issued, Pending, Cancelled, Inactive & Gone Out of Business statuses.', 'filter': ('sourceRegistry', 'eq', 'bc_vancouver'), 'sample_input': {'sources': ['bc_vancouver'], 'mode': 'all_signals', 'maxItems': 200}, 'authority': 'City of Vancouver Open Data (Opendatasoft v2.1)'},
    # Actor #8 — 3 US procurement landing pages
    {'slug': 'usaspending-expiring-federal-contracts', 'actor': 'us-federal-contract-awards-radar', 'h1': 'USAspending Expiring Federal Contracts & Recompetes API', 'title': 'USAspending Expiring Contracts Scraper — NAICS & Recompetes', 'desc': 'Pull US federal contracts & IDVs/GWACs from USAspending.gov API v2 filtered by expiring recompete window (<=90d, 180d, 365d), NAICS, SAM UEI & 8(a)/SDVOSB/WOSB.', 'filter': ('governmentLevel', 'eq', 'Federal'), 'sample_input': {'sources': ['us_federal_contracts', 'us_federal_idvs'], 'mode': 'expiring_recompetes', 'naicsCodes': ['541512'], 'recompeteWithinDays': 180, 'maxItems': 100}, 'authority': 'U.S. Department of the Treasury — USAspending.gov API v2'},
    {'slug': 'texas-dir-active-it-contracts', 'actor': 'us-federal-contract-awards-radar', 'h1': 'Texas DIR Active IT Cooperative Contracts & Emails CSV', 'title': 'Texas DIR Cooperative Contracts Scraper — Expiry & Emails API', 'desc': 'Export active Texas DIR IT, cloud, cybersecurity & staffing cooperative contracts with RFO numbers, termination dates & sanitized vendor/agency contract emails.', 'filter': ('sourcePortal', 'eq', 'us_tx_dir'), 'sample_input': {'sources': ['us_tx_dir'], 'mode': 'expiring_recompetes', 'recompeteWithinDays': 180, 'minAwardAmountUsd': 0, 'maxItems': 100}, 'authority': 'Texas Dept. of Information Resources (data.texas.gov)'},
    {'slug': 'ny-state-authority-contracts', 'actor': 'us-federal-contract-awards-radar', 'h1': 'New York State Authority Procurement Contracts API & CSV', 'title': 'NY State Authority Contracts Scraper — Open Awards & MWBE CSV', 'desc': 'Extract open New York State Authority procurement contracts (MTA, state universities, healthcare authorities) with USD amounts, MWBE tags & end dates.', 'filter': ('sourcePortal', 'eq', 'us_ny_state'), 'sample_input': {'sources': ['us_ny_state'], 'mode': 'all_signals', 'minAwardAmountUsd': 50000, 'maxItems': 100}, 'authority': 'NY State Authorities Budget Office (data.ny.gov)'},
    # Actor #7 — 2 recall landing pages
    {'slug': 'openfda-recalls-enforcement-api', 'actor': 'global-regulatory-recalls-watch', 'h1': 'openFDA Food, Drug & Medical Device Recalls API (Class I–III)', 'title': 'openFDA Recalls Scraper — Food, Drug & Device Class I API', 'desc': 'Normalize 88,000+ US FDA Food, Drug & Medical Device enforcement recalls with Class I/II/III severity, recalling firms, lot quantities, n8n Slack alerts & MCP.', 'filter': ('agency', 'contains', 'FDA'), 'sample_input': {'sources': ['us_fda_food', 'us_fda_drug', 'us_fda_device'], 'severities': ['CRITICAL_CLASS_I'], 'onlyOngoing': True, 'maxItems': 100}, 'authority': 'U.S. Food and Drug Administration — openFDA Enforcement API'},
    {'slug': 'cpsc-usda-cfia-product-recalls-api', 'actor': 'global-regulatory-recalls-watch', 'h1': 'CPSC, USDA FSIS & CFIA Canada Recalls Unified JSON API', 'title': 'CPSC, USDA FSIS & CFIA Recalls Scraper — JSON, CSV & Alerts', 'desc': 'Combine US CPSC consumer product recalls, USDA FSIS meat/poultry alerts, and live CFIA Canada RSS notices in one normalized severity-ranked JSON/CSV feed.', 'filter': ('agency', 'in', ('US CPSC', 'USDA FSIS', 'CFIA Canada')), 'sample_input': {'sources': ['us_cpsc', 'us_usda_fsis', 'ca_cfia_recalls'], 'maxItems': 100}, 'authority': 'US CPSC, USDA FSIS & Canadian Food Inspection Agency (CFIA)'},
    # Actors #1, #2, #3 — 3 focused Canadian authority pages
    {'slug': 'bidsandtenders-ontario-municipal-rfps', 'actor': 'ca-municipal-bids-tenders', 'h1': 'Ontario Municipal & School-Board bids&tenders RFP Scraper', 'title': 'Ontario bids&tenders Scraper — 47 Municipal & School RFPs', 'desc': 'Monitor open RFPs, RFQs, tenders & addendums across 47 Ontario municipalities, regions & school boards (Oakville, Hamilton, York, Peel, Mississauga, London & more).', 'filter': ('province', 'eq', 'ON'), 'sample_input': {'provinces': ['ON'], 'status': 'Open', 'maxItemsPerPortal': 15, 'maxItems': 100}, 'authority': '47+ Ontario *.bidsandtenders.ca Municipal & School-Board Portals'},
    {'slug': 'health-canada-noc-din-clinical-trials-api', 'actor': 'health-canada-noc-trials', 'h1': 'Health Canada NOC, DIN & Clinical Trials (CTDB) API & CSV', 'title': 'Health Canada NOC & DIN Database Scraper — CTDB Cross-Link', 'desc': 'Download Health Canada Notice of Compliance (NOC) drug approvals, DINs, generics & biosimilars joined live to CTDB Clinical Trials protocols in JSON or CSV.', 'filter': None, 'sample_input': {'mode': 'joined_noc_approvals', 'maxItems': 100}, 'authority': 'Health Canada — DPD / NOC & Clinical Trials Database (CTDB)'},
    {'slug': 'ontario-ised-canadian-business-grants-api', 'actor': 'ca-business-grants', 'h1': 'Ontario, AgCanada & ISED Canadian Business Grants API (1,600+)', 'title': 'ISED Business Benefits Finder & Ontario Grants Scraper CSV', 'desc': 'Export 1,600+ open Canadian federal & provincial business grants, wage subsidies, loans & tax credits with parsed deadlines & 14-day closing-soon alerts.', 'filter': None, 'sample_input': {'sources': ['ontario', 'agcanada', 'ised_catalog'], 'onlyOpen': True, 'maxItems': 100}, 'authority': 'Ontario.ca, Agriculture Canada & ISED Open Canada'},
]

CSS = """
:root{--bg:#0b1020;--surface:#131b2e;--surface2:#1a2540;--border:#273556;--text:#e8edf7;--muted:#9fb0d0;--accent:#7c5cff;--accent2:#ffc107;--red:#ef4444;--ok:#22c55e;--radius:14px}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:radial-gradient(circle at 50% 0%,#16203a 0%,var(--bg) 55%);color:var(--text);font-family:system-ui,-apple-system,Segoe UI,Roboto,Inter,Arial,sans-serif;line-height:1.55}
a{color:#b4a2ff;text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding:24px 20px 64px}
header.nav{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;padding:14px 0 24px;border-bottom:1px solid var(--border);margin-bottom:32px}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;color:#fff;font-size:1.05rem}
.brand-dot{width:12px;height:12px;border-radius:50%;background:linear-gradient(135deg,var(--accent),var(--accent2))}
nav.links{display:flex;flex-wrap:wrap;gap:18px;font-size:.92rem}
.hero{text-align:center;max-width:860px;margin:0 auto 36px}
.hero h1{font-size:clamp(1.75rem,3.4vw,2.7rem);line-height:1.18;margin:0 0 14px;color:#fff;letter-spacing:-.02em}
.hero p{color:var(--muted);font-size:1.06rem;margin:0 0 22px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin:24px 0 32px}
.stat{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:14px;text-align:center}
.stat strong{display:block;font-size:1.35rem;color:#fff}.stat span{font-size:.82rem;color:var(--muted)}
.search-bar{width:100%;max-width:560px;padding:12px 16px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:#fff;font-size:.98rem;outline:none}
.search-bar:focus{border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:18px;margin-top:20px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:20px;display:flex;flex-direction:column;gap:12px}
.card-head{display:flex;gap:14px;align-items:flex-start}
.card-head img{width:54px;height:54px;border-radius:12px;flex-shrink:0;border:1px solid var(--border)}
.card h2,.card h3{margin:0;font-size:1.06rem;line-height:1.3;color:#fff}
.card p{margin:0;color:var(--muted);font-size:.9rem}
.badges{display:flex;flex-wrap:wrap;gap:6px}
.badge{font-size:.74rem;font-weight:600;padding:3px 9px;border-radius:999px;background:var(--surface2);color:#d7e1f5;border:1px solid var(--border)}
.badge.price{color:var(--accent2);border-color:rgba(255,193,7,.35)}
.badge.region{color:#86efac;border-color:rgba(34,197,94,.3)}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:auto;padding-top:6px}
.btn{display:inline-block;padding:8px 14px;border-radius:9px;font-size:.86rem;font-weight:600;border:1px solid var(--border);background:var(--surface2);color:#fff;cursor:pointer}
.btn:hover{text-decoration:none;border-color:var(--accent)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.btn.primary:hover{background:#6a48f5}
section{margin-top:42px}
section h2{font-size:1.4rem;margin:0 0 10px;color:#fff}
.sub{color:var(--muted);margin:0 0 16px;font-size:.94rem}
.pill-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));gap:10px}
.pill{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:12px 14px;display:block;color:var(--text);font-size:.9rem}
.pill:hover{border-color:var(--accent);text-decoration:none}
.pill small{display:block;color:var(--muted);font-size:.78rem;margin-top:3px}
.table-wrap{overflow-x:auto;border:1px solid var(--border);border-radius:12px;background:var(--surface)}
table{width:100%;border-collapse:collapse;font-size:.82rem}
th,td{padding:9px 11px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top;max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
th{background:#0d1321;color:#fff;font-weight:600;position:sticky;top:0}
tr:nth-child(even) td{background:rgba(255,255,255,.02)}
.code-box{position:relative;background:#0a0f1d;border:1px solid var(--border);border-radius:11px;padding:14px 16px;overflow-x:auto;margin:10px 0 18px}
.code-box pre{margin:0;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.82rem;color:#dce6fa;white-space:pre}
.copy-btn{position:absolute;top:10px;right:10px;font-size:.75rem;padding:4px 9px;border-radius:7px;background:var(--surface2);color:#fff;border:1px solid var(--border);cursor:pointer}
.copy-btn:hover{border-color:var(--accent)}
details{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:12px 16px;margin-bottom:10px}
summary{cursor:pointer;font-weight:600;color:#fff}
details p{margin:8px 0 0;color:var(--muted);font-size:.92rem}
.crumb{font-size:.85rem;color:var(--muted);margin-bottom:16px}
.actor-hero{display:flex;flex-wrap:wrap;gap:20px;align-items:center;background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:24px}
.actor-hero img{width:84px;height:84px;border-radius:16px;border:1px solid var(--border)}
.actor-hero h1{margin:0 0 8px;font-size:clamp(1.35rem,2.6vw,2rem);color:#fff}
footer{margin-top:56px;padding-top:20px;border-top:1px solid var(--border);color:var(--muted);font-size:.84rem;display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px}
"""

COPY_JS = """
<script>
document.querySelectorAll('.copy-btn').forEach(btn => {
  btn.addEventListener('click', async () => {
    const code = btn.parentElement.querySelector('pre').innerText;
    try { await navigator.clipboard.writeText(code); btn.textContent = 'Copied!'; }
    catch { btn.textContent = 'Select & copy'; }
    setTimeout(() => { btn.textContent = 'Copy'; }, 1600);
  });
});
const search = document.getElementById('catalog-search');
if (search) {
  search.addEventListener('input', () => {
    const q = search.value.trim().toLowerCase();
    document.querySelectorAll('[data-search]').forEach(el => {
      el.style.display = !q || el.getAttribute('data-search').includes(q) ? '' : 'none';
    });
  });
}
</script>
"""


def esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ''), quote=True)


def json_ld_tag(obj: dict[str, Any]) -> str:
    dumped = json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')
    return f'<script type="application/ld+json">{dumped}</script>'


def load_catalog() -> list[dict[str, Any]]:
    source = (ROOT / 'scripts' / 'sync-apify-actors.py').read_text(encoding='utf-8')
    tree = ast.parse(source, filename='sync-apify-actors.py')
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == 'ACTOR_CATALOG':
            assert node.value is not None
            return list(ast.literal_eval(node.value))
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == 'ACTOR_CATALOG':
                    return list(ast.literal_eval(node.value))
    raise RuntimeError('ACTOR_CATALOG literal not found in scripts/sync-apify-actors.py')


def load_task_specs() -> list[dict[str, Any]]:
    path = ROOT / 'scripts' / 'publish-apify-tasks.py'
    if not path.is_file():
        return []
    source = path.read_text(encoding='utf-8')
    tree = ast.parse(source, filename='publish-apify-tasks.py')
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == 'TASK_SPECS':
            assert node.value is not None
            return list(ast.literal_eval(node.value))
    return []


def load_csv(filename: str) -> tuple[list[str], list[dict[str, str]]]:
    p = ROOT / 'examples' / 'samples' / filename
    with p.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def filter_rows(rows: list[dict[str, str]], rule: tuple[str, str, Any] | None) -> tuple[list[dict[str, str]], bool]:
    if not rule:
        return rows, True
    col, op, target = rule
    if op == 'eq':
        matched = [r for r in rows if (r.get(col) or '').strip().lower() == str(target).lower()]
    elif op == 'contains':
        matched = [r for r in rows if str(target).lower() in (r.get(col) or '').lower()]
    elif op == 'in':
        allowed = {str(x).lower() for x in target}
        matched = [r for r in rows if (r.get(col) or '').strip().lower() in allowed]
    else:
        matched = rows
    if matched:
        return matched, True
    return rows[:8], False


def render_table(cols: list[str], rows: list[dict[str, str]], *, limit: int = 12) -> str:
    head = ''.join(f'<th>{esc(c)}</th>' for c in cols)
    body_rows: list[str] = []
    for row in rows[:limit]:
        cells: list[str] = []
        for c in cols:
            val = (row.get(c) or '').strip()
            if c == 'sourceUrl' and val.startswith(('http://', 'https://')):
                cells.append(f'<td><a href="{esc(val)}" target="_blank" rel="noopener noreferrer nofollow">Official record ↗</a></td>')
            else:
                short = (val[:120] + '…') if len(val) > 120 else val
                cells.append(f'<td title="{esc(val)}">{esc(short or "—")}</td>')
        body_rows.append('<tr>' + ''.join(cells) + '</tr>')
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table></div>'


def code_block(content: str) -> str:
    return f'<div class="code-box"><button class="copy-btn" type="button">Copy</button><pre>{esc(content)}</pre></div>'


def page_shell(
    *,
    title: str,
    desc: str,
    canonical: str,
    body: str,
    json_lds: list[dict[str, Any]],
    updated_iso: str,
    depth: int = 0,
    og_image: str | None = None,
) -> str:
    prefix = '' if depth == 0 else '../' * depth
    img_url = og_image or f'{SITE_BASE}/icons/na-building-permits-radar.png'
    ld_html = '\n  '.join(json_ld_tag(obj) for obj in json_lds)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#0b1020">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
  <link rel="canonical" href="{esc(canonical)}">
  <link rel="alternate" type="text/plain" title="LLMs Index" href="{SITE_BASE}/llms.txt">
  <link rel="alternate" type="application/rss+xml" title="skybullet Open-Data APIs RSS" href="{SITE_BASE}/feed.xml">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="skybullet Open-Data APIs">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:image" content="{esc(img_url)}">
  <meta property="og:image:width" content="512">
  <meta property="og:image:height" content="512">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(desc)}">
  <meta name="twitter:image" content="{esc(img_url)}">
  <style>{CSS}</style>
  {ld_html}
</head>
<body>
  <div class="wrap">
    <header class="nav">
      <a class="brand" href="{prefix}index.html"><span class="brand-dot"></span>skybullet Open-Data APIs</a>
      <nav class="links">
        <a href="{prefix}index.html#actors">8 Apify Actors</a>
        <a href="{prefix}index.html#datasets">26 Registry Feeds</a>
        <a href="{prefix}index.html#n8n">n8n Templates</a>
        <a href="{prefix}index.html#guides">Guides</a>
        <a href="{prefix}llms.txt">llms.txt</a>
        <a href="https://apify.com/{APIFY_USER}" target="_blank" rel="noopener">Apify Store ↗</a>
        <a href="{GITHUB_BASE}" target="_blank" rel="noopener">GitHub ↗</a>
      </nav>
    </header>
    {body}
    <footer>
      <span>Official US &amp; Canadian public open-data wrappers by <a href="https://apify.com/{APIFY_USER}">skybullet</a>. Updated {esc(updated_iso)}.</span>
      <span><a href="{prefix}sitemap.xml">sitemap.xml</a> · <a href="{prefix}feed.xml">feed.xml</a> · <a href="{prefix}mcp.json">mcp.json</a> · <a href="{prefix}robots.txt">robots.txt</a> · <a href="{prefix}llms.txt">llms.txt</a> · <a href="{prefix}llms-full.txt">llms-full.txt</a></span>
    </footer>
  </div>
  {COPY_JS}
</body>
</html>
"""


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode('utf-8'))


def main() -> None:
    now = datetime.now(UTC)
    today_iso = now.date().isoformat()
    catalog = load_catalog()
    by_slug = {c['slug']: c for c in catalog}
    task_specs = load_task_specs()
    tasks_by_actor: dict[str, list[dict[str, Any]]] = {}
    for ts in task_specs:
        tasks_by_actor.setdefault(ts['actor'], []).append(ts)

    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)
    SITE_DIR.mkdir(parents=True)

    # Copy static icons, live sample CSVs, n8n workflow JSONs, and MCP discovery manifest
    shutil.copytree(ROOT / 'assets' / 'icons', SITE_DIR / 'icons')
    shutil.copytree(ROOT / 'examples' / 'samples', SITE_DIR / 'samples')
    shutil.copytree(ROOT / 'examples' / 'n8n', SITE_DIR / 'n8n')
    shutil.copy2(ROOT / 'mcp.json', SITE_DIR / 'mcp.json')
    (SITE_DIR / '.well-known').mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'mcp.json', SITE_DIR / '.well-known' / 'mcp.json')
    write_text(SITE_DIR / '.nojekyll', '')

    loaded_csvs: dict[str, tuple[list[str], list[dict[str, str]]]] = {}
    for slug, meta in ACTOR_META.items():
        loaded_csvs[slug] = load_csv(meta['sample'])

    sitemap_urls: list[tuple[str, str, str]] = []
    llms_lines: list[str] = [
        '# skybullet Open-Data Apify Actors & MCP Servers',
        '',
        '> Eight lightweight (256–512 MB RAM), pure-HTTP, zero-API-key Pay-Per-Event Apify Actors and MCP tools exporting live US & Canadian government open data (building permits, licensed/bonded contractors, surety bond cancellations, USAspending federal awards & recompetes, openFDA/CPSC/USDA/CFIA recalls, Quebec RENA debarments, Health Canada NOC/clinical trials, municipal bidsandtenders RFPs, and business grants).',
        '',
        f'Last refreshed: {today_iso}',
        '',
        '## Apify Store Actors & Documentation',
    ]
    llms_full: list[str] = list(llms_lines)

    # 1. Build 8 dedicated Actor pages
    for cfg in catalog:
        slug = cfg['slug']
        meta = ACTOR_META[slug]
        apify_url = f'https://apify.com/{APIFY_USER}/{slug}'
        canonical = f'{SITE_BASE}/actors/{slug}/'
        csv_url = f'{SITE_BASE}/samples/{meta["sample"]}'
        mcp_url = f'https://mcp.apify.com/?tools=fetch-actor-details,{APIFY_USER}/{slug}'
        tiers = cfg['result_tiers_usd']
        free_1k = tiers['FREE'] * 1000
        bronze_1k = tiers['BRONZE'] * 1000
        silver_1k = tiers['SILVER'] * 1000
        gold_1k = tiers['GOLD'] * 1000
        start_fee = float(cfg['start_price_usd'])
        _, rows = loaded_csvs[slug]
        cols = [c for c in meta['preview_cols'] if rows and c in rows[0]] or list(rows[0].keys())[:8]

        curl_snip = (
            f'curl -X POST "https://api.apify.com/v2/acts/{APIFY_USER}~{slug}/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \\\n'
            f'  -H "Content-Type: application/json" \\\n'
            f'  -d \'{json.dumps(cfg["example_input"])}\''
        )
        py_snip = (
            'from apify_client import ApifyClient\n\n'
            'client = ApifyClient("YOUR_APIFY_TOKEN")\n'
            f'run = client.actor("{APIFY_USER}/{slug}").call(run_input={json.dumps(cfg["example_input"], indent=2)})\n'
            'items = client.dataset(run["defaultDatasetId"]).list_items().items\n'
            'print(f"Fetched {len(items)} live records")'
        )
        mcp_snip = json.dumps({'mcpServers': {slug: {'url': mcp_url}}}, indent=2)

        n8n_btn = (
            f'<a class="btn" href="../../n8n/{esc(meta["n8n"])}" download>Download n8n JSON</a>'
            if meta['n8n']
            else ''
        )
        child_pages = [dp for dp in DATASET_PAGES if dp['actor'] == slug]
        child_html = ''.join(
            f'<a class="pill" href="../../datasets/{esc(dp["slug"])}/"><strong>{esc(dp["h1"])}</strong><small>{esc(dp["authority"])}</small></a>'
            for dp in child_pages
        )
        actor_tasks = tasks_by_actor.get(slug, [])
        tasks_html = ''.join(
            f'<a class="pill" href="https://apify.com/{APIFY_USER}/{esc(slug)}/examples/{esc(t["name"])}" target="_blank" rel="noopener">'
            f'<strong>{esc(t["title"])} ↗</strong><small>1-click pre-configured task on Apify Store</small></a>'
            for t in actor_tasks
        )
        tasks_section = (
            f'<section><h2>1-Click Pre-Configured Tasks on Apify Store ({len(actor_tasks)})</h2>'
            f'<p class="sub">Run these ready-to-use workflows directly on Apify Store with zero JSON setup:</p>'
            f'<div class="pill-grid">{tasks_html}</div></section>'
            if actor_tasks
            else ''
        )
        rel_html = ''.join(
            f'<a class="pill" href="../{esc(rs)}/"><strong>{esc(by_slug[rs]["title"])}</strong><small>{esc(ACTOR_META[rs]["region"])} · ${by_slug[rs]["result_tiers_usd"]["FREE"]*1000:.2f}/1k</small></a>'
            for rs in meta['related']
        )
        faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in meta['faqs'])

        body = f"""
    <div class="crumb"><a href="../../index.html">Catalog</a> / <a href="../../index.html#actors">Actors</a> / {esc(cfg['title'])}</div>
    <div class="actor-hero">
      <img src="../../icons/{esc(slug)}.png" alt="{esc(cfg['title'])} icon" width="84" height="84">
      <div style="flex:1;min-width:260px">
        <div class="badges" style="margin-bottom:8px">
          <span class="badge region">{esc(meta['region'])}</span>
          <span class="badge">{esc(meta['badge'])}</span>
          <span class="badge price">${free_1k:.2f} → ${gold_1k:.2f} / 1k (+${start_fee:.3f} start)</span>
          <span class="badge">{cfg['default_memory_mbytes']} MB HTTP · Zero API Key</span>
        </div>
        <h1>{esc(cfg['title'])}</h1>
        <p class="sub" style="margin-bottom:14px">{esc(cfg['description'])}</p>
        <div class="actions" style="padding-top:0">
          <a class="btn primary" href="{esc(apify_url)}" target="_blank" rel="noopener">Run on Apify Store ↗</a>
          <a class="btn" href="../../samples/{esc(meta['sample'])}" download>Download 25-Row CSV</a>
          {n8n_btn}
          <a class="btn" href="{GITHUB_BASE}/tree/main/actors/{esc(slug)}" target="_blank" rel="noopener">Source on GitHub ↗</a>
        </div>
      </div>
    </div>

    <section>
      <h2>Live Sample Preview ({len(rows)} Verified Rows · Updated {esc(today_iso)})</h2>
      <p class="sub">Real records extracted directly from official government open-data endpoints (showing first 15 rows). Download the full CSV above or run up to 5,000 rows per run on Apify.</p>
      {render_table(cols, rows, limit=15)}
    </section>

    <section>
      <h2>Transparent Pay-Per-Event Pricing (No Hidden Proxy or Usage Fees)</h2>
      <div class="table-wrap"><table>
        <thead><tr><th>Event</th><th>Free</th><th>Bronze (Starter)</th><th>Silver (Scale)</th><th>Gold+ (Business)</th></tr></thead>
        <tbody>
          <tr><td><code>apify-actor-start</code> (one-time per run)</td><td>${start_fee:.3f}</td><td>${start_fee:.3f}</td><td>${start_fee:.3f}</td><td>${start_fee:.3f}</td></tr>
          <tr><td><code>result-item</code> (per verified record)</td><td>${free_1k:.2f} / 1k</td><td>${bronze_1k:.2f} / 1k</td><td>${silver_1k:.2f} / 1k</td><td>${gold_1k:.2f} / 1k</td></tr>
        </tbody>
      </table></div>
    </section>

    <section>
      <h2>Quickstart: MCP (Claude / Cursor), cURL (Clay / Make / n8n) &amp; Python</h2>
      <h3>MCP Server Config (<code>mcp.apify.com</code>)</h3>
      {code_block(mcp_snip)}
      <h3>cURL / Clay.com Direct HTTP</h3>
      {code_block(curl_snip)}
      <h3>Python (<code>apify-client</code>)</h3>
      {code_block(py_snip)}
    </section>

    {tasks_section}

    <section>
      <h2>Filtered Registry &amp; City Endpoints</h2>
      <div class="pill-grid">{child_html}</div>
    </section>

    <section>
      <h2>Frequently Asked Questions</h2>
      {faq_html}
    </section>

    <section>
      <h2>Related Official-Data Actors</h2>
      <div class="pill-grid">{rel_html}</div>
    </section>
"""
        json_lds = [
            {
                '@context': 'https://schema.org',
                '@type': 'Dataset',
                'name': cfg['title'],
                'description': cfg['description'],
                'url': canonical,
                'sameAs': apify_url,
                'keywords': meta['keywords'],
                'license': meta['license_url'],
                'isAccessibleForFree': True,
                'dateModified': today_iso,
                'creator': {'@type': 'Organization', 'name': 'skybullet', 'url': f'https://apify.com/{APIFY_USER}'},
                'distribution': [
                    {'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': csv_url, 'name': f'{slug} 25-row live sample CSV'},
                    {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': apify_url, 'name': f'{slug} Apify API / JSON / Excel export'},
                ],
            },
            {
                '@context': 'https://schema.org',
                '@type': 'SoftwareApplication',
                'name': cfg['title'],
                'applicationCategory': 'DeveloperApplication',
                'operatingSystem': 'Cloud / Web API / MCP',
                'url': apify_url,
                'description': cfg['seo_description'],
                'offers': {'@type': 'Offer', 'price': f'{tiers["GOLD"]:.4f}', 'priceCurrency': 'USD', 'description': f'Pay-per-event starting at ${gold_1k:.2f}/1k (Gold+) to ${free_1k:.2f}/1k (Free) plus ${start_fee:.3f} run start.'},
            },
            {
                '@context': 'https://schema.org',
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Catalog', 'item': f'{SITE_BASE}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': cfg['title'], 'item': canonical},
                ],
            },
            {
                '@context': 'https://schema.org',
                '@type': 'FAQPage',
                'mainEntity': [
                    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                    for q, a in meta['faqs']
                ],
            },
        ]
        write_text(
            SITE_DIR / 'actors' / slug / 'index.html',
            page_shell(
                title=f'{cfg["seo_title"]} | skybullet',
                desc=cfg['seo_description'],
                canonical=canonical,
                body=body,
                json_lds=json_lds,
                updated_iso=today_iso,
                depth=2,
                og_image=f'{SITE_BASE}/icons/{slug}.png',
            ),
        )
        sitemap_urls.append((canonical, today_iso, '0.9'))
        llms_lines.append(f'- [{cfg["title"]}]({apify_url}) — {cfg["seo_description"]} | Docs: {canonical} | Sample CSV: {csv_url}')
        llms_full.extend([
            f'### {meta["num"]}. {cfg["title"]}',
            f'- Apify Store: {apify_url}',
            f'- Actor ID: `{APIFY_USER}/{slug}`',
            f'- MCP URL: `{mcp_url}`',
            f'- Landing page: {canonical}',
            f'- Live sample CSV: {csv_url}',
            f'- Pricing: `${start_fee:.3f}` start + `${free_1k:.2f}/1k` (Free) → `${gold_1k:.2f}/1k` (Gold+), usage pass-through OFF',
            f'- Description: {cfg["description"]}',
            f'- Example input: `{json.dumps(cfg["example_input"])}`',
            '',
        ])

    # 2. Build 26 targeted long-tail dataset / city / agency pages
    llms_lines.extend(['', '## Targeted Registry & City Guides'])
    for dp in DATASET_PAGES:
        slug = dp['actor']
        cfg = by_slug[slug]
        meta = ACTOR_META[slug]
        apify_url = f'https://apify.com/{APIFY_USER}/{slug}'
        parent_url = f'{SITE_BASE}/actors/{slug}/'
        canonical = f'{SITE_BASE}/datasets/{dp["slug"]}/'
        csv_url = f'{SITE_BASE}/samples/{meta["sample"]}'
        _, all_rows = loaded_csvs[slug]
        matched_rows, exact_hit = filter_rows(all_rows, dp['filter'])
        cols = [c for c in meta['preview_cols'] if matched_rows and c in matched_rows[0]] or list(all_rows[0].keys())[:8]
        note = (
            f'Showing {len(matched_rows)} matching row(s) filtered from the latest balanced 25-row sample CSV ({today_iso}).'
            if exact_hit
            else f'Showing preview rows from the parent multi-source sample CSV ({today_iso}). Use the pre-filtered input payload below on Apify to pull dedicated records exclusively from {dp["authority"]}.'
        )
        inp_json = json.dumps(dp['sample_input'], indent=2)
        curl_snip = (
            f'curl -X POST "https://api.apify.com/v2/acts/{APIFY_USER}~{slug}/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \\\n'
            f'  -H "Content-Type: application/json" \\\n'
            f'  -d \'{json.dumps(dp["sample_input"])}\''
        )
        peers = [p for p in DATASET_PAGES if p['actor'] == slug and p['slug'] != dp['slug']][:8]
        peer_html = ''.join(
            f'<a class="pill" href="../{esc(p["slug"])}/"><strong>{esc(p["h1"])}</strong><small>{esc(p["authority"])}</small></a>'
            for p in peers
        )
        faqs = [
            (f'Where does this {dp["h1"]} data come from?', f'Records are extracted directly from {dp["authority"]} with no middleman scraping caches, zero API keys, and explicit dataLicense attribution ({meta["license_name"]}).'),
            ('How do I automate daily or weekly CSV/Slack updates?', f'Add "onlyNewSinceLastRun": true to the JSON payload above and run {APIFY_USER}/{slug} on Apify Schedules, Make.com, n8n, or Clay HTTP API. Unchanged rows incur zero result-item charges.'),
        ]
        body = f"""
    <div class="crumb"><a href="../../index.html">Catalog</a> / <a href="../../actors/{esc(slug)}/">{esc(cfg['title'])}</a> / {esc(dp['h1'])}</div>
    <div class="actor-hero">
      <img src="../../icons/{esc(slug)}.png" alt="{esc(dp['h1'])} icon" width="76" height="76">
      <div style="flex:1;min-width:260px">
        <div class="badges" style="margin-bottom:8px">
          <span class="badge region">{esc(meta['region'])}</span>
          <span class="badge">{esc(dp['authority'])}</span>
          <span class="badge price">${cfg['result_tiers_usd']['FREE']*1000:.2f} → ${cfg['result_tiers_usd']['GOLD']*1000:.2f} / 1k</span>
        </div>
        <h1>{esc(dp['h1'])}</h1>
        <p class="sub" style="margin-bottom:14px">{esc(dp['desc'])}</p>
        <div class="actions" style="padding-top:0">
          <a class="btn primary" href="{esc(apify_url)}" target="_blank" rel="noopener">Run Filtered Export on Apify ↗</a>
          <a class="btn" href="../../actors/{esc(slug)}/">Full Actor Docs</a>
          <a class="btn" href="../../samples/{esc(meta['sample'])}" download>Download Sample CSV</a>
        </div>
      </div>
    </div>

    <section>
      <h2>Live Sample Rows ({esc(today_iso)})</h2>
      <p class="sub">{esc(note)}</p>
      {render_table(cols, matched_rows, limit=12)}
    </section>

    <section>
      <h2>Pre-Filtered Apify Run Input</h2>
      <p class="sub">Paste this JSON input directly into <a href="{esc(apify_url)}" target="_blank" rel="noopener"><code>{APIFY_USER}/{esc(slug)}</code></a> (raise <code>maxItems</code> up to 5,000 for bulk lists):</p>
      {code_block(inp_json)}
      <h3>Direct cURL / Clay HTTP Request</h3>
      {code_block(curl_snip)}
    </section>

    <section>
      <h2>FAQ</h2>
      {''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in faqs)}
    </section>

    {f'<section><h2>More Feeds in This Actor</h2><div class="pill-grid">{peer_html}</div></section>' if peer_html else ''}
"""
        json_lds = [
            {
                '@context': 'https://schema.org',
                '@type': 'Dataset',
                'name': dp['h1'],
                'description': dp['desc'],
                'url': canonical,
                'sameAs': apify_url,
                'isPartOf': parent_url,
                'license': meta['license_url'],
                'isAccessibleForFree': True,
                'dateModified': today_iso,
                'creator': {'@type': 'Organization', 'name': dp['authority']},
                'publisher': {
                '@type': 'Organization',
                'name': 'skybullet',
                'url': f'https://apify.com/{APIFY_USER}',
                'sameAs': [f'https://apify.com/{APIFY_USER}', GITHUB_BASE],
            },
                'distribution': [
                    {'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': csv_url, 'name': f'{dp["slug"]} sample CSV'},
                ],
            },
            {
                '@context': 'https://schema.org',
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Catalog', 'item': f'{SITE_BASE}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': cfg['title'], 'item': parent_url},
                    {'@type': 'ListItem', 'position': 3, 'name': dp['h1'], 'item': canonical},
                ],
            },
            {
                '@context': 'https://schema.org',
                '@type': 'FAQPage',
                'mainEntity': [
                    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                    for q, a in faqs
                ],
            },
        ]
        write_text(
            SITE_DIR / 'datasets' / dp['slug'] / 'index.html',
            page_shell(
                title=f'{dp["title"]} | skybullet',
                desc=dp['desc'],
                canonical=canonical,
                body=body,
                json_lds=json_lds,
                updated_iso=today_iso,
                depth=2,
                og_image=f'{SITE_BASE}/icons/{slug}.png',
            ),
        )
        sitemap_urls.append((canonical, today_iso, '0.7'))
        llms_lines.append(f'- [{dp["h1"]}]({canonical}) — via `{APIFY_USER}/{slug}`')

    # 3. Build homepage `/`
    cards_html: list[str] = []
    for cfg in catalog:
        slug = cfg['slug']
        meta = ACTOR_META[slug]
        apify_url = f'https://apify.com/{APIFY_USER}/{slug}'
        free_1k = cfg['result_tiers_usd']['FREE'] * 1000
        gold_1k = cfg['result_tiers_usd']['GOLD'] * 1000
        start_fee = float(cfg['start_price_usd'])
        s_blob = f'{slug} {cfg["title"]} {cfg["description"]} {meta["region"]} {meta["badge"]} {" ".join(meta["keywords"])}'.lower()
        cards_html.append(f"""
      <article class="card" data-search="{esc(s_blob)}">
        <div class="card-head">
          <img src="icons/{esc(slug)}.png" alt="{esc(cfg['title'])} icon" width="54" height="54" loading="lazy">
          <div>
            <h2><a href="actors/{esc(slug)}/">{esc(cfg['title'])}</a></h2>
            <div class="badges" style="margin-top:6px">
              <span class="badge region">{esc(meta['region'])}</span>
              <span class="badge price">${free_1k:.2f}→${gold_1k:.2f}/1k (+${start_fee:.3f})</span>
            </div>
          </div>
        </div>
        <p>{esc(cfg['description'])}</p>
        <div class="actions">
          <a class="btn primary" href="{esc(apify_url)}" target="_blank" rel="noopener">Apify Store ↗</a>
          <a class="btn" href="actors/{esc(slug)}/">Live Preview</a>
          <a class="btn" href="samples/{esc(meta['sample'])}" download>CSV</a>
        </div>
      </article>""")

    pills_html = ''.join(
        f'<a class="pill" data-search="{esc((dp["h1"] + " " + dp["desc"] + " " + dp["authority"]).lower())}" href="datasets/{esc(dp["slug"])}/">'
        f'<strong>{esc(dp["h1"])}</strong><small>{esc(dp["authority"])}</small></a>'
        for dp in DATASET_PAGES
    )
    all_mcp_tools = ','.join(['fetch-actor-details', *(f'{APIFY_USER}/{c["slug"]}' for c in catalog)])
    all_mcp_json = json.dumps({'mcpServers': {'skybullet-open-data': {'url': f'https://mcp.apify.com/?tools={all_mcp_tools}'}}}, indent=2)

    n8n_items = [
        ('high-value-building-permits-to-slack-sheets.json', 'Daily $250k+ US & Canada Building Permits → Sheets & $1M+ Slack Alerts'),
        ('us-contractor-bond-cancellation-alerts.json', 'Daily US Contractor Bond Cancellation & Suspension Alerts → Slack'),
        ('us-federal-expiring-recompetes-tracker.json', 'Weekly US Federal Expiring Recompetes (180d, NAICS 541512) → Sheets & Slack'),
        ('fda-cpsc-class1-recall-alerts.json', 'Daily FDA Class I & CPSC Fire/Safety Recalls → Sheets & Slack'),
        ('ca-municipal-rfp-addendum-alerts.json', 'Daily Canadian Municipal RFPs & Addendums (55 Portals) → Sheets & Slack'),
        ('health-canada-noc-approval-alerts.json', 'Daily Health Canada NOC Drug Approvals & CTDB Matches → Sheets & Slack'),
        ('ca-business-grants-closing-alerts.json', 'Weekly Canadian Business Grants Closing in 14 Days → Sheets & Slack'),
        ('ca-contractors-rbq-rena-alerts.json', 'Daily Quebec RBQ, RENA Debarments & Toronto Contractor Alerts → Sheets & Slack'),
    ]
    n8n_html = ''.join(
        f'<a class="pill" href="n8n/{esc(f)}" download><strong>{esc(label)}</strong><small>Zero-dependency built-in n8n nodes · delta mode enabled</small></a>'
        for f, label in n8n_items
    )

    # 2b. Build 4 integration & workflow guide pages
    all_actor_links_html = ''.join(
        f'<a class="pill" href="../../actors/{esc(c["slug"])}/"><strong>{esc(c["title"])}</strong>'
        f'<small>{esc(ACTOR_META[c["slug"]]["region"])} · ${c["result_tiers_usd"]["FREE"]*1000:.2f}→${c["result_tiers_usd"]["GOLD"]*1000:.2f}/1k</small></a>'
        for c in catalog
    )
    guide_n8n_links_html = ''.join(
        f'<a class="pill" href="../../n8n/{esc(f)}" download><strong>{esc(label)}</strong><small>Download n8n JSON blueprint</small></a>'
        for f, label in n8n_items
    )
    clay_curl = (
        f'curl -X POST "https://api.apify.com/v2/acts/{APIFY_USER}~na-building-permits-radar/run-sync-get-dataset-items?token=YOUR_APIFY_TOKEN" \\\n'
        '  -H "Content-Type: application/json" \\\n'
        '  -d \'{"sources": ["us_austin", "us_los_angeles"], "minValuation": 100000, "maxItems": 100, "onlyNewSinceLastRun": true}\''
    )
    delta_json = json.dumps(
        {
            'sources': ['us_wa_bond_alerts'],
            'mode': 'flagged_enforcement',
            'maxItems': 100,
            'onlyNewSinceLastRun': True,
            'stateKey': 'prod-wa-bond-alerts-daily',
        },
        indent=2,
    )
    guide_pages: list[dict[str, Any]] = [
        {
            'slug': 'mcp-server-claude-cursor',
            'title': 'Connect US & Canada Open-Data Scrapers to Claude, Cursor & Windsurf via Apify MCP',
            'seo_title': 'Apify MCP Setup Guide — Claude, Cursor & Windsurf',
            'desc': 'Connect all 8 zero-API-key skybullet public-data Actors (permits, contractors, surety bonds, USAspending recompetes, recalls, RFPs & grants) to Claude, Cursor, and Windsurf using mcp.apify.com.',
            'badge': 'MCP & AI Agents',
            'body_html': (
                f'<section><h2>1. Drop-In Combined <code>.mcp.json</code> (All 8 Actors)</h2>'
                f'<p class="sub">Paste into Claude Desktop, Cursor (<code>.cursor/mcp.json</code>), or Windsurf to query official US &amp; Canadian registries mid-conversation. Discovery manifest: <a href="../../.well-known/mcp.json"><code>/.well-known/mcp.json</code></a>.</p>'
                f'{code_block(all_mcp_json)}</section>'
                '<section><h2>2. Example Agent Prompts</h2>'
                '<div class="pill-grid">'
                '<div class="pill"><strong>Solar &amp; EV Building Permits</strong><small>"Pull 20 recent Los Angeles LADBS solar or EV permits over $75k and summarize addresses and valuations."</small></div>'
                '<div class="pill"><strong>Bond Cancellation Outreach</strong><small>"Check WA L&amp;I cancelled surety bonds and Oregon CCB bonded contractors expiring within 60 days."</small></div>'
                '<div class="pill"><strong>Federal Capture Research</strong><small>"Find USAspending NAICS 541512 IT contracts over $250k expiring in the next 180 days."</small></div>'
                '<div class="pill"><strong>Supplier Recall Screening</strong><small>"Search openFDA, USDA FSIS, and CFIA Canada recalls for any ongoing Class I alerts this week."</small></div>'
                '</div></section>'
            ),
            'faqs': [
                ('Do I need individual government API keys for MCP?', 'No. Every Actor queries official US and Canadian open-data endpoints with zero third-party keys — only your Apify MCP authorization is needed.'),
                ('Can I load just one Actor instead of all eight?', 'Yes. Each Actor page lists its single-tool mcp.apify.com URL containing only fetch-actor-details and that specific Actor ID.'),
            ],
        },
        {
            'slug': 'n8n-public-data-alerts',
            'title': '8 Zero-Dependency n8n Delta-Alert Blueprints for Public Registries',
            'seo_title': '8 Free n8n Public-Data Alert Blueprints (Delta Mode)',
            'desc': 'Download 8 ready-to-import n8n workflow JSONs covering building permits, contractor bonds, USAspending recompetes, FDA/CPSC recalls, bids&tenders RFPs, Health Canada NOCs, grants & RBQ/RENA.',
            'badge': 'n8n Automation',
            'body_html': (
                f'<section><h2>Download All 8 Blueprints</h2>'
                f'<p class="sub">Built with native n8n nodes (<code>Schedule Trigger</code>, <code>HTTP Request</code>, <code>Google Sheets</code>) — no community node install required. Every template sets <code>onlyNewSinceLastRun: true</code>.</p>'
                f'<div class="pill-grid">{guide_n8n_links_html}</div></section>'
                '<section><h2>2-Minute Import Checklist</h2>'
                '<ol style="color:var(--muted);padding-left:20px">'
                '<li>In n8n, open <strong>Workflows → Import from File</strong> and select any JSON blueprint above.</li>'
                '<li>Replace <code>YOUR_APIFY_TOKEN</code> in the HTTP Request Authorization header.</li>'
                '<li>Add your Google Sheet ID and Slack Incoming Webhook URL, run <strong>Test workflow</strong>, then toggle <strong>Active</strong>.</li>'
                '</ol></section>'
            ),
            'faqs': [
                ('Do these n8n templates bill when no new records appear?', 'No. With onlyNewSinceLastRun enabled, unchanged records are skipped with zero result-item charges — only the $0.005 run-start event fires.'),
                ('Can I switch any schedule from daily to hourly or weekly?', 'Yes. Edit the Schedule Trigger node interval in n8n without changing the Apify payload or stateKey.'),
            ],
        },
        {
            'slug': 'clay-lead-enrichment',
            'title': 'Enrich Clay.com Tables with Building Permits, Contractor Phones & Surety Bonds',
            'seo_title': 'Clay.com Lead Enrichment Guide — Permits & Contractors API',
            'desc': 'Use Clay HTTP API columns to stream Austin contractor phone numbers, LA solar/EV building permits, WA cancelled surety bonds, and OR CCB bonded/GL-insured contractors straight from Apify.',
            'badge': 'Clay & GTM Engineering',
            'body_html': (
                f'<section><h2>Direct Clay HTTP API Request</h2>'
                f'<p class="sub">Configure a Clay <strong>HTTP API</strong> action with <code>POST</code> to any Actor&rsquo;s <code>run-sync-get-dataset-items</code> endpoint to return clean JSON rows ready for waterfall enrichment.</p>'
                f'{code_block(clay_curl)}</section>'
                '<section><h2>Highest-Converting B2B Trigger Tables</h2>'
                '<div class="pill-grid">'
                '<div class="pill"><strong>Austin Contractor Phones</strong><small>na-building-permits-radar · Pull contractorName &amp; contractorPhone on new $100k+ permits.</small></div>'
                '<div class="pill"><strong>WA Surety Bond Alerts</strong><small>us-contractors-license-radar · Target contractors immediately after bond cancellation or impairment.</small></div>'
                '<div class="pill"><strong>Oregon CCB Bond + GL</strong><small>us-contractors-license-radar · Pre-qualify trades carrying verified $1M+ GL insurance policies.</small></div>'
                '<div class="pill"><strong>Texas DIR IT Contacts</strong><small>us-federal-contract-awards-radar · Extract vendor &amp; agency emails on active IT cooperative contracts.</small></div>'
                '</div></section>'
            ),
            'faqs': [
                ('Does Clay need a proxy or scraper token besides Apify?', 'No. Pass only your Apify API token via query parameter or Bearer header; all government open-data endpoints are queried directly with zero proxy surcharges.'),
                ('Are consumer emails scrubbed before CRM import?', 'Yes. Personal webmail domains (gmail, yahoo, hotmail, outlook, icloud) are automatically scrubbed for PIPEDA-friendly B2B outreach.'),
            ],
        },
        {
            'slug': 'delta-mode-zero-duplicate-alerts',
            'title': 'Scheduled Delta Mode: Zero-Duplicate Public-Data Monitoring on Apify',
            'seo_title': 'Apify Delta Mode Guide — Zero-Duplicate Public Data Alerts',
            'desc': 'How onlyNewSinceLastRun and named stateKey KV persistence eliminate duplicate rows and cut recurring Pay-Per-Event costs across all 8 skybullet Actors.',
            'badge': 'Cost Optimization',
            'body_html': (
                f'<section><h2>Enable Delta Mode on Any Actor</h2>'
                f'<p class="sub">Pass <code>onlyNewSinceLastRun: true</code> together with a stable <code>stateKey</code> to persist record fingerprints in Apify Key-Value Store between scheduled runs.</p>'
                f'{code_block(delta_json)}</section>'
                '<section><h2>Why It Matters for Cost &amp; Signal Quality</h2>'
                '<ul style="color:var(--muted);padding-left:20px">'
                '<li><strong>Zero duplicate billing:</strong> Unchanged permits, licences, grants, recalls, and awards incur <code>$0</code> in <code>result-item</code> events.</li>'
                '<li><strong>Change detection where it counts:</strong> Municipal bids track <code>addendumsCount</code> and <code>closingAt</code>, so amended tenders automatically re-emit.</li>'
                '<li><strong>Isolated pipelines:</strong> Use distinct <code>stateKey</code> values (e.g., <code>austin-solar-daily</code> vs <code>toronto-commercial-weekly</code>) to run multiple schedules on the same Actor without collisions.</li>'
                '</ul></section>'
            ),
            'faqs': [
                ('What happens if a second scheduled run finds zero new records?', 'The dataset returns 0 rows, zero result-item charges occur, and only the $0.005 apify-actor-start fee applies.'),
                ('How do I reset delta history and replay all records?', 'Either change stateKey to a fresh string or run once with onlyNewSinceLastRun set to false.'),
            ],
        },
    ]

    llms_lines.extend(['', '## Integration & Automation Guides'])
    llms_full.extend(['', '## Integration & Automation Guides'])
    for gp in guide_pages:
        g_canonical = f'{SITE_BASE}/guides/{gp["slug"]}/'
        g_faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in gp['faqs'])
        other_guides = ''.join(
            f'<a class="pill" href="../{esc(og["slug"])}/"><strong>{esc(og["seo_title"])}</strong><small>{esc(og["badge"])}</small></a>'
            for og in guide_pages
            if og['slug'] != gp['slug']
        )
        g_body = f"""
    <div class="crumb"><a href="../../index.html">Catalog</a> / <a href="../../index.html#guides">Guides</a> / {esc(gp['seo_title'])}</div>
    <div class="hero" style="text-align:left;max-width:none;margin-bottom:24px">
      <div class="badges" style="margin-bottom:10px">
        <span class="badge region">{esc(gp['badge'])}</span>
        <span class="badge">Updated {esc(today_iso)}</span>
      </div>
      <h1 style="font-size:clamp(1.55rem,2.8vw,2.2rem)">{esc(gp['title'])}</h1>
      <p style="margin-bottom:0">{esc(gp['desc'])}</p>
    </div>
    {gp['body_html']}
    <section>
      <h2>All 8 Compatible Apify Store Actors</h2>
      <div class="pill-grid">{all_actor_links_html}</div>
    </section>
    <section>
      <h2>FAQ</h2>
      {g_faq_html}
    </section>
    <section>
      <h2>More Integration Guides</h2>
      <div class="pill-grid">{other_guides}</div>
    </section>
"""
        g_lds = [
            {
                '@context': 'https://schema.org',
                '@type': 'TechArticle',
                'headline': gp['title'],
                'description': gp['desc'],
                'url': g_canonical,
                'datePublished': today_iso,
                'dateModified': today_iso,
                'author': {'@type': 'Organization', 'name': 'skybullet', 'url': f'https://apify.com/{APIFY_USER}'},
                'publisher': {'@type': 'Organization', 'name': 'skybullet', 'url': f'https://apify.com/{APIFY_USER}'},
            },
            {
                '@context': 'https://schema.org',
                '@type': 'BreadcrumbList',
                'itemListElement': [
                    {'@type': 'ListItem', 'position': 1, 'name': 'Catalog', 'item': f'{SITE_BASE}/'},
                    {'@type': 'ListItem', 'position': 2, 'name': gp['seo_title'], 'item': g_canonical},
                ],
            },
            {
                '@context': 'https://schema.org',
                '@type': 'FAQPage',
                'mainEntity': [
                    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                    for q, a in gp['faqs']
                ],
            },
        ]
        write_text(
            SITE_DIR / 'guides' / gp['slug'] / 'index.html',
            page_shell(
                title=f'{gp["seo_title"]} | skybullet',
                desc=gp['desc'],
                canonical=g_canonical,
                body=g_body,
                json_lds=g_lds,
                updated_iso=today_iso,
                depth=2,
            ),
        )
        sitemap_urls.append((g_canonical, today_iso, '0.8'))
        llms_lines.append(f'- [{gp["title"]}]({g_canonical}) — {gp["desc"]}')
        llms_full.append(f'- [{gp["title"]}]({g_canonical}) — {gp["desc"]}')

    guides_html = ''.join(
        f'<a class="pill" href="guides/{esc(gp["slug"])}/"><strong>{esc(gp["seo_title"])}</strong><small>{esc(gp["badge"])} · {esc(gp["desc"][:110])}…</small></a>'
        for gp in guide_pages
    )

    home_body = f"""
    <div class="hero">
      <h1>Official US &amp; Canada Open-Data Scrapers, APIs &amp; MCP Servers</h1>
      <p>8 lightweight (256–512 MB) pure-HTTP, zero-API-key Pay-Per-Event Apify Actors exporting building permits, licensed &amp; bonded contractors, surety bond cancellations, USAspending federal awards &amp; recompetes, FDA/CPSC/USDA/CFIA recalls, municipal RFPs, grants &amp; Health Canada approvals.</p>
      <input id="catalog-search" class="search-bar" type="search" placeholder="Filter actors, cities, states, agencies (e.g. Austin, RBQ, WA L&amp;I, USAspending, openFDA)…" aria-label="Filter datasets">
      <div class="stats">
        <div class="stat"><strong>8</strong><span>Apify PPE Actors</span></div>
        <div class="stat"><strong>{len(task_specs)}</strong><span>1-Click Apify Tasks</span></div>
        <div class="stat"><strong>{len(DATASET_PAGES)}</strong><span>Registry &amp; City Feeds</span></div>
        <div class="stat"><strong>500k+</strong><span>Official Records Indexed</span></div>
        <div class="stat"><strong>$0</strong><span>API Keys or Proxies</span></div>
        <div class="stat"><strong>{esc(today_iso)}</strong><span>Last Auto-Refresh</span></div>
      </div>
    </div>

    <section id="actors">
      <h2>Production Apify Store Actors</h2>
      <p class="sub">Every Actor outputs JSON, CSV, Excel, Parquet, REST API, and MCP with 1:1 Pay-Per-Event billing and scheduled delta alerts (<code>$0</code> on unchanged rows).</p>
      <div class="grid">{''.join(cards_html)}</div>
    </section>

    <section id="datasets">
      <h2>Direct City, State &amp; Agency Feed Guides ({len(DATASET_PAGES)})</h2>
      <p class="sub">Pre-filtered JSON payloads, cURL/Clay commands, and live sample previews for each underlying government registry.</p>
      <div class="pill-grid">{pills_html}</div>
    </section>

    <section id="mcp">
      <h2>Connect All 8 Actors via Apify MCP (Claude, Cursor, Windsurf)</h2>
      <p class="sub">Drop into <code>.mcp.json</code> to let your AI agent query live permits, contractor licences/bonds, federal recompetes, and regulatory recalls autonomously.</p>
      {code_block(all_mcp_json)}
    </section>

    <section id="n8n">
      <h2>Free Ready-to-Import n8n Delta-Alert Templates (8)</h2>
      <div class="pill-grid">{n8n_html}</div>
    </section>

    <section id="guides">
      <h2>Integration &amp; Automation Guides ({len(guide_pages)})</h2>
      <p class="sub">Step-by-step setup guides for MCP AI agents, n8n, Clay.com, and zero-duplicate delta monitoring — plus <a href="mcp.json"><code>mcp.json</code></a> and <a href="feed.xml"><code>feed.xml</code></a>.</p>
      <div class="pill-grid">{guides_html}</div>
    </section>
"""
    home_ld = [
        {
            '@context': 'https://schema.org',
            '@type': 'DataCatalog',
            'name': 'skybullet North American & Regulatory Open-Data APIs',
            'description': 'Auto-refreshed catalog of 8 Pay-Per-Event Apify Actors & MCP servers wrapping official US and Canadian public registries.',
            'url': f'{SITE_BASE}/',
            'dateModified': today_iso,
            'publisher': {
                '@type': 'Organization',
                'name': 'skybullet',
                'url': f'https://apify.com/{APIFY_USER}',
                'sameAs': [f'https://apify.com/{APIFY_USER}', GITHUB_BASE],
            },
            'dataset': [
                {'@type': 'Dataset', 'name': c['title'], 'description': c['seo_description'], 'url': f'{SITE_BASE}/actors/{c["slug"]}/'}
                for c in catalog
            ],
        }
    ]
    write_text(
        SITE_DIR / 'index.html',
        page_shell(
            title='US & Canada Open-Data Scrapers, APIs & MCP Servers | skybullet on Apify',
            desc='Live JSON, CSV & MCP APIs for US & Canada building permits, WA L&I / OR CCB / TX TDLR / RBQ contractors, USAspending federal recompetes, FDA/CPSC recalls, municipal RFPs & grants.',
            canonical=f'{SITE_BASE}/',
            body=home_body,
            json_lds=home_ld,
            updated_iso=today_iso,
            depth=0,
        ),
    )
    sitemap_urls.insert(0, (f'{SITE_BASE}/', today_iso, '1.0'))

    if task_specs:
        llms_lines.extend(['', '## 1-Click Published Apify Store Tasks (AI & Search Landing Pages)'])
        llms_full.extend(['', '## 1-Click Published Apify Store Tasks'])
        for ts in task_specs:
            t_url = f'https://apify.com/{APIFY_USER}/{ts["actor"]}/examples/{ts["name"]}'
            llms_lines.append(f'- [{ts["title"]}]({t_url}) — {ts["seoDescription"]}')
            llms_full.append(f'- [{ts["title"]}]({t_url}) (`{APIFY_USER}/{ts["actor"]}`) — {ts["seoDescription"]}')

    # 4. Write sitemap.xml, feed.xml (RSS 2.0), robots.txt, IndexNow key, llms.txt, llms-full.txt
    sm_entries = '\n'.join(
        f'  <url><loc>{esc(u)}</loc><lastmod>{lm}</lastmod><changefreq>weekly</changefreq><priority>{pr}</priority></url>'
        for u, lm, pr in sitemap_urls
    )
    write_text(
        SITE_DIR / 'sitemap.xml',
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{sm_entries}\n'
        '</urlset>\n',
    )
    rss_pub = format_datetime(now)
    rss_items: list[str] = []
    for cfg in catalog:
        s_url = f'{SITE_BASE}/actors/{cfg["slug"]}/'
        rss_items.append(
            f'    <item>\n'
            f'      <title>{esc(cfg["title"])}</title>\n'
            f'      <link>{esc(s_url)}</link>\n'
            f'      <guid isPermaLink="false">{esc(s_url)}#{today_iso}</guid>\n'
            f'      <pubDate>{rss_pub}</pubDate>\n'
            f'      <description>{esc(cfg["seo_description"])}</description>\n'
            f'    </item>'
        )
    for gp in guide_pages:
        g_url = f'{SITE_BASE}/guides/{gp["slug"]}/'
        rss_items.append(
            f'    <item>\n'
            f'      <title>{esc(gp["title"])}</title>\n'
            f'      <link>{esc(g_url)}</link>\n'
            f'      <guid isPermaLink="false">{esc(g_url)}#{today_iso}</guid>\n'
            f'      <pubDate>{rss_pub}</pubDate>\n'
            f'      <description>{esc(gp["desc"])}</description>\n'
            f'    </item>'
        )
    write_text(
        SITE_DIR / 'feed.xml',
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        '  <channel>\n'
        '    <title>skybullet North American &amp; Regulatory Open-Data APIs</title>\n'
        f'    <link>{SITE_BASE}/</link>\n'
        f'    <atom:link href="{SITE_BASE}/feed.xml" rel="self" type="application/rss+xml"/>\n'
        '    <description>Auto-refreshed catalog of 8 Pay-Per-Event Apify Actors, 8 n8n blueprints, MCP servers, and integration guides for official US and Canadian public registries.</description>\n'
        '    <language>en-us</language>\n'
        f'    <lastBuildDate>{rss_pub}</lastBuildDate>\n'
        + '\n'.join(rss_items) + '\n'
        '  </channel>\n'
        '</rss>\n',
    )
    write_text(
        SITE_DIR / 'robots.txt',
        'User-agent: *\nAllow: /\n\n'
        f'Sitemap: {SITE_BASE}/sitemap.xml\n',
    )
    write_text(SITE_DIR / f'{INDEXNOW_KEY}.txt', INDEXNOW_KEY)
    write_text(SITE_DIR / 'llms.txt', '\n'.join(llms_lines) + '\n')
    write_text(SITE_DIR / 'llms-full.txt', '\n'.join(llms_full) + '\n')
    print(f'Built static SEO site in {SITE_DIR}: {len(sitemap_urls)} HTML pages (1 home + {len(catalog)} actors + {len(DATASET_PAGES)} dataset pages + {len(guide_pages)} guides), {len(task_specs)} linked Apify Tasks, feed.xml, mcp.json, .well-known/mcp.json, IndexNow key, sitemap.xml, robots.txt, llms.txt, llms-full.txt')


if __name__ == '__main__':
    main()
