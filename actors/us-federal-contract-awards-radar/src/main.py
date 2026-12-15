from __future__ import annotations

import asyncio
import os
import re
from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import quote

import httpx
from apify import Actor

from .billing import push_and_charge_item
from .compliance import attach_license_and_sanitize, sanitize_business_email
from .delta_state import DeltaStateManager

USASPENDING_SEARCH_URL = 'https://api.usaspending.gov/api/v2/search/spending_by_award/'
USASPENDING_AWARD_BASE = 'https://www.usaspending.gov/award/'
USASPENDING_FIELDS = [
    'Award ID',
    'Recipient Name',
    'Recipient UEI',
    'Award Amount',
    'Start Date',
    'End Date',
    'Awarding Agency',
    'Awarding Sub Agency',
    'Award Type',
    'Description',
    'NAICS Code',
    'NAICS Description',
    'Place of Performance State Code',
    'generated_internal_id',
]
CONTRACT_TYPE_CODES = ['A', 'B', 'C', 'D']
IDV_TYPE_CODES = ['IDV_A', 'IDV_B', 'IDV_B_A', 'IDV_B_B', 'IDV_B_C', 'IDV_C', 'IDV_D', 'IDV_E']

TX_DIR_URL = 'https://data.texas.gov/resource/vipt-h4ye.json'
TX_DIR_CONTRACT_BASE = 'https://dir.texas.gov/contracts/'

NY_STATE_URL = 'https://data.ny.gov/resource/ehig-g5x3.json'
NY_STATE_PORTAL_URL = 'https://data.ny.gov/Government-Finance/Procurement-Report-for-State-Authorities/ehig-g5x3'

ALL_SOURCES = ('us_federal_contracts', 'us_federal_idvs', 'us_tx_dir', 'us_ny_state')
VALID_MODES = ('all_signals', 'newly_awarded', 'expiring_recompetes')
VALID_SET_ASIDES = frozenset({'SBA', '8A', '8AN', 'SDVOSBC', 'WOSB', 'EDWOSB', 'HZC', 'VSA'})
SOURCE_LICENSES = {
    'us_federal_contracts': 'Public domain US federal open data — USAspending.gov (U.S. Department of the Treasury).',
    'us_federal_idvs': 'Public domain US federal open data — USAspending.gov IDV Registry (U.S. Department of the Treasury).',
    'us_tx_dir': 'Public state open data — Texas Department of Information Resources (data.texas.gov).',
    'us_ny_state': 'Public state open data — New York State Authorities Budget Office (data.ny.gov).',
}

USER_AGENT = 'us-federal-contract-awards-radar/0.1 (+https://apify.com)'
_ISO_RE = re.compile(r'(\d{4}-\d{2}-\d{2})')


def clean_str(value: Any, *, max_len: int = 0) -> str:
    if value is None:
        return ''
    text = re.sub(r'\s+', ' ', str(value)).strip()
    if max_len > 0 and len(text) > max_len:
        return text[: max_len - 3].rstrip() + '...'
    return text


def parse_iso_date(value: Any) -> str:
    m = _ISO_RE.search(clean_str(value))
    if not m:
        return ''
    try:
        date.fromisoformat(m.group(1))
        return m.group(1)
    except ValueError:
        return ''


def parse_usd_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(round(value))
    text = clean_str(value).replace('$', '').replace(',', '').replace(' ', '')
    if not text:
        return None
    try:
        return int(round(float(text)))
    except ValueError:
        return None


def compute_recompete_bucket(days_left: int | None) -> str | None:
    if days_left is None or days_left < 0:
        return None
    if days_left <= 90:
        return '<=90d'
    if days_left <= 180:
        return '91-180d'
    if days_left <= 365:
        return '181-365d'
    return '>365d'


def sql_escape(text: str) -> str:
    cleaned = re.sub(r'[\x00-\x1f;]+', ' ', text).strip()
    cleaned = cleaned.replace('--', ' ').replace('/*', ' ').replace('*/', ' ')
    return cleaned.replace("'", "''").replace('%', '').replace('_', '')


def build_socrata_url(base_url: str, params: dict[str, str]) -> str:
    return f'{base_url}?' + '&'.join(f'{k}={quote(v, safe="")}' for k, v in params.items())


def coerce_int(value: Any, *, default: int, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or value is None or value == '':
        return default
    try:
        parsed = int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def coerce_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    items = [value] if isinstance(value, str) else (list(value) if isinstance(value, list) else [])
    return list(dict.fromkeys(clean_str(x) for x in items if clean_str(x)))


def interleave_streams(streams: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    active = [s for s in streams if s]
    merged: list[dict[str, Any]] = []
    idx = 0
    while True:
        added = False
        for s in active:
            if idx < len(s):
                merged.append(s[idx])
                added = True
        if not added:
            break
        idx += 1
    return merged


async def _post_usaspending(client: httpx.AsyncClient, body: dict[str, Any], *, retries: int = 2) -> list[dict[str, Any]]:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = await client.post(USASPENDING_SEARCH_URL, json=body)
            resp.raise_for_status()
            return resp.json().get('results') or []
        except (httpx.HTTPError, ValueError) as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(0.7 * (2**attempt))
    raise RuntimeError(f'USAspending query failed: {last_exc}')


async def fetch_usaspending(
    client: httpx.AsyncClient,
    *,
    source_key: str,
    mode: str,
    naics_codes: list[str],
    states: list[str],
    set_asides: list[str],
    min_amount: int,
    query: str,
    lookback_days: int,
    recompete_days: int,
    limit: int,
    today: date,
    extracted_at: str,
) -> list[dict[str, Any]]:
    is_idv = source_key == 'us_federal_idvs'
    codes = IDV_TYPE_CODES if is_idv else CONTRACT_TYPE_CODES

    start_win = (today - timedelta(days=365 if mode == 'expiring_recompetes' else lookback_days)).isoformat()
    filters: dict[str, Any] = {
        'award_type_codes': codes,
        'time_period': [{'start_date': start_win, 'end_date': today.isoformat(), 'date_type': 'new_awards_only' if mode == 'newly_awarded' else 'action_date'}],
    }
    if naics_codes:
        filters['naics_codes'] = {'require': naics_codes}
    if states:
        filters['place_of_performance_locations'] = [{'country': 'USA', 'state': st} for st in states]
    if set_asides:
        filters['set_aside_type_codes'] = set_asides
    if min_amount > 0:
        filters['award_amounts'] = [{'lower_bound': min_amount}]
    if query:
        filters['keywords'] = [query]

    pages = 3 if mode == 'expiring_recompetes' else max(1, (limit + 99) // 100)
    page_limit = min(100, max(limit * 2, 100 if mode == 'expiring_recompetes' else 50))
    sort_field = 'Award Amount'

    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for page in range(1, min(pages, 5) + 1):
        rows = await _post_usaspending(
            client,
            {
                'fields': USASPENDING_FIELDS,
                'filters': filters,
                'limit': page_limit,
                'page': page,
                'sort': sort_field,
                'order': 'desc',
            },
        )
        if not rows:
            break
        for row in rows:
            gen_id = clean_str(row.get('generated_internal_id'))
            award_id = clean_str(row.get('Award ID')) or gen_id
            recipient = clean_str(row.get('Recipient Name')) or 'Unknown Recipient'
            if not award_id:
                continue
            start_d = parse_iso_date(row.get('Start Date'))
            end_d = parse_iso_date(row.get('End Date'))
            if start_d and start_d > (today + timedelta(days=30)).isoformat():
                continue  # skip erroneous far-future data-entry dates
            days_left = (date.fromisoformat(end_d) - today).days if end_d else None
            in_recompete = days_left is not None and 0 <= days_left <= recompete_days
            if mode == 'expiring_recompetes' and not in_recompete:
                continue
            rid = f'US-FED-{"IDV" if is_idv else "CON"}-{gen_id or award_id}'
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
            amt = parse_usd_int(row.get('Award Amount'))
            if min_amount > 0 and (amt is None or amt < min_amount):
                continue
            signal = 'EXPIRING_RECOMPETE' if in_recompete else ('NEW_IDV_VEHICLE' if is_idv else 'NEW_AWARD')
            source_url = f'{USASPENDING_AWARD_BASE}{quote(gen_id, safe="")}' if gen_id else 'https://www.usaspending.gov/search'
            out.append(
                attach_license_and_sanitize(
                    {
                        'recordId': rid,
                        'sourcePortal': source_key,
                        'governmentLevel': 'Federal',
                        'awardId': award_id,
                        'awardType': clean_str(row.get('Award Type')) or ('IDV' if is_idv else 'Definitive Contract'),
                        'signalType': signal,
                        'isExpiringRecompete': in_recompete,
                        'recompeteWindow': compute_recompete_bucket(days_left),
                        'awardingAgency': clean_str(row.get('Awarding Agency')) or 'U.S. Federal Government',
                        'awardingSubAgency': clean_str(row.get('Awarding Sub Agency')) or None,
                        'recipientName': recipient,
                        'recipientUei': clean_str(row.get('Recipient UEI')) or None,
                        'awardAmountUsd': amt,
                        'naicsCode': clean_str(row.get('NAICS Code')) or None,
                        'naicsDescription': clean_str(row.get('NAICS Description'), max_len=180) or None,
                        'description': clean_str(row.get('Description'), max_len=420) or f'Federal award {award_id}',
                        'smallBusinessFlag': ', '.join(set_asides) if set_asides else None,
                        'startDate': start_d or None,
                        'endDate': end_d or None,
                        'daysUntilExpiration': days_left,
                        'state': clean_str(row.get('Place of Performance State Code')).upper()[:2] or None,
                        'sourceUrl': source_url,
                        'extractedAt': extracted_at,
                    },
                    license_text=SOURCE_LICENSES[source_key],
                )
            )
            if len(out) >= limit:
                return out
        if len(rows) < page_limit:
            break
    if mode == 'expiring_recompetes':
        out.sort(key=lambda r: r.get('daysUntilExpiration') if r.get('daysUntilExpiration') is not None else 99999)
    return out


async def fetch_tx_dir(
    client: httpx.AsyncClient,
    *,
    mode: str,
    states: list[str],
    min_amount: int,
    query: str,
    recompete_days: int,
    limit: int,
    today: date,
    extracted_at: str,
) -> list[dict[str, Any]]:
    if (states and 'TX' not in states) or min_amount > 0:
        return []
    today_iso = today.isoformat()
    where_parts: list[str] = ['contract_number is not null']
    if mode == 'expiring_recompetes':
        end_iso = (today + timedelta(days=recompete_days)).isoformat()
        where_parts.append(f"contract_termination_date >= '{today_iso}T00:00:00.000'")
        where_parts.append(f"contract_termination_date <= '{end_iso}T23:59:59.000'")
        order_by = 'contract_termination_date ASC'
    elif mode == 'newly_awarded':
        where_parts.append('contract_start is not null')
        order_by = 'contract_start DESC'
    else:
        where_parts.append(f"contract_termination_date >= '{today_iso}T00:00:00.000'")
        order_by = 'contract_termination_date ASC'

    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(
            f'(upper(primary_vendor_name) like {like} or upper(rfo_description) like {like} '
            f'or upper(contract_number) like {like} or upper(contract_subtype) like {like})'
        )
    # TX DIR stores one row per brand/product line per contract_number (~10-20x rows per unique contract),
    # so project only the 11 fields we need and fetch a wider window before deduplicating by contract_number.
    raw_limit = min(5000, max(limit * 20, 500))
    url = build_socrata_url(
        TX_DIR_URL,
        {
            '$select': (
                'contract_number,primary_vendor_name,contract_start,contract_termination_date,'
                'contract_type,contract_subtype,rfo_description,rfo_number,'
                'primary_vendor_hub_status,vendor_contact_email,contract_manager_email'
            ),
            '$where': ' AND '.join(where_parts),
            '$order': order_by,
            '$limit': str(raw_limit),
        },
    )
    resp = await client.get(url)
    resp.raise_for_status()
    rows = resp.json()
    out: list[dict[str, Any]] = []
    seen_cnums: set[str] = set()
    for row in rows:
        cnum = clean_str(row.get('contract_number'))
        vendor = clean_str(row.get('primary_vendor_name'))
        if not cnum or not vendor or cnum in seen_cnums:
            continue
        seen_cnums.add(cnum)
        if len(out) >= limit:
            break
        start_d = parse_iso_date(row.get('contract_start'))
        end_d = parse_iso_date(row.get('contract_termination_date'))
        days_left = (date.fromisoformat(end_d) - today).days if end_d else None
        in_recompete = days_left is not None and 0 <= days_left <= recompete_days
        ctype = clean_str(row.get('contract_type')) or 'Cooperative Contract'
        csub = clean_str(row.get('contract_subtype'))
        rfo_desc = clean_str(row.get('rfo_description'), max_len=360)
        rfo_num = clean_str(row.get('rfo_number'))
        hub = clean_str(row.get('primary_vendor_hub_status'))
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-TXDIR-{cnum}',
                    'sourcePortal': 'us_tx_dir',
                    'governmentLevel': 'State',
                    'awardId': cnum,
                    'awardType': f'DIR Cooperative ({ctype})',
                    'signalType': 'EXPIRING_RECOMPETE' if in_recompete else 'ACTIVE_COOP_CONTRACT',
                    'isExpiringRecompete': in_recompete,
                    'recompeteWindow': compute_recompete_bucket(days_left),
                    'awardingAgency': 'Texas Dept. of Information Resources (DIR)',
                    'recipientName': vendor,
                    'naicsDescription': f'{ctype} — {csub}' if csub else ctype,
                    'description': f'{rfo_desc} (RFO: {rfo_num})' if rfo_num else (rfo_desc or cnum),
                    'procurementProcess': csub or 'Cooperative Procurement',
                    'smallBusinessFlag': f'TX HUB: {hub}' if hub and hub.upper() != 'N/A' else None,
                    'startDate': start_d or None,
                    'endDate': end_d or None,
                    'daysUntilExpiration': days_left,
                    'state': 'TX',
                    'contactEmail': sanitize_business_email(clean_str(row.get('vendor_contact_email'))),
                    'agencyContactEmail': sanitize_business_email(clean_str(row.get('contract_manager_email'))),
                    'sourceUrl': f'{TX_DIR_CONTRACT_BASE}{quote(cnum.lower(), safe="-")}',
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_tx_dir'],
            )
        )
    return out


async def fetch_ny_state(
    client: httpx.AsyncClient,
    *,
    mode: str,
    states: list[str],
    min_amount: int,
    query: str,
    recompete_days: int,
    limit: int,
    today: date,
    extracted_at: str,
) -> list[dict[str, Any]]:
    if states and 'NY' not in states:
        return []
    today_iso = today.isoformat()
    where_parts = ["status = 'OPEN'", 'vendor_name is not null', 'contract_amount is not null']
    if min_amount > 0:
        where_parts.append(f'contract_amount >= {min_amount}')
    if mode == 'expiring_recompetes':
        end_iso = (today + timedelta(days=recompete_days)).isoformat()
        where_parts.append(f"end_date >= '{today_iso}T00:00:00.000'")
        where_parts.append(f"end_date <= '{end_iso}T23:59:59.000'")
        order_by = 'end_date ASC'
    else:
        where_parts.append('award_date is not null')
        where_parts.append(f"end_date >= '{today_iso}T00:00:00.000'")
        order_by = 'award_date DESC'
    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(
            f'(upper(vendor_name) like {like} or upper(authority_name) like {like} '
            f'or upper(procurement_description) like {like} or upper(type_of_procurement) like {like})'
        )
    url = build_socrata_url(NY_STATE_URL, {'$where': ' AND '.join(where_parts), '$order': order_by, '$limit': str(max(1, min(500, limit)))})
    resp = await client.get(url)
    resp.raise_for_status()
    rows = resp.json()
    out: list[dict[str, Any]] = []
    for idx, row in enumerate(rows):
        vendor = clean_str(row.get('vendor_name'))
        auth = clean_str(row.get('authority_name'))
        if not vendor or not auth:
            continue
        start_d = parse_iso_date(row.get('award_date')) or parse_iso_date(row.get('begin_date'))
        end_d = parse_iso_date(row.get('end_date')) or parse_iso_date(row.get('renewal_date'))
        days_left = (date.fromisoformat(end_d) - today).days if end_d else None
        in_recompete = days_left is not None and 0 <= days_left <= recompete_days
        txn = clean_str(row.get('transaction_number')) or f'NY-{start_d or "ACT"}-{idx}'
        mwbe = clean_str(row.get('vendor_is_a_mwbe')).upper() == 'Y'
        key_raw = re.sub(r'[^A-Z0-9]+', '-', f'{auth[:18]}-{vendor[:18]}-{txn[:16]}-{start_d}'.upper()).strip('-')
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-NY-{key_raw}',
                    'sourcePortal': 'us_ny_state',
                    'governmentLevel': 'State',
                    'awardId': txn,
                    'awardType': clean_str(row.get('type_of_procurement')) or 'State Authority Contract',
                    'signalType': 'EXPIRING_RECOMPETE' if in_recompete else 'OPEN_STATE_AWARD',
                    'isExpiringRecompete': in_recompete,
                    'recompeteWindow': compute_recompete_bucket(days_left),
                    'awardingAgency': auth,
                    'recipientName': vendor,
                    'awardAmountUsd': parse_usd_int(row.get('contract_amount')),
                    'naicsDescription': clean_str(row.get('type_of_procurement')) or None,
                    'description': clean_str(row.get('procurement_description'), max_len=400) or f'NY State procurement by {auth}',
                    'procurementProcess': clean_str(row.get('award_process')) or None,
                    'smallBusinessFlag': 'NY MWBE Certified' if mwbe else None,
                    'startDate': start_d or None,
                    'endDate': end_d or None,
                    'daysUntilExpiration': days_left,
                    'state': 'NY',
                    'city': clean_str(row.get('vendor_city')).title() or None,
                    'sourceUrl': NY_STATE_PORTAL_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_ny_state'],
            )
        )
    return out


async def run_self_check(client: httpx.AsyncClient, sources: list[str]) -> dict[str, str]:
    report: dict[str, str] = {}
    for src in sources:
        if src in ('us_federal_contracts', 'us_federal_idvs'):
            await _post_usaspending(
                client,
                {
                    'fields': ['Award ID'],
                    'filters': {'award_type_codes': ['A'], 'time_period': [{'start_date': '2026-10-01', 'end_date': date.today().isoformat()}]},
                    'limit': 1,
                    'page': 1,
                },
                retries=1,
            )
            report[src] = 'OK (HTTP 200 POST)'
        elif src == 'us_tx_dir':
            r = await client.get(build_socrata_url(TX_DIR_URL, {'$limit': '1'}))
            r.raise_for_status()
            report[src] = 'OK (HTTP 200 JSON)'
        elif src == 'us_ny_state':
            r = await client.get(build_socrata_url(NY_STATE_URL, {'$limit': '1'}))
            r.raise_for_status()
            report[src] = 'OK (HTTP 200 JSON)'
    return report


def build_offline_fixtures(count: int, *, today: date, extracted_at: str) -> list[dict[str, Any]]:
    tpl = [
        ('us_federal_contracts', 'Federal', 'NEW_AWARD', False, 'Department of Defense', 1450000, '541512', 'VA'),
        ('us_federal_idvs', 'Federal', 'EXPIRING_RECOMPETE', True, 'General Services Administration', 8200000, '541511', 'MD'),
        ('us_tx_dir', 'State', 'EXPIRING_RECOMPETE', True, 'Texas Dept. of Information Resources (DIR)', None, None, 'TX'),
        ('us_ny_state', 'State', 'OPEN_STATE_AWARD', False, 'Metropolitan Transportation Authority', 527000, None, 'NY'),
    ]
    out: list[dict[str, Any]] = []
    for i in range(1, count + 1):
        src, lvl, sig, exp_flag, ag, amt, naics, st = tpl[(i - 1) % len(tpl)]
        sd = (today - timedelta(days=i)).isoformat()
        ed = (today + timedelta(days=45 + i)).isoformat()
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'GOV-FIX-{i:04d}',
                    'sourcePortal': src,
                    'governmentLevel': lvl,
                    'awardId': f'AWD-2026-{i:04d}',
                    'awardType': 'Definitive Contract',
                    'signalType': sig,
                    'isExpiringRecompete': exp_flag,
                    'recompeteWindow': '<=90d' if exp_flag else '181-365d',
                    'awardingAgency': ag,
                    'recipientName': f'Federal Systems Partner #{i} LLC',
                    'awardAmountUsd': amt,
                    'naicsCode': naics,
                    'description': f'Sample cloud modernization & infrastructure award #{i}',
                    'startDate': sd,
                    'endDate': ed,
                    'daysUntilExpiration': 45 + i,
                    'state': st,
                    'contactEmail': f'rep{i}@gmail.com' if i % 2 == 0 else f'contracts{i}@fedsyspartner.com',
                    'sourceUrl': 'https://www.usaspending.gov/search',
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES[src],
            )
        )
    return out


async def main() -> None:
    async with Actor:
        raw_input = await Actor.get_input() or {}
        if not isinstance(raw_input, dict):
            raw_input = {}

        mode = clean_str(raw_input.get('mode') or 'all_signals')
        if mode not in VALID_MODES:
            mode = 'all_signals'
        req_sources = [s for s in coerce_str_list(raw_input.get('sources')) if s in ALL_SOURCES]
        sources = req_sources or list(ALL_SOURCES)
        naics_codes = [re.sub(r'\D+', '', c) for c in coerce_str_list(raw_input.get('naicsCodes'))]
        naics_codes = [c for c in naics_codes if 2 <= len(c) <= 6]
        states = [s.upper()[:2] for s in coerce_str_list(raw_input.get('states')) if len(s.strip()) == 2]
        set_asides = [s.upper() for s in coerce_str_list(raw_input.get('setAsideTypes')) if s.upper() in VALID_SET_ASIDES]
        if naics_codes or set_asides:
            sources = [s for s in sources if s in ('us_federal_contracts', 'us_federal_idvs')]
        min_amount = coerce_int(raw_input.get('minAwardAmountUsd'), default=0, minimum=0, maximum=100_000_000_000)
        query = clean_str(raw_input.get('query'))
        lookback_days = coerce_int(raw_input.get('lookbackDays'), default=45, minimum=1, maximum=1095)
        recompete_days = coerce_int(raw_input.get('recompeteWithinDays'), default=180, minimum=7, maximum=1095)
        max_items = coerce_int(raw_input.get('maxItems'), default=25, minimum=1, maximum=5000)
        max_per_src = coerce_int(
            raw_input.get('maxItemsPerSource'),
            default=max(25, max_items) if len(sources) == 1 else 25,
            minimum=1,
            maximum=500,
        )
        fetch_n = max(max_per_src, max_items) if len(sources) == 1 else max_per_src
        only_new = bool(raw_input.get('onlyNewSinceLastRun', False))
        state_key = clean_str(raw_input.get('stateKey') or 'us-federal-contracts-delta')
        self_check = bool(raw_input.get('selfCheck', False))
        offline_mode = os.getenv('PPE_OFFLINE_FIXTURE') == '1'

        now_utc = datetime.now(UTC)
        today = now_utc.date()
        extracted_at = now_utc.replace(microsecond=0).isoformat()

        if self_check:
            if offline_mode:
                await Actor.set_status_message('Self-check OK (offline fixture mode; 0 billable items).')
                return
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers={'User-Agent': USER_AGENT}) as client:
                report = await run_self_check(client, sources or list(ALL_SOURCES))
            await Actor.set_value('SELF_CHECK_REPORT', {'checkedAt': extracted_at, 'sources': report})
            await Actor.set_status_message(f'Self-check OK across {len(report)} US procurement APIs (0 billable items).')
            return

        delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
        await delta.load()

        if offline_mode:
            candidates = build_offline_fixtures(max_items, today=today, extracted_at=extracted_at)
        else:
            timeout = httpx.Timeout(28.0, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={'User-Agent': USER_AGENT}) as client:
                async def run_src(src: str) -> list[dict[str, Any]]:
                    try:
                        if src in ('us_federal_contracts', 'us_federal_idvs'):
                            return await fetch_usaspending(
                                client,
                                source_key=src,
                                mode=mode,
                                naics_codes=naics_codes,
                                states=states,
                                set_asides=set_asides,
                                min_amount=min_amount,
                                query=query,
                                lookback_days=lookback_days,
                                recompete_days=recompete_days,
                                limit=fetch_n,
                                today=today,
                                extracted_at=extracted_at,
                            )
                        if src == 'us_tx_dir':
                            return await fetch_tx_dir(
                                client,
                                mode=mode,
                                states=states,
                                min_amount=min_amount,
                                query=query,
                                recompete_days=recompete_days,
                                limit=fetch_n,
                                today=today,
                                extracted_at=extracted_at,
                            )
                        if src == 'us_ny_state':
                            return await fetch_ny_state(
                                client,
                                mode=mode,
                                states=states,
                                min_amount=min_amount,
                                query=query,
                                recompete_days=recompete_days,
                                limit=fetch_n,
                                today=today,
                                extracted_at=extracted_at,
                            )
                    except Exception as exc:
                        Actor.log.warning(f'Source "{src}" failed and was skipped: {exc}')
                    return []

                batches = await asyncio.gather(*(run_src(s) for s in sources))
                candidates = interleave_streams(batches)

        emitted = 0
        skipped_delta = 0
        seen_ids: set[str] = set()

        try:
            for rec in candidates:
                if emitted >= max_items:
                    break
                rid = str(rec['recordId'])
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)

                fp = f"{rec['signalType']}|{rec.get('awardAmountUsd', '')}|{rec.get('endDate', '')}"
                if not delta.is_new_or_changed(rid, fp):
                    skipped_delta += 1
                    continue

                outcome = await push_and_charge_item(rec)
                if outcome.pushed:
                    emitted += 1
                    await delta.mark_emitted(rid, fp)
                if outcome.limit_reached:
                    break
        finally:
            await delta.flush()

        await Actor.set_status_message(f'Emitted {emitted} US federal/SLED contract award records' + (f' (skipped {skipped_delta} unchanged delta rows).' if skipped_delta else '.'))
