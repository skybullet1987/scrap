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

LA_URL = 'https://data.lacity.org/resource/pi9x-tg5x.json'
LA_PORTAL = 'https://data.lacity.org/City-Infrastructure-Service-Requests/Building-and-Safety-Issued-Building-Permits/pi9x-tg5x'

AUSTIN_URL = 'https://data.austintexas.gov/resource/3syk-w9eu.json'
AUSTIN_PORTAL = 'https://data.austintexas.gov/Building-and-Development/Issued-Construction-Permits/3syk-w9eu'

SEATTLE_URL = 'https://data.seattle.gov/resource/76t5-zqzr.json'
SEATTLE_PORTAL = 'https://data.seattle.gov/Built-Environment/Building-Permits/76t5-zqzr'

CINCY_URL = 'https://data.cincinnati-oh.gov/resource/cfkj-xb9y.json'
CINCY_PORTAL = 'https://data.cincinnati-oh.gov/Thriving-Neighborhoods/Cincinnati-Building-Permits/cfkj-xb9y'

MD_URL = 'https://data.montgomerycountymd.gov/resource/m88u-pqki.json'
MD_PORTAL = 'https://data.montgomerycountymd.gov/Licenses-Permits/Residential-Permit/m88u-pqki'

TORONTO_URL = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/datastore_search'
TORONTO_RESOURCE_ID = '6d0229af-bc54-46de-9c2b-26759b01dd05'
TORONTO_PORTAL = 'https://open.toronto.ca/dataset/building-permits-active-permits/'

CALGARY_URL = 'https://data.calgary.ca/resource/c2es-76ed.json'
CALGARY_PORTAL = 'https://data.calgary.ca/Business-and-Economic-Activity/Building-Permits/c2es-76ed'

EDMONTON_URL = 'https://data.edmonton.ca/resource/24uj-dj8v.json'
EDMONTON_PORTAL = 'https://data.edmonton.ca/Urban-Planning-Economy/General-Building-Permits/24uj-dj8v'

VANCOUVER_URL = 'https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/issued-building-permits/records'
VANCOUVER_PORTAL = 'https://opendata.vancouver.ca/explore/dataset/issued-building-permits/'

ALL_SOURCES = (
    'us_los_angeles',
    'us_austin',
    'us_seattle',
    'us_cincinnati',
    'us_montgomery_md',
    'ca_toronto',
    'ca_calgary',
    'ca_edmonton',
    'ca_vancouver',
)
SOURCE_COUNTRY = {s: ('US' if s.startswith('us_') else 'CA') for s in ALL_SOURCES}
SOURCE_LICENSES = {
    'us_los_angeles': 'Public municipal open data — City of Los Angeles Dept. of Building and Safety (data.lacity.org).',
    'us_austin': 'Public municipal open data — City of Austin Development Services (data.austintexas.gov).',
    'us_seattle': 'Public municipal open data — City of Seattle SDCI (data.seattle.gov).',
    'us_cincinnati': 'Public municipal open data — City of Cincinnati Dept. of Buildings & Inspections (data.cincinnati-oh.gov).',
    'us_montgomery_md': 'Public county open data — Montgomery County, Maryland Permitting Services (data.montgomerycountymd.gov).',
    'ca_toronto': 'Contains information licensed under the Open Government Licence – Toronto.',
    'ca_calgary': 'Contains information licensed under the Open Government Licence – City of Calgary.',
    'ca_edmonton': 'Contains information licensed under the Open Data Terms of Use – City of Edmonton.',
    'ca_vancouver': 'Contains information licensed under the Open Government Licence – Vancouver.',
}

USER_AGENT = 'na-building-permits-radar/0.1 (+https://apify.com)'
_ISO_RE = re.compile(r'(\d{4}-\d{2}-\d{2})')
_DIGITS_RE = re.compile(r'\D+')
_POSTAL_RE = re.compile(r'\b([ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z])\s?(\d[ABCEGHJ-NPRSTV-Z]\d)\b', re.I)


def clean_str(value: Any, *, max_len: int = 0) -> str:
    if value is None:
        return ''
    text = re.sub(r'\s+', ' ', str(value)).strip().strip('"').strip()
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


def parse_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(round(value)) if value >= 0 else None
    text = clean_str(value).replace('$', '').replace(',', '').replace(' ', '')
    if not text or text.upper() == 'DO NOT UPDATE OR DELETE THIS INFO FIELD':
        return None
    try:
        v = float(text)
    except ValueError:
        return None
    return int(round(v)) if v >= 0 else None


def parse_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return round(float(value), 6)
    except (TypeError, ValueError):
        return None


def format_phone(value: Any) -> str | None:
    digits = _DIGITS_RE.sub('', clean_str(value))
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    if len(digits) == 10:
        return f'{digits[:3]}-{digits[3:6]}-{digits[6:]}'
    return None


def safe_uri(value: Any, fallback: str) -> str:
    if isinstance(value, dict):
        value = value.get('url')
    u = clean_str(value).replace(' ', '%20')
    return u if u.startswith(('http://', 'https://')) else fallback


def valuation_tier(amount: int | None) -> str:
    if amount is None:
        return 'UNSPECIFIED'
    if amount >= 1_000_000:
        return 'MEGA_1M_PLUS'
    if amount >= 250_000:
        return 'HIGH_250K_TO_1M'
    if amount >= 50_000:
        return 'MID_50K_TO_250K'
    return 'STANDARD_UNDER_50K'


def classify_property_class(*parts: str) -> str:
    blob = ' '.join(p for p in parts if p).lower()
    if any(k in blob for k in ('industrial', 'warehouse', 'manufacturing', 'factory', 'plant')):
        return 'Industrial'
    if any(k in blob for k in ('multifamily', 'multi-family', 'multi family', 'apartment', 'condo', 'townhouse', '3-plex', 'fourplex', 'duplex')):
        return 'Multifamily'
    if any(k in blob for k in ('commercial', 'office', 'retail', 'restaurant', 'mercantile', 'hotel', 'mixed use', 'school', 'hospital', 'institutional', 'assembly', 'obc')):
        return 'Commercial'
    if any(k in blob for k in ('residential', 'single family', 'sfd', 'detached', 'dwelling', 'house', 'home improvement', '1 or 2 family')):
        return 'Residential'
    return 'Other'


def detect_signal_tags(blob: str, *, solar_flag: bool = False, ev_flag: bool = False) -> tuple[list[str], bool]:
    low = blob.lower()
    tags: list[str] = []
    is_solar_ev = solar_flag or ev_flag or bool(re.search(r'\b(solar|photovoltaic|\bpv\b|battery\s+storage|powerwall|ev\s+charger|electric\s+vehicle)\b', low))
    if is_solar_ev:
        tags.append('Solar / EV')
    if re.search(r'\b(new\s+construction|new\s+building|bldg-new|single\s+construction|new\s+3\s+storey|to\s+construct\s+a\s+new)\b', low) or re.search(r'\bwork:new\b', low):
        tags.append('New Construction')
    if re.search(r'\b(demolit\w*|bldg-demo|tear\s+down)\b', low):
        tags.append('Demolition')
    if re.search(r'\b(tenant\s+improvement|interior\s+alteration|fit-?out|change\s+of\s+use|restaurant|retail|office)\b', low):
        tags.append('Commercial TI')
    if re.search(r'\b(hvac|heat\s*pump|furnace|boiler|mechanical|air\s+conditioning|chiller|ventilation)\b', low):
        tags.append('HVAC / Mechanical')
    if re.search(r'\b(electrical|panel\s+upgrade|service\s+upgrade|generator|switchgear)\b', low):
        tags.append('Electrical')
    if re.search(r'\b(plumbing|sanitary|sewer|water\s+main|sprinkler|backflow)\b', low):
        tags.append('Plumbing')
    if re.search(r'\b(re-?roof|roofing|shingle|cool\s+roof|skylight)\b', low):
        tags.append('Roofing')
    if re.search(r'\b(secondary\s+suite|\badu\b|laneway|garden\s+suite|basement\s+suite|multifamily|apartment|townhouse|condo)\b', low):
        tags.append('Multifamily / ADU')
    return tags, is_solar_ev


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
        return max(minimum, min(maximum, int(float(str(value).strip()))))
    except (TypeError, ValueError):
        return default


def coerce_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    items = [value] if isinstance(value, str) else (list(value) if isinstance(value, list) else [])
    return list(dict.fromkeys(clean_str(x) for x in items if clean_str(x)))


async def http_get_json(client: httpx.AsyncClient, url: str, *, params: dict[str, str] | None = None, retries: int = 2) -> Any:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(0.6 * (2**attempt))
    raise RuntimeError(f'GET {url[:130]} failed: {last_exc}')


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


def _make_record(
    *,
    source_metro: str,
    country: str,
    city: str,
    state_prov: str,
    permit_num: str,
    address: str,
    status: str,
    permit_type: str,
    work_class: str,
    raw_class: str,
    valuation: int | None,
    description: str,
    issue_date: str,
    source_url: str,
    extracted_at: str,
    neighborhood: str = '',
    postal_or_zip: str = '',
    contractor_name: str = '',
    contractor_phone: str | None = None,
    housing_units_added: int | None = None,
    applied_date: str = '',
    expiration_date: str = '',
    lat: float | None = None,
    lon: float | None = None,
    solar_flag: bool = False,
    ev_flag: bool = False,
) -> dict[str, Any]:
    cur = 'USD' if country == 'US' else 'CAD'
    pclass = classify_property_class(raw_class, permit_type, work_class, description)
    tags, is_sev = detect_signal_tags(f'{permit_type} work:{work_class} {raw_class} {description}', solar_flag=solar_flag, ev_flag=ev_flag)
    clean_pnum = re.sub(r'\s+', '-', permit_num.upper())
    return attach_license_and_sanitize(
        {
            'recordId': f'{country}-{source_metro.split("_", 1)[1].upper()[:3]}-{clean_pnum}',
            'sourceMetro': source_metro,
            'country': country,
            'city': city,
            'stateOrProvince': state_prov,
            'neighborhood': clean_str(neighborhood) if clean_str(neighborhood).upper() not in ('', 'N/A') else None,
            'address': clean_str(address) or f'{city}, {state_prov}',
            'postalOrZip': clean_str(postal_or_zip) or None,
            'permitNumber': permit_num,
            'status': clean_str(status) or 'Issued',
            'propertyClass': pclass,
            'permitType': clean_str(permit_type) or 'Building Permit',
            'workClass': clean_str(work_class) or None,
            'estimatedValuation': valuation,
            'currency': cur,
            'valuationTier': valuation_tier(valuation),
            'signalTags': tags,
            'isSolarOrEv': is_sev,
            'housingUnitsAdded': housing_units_added,
            'contractorName': clean_str(contractor_name) or None,
            'contractorPhone': contractor_phone,
            'description': clean_str(description, max_len=420) or f'{permit_type} at {address}',
            'appliedDate': applied_date or None,
            'issueDate': issue_date or None,
            'expirationDate': expiration_date or None,
            'latitude': lat,
            'longitude': lon,
            'sourceUrl': source_url,
            'extractedAt': extracted_at,
        },
        license_text=SOURCE_LICENSES[source_metro],
    )


async def fetch_los_angeles(
    client: httpx.AsyncClient,
    *,
    min_val: int,
    query: str,
    since_date: str,
    limit: int,
    extracted_at: str,
    solar_ev_only: bool = False,
) -> list[dict[str, Any]]:
    where = ['issue_date is not null']
    if min_val > 0:
        where.append(f'valuation is not null AND valuation::number >= {min_val}')
    if since_date:
        where.append(f"issue_date >= '{since_date}T00:00:00.000'")
    if solar_ev_only:
        where.append(
            "(upper(solar) = 'Y' OR upper(ev) = 'Y' OR upper(work_desc) like '%SOLAR%' "
            "OR upper(work_desc) like '%PHOTOVOLTAIC%' OR upper(work_desc) like '%EV CHARGER%' "
            "OR upper(work_desc) like '%ELECTRIC VEHICLE%')"
        )
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(work_desc) like {like} or upper(primary_address) like {like} or upper(permit_type) like {like} or upper(use_desc) like {like})')
    rows = await http_get_json(client, build_socrata_url(LA_URL, {'$where': ' AND '.join(where), '$order': 'issue_date DESC', '$limit': str(limit)}))
    return [
        _make_record(
            source_metro='us_los_angeles',
            country='US',
            city='Los Angeles',
            state_prov='CA',
            permit_num=clean_str(r.get('permit_nbr')),
            address=clean_str(r.get('primary_address')),
            postal_or_zip=clean_str(r.get('zip_code')),
            neighborhood=clean_str(r.get('apc')) or clean_str(r.get('cpa')),
            status=clean_str(r.get('status_desc')) or 'Issued',
            permit_type=clean_str(r.get('permit_type')),
            work_class=clean_str(r.get('permit_sub_type')),
            raw_class=clean_str(r.get('use_desc')),
            valuation=parse_int(r.get('valuation')),
            description=clean_str(r.get('work_desc')),
            issue_date=parse_iso_date(r.get('issue_date')),
            lat=parse_float(r.get('lat')),
            lon=parse_float(r.get('lon')),
            solar_flag=clean_str(r.get('solar')).upper() == 'Y',
            ev_flag=clean_str(r.get('ev')).upper() == 'Y',
            source_url=LA_PORTAL,
            extracted_at=extracted_at,
        )
        for r in rows
        if clean_str(r.get('permit_nbr'))
    ]


async def fetch_austin(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where = ['issue_date is not null']
    if min_val > 0:
        where.append(f'total_job_valuation >= {min_val}')
    if since_date:
        where.append(f"issue_date >= '{since_date}T00:00:00.000'")
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(description) like {like} or upper(contractor_company_name) like {like} or upper(original_address1) like {like})')
    rows = await http_get_json(client, build_socrata_url(AUSTIN_URL, {'$where': ' AND '.join(where), '$order': 'issue_date DESC', '$limit': str(limit)}))
    return [
        _make_record(
            source_metro='us_austin',
            country='US',
            city='Austin',
            state_prov='TX',
            permit_num=clean_str(r.get('permit_number')),
            address=clean_str(r.get('original_address1')) or clean_str(r.get('permit_location')),
            postal_or_zip=clean_str(r.get('original_zip')),
            status=clean_str(r.get('status_current')) or 'Active',
            permit_type=clean_str(r.get('permit_type_desc')) or clean_str(r.get('permittype')),
            work_class=clean_str(r.get('work_class')),
            raw_class=f"{clean_str(r.get('permit_class_mapped'))} {clean_str(r.get('permit_class'))}",
            valuation=parse_int(r.get('total_job_valuation')),
            contractor_name=clean_str(r.get('contractor_company_name')),
            contractor_phone=format_phone(r.get('contractor_phone')),
            housing_units_added=parse_int(r.get('housing_units')),
            description=clean_str(r.get('description')),
            applied_date=parse_iso_date(r.get('applieddate')),
            issue_date=parse_iso_date(r.get('issue_date')),
            expiration_date=parse_iso_date(r.get('expiresdate')),
            lat=parse_float(r.get('latitude')),
            lon=parse_float(r.get('longitude')),
            source_url=safe_uri(r.get('link'), AUSTIN_PORTAL),
            extracted_at=extracted_at,
        )
        for r in rows
        if clean_str(r.get('permit_number'))
    ]


async def fetch_seattle(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where = ['issueddate is not null']
    if min_val > 0:
        where.append(f'estprojectcost >= {min_val}')
    if since_date:
        where.append(f"issueddate >= '{since_date}T00:00:00.000'")
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(description) like {like} or upper(contractorcompanyname) like {like} or upper(originaladdress1) like {like})')
    rows = await http_get_json(client, build_socrata_url(SEATTLE_URL, {'$where': ' AND '.join(where), '$order': 'issueddate DESC', '$limit': str(limit)}))
    return [
        _make_record(
            source_metro='us_seattle',
            country='US',
            city='Seattle',
            state_prov='WA',
            permit_num=clean_str(r.get('permitnum')),
            address=clean_str(r.get('originaladdress1')),
            postal_or_zip=clean_str(r.get('originalzip')),
            status=clean_str(r.get('statuscurrent')) or 'Issued',
            permit_type=clean_str(r.get('permittypedesc')) or clean_str(r.get('permittypemapped')),
            work_class=clean_str(r.get('permittypemapped')),
            raw_class=f"{clean_str(r.get('permitclassmapped'))} {clean_str(r.get('permitclass'))}",
            valuation=parse_int(r.get('estprojectcost')),
            contractor_name=clean_str(r.get('contractorcompanyname')),
            housing_units_added=parse_int(r.get('housingunitsadded')),
            description=clean_str(r.get('description')),
            applied_date=parse_iso_date(r.get('applieddate')),
            issue_date=parse_iso_date(r.get('issueddate')),
            expiration_date=parse_iso_date(r.get('expiresdate')),
            lat=parse_float(r.get('latitude')),
            lon=parse_float(r.get('longitude')),
            source_url=safe_uri(r.get('link'), SEATTLE_PORTAL),
            extracted_at=extracted_at,
        )
        for r in rows
        if clean_str(r.get('permitnum'))
    ]


async def fetch_cincinnati(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where = ['issueddate is not null']
    if min_val > 0:
        where.append(f'estprojectcostdec is not null AND estprojectcostdec::number >= {min_val}')
    if since_date:
        where.append(f"issueddate >= '{since_date}T00:00:00.000'")
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(description) like {like} or upper(companyname) like {like} or upper(originaladdress1) like {like})')
    rows = await http_get_json(client, build_socrata_url(CINCY_URL, {'$where': ' AND '.join(where), '$order': 'issueddate DESC', '$limit': str(limit)}))
    return [
        _make_record(
            source_metro='us_cincinnati',
            country='US',
            city='Cincinnati',
            state_prov='OH',
            permit_num=clean_str(r.get('permitnum')),
            address=clean_str(r.get('originaladdress1')),
            postal_or_zip=clean_str(r.get('originalzip')),
            neighborhood=clean_str(r.get('neighborhood')),
            status=clean_str(r.get('statuscurrentmapped')) or clean_str(r.get('statuscurrent')),
            permit_type=clean_str(r.get('permittypemapped')) or 'Building',
            work_class=clean_str(r.get('workclassmapped')),
            raw_class=clean_str(r.get('permitclass')),
            valuation=parse_int(r.get('estprojectcostdec')),
            contractor_name=clean_str(r.get('companyname')),
            housing_units_added=parse_int(r.get('units')),
            description=clean_str(r.get('description')),
            applied_date=parse_iso_date(r.get('applieddate')),
            issue_date=parse_iso_date(r.get('issueddate')),
            expiration_date=parse_iso_date(r.get('expiresdate')),
            lat=parse_float(r.get('latitude')),
            lon=parse_float(r.get('longitude')),
            source_url=safe_uri(r.get('link'), CINCY_PORTAL),
            extracted_at=extracted_at,
        )
        for r in rows
        if clean_str(r.get('permitnum'))
    ]


async def fetch_montgomery_md(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where = ['issueddate is not null']
    if min_val > 0:
        where.append(f'declaredvaluation >= {min_val}')
    if since_date:
        where.append(f"issueddate >= '{since_date}T00:00:00.000'")
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(description) like {like} or upper(city) like {like} or upper(stname) like {like})')
    rows = await http_get_json(client, build_socrata_url(MD_URL, {'$where': ' AND '.join(where), '$order': 'issueddate DESC', '$limit': str(limit)}))
    out: list[dict[str, Any]] = []
    for r in rows:
        pnum = clean_str(r.get('permitno'))
        if not pnum:
            continue
        addr = ' '.join(p for p in (clean_str(r.get('stno')), clean_str(r.get('stname')), clean_str(r.get('suffix'))) if p)
        city = clean_str(r.get('city')).title() or 'Rockville'
        loc = r.get('location') if isinstance(r.get('location'), dict) else {}
        out.append(
            _make_record(
                source_metro='us_montgomery_md',
                country='US',
                city=city,
                state_prov='MD',
                neighborhood='Montgomery County (DC Metro)',
                permit_num=pnum,
                address=addr,
                postal_or_zip=clean_str(r.get('zip')),
                status=clean_str(r.get('status')) or 'Issued',
                permit_type=clean_str(r.get('applicationtype')).title() or 'Residential Permit',
                work_class=clean_str(r.get('worktype')),
                raw_class=clean_str(r.get('usecode')),
                valuation=parse_int(r.get('declaredvaluation')),
                description=clean_str(r.get('description')),
                applied_date=parse_iso_date(r.get('addeddate')),
                issue_date=parse_iso_date(r.get('issueddate')),
                lat=parse_float(loc.get('latitude')),
                lon=parse_float(loc.get('longitude')),
                source_url=MD_PORTAL,
                extracted_at=extracted_at,
            )
        )
    return out


async def fetch_toronto(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    params: dict[str, str] = {
        'resource_id': TORONTO_RESOURCE_ID,
        'sort': '"ISSUED_DATE" desc nulls last',
        'limit': str(min(500, max(limit * 5, 100))),
    }
    if query:
        params['q'] = query
    data = await http_get_json(client, TORONTO_URL, params=params)
    rows = data.get('result', {}).get('records', [])
    out: list[dict[str, Any]] = []
    for r in rows:
        pnum = clean_str(r.get('PERMIT_NUM'))
        if not pnum:
            continue
        val = parse_int(r.get('EST_CONST_COST'))
        if min_val > 0 and (val is None or val < min_val):
            continue
        iss = parse_iso_date(r.get('ISSUED_DATE'))
        if since_date and (not iss or iss < since_date):
            continue
        addr = ' '.join(p for p in (clean_str(r.get('STREET_NUM')), clean_str(r.get('STREET_NAME')), clean_str(r.get('STREET_TYPE')), clean_str(r.get('STREET_DIRECTION'))) if p)
        out.append(
            _make_record(
                source_metro='ca_toronto',
                country='CA',
                city='Toronto',
                state_prov='ON',
                permit_num=pnum,
                address=addr,
                postal_or_zip=clean_str(r.get('POSTAL')),
                status=clean_str(r.get('STATUS')) or 'Permit Issued',
                permit_type=clean_str(r.get('PERMIT_TYPE')),
                work_class=clean_str(r.get('WORK')),
                raw_class=f"{clean_str(r.get('STRUCTURE_TYPE'))} {clean_str(r.get('PROPOSED_USE'))}",
                valuation=val,
                contractor_name=clean_str(r.get('BUILDER_NAME')),
                housing_units_added=parse_int(r.get('DWELLING_UNITS_CREATED')),
                description=clean_str(r.get('DESCRIPTION')),
                applied_date=parse_iso_date(r.get('APPLICATION_DATE')),
                issue_date=iss,
                source_url=TORONTO_PORTAL,
                extracted_at=extracted_at,
            )
        )
        if len(out) >= limit:
            break
    return out


async def fetch_calgary(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where = ['issueddate is not null']
    if min_val > 0:
        where.append(f'estprojectcost >= {min_val}')
    if since_date:
        where.append(f"issueddate >= '{since_date}T00:00:00.000'")
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(description) like {like} or upper(contractorname) like {like} or upper(originaladdress) like {like})')
    rows = await http_get_json(client, build_socrata_url(CALGARY_URL, {'$where': ' AND '.join(where), '$order': 'issueddate DESC', '$limit': str(limit)}))
    return [
        _make_record(
            source_metro='ca_calgary',
            country='CA',
            city='Calgary',
            state_prov='AB',
            neighborhood=clean_str(r.get('communityname')).title(),
            permit_num=clean_str(r.get('permitnum')),
            address=clean_str(r.get('originaladdress')),
            status=clean_str(r.get('statuscurrent')) or 'Issued',
            permit_type=clean_str(r.get('permittype')),
            work_class=clean_str(r.get('workclass')),
            raw_class=clean_str(r.get('permitclassmapped')),
            valuation=parse_int(r.get('estprojectcost')),
            contractor_name=clean_str(r.get('contractorname')) or clean_str(r.get('applicantname')),
            housing_units_added=parse_int(r.get('housingunits')),
            description=clean_str(r.get('description')),
            applied_date=parse_iso_date(r.get('applieddate')),
            issue_date=parse_iso_date(r.get('issueddate')),
            lat=parse_float(r.get('latitude')),
            lon=parse_float(r.get('longitude')),
            source_url=CALGARY_PORTAL,
            extracted_at=extracted_at,
        )
        for r in rows
        if clean_str(r.get('permitnum'))
    ]


async def fetch_edmonton(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where = ['issue_date is not null']
    if min_val > 0:
        where.append(f'construction_value >= {min_val}')
    if since_date:
        where.append(f"issue_date >= '{since_date}T00:00:00.000'")
    sq = sql_escape(query)
    if sq:
        like = f"'%{sq.upper()}%'"
        where.append(f'(upper(job_description) like {like} or upper(address) like {like} or upper(neighbourhood) like {like})')
    rows = await http_get_json(client, build_socrata_url(EDMONTON_URL, {'$where': ' AND '.join(where), '$order': 'issue_date DESC', '$limit': str(limit)}))
    return [
        _make_record(
            source_metro='ca_edmonton',
            country='CA',
            city='Edmonton',
            state_prov='AB',
            neighborhood=clean_str(r.get('neighbourhood')).title(),
            permit_num=clean_str(r.get('row_id')),
            address=clean_str(r.get('address')),
            status='Issued',
            permit_type=clean_str(r.get('job_category')) or 'Building Permit',
            work_class=clean_str(r.get('work_type')) or clean_str(r.get('job_category')),
            raw_class=clean_str(r.get('building_type')),
            valuation=parse_int(r.get('construction_value')),
            housing_units_added=parse_int(r.get('units_added')),
            description=clean_str(r.get('job_description')),
            issue_date=parse_iso_date(r.get('issue_date')),
            lat=parse_float(r.get('latitude')),
            lon=parse_float(r.get('longitude')),
            source_url=EDMONTON_PORTAL,
            extracted_at=extracted_at,
        )
        for r in rows
        if clean_str(r.get('row_id'))
    ]


async def fetch_vancouver(client: httpx.AsyncClient, *, min_val: int, query: str, since_date: str, limit: int, extracted_at: str) -> list[dict[str, Any]]:
    where_parts = ['issuedate is not null']
    if min_val > 0:
        where_parts.append(f'projectvalue >= {min_val}')
    if since_date:
        where_parts.append(f"issuedate >= date'{since_date}'")
    sq = sql_escape(query).replace('"', '')
    if sq:
        where_parts.append(f'search("{sq}")')
    params = {
        'where': ' AND '.join(where_parts),
        'order_by': 'issuedate desc',
        'limit': str(min(100, limit)),
    }
    data = await http_get_json(client, VANCOUVER_URL, params=params)
    out: list[dict[str, Any]] = []
    for r in data.get('results', []):
        pnum = clean_str(r.get('permitnumber'))
        if not pnum:
            continue
        puse = r.get('propertyuse')
        puse_str = ' '.join(puse) if isinstance(puse, list) else clean_str(puse)
        addr = clean_str(r.get('address'))
        pm = _POSTAL_RE.search(addr)
        out.append(
            _make_record(
                source_metro='ca_vancouver',
                country='CA',
                city='Vancouver',
                state_prov='BC',
                neighborhood=clean_str(r.get('geolocalarea')),
                permit_num=pnum,
                address=addr,
                postal_or_zip=f'{pm.group(1).upper()} {pm.group(2).upper()}' if pm else '',
                status='Issued',
                permit_type=clean_str(r.get('permitcategory')) or 'Building Permit',
                work_class=clean_str(r.get('typeofwork')),
                raw_class=puse_str,
                valuation=parse_int(r.get('projectvalue')),
                contractor_name=clean_str(r.get('buildingcontractor')) or clean_str(r.get('applicant')),
                description=clean_str(r.get('projectdescription')),
                applied_date=parse_iso_date(r.get('permitnumbercreateddate')),
                issue_date=parse_iso_date(r.get('issuedate')),
                source_url=VANCOUVER_PORTAL,
                extracted_at=extracted_at,
            )
        )
    return out


async def run_self_check(client: httpx.AsyncClient, sources: list[str]) -> dict[str, str]:
    checks = {
        'us_los_angeles': (build_socrata_url(LA_URL, {'$limit': '1'}), None),
        'us_austin': (build_socrata_url(AUSTIN_URL, {'$limit': '1'}), None),
        'us_seattle': (build_socrata_url(SEATTLE_URL, {'$limit': '1'}), None),
        'us_cincinnati': (build_socrata_url(CINCY_URL, {'$limit': '1'}), None),
        'us_montgomery_md': (build_socrata_url(MD_URL, {'$limit': '1'}), None),
        'ca_toronto': (TORONTO_URL, {'resource_id': TORONTO_RESOURCE_ID, 'limit': '1'}),
        'ca_calgary': (build_socrata_url(CALGARY_URL, {'$limit': '1'}), None),
        'ca_edmonton': (build_socrata_url(EDMONTON_URL, {'$limit': '1'}), None),
        'ca_vancouver': (VANCOUVER_URL, {'limit': '1'}),
    }
    report: dict[str, str] = {}
    for src in sources:
        url, params = checks[src]
        await http_get_json(client, url, params=params, retries=1)
        report[src] = 'OK (HTTP 200 JSON)'
    return report


def build_offline_fixtures(count: int, *, today: date, extracted_at: str) -> list[dict[str, Any]]:
    metros = [
        ('us_los_angeles', 'US', 'Los Angeles', 'CA', 1250000, 'New Construction of Solar-Ready Mixed-Use Building', True),
        ('us_austin', 'US', 'Austin', 'TX', 850000, 'Commercial restaurant tenant improvement and HVAC', False),
        ('us_seattle', 'US', 'Seattle', 'WA', 2100000, 'Multifamily 8-unit residential development', False),
        ('ca_toronto', 'CA', 'Toronto', 'ON', 640000, 'Detached dwelling new construction with secondary suite', False),
        ('ca_vancouver', 'CA', 'Vancouver', 'BC', 320000, 'Office interior alteration and heat pump upgrade', False),
    ]
    out: list[dict[str, Any]] = []
    for i in range(1, count + 1):
        sm, ctry, city, st, val, desc, sev = metros[(i - 1) % len(metros)]
        rec = _make_record(
            source_metro=sm,
            country=ctry,
            city=city,
            state_prov=st,
            permit_num=f'BP-2026-{i:04d}',
            address=f'{100 + i} Main St',
            status='Issued',
            permit_type='Building Permit',
            work_class='New',
            raw_class='Commercial' if i % 2 else 'Multifamily',
            valuation=val,
            contractor_name=f'Summit Builders #{i} Corp',
            description=desc,
            issue_date=(today - timedelta(days=i)).isoformat(),
            solar_flag=sev,
            source_url=AUSTIN_PORTAL,
            extracted_at=extracted_at,
        )
        rec['contactEmail'] = f'owner{i}@gmail.com' if i % 2 == 0 else f'estimating{i}@summitbuilders.com'
        out.append(attach_license_and_sanitize(rec, license_text=SOURCE_LICENSES[sm]))
    return out


async def main() -> None:
    async with Actor:
        raw_input = await Actor.get_input() or {}
        if not isinstance(raw_input, dict):
            raw_input = {}

        req_sources = [s for s in coerce_str_list(raw_input.get('sources')) if s in ALL_SOURCES]
        sources = req_sources or list(ALL_SOURCES)
        countries = {c.upper() for c in coerce_str_list(raw_input.get('countries')) if c.upper() in ('US', 'CA')}
        if countries:
            sources = [s for s in sources if SOURCE_COUNTRY[s] in countries]
        prop_classes = set(coerce_str_list(raw_input.get('propertyClasses')))
        wanted_tags = set(coerce_str_list(raw_input.get('signalTags')))
        min_val = coerce_int(raw_input.get('minValuation'), default=50000, minimum=0, maximum=10_000_000_000)
        query = clean_str(raw_input.get('query'))
        since_date = parse_iso_date(raw_input.get('sinceDate'))
        max_items = coerce_int(raw_input.get('maxItems'), default=25, minimum=1, maximum=5000)
        max_per_src = coerce_int(
            raw_input.get('maxItemsPerSource'),
            default=max(25, max_items) if len(sources) == 1 else 15,
            minimum=1,
            maximum=500,
        )
        fetch_n = max(max_per_src, max_items) if len(sources) == 1 else max_per_src
        if prop_classes or wanted_tags:
            fetch_n = min(500, max(fetch_n * 3, 45))
        only_new = bool(raw_input.get('onlyNewSinceLastRun', False))
        state_key = clean_str(raw_input.get('stateKey') or 'na-building-permits-delta')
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
            await Actor.set_status_message(f'Self-check OK across {len(report)} North American permit portals (0 billable items).')
            return

        delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
        await delta.load()

        if offline_mode:
            candidates = build_offline_fixtures(max_items, today=today, extracted_at=extracted_at)
        else:
            dispatch = {
                'us_los_angeles': fetch_los_angeles,
                'us_austin': fetch_austin,
                'us_seattle': fetch_seattle,
                'us_cincinnati': fetch_cincinnati,
                'us_montgomery_md': fetch_montgomery_md,
                'ca_toronto': fetch_toronto,
                'ca_calgary': fetch_calgary,
                'ca_edmonton': fetch_edmonton,
                'ca_vancouver': fetch_vancouver,
            }
            timeout = httpx.Timeout(25.0, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={'User-Agent': USER_AGENT}) as client:
                async def run_src(src: str) -> list[dict[str, Any]]:
                    try:
                        extra_kw: dict[str, Any] = {'solar_ev_only': True} if (src == 'us_los_angeles' and wanted_tags == {'Solar / EV'}) else {}
                        return await dispatch[src](client, min_val=min_val, query=query, since_date=since_date, limit=fetch_n, extracted_at=extracted_at, **extra_kw)
                    except Exception as exc:
                        Actor.log.warning(f'Metro "{src}" failed and was skipped: {exc}')
                        return []

                batches = await asyncio.gather(*(run_src(s) for s in sources))
                candidates = interleave_streams(batches)

        emitted = 0
        skipped_delta = 0
        seen_ids: set[str] = set()
        q_low = query.lower()

        try:
            for rec in candidates:
                if emitted >= max_items:
                    break
                if not offline_mode:
                    if prop_classes and rec.get('propertyClass') not in prop_classes:
                        continue
                    if wanted_tags and not (wanted_tags & set(rec.get('signalTags') or [])):
                        continue
                    if min_val > 0 and (rec.get('estimatedValuation') or 0) < min_val:
                        continue
                    if since_date and (not rec.get('issueDate') or str(rec['issueDate']) < since_date):
                        continue
                    if q_low:
                        hay = ' '.join(str(rec.get(k) or '') for k in ('description', 'contractorName', 'address', 'permitType', 'neighborhood', 'permitNumber', 'city')).lower()
                        if q_low not in hay:
                            continue

                rid = str(rec['recordId'])
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)

                fp = f"{rec['status']}|{rec.get('estimatedValuation', '')}"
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

        await Actor.set_status_message(f'Emitted {emitted} North American building permit records' + (f' (skipped {skipped_delta} unchanged delta rows).' if skipped_delta else '.'))
