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
from .compliance import attach_license_and_sanitize
from .delta_state import DeltaStateManager

# Verified live official US state Socrata open-data APIs (zero API key required)
WA_LNI_URL = 'https://data.wa.gov/resource/m8qx-ubtq.json'
WA_LNI_BOND_URL = 'https://data.wa.gov/resource/bzff-4fmt.json'
WA_VERIFY_URL = 'https://secure.lni.wa.gov/verify/'

OR_CCB_URL = 'https://data.oregon.gov/resource/g77e-6bhs.json'
OR_VERIFY_URL = 'https://search.ccb.state.or.us/search/'

TX_TDLR_URL = 'https://data.texas.gov/resource/7358-krk7.json'
TX_VERIFY_URL = 'https://www.tdlr.texas.gov/LicenseSearch/'

CT_DCP_URL = 'https://data.ct.gov/resource/5r9m-qgni.json'
CT_VERIFY_URL = 'https://www.elicense.ct.gov/Lookup/LicenseLookup.aspx'

ALL_SOURCES = ('us_wa_lni', 'us_wa_bond_alerts', 'us_or_ccb', 'us_tx_tdlr', 'us_ct_dcp')
VALID_MODES = ('all_signals', 'newly_licensed', 'flagged_enforcement', 'expiring_soon')
SOURCE_LICENSING_STATE = {
    'us_wa_lni': 'WA',
    'us_wa_bond_alerts': 'WA',
    'us_or_ccb': 'OR',
    'us_tx_tdlr': 'TX',
    'us_ct_dcp': 'CT',
}
SOURCE_LICENSES = {
    'us_wa_lni': 'Public domain state open data — Washington State Department of Labor & Industries (data.wa.gov).',
    'us_wa_bond_alerts': 'Public domain state open data — Washington State L&I Contractor Bond Registry (data.wa.gov).',
    'us_or_ccb': 'Public state open data — Oregon Construction Contractors Board (data.oregon.gov).',
    'us_tx_tdlr': 'Public state open data — Texas Department of Licensing and Regulation (data.texas.gov).',
    'us_ct_dcp': 'Public state open data — Connecticut Department of Consumer Protection (data.ct.gov).',
}
TX_CONTRACTOR_TYPES = (
    'A/C Contractor',
    'Electrical Contractor',
    'Appliance Installation Contractor',
    'Electrical Sign Contractor',
    'Elevator Contractor',
)

USER_AGENT = 'us-contractors-license-radar/0.1 (+https://apify.com)'
_ISO_DATE_RE = re.compile(r'(\d{4}-\d{2}-\d{2})')
_MDY_DATE_RE = re.compile(r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b')
_DIGITS_RE = re.compile(r'\D+')


def clean_str(value: Any) -> str:
    if value is None:
        return ''
    return re.sub(r'\s+', ' ', str(value)).strip()


def parse_us_date(value: Any) -> str:
    """Parse ISO-8601 (YYYY-MM-DD...) or US slash date (MM/DD/YYYY) into YYYY-MM-DD."""
    text = clean_str(value)
    if not text:
        return ''
    m_iso = _ISO_DATE_RE.search(text)
    if m_iso:
        try:
            date.fromisoformat(m_iso.group(1))
            return m_iso.group(1)
        except ValueError:
            return ''
    m_mdy = _MDY_DATE_RE.search(text)
    if m_mdy:
        mm, dd, yyyy = int(m_mdy.group(1)), int(m_mdy.group(2)), int(m_mdy.group(3))
        try:
            return date(yyyy, mm, dd).isoformat()
        except ValueError:
            return ''
    return ''


def parse_usd_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(round(value)) if value >= 0 else None
    text = clean_str(value).replace('$', '').replace(',', '').replace(' ', '')
    if not text:
        return None
    try:
        parsed = float(text)
    except ValueError:
        return None
    return int(round(parsed)) if parsed >= 0 else None


def format_phone(value: Any) -> str | None:
    digits = _DIGITS_RE.sub('', clean_str(value))
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    if len(digits) == 10:
        return f'{digits[:3]}-{digits[3:6]}-{digits[6:]}'
    return None


def format_zip(value: Any) -> str | None:
    digits = _DIGITS_RE.sub('', clean_str(value))
    if len(digits) == 9:
        return f'{digits[:5]}-{digits[5:]}'
    if len(digits) >= 5:
        return digits[:5]
    return None


def days_until(iso_date: str, *, today: date) -> int | None:
    if not iso_date:
        return None
    try:
        return (date.fromisoformat(iso_date) - today).days
    except ValueError:
        return None


def is_recent(iso_date: str, *, today: date, window_days: int) -> bool:
    if not iso_date:
        return False
    try:
        delta = (today - date.fromisoformat(iso_date)).days
    except ValueError:
        return False
    return -7 <= delta <= window_days


def classify_us_trade(raw_type: str, company_name: str = '') -> str:
    blob = f'{raw_type} {company_name}'.lower()
    if re.search(r'\b(elevator|escalator|lift|crane|industrial)\b', blob):
        return 'Elevator / Industrial'
    if re.search(r'\b(a/c|air\s+conditioning|hvac|heating|cooling|refrigerat|ventilation|furnace)\b', blob):
        return 'HVAC / Air Conditioning'
    if re.search(r'\b(electric\w*|solar|photovoltaic|low\s+voltage|telecom)\b', blob):
        return 'Electrical'
    if re.search(r'\b(plumb\w*|mechanical|boiler|sewer|drain|pipe|fire\s+sprinkler)\b', blob):
        return 'Plumbing & Mechanical'
    if re.search(r'\b(roof\w*|siding|gutter|exterior|fenc\w*|paving|asphalt|concrete|excavat\w*|landscap\w*|masonry)\b', blob):
        return 'Roofing & Exterior'
    if re.search(r'\b(paint\w*|wallcover\w*|drywall|floor\w*|tile|cabinet\w*|finish\w*|glaz\w*|window)\b', blob):
        return 'Painting & Finishing'
    if re.search(r'\b(general|home\s+improvement|residential\s+general|commercial\s+general|rgc|cgc|remodel|builder)\b', blob):
        return 'General / Home Improvement'
    return 'Specialty Trade'


def normalize_us_status(raw_status: str, *, bond_issue: bool = False) -> tuple[str, bool]:
    low = clean_str(raw_status).lower()
    if 'revok' in low:
        return 'REVOKED', True
    if 'suspend' in low:
        return 'SUSPENDED', True
    if 'denied' in low:
        return 'DENIED', True
    if 'under review' in low:
        return 'UNDER_REVIEW', True
    if 'out of business' in low or 'inactive' in low or 'superceded' in low:
        return 'INACTIVE', True
    if 'expir' in low:
        return 'EXPIRED', True
    if 'pending' in low:
        return 'PENDING', False
    if bond_issue:
        return 'BOND_ALERT', True
    return 'ACTIVE', False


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
    out: list[str] = []
    seen: set[str] = set()
    for it in items:
        s = clean_str(it)
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


async def http_get_json(client: httpx.AsyncClient, url: str, *, retries: int = 2) -> Any:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(0.6 * (2**attempt))
    raise RuntimeError(f'GET {url[:140]} failed: {last_exc}')


def interleave_streams(streams: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    active = [s for s in streams if s]
    merged: list[dict[str, Any]] = []
    idx = 0
    while True:
        added = False
        for stream in active:
            if idx < len(stream):
                merged.append(stream[idx])
                added = True
        if not added:
            break
        idx += 1
    return merged


async def enrich_wa_bonds(client: httpx.AsyncClient, licence_numbers: list[str]) -> dict[str, dict[str, Any]]:
    """Batch cross-link WA L&I contractor licence numbers against the official WA surety bond dataset."""
    clean_nos = [sql_escape(n) for n in dict.fromkeys(licence_numbers) if n]
    if not clean_nos:
        return {}
    index: dict[str, dict[str, Any]] = {}
    for start in range(0, len(clean_nos), 40):
        chunk = clean_nos[start : start + 40]
        in_list = ','.join(f"'{n}'" for n in chunk)
        url = build_socrata_url(
            WA_LNI_BOND_URL,
            {
                '$where': f'contractorlicensenumber in ({in_list})',
                '$order': 'bondeffectivedate DESC',
                '$limit': str(len(chunk) * 3),
            },
        )
        try:
            rows = await http_get_json(client, url, retries=1)
        except Exception:
            continue
        for row in rows:
            lic = clean_str(row.get('contractorlicensenumber'))
            if lic and lic not in index:
                index[lic] = row
    return index


async def fetch_wa_lni(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    limit: int,
    today: date,
    newly_days: int,
    expiring_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    base: list[str] = ["contractorlicensestatus != 'PASSED AWAY'"]
    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        base.append(
            f'(upper(businessname) like {like} or upper(city) like {like} '
            f'or upper(specialtycode1desc) like {like} or upper(contractorlicensenumber) like {like})'
        )

    async def run_branch(extra: list[str], order_by: str, n: int) -> list[dict[str, Any]]:
        url = build_socrata_url(
            WA_LNI_URL,
            {'$where': ' AND '.join([*base, *extra]), '$order': order_by, '$limit': str(max(1, min(1000, n)))},
        )
        return await http_get_json(client, url)

    today_iso = today.isoformat()
    if mode == 'newly_licensed':
        cutoff = (today - timedelta(days=newly_days)).isoformat()
        raw_rows = await run_branch(
            ["contractorlicensestatus = 'ACTIVE'", f"licenseeffectivedate >= '{cutoff}T00:00:00.000'", f"licenseeffectivedate <= '{today_iso}T23:59:59.000'"],
            'licenseeffectivedate DESC',
            limit,
        )
    elif mode == 'flagged_enforcement':
        raw_rows = await run_branch(
            ["contractorlicensestatus in ('SUSPENDED','OUT OF BUSINESS')", 'licenseeffectivedate is not null'],
            'licenseeffectivedate DESC',
            limit,
        )
    elif mode == 'expiring_soon':
        end_iso = (today + timedelta(days=expiring_days)).isoformat()
        raw_rows = await run_branch(
            [
                "contractorlicensestatus = 'ACTIVE'",
                f"licenseexpirationdate >= '{today_iso}T00:00:00.000'",
                f"licenseexpirationdate <= '{end_iso}T23:59:59.000'",
            ],
            'licenseexpirationdate ASC',
            limit,
        )
    else:
        half = max(4, limit // 2)
        fresh_r, susp_r = await asyncio.gather(
            run_branch(
                ["contractorlicensestatus = 'ACTIVE'", f"licenseeffectivedate <= '{today_iso}T23:59:59.000'"],
                'licenseeffectivedate DESC',
                limit,
            ),
            run_branch(
                ["contractorlicensestatus = 'SUSPENDED'", 'licenseeffectivedate is not null'],
                'licenseeffectivedate DESC',
                half,
            ),
        )
        raw_rows = interleave_streams([fresh_r, susp_r])[:limit]

    bonds = await enrich_wa_bonds(client, [clean_str(r.get('contractorlicensenumber')) for r in raw_rows])
    out: list[dict[str, Any]] = []
    for row in raw_rows:
        lic = clean_str(row.get('contractorlicensenumber'))
        name = clean_str(row.get('businessname'))
        if not lic or not name:
            continue
        bond = bonds.get(lic) or {}
        bond_cancel = parse_us_date(bond.get('bondcanceldate')) or parse_us_date(bond.get('bondimpaireddate'))
        bond_impaired = clean_str(bond.get('bondimpaired')).upper() in ('Y', 'YES', 'TRUE', '1') or bool(bond_cancel)
        raw_status = clean_str(row.get('contractorlicensestatus')) or 'ACTIVE'
        norm_status, is_flagged = normalize_us_status(raw_status, bond_issue=bond_impaired)
        eff_date = parse_us_date(row.get('licenseeffectivedate'))
        exp_date = parse_us_date(row.get('licenseexpirationdate'))
        d_exp = days_until(exp_date, today=today)
        newly = (not is_flagged) and is_recent(eff_date, today=today, window_days=newly_days)
        if norm_status == 'SUSPENDED':
            signal = 'SUSPENDED_LICENSE'
        elif norm_status in ('INACTIVE', 'EXPIRED', 'REVOKED'):
            signal = f'{norm_status}_LICENSE'
        elif bond_impaired:
            signal = 'BOND_CANCELLED_OR_IMPAIRED'
        elif d_exp is not None and 0 <= d_exp <= expiring_days:
            signal = 'EXPIRING_SOON'
        elif newly:
            signal = 'NEWLY_LICENSED'
        else:
            signal = 'ACTIVE_LICENSED'

        ltype = clean_str(row.get('contractorlicensetypecodedesc'))
        spec1 = clean_str(row.get('specialtycode1desc'))
        raw_type = f'{ltype} — {spec1}' if (ltype and spec1) else (spec1 or ltype or 'Construction Contractor')
        # Privacy guard: omit primaryprincipalname
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-WA-{lic}',
                    'sourceRegistry': 'us_wa_lni',
                    'registryName': 'Washington State Dept. of Labor & Industries (L&I)',
                    'licensingState': 'WA',
                    'companyName': name,
                    'licenceNumber': lic,
                    'businessId': clean_str(row.get('ubi')) or None,
                    'entityType': clean_str(row.get('businesstypecodedesc')) or None,
                    'tradeCategory': classify_us_trade(raw_type, name),
                    'rawLicenseType': raw_type,
                    'normalizedStatus': norm_status,
                    'rawStatus': raw_status,
                    'signalType': signal,
                    'isFlagged': is_flagged,
                    'isNewlyLicensed': newly,
                    'bondImpairedOrCancelled': bond_impaired,
                    'issueDate': eff_date or None,
                    'expirationDate': exp_date or None,
                    'daysUntilExpiration': d_exp,
                    'eventDate': (bond_cancel if bond_impaired else None) or eff_date or exp_date or None,
                    'bondCompany': clean_str(bond.get('bondfirmname')) or None,
                    'bondAmountUsd': parse_usd_int(bond.get('bondamt')),
                    'bondExpirationDate': parse_us_date(bond.get('bondexpirationdate')) or None,
                    'bondCancelDate': bond_cancel or None,
                    'address': clean_str(row.get('address1')) or None,
                    'city': clean_str(row.get('city')).title() or None,
                    'state': (clean_str(row.get('state')) or 'WA').upper()[:2],
                    'zipCode': format_zip(row.get('zip')),
                    'businessPhone': format_phone(row.get('phonenumber')),
                    'sourceUrl': WA_VERIFY_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_wa_lni'],
            )
        )
    return out


async def fetch_wa_bond_alerts(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    limit: int,
    today: date,
    expiring_days: int,
    min_bond: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    if mode == 'newly_licensed':
        return []
    today_iso = today.isoformat()
    where_parts: list[str] = []
    if mode == 'expiring_soon':
        end_iso = (today + timedelta(days=expiring_days)).isoformat()
        where_parts.extend(
            [
                "licensestatusdesc = 'ACTIVE'",
                f"bondexpirationdate >= '{today_iso}T00:00:00.000'",
                f"bondexpirationdate <= '{end_iso}T23:59:59.000'",
            ]
        )
        order_by = 'bondexpirationdate ASC'
    else:
        where_parts.append(f"(bondcanceldate is not null and bondcanceldate <= '{today_iso}T23:59:59.000')")
        order_by = 'bondcanceldate DESC'
    if min_bond > 0:
        where_parts.append(f'bondamt >= {min_bond}')
    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(f'(upper(businessname) like {like} or upper(bondfirmname) like {like} or upper(contractorlicensenumber) like {like})')

    url = build_socrata_url(
        WA_LNI_BOND_URL,
        {'$where': ' AND '.join(where_parts), '$order': order_by, '$limit': str(max(1, min(1000, limit)))},
    )
    rows = await http_get_json(client, url)
    out: list[dict[str, Any]] = []
    for row in rows:
        lic = clean_str(row.get('contractorlicensenumber'))
        name = clean_str(row.get('businessname'))
        if not lic or not name:
            continue
        raw_status = clean_str(row.get('licensestatusdesc')) or 'ACTIVE'
        cancel_date = parse_us_date(row.get('bondcanceldate')) or parse_us_date(row.get('bondimpaireddate'))
        bond_exp = parse_us_date(row.get('bondexpirationdate'))
        eff = parse_us_date(row.get('bondeffectivedate'))
        is_cancel_mode = mode != 'expiring_soon'
        norm_status, is_flagged = normalize_us_status(raw_status, bond_issue=is_cancel_mode)
        raw_type = clean_str(row.get('contractorlicensetypecodedesc')) or 'Bonded Contractor'
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-WABOND-{lic}-{cancel_date or bond_exp or "CUR"}',
                    'sourceRegistry': 'us_wa_bond_alerts',
                    'registryName': 'Washington State L&I Surety Bond Registry',
                    'licensingState': 'WA',
                    'companyName': name,
                    'licenceNumber': lic,
                    'businessId': clean_str(row.get('ubi')) or None,
                    'tradeCategory': classify_us_trade(raw_type, name),
                    'rawLicenseType': raw_type,
                    'normalizedStatus': norm_status,
                    'rawStatus': f'{raw_status} (Bond {"Cancelled/Impaired" if is_cancel_mode else "Expiring"})',
                    'signalType': 'BOND_CANCELLED_OR_IMPAIRED' if is_cancel_mode else 'BOND_EXPIRING_SOON',
                    'isFlagged': is_flagged,
                    'isNewlyLicensed': False,
                    'bondImpairedOrCancelled': is_cancel_mode,
                    'issueDate': eff or None,
                    'expirationDate': bond_exp or None,
                    'daysUntilExpiration': days_until(bond_exp, today=today),
                    'eventDate': cancel_date or bond_exp or eff or None,
                    'bondCompany': clean_str(row.get('bondfirmname')) or None,
                    'bondAmountUsd': parse_usd_int(row.get('bondamt')),
                    'bondExpirationDate': bond_exp or None,
                    'bondCancelDate': cancel_date or None,
                    'state': 'WA',
                    'sourceUrl': WA_VERIFY_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_wa_bond_alerts'],
            )
        )
    return out


async def fetch_or_ccb(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    limit: int,
    today: date,
    newly_days: int,
    expiring_days: int,
    min_bond: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    if mode == 'flagged_enforcement':
        # Oregon's public CCB dataset publishes active bonded/insured licences only
        return []
    # Filter to bonded numeric CCB contractor licences (avoids non-numeric legacy codes like '5001OCLS')
    where_parts: list[str] = ['bond_amount is not null']
    if min_bond > 0:
        where_parts.append(f'bond_amount::number >= {min_bond}')
    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(
            f'(upper(full_name) like {like} or upper(city) like {like} '
            f'or upper(endorsement_text) like {like} or upper(bond_company) like {like} '
            f'or upper(ins_company) like {like} or license_number like {like})'
        )
    # license_number is monotonically increasing in Oregon CCB (newest registrations have highest numbers)
    fetch_n = min(1000, max(limit, 250 if mode == 'expiring_soon' else limit * 2))
    params = {'$order': 'license_number::number DESC', '$limit': str(fetch_n)}
    if where_parts:
        params['$where'] = ' AND '.join(where_parts)
    rows = await http_get_json(client, build_socrata_url(OR_CCB_URL, params))
    out: list[dict[str, Any]] = []
    for row in rows:
        lic = clean_str(row.get('license_number'))
        name = clean_str(row.get('full_name'))
        if not lic or not name:
            continue
        issue_d = parse_us_date(row.get('orig_regis_date'))
        exp_d = parse_us_date(row.get('lic_exp_date'))
        bond_exp = parse_us_date(row.get('bond_exp_date'))
        ins_exp = parse_us_date(row.get('ins_exp_date'))
        d_exp = days_until(exp_d, today=today)
        newly = is_recent(issue_d, today=today, window_days=newly_days)
        if mode == 'newly_licensed' and not newly:
            continue
        if mode == 'expiring_soon':
            min_days = min([d for d in (d_exp, days_until(bond_exp, today=today), days_until(ins_exp, today=today)) if d is not None], default=9999)
            if not (0 <= min_days <= expiring_days):
                continue
        signal = 'EXPIRING_SOON' if (d_exp is not None and 0 <= d_exp <= expiring_days) else ('NEWLY_LICENSED' if newly else 'ACTIVE_LICENSED')
        endorsement = clean_str(row.get('endorsement_text')) or clean_str(row.get('license_type')) or 'Licensed Contractor'
        county = clean_str(row.get('county_name'))
        # Privacy guard: omit rmi_name
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-OR-{lic}',
                    'sourceRegistry': 'us_or_ccb',
                    'registryName': 'Oregon Construction Contractors Board (CCB)',
                    'licensingState': 'OR',
                    'companyName': name,
                    'licenceNumber': lic,
                    'entityType': clean_str(row.get('exempt_text')) or None,
                    'tradeCategory': classify_us_trade(endorsement, name),
                    'rawLicenseType': endorsement,
                    'normalizedStatus': 'ACTIVE',
                    'rawStatus': 'Active (Bonded & Insured)',
                    'signalType': signal,
                    'isFlagged': False,
                    'isNewlyLicensed': newly,
                    'bondImpairedOrCancelled': False,
                    'issueDate': issue_d or None,
                    'expirationDate': exp_d or None,
                    'daysUntilExpiration': d_exp,
                    'eventDate': issue_d or exp_d or None,
                    'bondCompany': clean_str(row.get('bond_company')) or None,
                    'bondAmountUsd': parse_usd_int(row.get('bond_amount')),
                    'bondExpirationDate': bond_exp or None,
                    'insuranceCompany': clean_str(row.get('ins_company')) or None,
                    'insuranceAmountUsd': parse_usd_int(row.get('ins_amount')),
                    'insuranceExpirationDate': ins_exp or None,
                    'address': clean_str(row.get('address')) or None,
                    'city': clean_str(row.get('city')).title() or None,
                    'county': county.title() if county and county.lower() != 'out of state' else None,
                    'state': (clean_str(row.get('state')) or 'OR').upper()[:2],
                    'zipCode': format_zip(row.get('zip_code')),
                    'businessPhone': format_phone(row.get('phone_number')),
                    'sourceUrl': OR_VERIFY_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_or_ccb'],
            )
        )
        if len(out) >= limit:
            break
    out.sort(key=lambda r: r.get('issueDate') or '', reverse=True)
    return out


async def fetch_tx_tdlr(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    limit: int,
    today: date,
    newly_days: int,
    expiring_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    if mode in ('flagged_enforcement', 'newly_licensed'):
        # TDLR open-data table exposes currently active licences + MM/DD/YYYY expiration (no original issue date)
        return []
    in_types = ','.join(f"'{t}'" for t in TX_CONTRACTOR_TYPES)
    where_parts = [f'license_type in ({in_types})']
    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(
            f'(upper(business_name) like {like} or upper(license_type) like {like} '
            f'or upper(business_county) like {like} or license_number like {like})'
        )
    fetch_n = min(1000, max(limit * 4, 200))
    params = {'$where': ' AND '.join(where_parts), '$order': ':id DESC', '$limit': str(fetch_n)}
    rows = await http_get_json(client, build_socrata_url(TX_TDLR_URL, params))
    out: list[dict[str, Any]] = []
    for row in rows:
        lic = clean_str(row.get('license_number'))
        name = clean_str(row.get('business_name'))
        ltype = clean_str(row.get('license_type'))
        if not lic or not name:
            continue
        exp_d = parse_us_date(row.get('license_expiration_date_mmddccyy'))
        d_exp = days_until(exp_d, today=today)
        is_exp_soon = d_exp is not None and 0 <= d_exp <= expiring_days
        if mode == 'expiring_soon' and not is_exp_soon:
            continue
        county = clean_str(row.get('business_county')).title()
        # Privacy guard: omit owner_name
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-TX-{re.sub(r"[^A-Z0-9]+", "", ltype.upper())[:4]}-{lic}',
                    'sourceRegistry': 'us_tx_tdlr',
                    'registryName': 'Texas Dept. of Licensing & Regulation (TDLR)',
                    'licensingState': 'TX',
                    'companyName': name,
                    'licenceNumber': lic,
                    'tradeCategory': classify_us_trade(ltype, name),
                    'rawLicenseType': f'{ltype} ({clean_str(row.get("license_subtype"))})' if clean_str(row.get('license_subtype')) else ltype,
                    'normalizedStatus': 'ACTIVE',
                    'rawStatus': 'Active (TDLR)',
                    'signalType': 'EXPIRING_SOON' if is_exp_soon else 'ACTIVE_LICENSED',
                    'isFlagged': False,
                    'isNewlyLicensed': False,
                    'bondImpairedOrCancelled': False,
                    'expirationDate': exp_d or None,
                    'daysUntilExpiration': d_exp,
                    'eventDate': exp_d or None,
                    'county': county or None,
                    'city': f'{county} County' if county else None,
                    'state': 'TX',
                    'sourceUrl': TX_VERIFY_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_tx_tdlr'],
            )
        )
        if len(out) >= limit:
            break
    if mode == 'expiring_soon':
        out.sort(key=lambda r: r.get('expirationDate') or '9999-99-99')
    return out


async def fetch_ct_dcp(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    limit: int,
    today: date,
    newly_days: int,
    expiring_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    base: list[str] = ['businessname is not null']
    safe_q = sql_escape(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        base.append(f'(upper(businessname) like {like} or upper(city) like {like} or upper(fullcredentialcode) like {like})')

    async def run_branch(extra: list[str], order_by: str, n: int) -> list[dict[str, Any]]:
        url = build_socrata_url(
            CT_DCP_URL,
            {'$where': ' AND '.join([*base, *extra]), '$order': order_by, '$limit': str(max(1, min(1000, n)))},
        )
        return await http_get_json(client, url)

    today_iso = today.isoformat()
    if mode == 'newly_licensed':
        cutoff = (today - timedelta(days=newly_days)).isoformat()
        raw_rows = await run_branch(["status = 'ACTIVE'", f"issuedate >= '{cutoff}T00:00:00.000'"], 'issuedate DESC', limit)
    elif mode == 'flagged_enforcement':
        raw_rows = await run_branch(
            ["status in ('SUSPENDED','REVOKED','ACTIVE UNDER REVIEW','DENIED')"],
            'effectivedate DESC',
            limit,
        )
    elif mode == 'expiring_soon':
        end_iso = (today + timedelta(days=expiring_days)).isoformat()
        raw_rows = await run_branch(
            ["status = 'ACTIVE'", f"expirationdate >= '{today_iso}T00:00:00.000'", f"expirationdate <= '{end_iso}T23:59:59.000'"],
            'expirationdate ASC',
            limit,
        )
    else:
        half = max(4, limit // 2)
        act_r, flag_r = await asyncio.gather(
            run_branch(["status = 'ACTIVE'", 'issuedate is not null'], 'issuedate DESC', limit),
            run_branch(["status in ('SUSPENDED','REVOKED','ACTIVE UNDER REVIEW')"], 'effectivedate DESC', half),
        )
        raw_rows = interleave_streams([act_r, flag_r])[:limit]

    out: list[dict[str, Any]] = []
    for row in raw_rows:
        code = clean_str(row.get('fullcredentialcode')) or clean_str(row.get('credentialid'))
        name = clean_str(row.get('businessname')) or clean_str(row.get('name'))
        if not code or not name:
            continue
        raw_status = clean_str(row.get('status')) or 'ACTIVE'
        reason = clean_str(row.get('statusreason'))
        norm_status, is_flagged = normalize_us_status(raw_status)
        issue_d = parse_us_date(row.get('issuedate'))
        eff_d = parse_us_date(row.get('effectivedate'))
        exp_d = parse_us_date(row.get('expirationdate'))
        d_exp = days_until(exp_d, today=today)
        newly = (not is_flagged) and is_recent(issue_d, today=today, window_days=newly_days)
        if is_flagged:
            signal = f'{norm_status}_LICENSE'
        elif d_exp is not None and 0 <= d_exp <= expiring_days:
            signal = 'EXPIRING_SOON'
        elif newly:
            signal = 'NEWLY_LICENSED'
        else:
            signal = 'ACTIVE_LICENSED'
        cred = clean_str(row.get('credential')) or 'Home Improvement Contractor'
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-CT-{code}',
                    'sourceRegistry': 'us_ct_dcp',
                    'registryName': 'Connecticut Dept. of Consumer Protection (DCP)',
                    'licensingState': 'CT',
                    'companyName': name,
                    'licenceNumber': code,
                    'entityType': clean_str(row.get('type')).title() or None,
                    'tradeCategory': classify_us_trade(cred, name),
                    'rawLicenseType': cred.title(),
                    'normalizedStatus': norm_status,
                    'rawStatus': f'{raw_status} ({reason})' if reason and reason.lower() != raw_status.lower() else raw_status,
                    'signalType': signal,
                    'isFlagged': is_flagged,
                    'isNewlyLicensed': newly,
                    'bondImpairedOrCancelled': False,
                    'issueDate': issue_d or eff_d or None,
                    'expirationDate': exp_d or None,
                    'daysUntilExpiration': d_exp,
                    'eventDate': (eff_d if is_flagged else issue_d) or eff_d or exp_d or None,
                    'city': clean_str(row.get('city')).title() or None,
                    'state': (clean_str(row.get('state')) or 'CT').upper()[:2],
                    'zipCode': format_zip(row.get('zip')),
                    'sourceUrl': CT_VERIFY_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_ct_dcp'],
            )
        )
    return out


async def run_self_check(client: httpx.AsyncClient, sources: list[str]) -> dict[str, str]:
    urls = {
        'us_wa_lni': build_socrata_url(WA_LNI_URL, {'$limit': '1'}),
        'us_wa_bond_alerts': build_socrata_url(WA_LNI_BOND_URL, {'$limit': '1'}),
        'us_or_ccb': build_socrata_url(OR_CCB_URL, {'$limit': '1'}),
        'us_tx_tdlr': build_socrata_url(TX_TDLR_URL, {'$limit': '1'}),
        'us_ct_dcp': build_socrata_url(CT_DCP_URL, {'$limit': '1'}),
    }
    report: dict[str, str] = {}
    for src in sources:
        await http_get_json(client, urls[src], retries=1)
        report[src] = 'OK (HTTP 200 JSON)'
    return report


def build_offline_fixtures(count: int, *, today: date, extracted_at: str) -> list[dict[str, Any]]:
    rows = [
        ('us_wa_lni', 'WA', 'Seattle', 'ACTIVE', 'NEWLY_LICENSED', False, True, False, 'General / Home Improvement', 30000, None),
        ('us_wa_bond_alerts', 'WA', 'Tacoma', 'BOND_ALERT', 'BOND_CANCELLED_OR_IMPAIRED', True, False, True, 'Roofing & Exterior', 15000, None),
        ('us_or_ccb', 'OR', 'Portland', 'ACTIVE', 'NEWLY_LICENSED', False, True, False, 'General / Home Improvement', 25000, 1000000),
        ('us_tx_tdlr', 'TX', 'Austin', 'ACTIVE', 'ACTIVE_LICENSED', False, False, False, 'HVAC / Air Conditioning', None, None),
        ('us_ct_dcp', 'CT', 'Hartford', 'SUSPENDED', 'SUSPENDED_LICENSE', True, False, False, 'General / Home Improvement', None, None),
    ]
    out: list[dict[str, Any]] = []
    for i in range(1, count + 1):
        src, st, city, nst, sig, flg, newly, bimp, trade, bond, ins = rows[(i - 1) % len(rows)]
        ev = (today - timedelta(days=i)).isoformat()
        exp = (today + timedelta(days=180 + i)).isoformat()
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-{st}-FIX-{i:04d}',
                    'sourceRegistry': src,
                    'registryName': f'Offline US Registry ({src})',
                    'licensingState': st,
                    'companyName': f'Cascade Trade Builders #{i} LLC',
                    'licenceNumber': f'{st}LIC-{100000 + i}',
                    'tradeCategory': trade,
                    'rawLicenseType': trade,
                    'normalizedStatus': nst,
                    'rawStatus': nst,
                    'signalType': sig,
                    'isFlagged': flg,
                    'isNewlyLicensed': newly,
                    'bondImpairedOrCancelled': bimp,
                    'issueDate': ev,
                    'expirationDate': exp,
                    'daysUntilExpiration': 180 + i,
                    'eventDate': ev,
                    'bondAmountUsd': bond,
                    'insuranceAmountUsd': ins,
                    'city': city,
                    'state': st,
                    'contactEmail': f'owner{i}@gmail.com' if i % 2 == 0 else f'bids{i}@cascadetrade.com',
                    'sourceUrl': WA_VERIFY_URL,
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
        states = {s.upper() for s in coerce_str_list(raw_input.get('states')) if len(s.strip()) == 2}
        trades = set(coerce_str_list(raw_input.get('tradeCategory')))
        query = clean_str(raw_input.get('query'))
        newly_days = coerce_int(raw_input.get('newlyLicensedDays'), default=90, minimum=1, maximum=3650)
        expiring_days = coerce_int(raw_input.get('expiringWithinDays'), default=60, minimum=1, maximum=730)
        min_bond = coerce_int(raw_input.get('minBondAmountUsd'), default=0, minimum=0, maximum=10000000)
        if min_bond > 0:
            sources = [s for s in sources if s in ('us_wa_lni', 'us_wa_bond_alerts', 'us_or_ccb')]
        max_items = coerce_int(raw_input.get('maxItems'), default=25, minimum=1, maximum=5000)
        max_per_src = coerce_int(
            raw_input.get('maxItemsPerSource'),
            default=max(25, max_items) if len(sources) == 1 else 25,
            minimum=1,
            maximum=1000,
        )
        fetch_n = max(max_per_src, max_items) if len(sources) == 1 else max_per_src
        only_new = bool(raw_input.get('onlyNewSinceLastRun', False))
        state_key = clean_str(raw_input.get('stateKey') or 'us-contractors-license-delta')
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
            await Actor.set_status_message(f'Self-check OK across {len(report)} official US state registries (0 billable items).')
            return

        delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
        await delta.load()

        if offline_mode:
            candidates = build_offline_fixtures(max_items, today=today, extracted_at=extracted_at)
        else:
            timeout = httpx.Timeout(25.0, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={'User-Agent': USER_AGENT}) as client:
                async def run_src(src: str) -> list[dict[str, Any]]:
                    try:
                        if src == 'us_wa_lni':
                            return await fetch_wa_lni(client, mode=mode, query=query, limit=fetch_n, today=today, newly_days=newly_days, expiring_days=expiring_days, extracted_at=extracted_at)
                        if src == 'us_wa_bond_alerts':
                            return await fetch_wa_bond_alerts(client, mode=mode, query=query, limit=fetch_n, today=today, expiring_days=expiring_days, min_bond=min_bond, extracted_at=extracted_at)
                        if src == 'us_or_ccb':
                            return await fetch_or_ccb(client, mode=mode, query=query, limit=fetch_n, today=today, newly_days=newly_days, expiring_days=expiring_days, min_bond=min_bond, extracted_at=extracted_at)
                        if src == 'us_tx_tdlr':
                            return await fetch_tx_tdlr(client, mode=mode, query=query, limit=fetch_n, today=today, newly_days=newly_days, expiring_days=expiring_days, extracted_at=extracted_at)
                        if src == 'us_ct_dcp':
                            return await fetch_ct_dcp(client, mode=mode, query=query, limit=fetch_n, today=today, newly_days=newly_days, expiring_days=expiring_days, extracted_at=extracted_at)
                    except Exception as exc:
                        Actor.log.warning(f'Source "{src}" failed and was skipped: {exc}')
                    return []

                batches = await asyncio.gather(*(run_src(s) for s in sources))
                for s, rows in zip(sources, batches):
                    Actor.log.info(f'Source "{s}" returned {len(rows)} candidate records.')
                candidates = interleave_streams(batches)

        emitted = 0
        skipped_delta = 0
        budget_stopped = False
        seen_ids: set[str] = set()
        q_low = query.lower()

        try:
            for rec in candidates:
                if emitted >= max_items:
                    break
                if not offline_mode:
                    if states and rec.get('state') not in states and rec.get('licensingState') not in states:
                        continue
                    if trades and rec.get('tradeCategory') not in trades:
                        continue
                    if min_bond > 0 and (rec.get('bondAmountUsd') or 0) < min_bond:
                        continue
                    if q_low:
                        hay = ' '.join(
                            str(rec.get(k) or '')
                            for k in ('companyName', 'licenceNumber', 'businessId', 'city', 'county', 'rawLicenseType', 'bondCompany', 'insuranceCompany')
                        ).lower()
                        if q_low not in hay:
                            continue

                rid = str(rec['recordId'])
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)

                fp = f"{rec['normalizedStatus']}|{rec.get('expirationDate', '')}|{rec['bondImpairedOrCancelled']}"
                if not delta.is_new_or_changed(rid, fp):
                    skipped_delta += 1
                    continue

                outcome = await push_and_charge_item(rec)
                if outcome.pushed:
                    emitted += 1
                    await delta.mark_emitted(rid, fp)
                if outcome.limit_reached:
                    budget_stopped = True
                    break
        finally:
            await delta.flush()

        msg = f'Emitted {emitted} US licensed contractor records'
        if skipped_delta:
            msg += f' (skipped {skipped_delta} unchanged delta rows)'
        if budget_stopped:
            msg += ' [stopped cleanly at maxTotalChargeUsd]'
        await Actor.set_status_message(msg + '.')
        Actor.log.info(msg)
