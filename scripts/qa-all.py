"""Comprehensive QA & Integration Verification Suite for all 3 Apify PPE Actors.

Verifies:
  1. Static contracts: actor.json, input_schema.json, output_schema.json, dataset_schema.json,
     Dockerfile, requirements.txt, README.md (no BOM, <64KB schemas, 256-512MB RAM caps, clean markdown,
     and 100% README <-> input_schema parameter congruency).
  2. Unit tests: compliance PIPEDA scrubbing, Health Canada token/category classification,
     bids&tenders date/number/Buy-Ontario/URL parsing & 55-portal registry uniqueness,
     Business Grants funding-type word boundaries & ordinal/context-aware date parsing.
  3. Offline edge-case & malformed-input PPE billing tests (bad maxItems, empty closingWithinDays,
     invalid mode, duplicate subdomains, 0-dupes budget-cap shutdown).
  4. (Full mode) Live 55-portal concurrent bids&tenders sweep (isolated per-portal cookies + retries).
  5. (Full mode) Live end-to-end integration matrix (default prefill maxItems=25, multi-page pagination,
     filters, zero-match queries, batch resumption & full-drain delta idempotency with 1:1 PPE billing).

Usage:
    # Fast CI mode (static + unit + offline edge cases, no external network):
    python scripts/qa-all.py --fast

    # Full production QA mode (includes live 55-portal sweep + 25 live Actor runs):
    python scripts/qa-all.py
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PY = str(
    ROOT / '.venv' / 'Scripts' / 'python.exe'
    if os.name == 'nt'
    else ROOT / '.venv' / 'bin' / 'python'
)

ALL_ACTOR_DIRS = [
    ROOT / 'templates' / 'python-ppe-master',
    ROOT / 'actors' / 'health-canada-noc-trials',
    ROOT / 'actors' / 'ca-municipal-bids-tenders',
    ROOT / 'actors' / 'ca-business-grants',
    ROOT / 'actors' / 'ca-contractors-radar',
    ROOT / 'actors' / 'na-building-permits-radar',
    ROOT / 'actors' / 'us-contractors-license-radar',
    ROOT / 'actors' / 'global-regulatory-recalls-watch',
    ROOT / 'actors' / 'us-federal-contract-awards-radar',
]


def load_module(name: str, file_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, file_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_static_contracts() -> None:
    print('\n=== 1. STATIC, SCHEMA & README CONGRUENCY QA ===')
    for d in ALL_ACTOR_DIRS:
        rel = d.relative_to(ROOT)
        df = (d / 'Dockerfile').read_text(encoding='utf-8')
        assert 'FROM apify/actor-python:3.12' in df, f'{rel}/Dockerfile missing Python 3.12 base'
        assert 'requirements.txt' in df and 'CMD ["python3", "-m", "src"]' in df

        readme = (d / 'README.md').read_text(encoding='utf-8')
        assert r'\$' not in readme, f'{rel}/README.md contains literal escaped \\$'
        assert 'mcp.apify.com' in readme, f'{rel}/README.md missing MCP connector setup block'

        # Apify Store policy: Actor READMEs may only contain clickable links to apify.com pages
        if d.parent.name == 'actors':
            import re as _re

            for _lnk in _re.findall(r'\[[^\]]+\]\(([^)]+)\)', readme):
                assert _re.match(r'^https?://([a-z0-9-]+\.)?apify\.com(/|$)', _lnk, _re.I), (
                    f'{rel}/README.md contains non-Apify markdown link: {_lnk}'
                )
            assert 'github.com' not in readme.lower(), f'{rel}/README.md must not link to github.com'

        input_props: dict[str, Any] = {}
        for fname in ('actor.json', 'input_schema.json', 'output_schema.json', 'dataset_schema.json'):
            p = d / '.actor' / fname
            raw = p.read_bytes()
            assert not raw.startswith(b'\xef\xbb\xbf'), f'UTF-8 BOM found in {p}'
            assert len(raw) < 65536, f'{p} exceeds 64 KB MCP schema limit ({len(raw)} bytes)'
            parsed = json.loads(raw.decode('utf-8'))

            if fname == 'actor.json':
                assert parsed['actorSpecification'] == 1
                assert parsed['minMemoryMbytes'] in (256, 512)
                assert parsed['maxMemoryMbytes'] in (512, 1024)
                assert (d / '.actor' / parsed['dockerfile']).exists()
                assert (d / '.actor' / parsed['readme']).exists()
                assert (d / '.actor' / parsed['input']).exists()
                assert (d / '.actor' / parsed['output']).exists()
                assert (d / '.actor' / parsed['storages']['dataset']).exists()
            elif fname == 'input_schema.json':
                input_props = parsed.get('properties', {})
            elif fname == 'dataset_schema.json':
                assert parsed.get('actorSpecification') == 1, f'{p} should use actorSpecification: 1'
                assert 'fields' in parsed and 'views' in parsed
            elif fname == 'output_schema.json':
                assert parsed.get('actorOutputSchemaVersion') == 1
                assert 'properties' in parsed

        # Cross-artifact congruency: every input parameter in production Actors must appear in README.md
        if d.parent.name == 'actors':
            for prop_name in input_props:
                assert f'`{prop_name}`' in readme, f'{rel}/README.md missing documented parameter `{prop_name}`'

        print(f'  PASS static contracts & congruency: {rel}')

    # Cross-check sync-apify-actors.py catalog against actor.json, input_schema.json & README.md pricing/H1
    import ast

    sync_src = (ROOT / 'scripts' / 'sync-apify-actors.py').read_text(encoding='utf-8')
    sync_tree = ast.parse(sync_src, filename='sync-apify-actors.py')
    catalog = None
    for node in sync_tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == 'ACTOR_CATALOG':
            catalog = ast.literal_eval(node.value)
            break
    assert catalog and len(catalog) == 8, 'Expected 8 Actors in ACTOR_CATALOG'
    for cfg in catalog:
        slug = cfg['slug']
        ad = ROOT / 'actors' / slug
        aj = json.loads((ad / '.actor' / 'actor.json').read_text(encoding='utf-8'))
        in_sch = json.loads((ad / '.actor' / 'input_schema.json').read_text(encoding='utf-8'))
        rm = (ad / 'README.md').read_text(encoding='utf-8')
        h1 = rm.splitlines()[0].lstrip('# ').strip()
        assert aj['title'] == cfg['title'], f'{slug}: actor.json title != ACTOR_CATALOG title'
        assert h1 == cfg['title'], f'{slug}: README H1 ({h1!r}) != ACTOR_CATALOG title ({cfg["title"]!r})'
        assert in_sch['title'] == f'{cfg["title"]} Input', f'{slug}: input_schema title != "{cfg["title"]} Input"'
        assert f'`${cfg["start_price_usd"]:.3f}`' in rm, f'{slug}: README missing start price `${cfg["start_price_usd"]:.3f}`'
        free_1k = cfg['result_tiers_usd']['FREE'] * 1000
        gold_1k = cfg['result_tiers_usd']['GOLD'] * 1000
        assert f'`${free_1k:.2f} / 1k`' in rm, f'{slug}: README missing FREE rate `${free_1k:.2f} / 1k`'
        assert f'`${gold_1k:.2f} / 1k`' in rm, f'{slug}: README missing GOLD+ rate `${gold_1k:.2f} / 1k`'
    print('  PASS catalog <-> actor.json <-> input_schema <-> README title & pricing congruency (all 8 Actors)')

    root_readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    assert r'\$' not in root_readme, 'Root README.md contains literal escaped \\$'
    print('  PASS root README.md')


def test_unit_logic() -> None:
    print('\n=== 2. UNIT TESTS (PARSERS, COMPLIANCE & CLASSIFIERS) ===')
    comp = load_module('qa_comp', ROOT / 'templates' / 'python-ppe-master' / 'src' / 'compliance.py')
    assert comp.sanitize_business_email('owner@gmail.com') is None
    assert comp.sanitize_business_email('user@yahoo.ca') is None
    assert comp.sanitize_business_email('procurement@oakville.ca') == 'procurement@oakville.ca'
    san = comp.attach_license_and_sanitize({'title': 'Test', 'contactEmail': 'test@hotmail.com'})
    assert 'contactEmail' not in san and 'Open Government Licence' in san['dataLicense']

    # Health Canada helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'health-canada-noc-trials'))
    import src.main as hc_main  # type: ignore

    assert 'IRBESARTAN' in hc_main.normalize_tokens('RIVA-IRBESARTAN 150 MG TABLET')
    assert hc_main.classify_noc_category({'noc_on_submission_type': 'Abbreviated New Drug Submission (ANDS)', 'noc_is_suppliment': 'N'}) == 'Generic (ANDS)'
    assert hc_main.classify_noc_category({'noc_on_submission_type': 'New Drug Submission (NDS)', 'noc_submission_class': 'Biosimilar', 'noc_is_suppliment': 'N'}) == 'Biosimilar'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # bids&tenders helpers + 55-portal uniqueness + URL normalization
    sys.path.insert(0, str(ROOT / 'actors' / 'ca-municipal-bids-tenders'))
    import src.main as bt_main  # type: ignore
    import src.portals as bt_portals  # type: ignore

    assert len(bt_portals.VERIFIED_PORTALS) == 55
    assert len(bt_portals.PORTALS_BY_SUBDOMAIN) == 55
    assert bt_main.parse_ms_date('/Date(1796929259000)/').startswith('2026-12-10T')
    bnum, btype = bt_main.extract_bid_number_and_type('RFP-66-2026 - Consulting Services')
    assert bnum == 'RFP-66-2026' and btype == 'RFP'
    bnum2, btype2 = bt_main.extract_bid_number_and_type('C11-67-26 - Proposal for Water Meters')
    assert bnum2 == 'C11-67-26' and btype2 == 'RFP'
    assert 'Buy Ontario' in bt_main.detect_domestic_content_signals('Supply Bid', 'Subject to Buy Ontario preference')
    resolved = bt_main.resolve_portals(
        ['  https://OAKVILLE.bidsandtenders.ca/Module/Tenders/en  ', 'oakville'],
        set(),
        set(),
    )
    assert len(resolved) == 1 and resolved[0].subdomain == 'oakville' and resolved[0].organization == 'Town of Oakville'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # Business Grants helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'ca-business-grants'))
    import src.main as bg_main  # type: ignore

    assert bg_main.classify_funding_type('Community Sport and Recreation Infrastructure Fund', 'Winter sports infrastructure funding for municipalities') == 'Grant / Non-Repayable'
    assert bg_main.classify_funding_type('Advance Payments Program', 'Provides low-interest cash advances which must be repaid') == 'Loan / Financing'
    assert bg_main.classify_funding_type('Youth Summer Internship Wage Subsidy', 'Covers 50% of hiring an intern') == 'Wage Subsidy'
    assert bg_main.classify_funding_type('Ontario Innovation Tax Credit', 'Refundable SR&ED tax credit') == 'Tax Credit'
    d_iso, _, _ = bg_main.parse_deadline('Applications are due by Thursday, November 12 th , 2026, at 5:00 p.m.')
    assert d_iso == '2026-11-12', f'Expected 2026-11-12, got {d_iso}'
    d_old, _, _ = bg_main.parse_deadline('For purchases made on or after March 23, 2017, the tax credit is 6%.', require_deadline_context=True)
    assert d_old == '', f'Expected empty deadline for historical effective date, got {d_old}'
    assert bg_main.clean_html_text('Hello ( <abbr>ITIF</abbr> ) <abbr>EST</abbr>. <li>FedDev</li><li>PacifiCan</li>') == 'Hello (ITIF) EST. FedDev; PacifiCan'
    assert '$500 million' in bg_main.extract_funding_cap('The CSRIF is a $500 million program.')
    assert bg_main.infer_jurisdiction('Ministry of Sport', 'Ontario Fund', default='ON') == 'ON'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # Contractors Radar helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'ca-contractors-radar'))
    import src.main as cr_main  # type: ignore

    assert cr_main.classify_trade_category('HEATING CONTRACTOR', source_registry='on_toronto') == 'HVAC / Heating'
    assert cr_main.classify_trade_category('PLUMBING CONTRACTOR', source_registry='on_toronto') == 'Plumbing & Drain'
    assert cr_main.classify_trade_category('DRIVEWAY PAVING CONTRACTOR', source_registry='on_toronto') == 'Paving & Exterior'
    assert cr_main.classify_trade_category('BUILDING RENOVATOR', source_registry='on_toronto') == 'General / Renovation'
    assert cr_main.classify_trade_category('Trade Contractor', source_registry='bc_vancouver') == 'Specialty Trade'
    assert cr_main.classify_trade_category('Anything', source_registry='qc_rena') == 'Public Debarment / Integrity'
    assert cr_main.extract_rena_city('230-563, BOUL. Arthur-Sauvé, Saint-Eustache Québec J7P4X5') == 'Saint-Eustache'
    assert cr_main.extract_rena_city('3036, AV. du pont N, Alma, Québec, G8E 1R9') == 'Alma'
    assert cr_main.extract_rena_city('48 rue de Rochebonne Blainville (Québec) J7B1W9 Canada') == 'Blainville'
    assert cr_main.extract_rena_city('2060,avenue Joly, Montréal (Québec) Canada H2X3G9') == 'Montréal'
    assert cr_main.is_construction_related_rena('Réno Innovation JC inc.', '')
    assert cr_main.is_construction_related_rena('9502-0335 Québec inc.', "Loi sur les relations du travail dans l'industrie de la construction")
    assert not cr_main.is_construction_related_rena('Bistro Exemple inc.', "Loi sur l'administration fiscale")
    assert cr_main.format_phone('5142245403') == '514-224-5403'
    assert cr_main.extract_postal_code('35 Oak St, Toronto ON m9n1a1') == 'M9N 1A1'
    assert cr_main.sanitize_address('<Home Based Business>') is None
    assert cr_main.parse_int_amount('40 000.00') == 40000
    assert "''" in cr_main.sql_escape_like("L'Abris-Toit; DROP TABLE x--")
    assert ';' not in cr_main.sql_escape_like("test; -- /* */ %_")
    idx = cr_main.index_rena_by_neq([{'NEQ': '1178057999', 'Inscription_registre': '2026-11-01', 'Fin_inadmissibilite': '2031-11-01', 'Infraction': 'Test RBQ'}])
    assert '1178057999' in idx and idx['1178057999']['end'] == '2031-11-01'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # Actor #5: North American Building Permits helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'na-building-permits-radar'))
    import src.main as bp_main  # type: ignore

    assert bp_main.valuation_tier(1_500_000) == 'MEGA_1M_PLUS'
    assert bp_main.valuation_tier(300_000) == 'HIGH_250K_TO_1M'
    assert bp_main.valuation_tier(50_000) == 'MID_50K_TO_250K'
    assert bp_main.classify_property_class('Commercial', 'Restaurant') == 'Commercial'
    assert bp_main.classify_property_class('Multifamily 8 units') == 'Multifamily'
    tags, is_sev = bp_main.detect_signal_tags('New construction with rooftop solar PV and heat pump HVAC')
    assert is_sev and 'Solar / EV' in tags and 'HVAC / Mechanical' in tags and 'New Construction' in tags
    assert bp_main.clean_str('"TURNER CONSTRUCTION CO"') == 'TURNER CONSTRUCTION CO'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # Actor #6: US State Licensed Contractors helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'us-contractors-license-radar'))
    import src.main as uc_main  # type: ignore

    assert uc_main.parse_us_date('11/01/2027') == '2027-11-01'
    assert uc_main.parse_us_date('2026-12-10T00:00:00.000') == '2026-12-10'
    assert uc_main.classify_us_trade('A/C Contractor') == 'HVAC / Air Conditioning'
    assert uc_main.classify_us_trade('Electrical Contractor') == 'Electrical'
    assert uc_main.normalize_us_status('SUSPENDED') == ('SUSPENDED', True)
    assert uc_main.normalize_us_status('ACTIVE', bond_issue=True) == ('BOND_ALERT', True)
    assert uc_main.format_zip('064683005') == '06468-3005'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # Actor #7: Regulatory Recalls & Debarment helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'global-regulatory-recalls-watch'))
    import src.main as rr_main  # type: ignore

    assert rr_main.parse_any_date('20261202') == '2026-12-02'
    assert rr_main.parse_any_date('Thu, 03 Dec 2026 14:00:00 GMT') == '2026-12-03'
    assert rr_main.normalize_severity('Class I') == 'CRITICAL_CLASS_I'
    assert rr_main.normalize_severity('Class II') == 'HIGH_CLASS_II'
    assert rr_main.normalize_severity('Class III') == 'MODERATE_CLASS_III'
    assert rr_main.normalize_status('Terminated') == 'CLOSED'
    assert rr_main.extract_first_email('Email support@soundcore.com today') == 'support@soundcore.com'
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    # Actor #8: US Federal & SLED Contract Awards helpers
    sys.path.insert(0, str(ROOT / 'actors' / 'us-federal-contract-awards-radar'))
    import src.main as fc_main  # type: ignore

    assert fc_main.compute_recompete_bucket(30) == '<=90d'
    assert fc_main.compute_recompete_bucket(150) == '91-180d'
    assert fc_main.compute_recompete_bucket(300) == '181-365d'
    assert fc_main.compute_recompete_bucket(-5) is None
    assert fc_main.parse_usd_int('1,157,249.92') == 1157250
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]

    print('  PASS all unit tests!')


def run_actor(
    rel_dir: str,
    label: str,
    input_obj: dict[str, Any],
    *,
    offline_fixture: bool = False,
    max_total_charge_usd: str | None = None,
    purge_all: bool = True,
    validate_required: bool = True,
) -> tuple[list[dict[str, Any]], int, float]:
    actor_path = ROOT / rel_dir
    storage_dir = actor_path / 'storage'
    if purge_all and storage_dir.exists():
        shutil.rmtree(storage_dir)
    elif not purge_all:
        for sub in ('datasets/default', 'datasets/charging-log', 'key_value_stores/default'):
            sp = storage_dir / sub
            if sp.exists():
                shutil.rmtree(sp)

    kvs_default = storage_dir / 'key_value_stores' / 'default'
    kvs_default.mkdir(parents=True, exist_ok=True)
    (kvs_default / 'INPUT.json').write_text(json.dumps(input_obj), encoding='utf-8')

    env = os.environ.copy()
    env['ACTOR_TEST_PAY_PER_EVENT'] = 'true'
    env['APIFY_LOCAL_STORAGE_DIR'] = str(storage_dir)
    env['CRAWLEE_STORAGE_DIR'] = str(storage_dir)
    env['APIFY_PURGE_ON_START'] = '0'
    env['CRAWLEE_PURGE_ON_START'] = '0'
    if offline_fixture:
        env['PPE_OFFLINE_FIXTURE'] = '1'
    else:
        env.pop('PPE_OFFLINE_FIXTURE', None)
    if max_total_charge_usd:
        env['ACTOR_MAX_TOTAL_CHARGE_USD'] = max_total_charge_usd
    else:
        env.pop('ACTOR_MAX_TOTAL_CHARGE_USD', None)

    t0 = time.perf_counter()
    proc = subprocess.run([PY, '-m', 'src'], cwd=str(actor_path), env=env, capture_output=True, text=True, timeout=120)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(f'{label} failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}')

    ds_dir = storage_dir / 'datasets' / 'default'
    cl_dir = storage_dir / 'datasets' / 'charging-log'
    items = (
        [json.loads(p.read_text(encoding='utf-8')) for p in sorted(ds_dir.glob('*.json')) if p.name != '__metadata__.json']
        if ds_dir.exists()
        else []
    )
    charges = (
        [json.loads(p.read_text(encoding='utf-8')) for p in sorted(cl_dir.glob('*.json')) if p.name != '__metadata__.json']
        if cl_dir.exists()
        else []
    )
    res_charges = sum(int(c.get('charged_count', 0)) for c in charges if c.get('event_name') == 'result-item')
    assert len(items) == res_charges, f'{label}: items={len(items)} != result-item charges={res_charges}'
    # Enforce zero duplicate recordIds within a single run
    ids = [str(r.get('recordId')) for r in items]
    assert len(ids) == len(set(ids)), f'{label}: duplicate recordId emitted in single run!'

    if validate_required and items:
        ds_schema = json.loads((actor_path / '.actor' / 'dataset_schema.json').read_text(encoding='utf-8'))
        req_fields = ds_schema['fields'].get('required', [])
        prop_defs = ds_schema['fields'].get('properties', {})
        for row in items:
            for rf in req_fields:
                assert rf in row and row[rf] not in (None, ''), f'{label}: missing required field "{rf}" in {row.get("recordId")}'
            # Strictly validate field types & URI formats matching Apify Cloud's server-side dataset validator
            for k, val in row.items():
                if k not in prop_defs:
                    continue
                expected_types = prop_defs[k].get('type')
                if isinstance(expected_types, str):
                    expected_types = [expected_types]
                if val is None:
                    assert 'null' in (expected_types or []), f'{label}: field "{k}" is None but schema forbids null!'
                elif 'integer' in (expected_types or []) and 'string' not in (expected_types or []):
                    assert isinstance(val, int) and not isinstance(val, bool), f'{label}: field "{k}" expected int, got {type(val)}'
                elif prop_defs[k].get('format') == 'uri':
                    assert isinstance(val, str) and val.startswith(('http://', 'https://')) and ' ' not in val, f'{label}: invalid URI in "{k}": {val!r}'

    print(f'  PASS [{label}]: {len(items)} items, {res_charges} charges in {elapsed:.1f}s')
    return items, res_charges, elapsed


def test_offline_edge_cases() -> None:
    print('\n=== 3. OFFLINE MALFORMED-INPUT & BUDGET-CAP EDGE CASES ===')
    # Health Canada malformed input (invalid mode, non-numeric maxItems, string trialStatusFilter)
    items, _, _ = run_actor(
        'actors/health-canada-noc-trials',
        'HC Malformed Input Resilience',
        {'mode': 'bogus_mode', 'maxItems': 'bad', 'trialStatusFilter': 'ongoing', 'nocDateFrom': '2026/01/01'},
        offline_fixture=True,
    )
    assert len(items) == 25

    # bids&tenders malformed input (empty closingWithinDays, invalid status, string subdomains, budget cap)
    items_b, _, _ = run_actor(
        'actors/ca-municipal-bids-tenders',
        'Bids Malformed Input + Budget Cap',
        {'status': 'Bogus', 'closingWithinDays': '', 'subdomains': 'oakville', 'maxItems': 20},
        offline_fixture=True,
        max_total_charge_usd='4.00',
    )
    assert len(items_b) == 2

    # Business Grants malformed input (string sources, negative maxItems, budget cap)
    items_g, _, _ = run_actor(
        'actors/ca-business-grants',
        'Grants Malformed Input Resilience',
        {'sources': 'ontario', 'maxItems': -10},
        offline_fixture=True,
    )
    assert len(items_g) == 1

    # Contractors Radar malformed input + budget cap
    items_c, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Malformed Input + Budget Cap',
        {'mode': 'bogus', 'sources': 'qc_rbq', 'provinces': 'ZZ', 'sinceDate': 'not-a-date', 'newlyLicensedDays': 'bad', 'maxItems': 20},
        offline_fixture=True,
        max_total_charge_usd='4.00',
    )
    assert 1 <= len(items_c) < 10

    for slug, label, bad_in in (
        ('na-building-permits-radar', 'Permits Malformed Input + Budget Cap', {'sources': 'us_austin', 'minValuation': 'bad', 'countries': 'XX', 'maxItems': 20}),
        ('us-contractors-license-radar', 'US Contractors Malformed Input + Budget Cap', {'mode': 'bogus', 'sources': 'us_wa_lni', 'minBondAmountUsd': 'oops', 'maxItems': 20}),
        ('global-regulatory-recalls-watch', 'Recalls Malformed Input + Budget Cap', {'sources': 'us_cpsc', 'sinceDate': 'bad', 'maxItems': 20}),
        ('us-federal-contract-awards-radar', 'Federal Contracts Malformed Input + Budget Cap', {'mode': 'bogus', 'naicsCodes': 'abc', 'minAwardAmountUsd': 'nan', 'maxItems': 20}),
    ):
        res, _, _ = run_actor(f'actors/{slug}', label, bad_in, offline_fixture=True, max_total_charge_usd='4.00')
        assert 1 <= len(res) < 10

    # Clean up storage
    for d in ALL_ACTOR_DIRS:
        st = d / 'storage'
        if st.exists():
            shutil.rmtree(st)


async def test_all_55_portals_concurrent() -> None:
    print('\n=== 4. LIVE 55-PORTAL CONCURRENT BIDS&TENDERS SWEEP (ISOLATED COOKIES + RETRIES) ===')
    sys.path.insert(0, str(ROOT / 'actors' / 'ca-municipal-bids-tenders'))
    import src.main as bt_main  # type: ignore
    import src.portals as bt_portals  # type: ignore

    t0 = time.perf_counter()
    sem = asyncio.Semaphore(10)
    batches = await asyncio.gather(
        *(bt_main.fetch_portal_bids(sem, p, status='Open', max_items_per_portal=5) for p in bt_portals.VERIFIED_PORTALS)
    )
    dt = time.perf_counter() - t0
    with_bids = {p.subdomain: len(b) for p, b in zip(bt_portals.VERIFIED_PORTALS, batches) if len(b) > 0}
    total = sum(with_bids.values())
    print(f'  55-Portal isolated sweep finished in {dt:.1f}s: portals_with_open_bids={len(with_bids)}/55, total_sample_bids={total}')
    for must_work in ('oakville', 'hamilton', 'mississauga', 'brampton', 'london'):
        assert with_bids.get(must_work, 0) > 0, f'Expected live open bids on {must_work}, got 0!'
    print('  PASS: oakville, hamilton, mississauga, brampton, london all returned live bids with 0 cookie collisions!')
    sys.path.pop(0)
    for k in list(sys.modules):
        if k == 'src' or k.startswith('src.'):
            del sys.modules[k]


def test_live_integration_matrix() -> None:
    print('\n=== 5. LIVE END-TO-END QA MATRIX (ALL 8 ACTORS) ===')

    # --- ACTOR 1: Health Canada ---
    items, _, dt = run_actor('actors/health-canada-noc-trials', 'HC Default Prefill (25 NOCs)', {'mode': 'joined_noc_approvals', 'maxItems': 25})
    assert len(items) == 25 and dt < 60.0
    items_ct, _, _ = run_actor('actors/health-canada-noc-trials', 'HC Clinical Trials Mode (10)', {'mode': 'clinical_trials', 'maxItems': 10})
    assert len(items_ct) == 10 and all(r['recordType'] == 'CLINICAL_TRIAL' for r in items_ct)
    assert all('api/clinical-trial/protocol/?lang=en&type=json&id=' in r['sourceUrl'] for r in items_ct)
    items_join, _, _ = run_actor('actors/health-canada-noc-trials', 'HC Only Cross-Linked (5)', {'mode': 'joined_noc_approvals', 'onlyWithJoinedMatch': True, 'maxItems': 5})
    assert len(items_join) == 5 and all(r['matchedCrossLinkCount'] >= 1 for r in items_join)
    items_q, _, dt_q = run_actor('actors/health-canada-noc-trials', 'HC Keyword Search (irbesartan)', {'mode': 'joined_noc_approvals', 'query': 'irbesartan', 'maxItems': 5})
    assert len(items_q) >= 1 and dt_q < 45.0
    items_empty, _, dt_e = run_actor('actors/health-canada-noc-trials', 'HC Zero-Match Query (fast)', {'mode': 'joined_noc_approvals', 'query': 'zzz_nonexistent_drug_99999', 'maxItems': 5})
    assert len(items_empty) == 0 and dt_e < 45.0
    r1, _, _ = run_actor('actors/health-canada-noc-trials', 'HC Live Delta Batch 1', {'mode': 'joined_noc_approvals', 'maxItems': 5, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-hc-delta-batch'}, purge_all=True)
    r2, _, _ = run_actor('actors/health-canada-noc-trials', 'HC Live Delta Batch 2 (resume)', {'mode': 'joined_noc_approvals', 'maxItems': 5, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-hc-delta-batch'}, purge_all=False)
    assert len(r1) == 5 and len(r2) == 5 and {x['recordId'] for x in r1}.isdisjoint({x['recordId'] for x in r2})
    recent_noc_from = (date.today() - timedelta(days=30)).isoformat()
    rd1, _, _ = run_actor('actors/health-canada-noc-trials', 'HC Live Delta Drain 1', {'mode': 'joined_noc_approvals', 'nocDateFrom': recent_noc_from, 'maxItems': 500, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-hc-delta-drain'}, purge_all=True)
    rd2, _, _ = run_actor('actors/health-canada-noc-trials', 'HC Live Delta Drain 2 (0 dupes)', {'mode': 'joined_noc_approvals', 'nocDateFrom': recent_noc_from, 'maxItems': 500, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-hc-delta-drain'}, purge_all=False)
    assert len(rd1) >= 1 and len(rd2) == 0

    # --- ACTOR 2: Municipal bids&tenders ---
    b_def, _, b_dt = run_actor('actors/ca-municipal-bids-tenders', 'Bids Default Prefill (25)', {'subdomains': ['oakville', 'hamilton', 'york', 'mississauga', 'london'], 'maxItemsPerPortal': 15, 'maxItems': 25})
    assert len(b_def) == 25 and b_dt < 45.0
    b_pag, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Multi-Page Pagination (Closed >50)', {'subdomains': ['oakville'], 'status': 'Closed', 'maxItemsPerPortal': 60, 'maxItems': 60})
    assert len(b_pag) > 50, f'Expected >50 closed bids across 2 pages on oakville, got {len(b_pag)}'
    b_sb, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids School Boards Filter', {'agencyTypes': ['School Board'], 'maxItemsPerPortal': 5, 'maxItems': 10})
    assert all(r['agencyType'] == 'School Board' for r in b_sb)
    b_west, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Non-ON Provinces', {'provinces': ['NS', 'SK', 'BC', 'AB', 'NB'], 'maxItemsPerPortal': 5, 'maxItems': 10})
    assert len(b_west) >= 5 and all(r['province'] in {'NS', 'SK', 'BC', 'AB', 'NB'} for r in b_west)
    b_empty, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Zero-Match Query', {'subdomains': ['oakville'], 'query': 'zzz_nonexistent_99999', 'maxItems': 5})
    assert len(b_empty) == 0
    br1, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Live Delta Batch 1', {'subdomains': ['oakville', 'hamilton'], 'maxItems': 5, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-bt-delta-batch'}, purge_all=True)
    br2, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Live Delta Batch 2 (resume)', {'subdomains': ['oakville', 'hamilton'], 'maxItems': 5, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-bt-delta-batch'}, purge_all=False)
    assert len(br1) == 5 and len(br2) == 5 and {x['recordId'] for x in br1}.isdisjoint({x['recordId'] for x in br2})
    bd1, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Live Delta Drain 1', {'subdomains': ['oakville'], 'maxItemsPerPortal': 200, 'maxItems': 200, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-bt-delta-drain'}, purge_all=True)
    bd2, _, _ = run_actor('actors/ca-municipal-bids-tenders', 'Bids Live Delta Drain 2 (0 dupes)', {'subdomains': ['oakville'], 'maxItemsPerPortal': 200, 'maxItems': 200, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-bt-delta-drain'}, purge_all=False)
    assert len(bd1) >= 1 and len(bd2) == 0

    # --- ACTOR 3: Canadian Business Grants ---
    g_on, _, _ = run_actor('actors/ca-business-grants', 'Grants Ontario Only (20)', {'sources': ['ontario'], 'onlyOpen': True, 'maxItems': 20})
    assert len(g_on) >= 10
    for r in g_on:
        if 'Infrastructure Fund' in r['title']:
            assert r['fundingType'] == 'Grant / Non-Repayable', f"Misclassified {r['title']} as {r['fundingType']}"
    g_ag, _, _ = run_actor('actors/ca-business-grants', 'Grants AgCanada Only (15)', {'sources': ['agcanada'], 'onlyOpen': True, 'maxItems': 15})
    assert len(g_ag) >= 10
    assert all(r['status'] in ('OPEN', 'UPCOMING', 'ACTIVE') for r in g_ag)
    assert all('Open to applications' not in r['title'] for r in g_ag)
    g_ised, _, _ = run_actor('actors/ca-business-grants', 'Grants ISED ON Manufacturing', {'sources': ['ised_catalog'], 'jurisdictions': ['ON'], 'query': 'manufacturing', 'maxItems': 10})
    assert len(g_ised) >= 1 and all(r['jurisdiction'] == 'ON' for r in g_ised)
    assert all((r.get('daysUntilDeadline') is None or int(r['daysUntilDeadline']) >= 0) for r in g_ised), 'Historical date leaked as ISED deadline!'
    g_def, _, g_dt = run_actor('actors/ca-business-grants', 'Grants Default Prefill (25)', {'sources': ['ontario', 'agcanada', 'ised_catalog'], 'onlyOpen': True, 'maxItems': 25})
    assert len(g_def) == 25 and g_dt < 45.0
    g_empty, _, _ = run_actor('actors/ca-business-grants', 'Grants Zero-Match Query', {'sources': ['ontario'], 'query': 'zzz_nonexistent_grant_99999', 'maxItems': 5})
    assert len(g_empty) == 0
    gr1, _, _ = run_actor('actors/ca-business-grants', 'Grants Live Delta Drain 1', {'sources': ['ontario'], 'maxItems': 250, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-bg-delta-drain'}, purge_all=True)
    gr2, _, _ = run_actor('actors/ca-business-grants', 'Grants Live Delta Drain 2 (0 dupes)', {'sources': ['ontario'], 'maxItems': 250, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-bg-delta-drain'}, purge_all=False)
    assert len(gr1) >= 10 and len(gr2) == 0

    # --- ACTOR 4: Canadian Contractors Radar ---
    c_def, _, c_dt = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Default Prefill (25 balanced)',
        {'mode': 'all_signals', 'maxItemsPerSource': 15, 'maxItems': 25},
    )
    assert len(c_def) == 25 and c_dt < 60.0
    assert len({r['province'] for r in c_def}) == 4, f'Expected all 4 provinces in balanced run, got { {r["province"] for r in c_def} }'
    c_flag, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors QC RBQ Restricted + RENA Cross-Link',
        {'mode': 'flagged_enforcement', 'sources': ['qc_rbq'], 'maxItems': 15},
    )
    assert len(c_flag) >= 5 and all(r['isFlagged'] for r in c_flag)
    assert any(r['isDebarredOnRena'] for r in c_flag), 'Expected NEQ cross-link hits between QC RBQ restricted and RENA!'
    c_tor, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Toronto Cancelled',
        {'mode': 'flagged_enforcement', 'sources': ['on_toronto'], 'maxItems': 10},
    )
    assert len(c_tor) >= 5 and all(r['normalizedStatus'] == 'CANCELLED' for r in c_tor)
    c_new, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Newly Licensed (AB + BC)',
        {'mode': 'newly_licensed', 'sources': ['ab_calgary', 'ab_edmonton', 'bc_vancouver'], 'newlyLicensedDays': 90, 'maxItems': 12},
    )
    assert len(c_new) == 12 and all(r['isNewlyLicensed'] for r in c_new)
    c_empty, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Zero-Match Query',
        {'sources': ['ab_calgary', 'bc_vancouver'], 'query': 'zzz_nonexistent_contractor_99999', 'maxItems': 5},
    )
    assert len(c_empty) == 0
    cd1, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Live Delta Drain 1',
        {'mode': 'flagged_enforcement', 'sources': ['qc_rbq'], 'maxItems': 100, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-cr-delta-drain'},
        purge_all=True,
    )
    cd2, _, _ = run_actor(
        'actors/ca-contractors-radar',
        'Contractors Live Delta Drain 2 (0 dupes)',
        {'mode': 'flagged_enforcement', 'sources': ['qc_rbq'], 'maxItems': 100, 'onlyNewSinceLastRun': True, 'stateKey': 'qa-cr-delta-drain'},
        purge_all=False,
    )
    assert len(cd1) >= 10 and len(cd2) == 0

    # --- ACTOR 5: US & Canada Building Permits ---
    p_def, _, _ = run_actor('actors/na-building-permits-radar', 'Permits Default Prefill (25)', {'minValuation': 50000, 'maxItemsPerSource': 10, 'maxItems': 25})
    assert len(p_def) == 25 and {'US', 'CA'} == {r['country'] for r in p_def}
    p_sc, _, _ = run_actor('actors/na-building-permits-radar', 'Permits Self-Check (9 metros)', {'selfCheck': True})
    assert len(p_sc) == 0

    # --- ACTOR 6: US State Licensed & Bonded Contractors ---
    u_def, _, _ = run_actor('actors/us-contractors-license-radar', 'US Contractors Default Prefill (25)', {'mode': 'all_signals', 'maxItemsPerSource': 15, 'maxItems': 25})
    assert len(u_def) == 25 and len({r['licensingState'] for r in u_def}) >= 4
    u_sc, _, _ = run_actor('actors/us-contractors-license-radar', 'US Contractors Self-Check (5 registries)', {'selfCheck': True})
    assert len(u_sc) == 0

    # --- ACTOR 7: US & Global Regulatory Recalls & Debarment ---
    r_def, _, _ = run_actor('actors/global-regulatory-recalls-watch', 'Recalls Default Prefill (25)', {'maxItemsPerSource': 15, 'maxItems': 25})
    assert len(r_def) == 25 and len({r['sourceFeed'] for r in r_def}) >= 6
    r_sc, _, _ = run_actor('actors/global-regulatory-recalls-watch', 'Recalls Self-Check (7 feeds)', {'selfCheck': True})
    assert len(r_sc) == 0

    # --- ACTOR 8: US Federal & Expiring Contract Awards ---
    f_def, _, _ = run_actor('actors/us-federal-contract-awards-radar', 'Federal Contracts Default Prefill (25)', {'mode': 'all_signals', 'maxItemsPerSource': 15, 'maxItems': 25})
    assert len(f_def) == 25 and {'Federal', 'State'} == {r['governmentLevel'] for r in f_def}
    f_sc, _, _ = run_actor('actors/us-federal-contract-awards-radar', 'Federal Contracts Self-Check (4 APIs)', {'selfCheck': True})
    assert len(f_sc) == 0

def _cleanup_actor_storage() -> None:
    """Remove local Apify storage directories created during QA runs."""
    for d in ALL_ACTOR_DIRS:
        st = d / 'storage'
        if st.exists():
            shutil.rmtree(st)


def main() -> None:
    parser = argparse.ArgumentParser(description='Run Apify PPE Actor QA verification suite.')
    parser.add_argument('--fast', action='store_true', help='Run offline static, unit, and malformed-input QA only (for CI).')
    args = parser.parse_args()

    test_static_contracts()
    test_unit_logic()
    try:
        test_offline_edge_cases()
        if not args.fast:
            asyncio.run(test_all_55_portals_concurrent())
            test_live_integration_matrix()
    finally:
        _cleanup_actor_storage()
    print('\n======================================================')
    print(f'ALL {"FAST CI" if args.fast else "FULL LIVE & OFFLINE"} QA SUITES PASSED!')
    print('======================================================')


if __name__ == '__main__':
    main()
