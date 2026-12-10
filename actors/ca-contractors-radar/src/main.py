from __future__ import annotations

import asyncio
import json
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

# Official Canadian provincial & municipal open-data endpoints (verified live)
RBQ_RESOURCE_ID = '32f6ec46-85fd-45e9-945b-965d9235840a'
DQ_DATASTORE_SQL_URL = 'https://www.donneesquebec.ca/recherche/api/3/action/datastore_search_sql'
DQ_DATASTORE_SEARCH_URL = 'https://www.donneesquebec.ca/recherche/api/3/action/datastore_search'
RBQ_PORTAL_URL = 'https://www.donneesquebec.ca/recherche/dataset/licencesactives'
RBQ_VERIFY_URL = 'https://www.pes.rbq.gouv.qc.ca/RegistreLicences/Recherche'

RENA_JSON_URL = (
    'https://www.donneesquebec.ca/recherche/dataset/14d93d62-16bf-48da-ae4f-4be21a32e2ad/'
    'resource/c8843f2e-16ef-4dfe-a5e3-4b4089fc3f9e/download/rena.json'
)
RENA_PORTAL_URL = 'https://www.donneesquebec.ca/recherche/dataset/registre-des-entreprises-non-admissibles-aux-contrats-publics-rena'

TORONTO_RESOURCE_ID = '169e90ba-3ae0-43dd-8b2f-919e87002f50'
TORONTO_DATASTORE_URL = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/datastore_search'
TORONTO_PORTAL_URL = 'https://open.toronto.ca/dataset/municipal-licensing-and-standards-business-licences-and-permits/'
TORONTO_CONTRACTOR_CATEGORIES = (
    'BUILDING RENOVATOR',
    'PLUMBING CONTRACTOR',
    'HEATING CONTRACTOR',
    'PLUMBING & HEATING CONTRACTOR',
    'DRIVEWAY PAVING CONTRACTOR',
    'DRAIN CONTRACTOR',
)

CALGARY_API_URL = 'https://data.calgary.ca/resource/vdjc-pybd.json'
CALGARY_PORTAL_URL = 'https://data.calgary.ca/Business-and-Economic-Activity/Calgary-Business-Licenses/vdjc-pybd'

EDMONTON_API_URL = 'https://data.edmonton.ca/resource/qhi4-bdpu.json'
EDMONTON_PORTAL_URL = 'https://data.edmonton.ca/Business-and-Economy/City-of-Edmonton-Business-Licences/qhi4-bdpu'

VANCOUVER_API_URL = 'https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/business-licences/records'
VANCOUVER_PORTAL_URL = 'https://opendata.vancouver.ca/explore/dataset/business-licences/'

ALL_SOURCES = ('qc_rbq', 'qc_rena', 'on_toronto', 'ab_calgary', 'ab_edmonton', 'bc_vancouver')
VALID_MODES = ('all_signals', 'newly_licensed', 'flagged_enforcement')
VALID_PROVINCES = frozenset({'QC', 'ON', 'AB', 'BC'})
SOURCE_PROVINCE = {
    'qc_rbq': 'QC',
    'qc_rena': 'QC',
    'on_toronto': 'ON',
    'ab_calgary': 'AB',
    'ab_edmonton': 'AB',
    'bc_vancouver': 'BC',
}
SOURCE_LICENSES = {
    'qc_rbq': 'Contains information licensed under CC BY 4.0 — Régie du bâtiment du Québec (Données Québec).',
    'qc_rena': 'Contains information licensed under CC BY 4.0 — Autorité des marchés publics (Données Québec).',
    'on_toronto': 'Contains information licensed under the Open Government Licence – Toronto.',
    'ab_calgary': 'Contains information licensed under the Open Government Licence – City of Calgary.',
    'ab_edmonton': 'Contains information licensed under the Open Data Terms of Use – City of Edmonton.',
    'bc_vancouver': 'Contains information licensed under the Open Government Licence – Vancouver.',
}

USER_AGENT = 'ca-contractors-radar/0.1 (+https://apify.com)'
_ISO_DATE_RE = re.compile(r'(\d{4}-\d{2}-\d{2})')
_POSTAL_RE = re.compile(r'\b([ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z])\s?(\d[ABCEGHJ-NPRSTV-Z]\d)\b', re.I)
_DIGITS_RE = re.compile(r'\D+')
_PAREN_PERSON_RE = re.compile(r'^\([^()]+\)$')

_CONSTRUCTION_RENA_RE = re.compile(
    r'\b('
    r'construction|b[aâ]timent|r[eé]novation|renovation|r[eé]no|entrepreneur|excavation|'
    r'toiture|roofing|plomberie|plumbing|heating|chauffage|ventilation|hvac|'
    r'[eé]lectri\w*|electric\w*|ma[cç]onnerie|masonry|b[eé]ton|concrete|pavage|paving|'
    r'asphalte|asphalt|charpent\w*|menuiser\w*|carpentr\w*|framing|d[eé]molition|'
    r'demolition|terrassement|d[eé]neigement|paysag\w*|landscap\w*|fondation|foundation|'
    r'isolation|insulation|peinture|painting|gypse|drywall|rev[eê]tement|siding|'
    r'fen[eê]tre|window|coffrage|structure|acier|steel|soudure|welding|forage|drilling|'
    r'aqueduc|egout|[eé]gout|g[eé]nie\s+civil|civil|travaux\s+publics|rbq|ccq|r-20|b-1\.1|'
    r'industrie\s+de\s+la\s+construction|m[eé]canique|mechanical|ascenseur|elevator|'
    r'gicleur|sprinkler|sinistre|restoration|immobilier|habitation|d[eé]velopp\w*'
    r')\b',
    re.I,
)

_RENA_PROV_PATTERN = (
    r'(?:Qu[eé]bec|QC|Ontario|ON|Nouveau-Brunswick|NB|Alberta|AB|'
    r'Colombie-Britannique|BC|Manitoba|MB|Saskatchewan|SK|Nouvelle-[EÉ]cosse|NS)'
)
_RENA_CITY_RE = re.compile(
    rf',\s*([^,()]+?)\s*(?:,\s*)?(?:\(\s*)?{_RENA_PROV_PATTERN}(?:\s*\))?'
    rf'(?:\s*,|\s+Canada|\s+[A-Z]\d[A-Z]|\s*$)',
    re.I,
)
_RENA_CITY_NOCOMMA_RE = re.compile(
    rf'\b([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ\'\-]+)\s+(?:\(\s*)?{_RENA_PROV_PATTERN}(?:\s*\))?'
    rf'(?:\s*,|\s+Canada|\s+[A-Z]\d[A-Z]|\s*$)',
)


def extract_rena_city(raw_addr: str) -> str:
    """Extract municipality from Quebec RENA address lines with optional commas/parentheses."""
    cleaned = clean_str(raw_addr)
    if not cleaned:
        return ''
    match = _RENA_CITY_RE.search(cleaned)
    if match:
        return clean_str(match.group(1)).strip(',')
    fallback = _RENA_CITY_NOCOMMA_RE.search(cleaned)
    return clean_str(fallback.group(1)).strip(',') if fallback else ''


def clean_str(value: Any) -> str:
    """Normalize arbitrary scalar values to single-spaced trimmed text."""
    if value is None:
        return ''
    return re.sub(r'\s+', ' ', str(value)).strip()


def parse_iso_date(value: Any) -> str:
    """Extract leading YYYY-MM-DD date string or return empty string."""
    text = clean_str(value)
    if not text:
        return ''
    match = _ISO_DATE_RE.search(text)
    if not match:
        return ''
    candidate = match.group(1)
    try:
        date.fromisoformat(candidate)
    except ValueError:
        return ''
    return candidate


def parse_int_amount(value: Any) -> int | None:
    """Parse CAD currency/numeric string (e.g. '40000', '40 000.00', 2.0) to integer."""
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


def format_phone(value: Any, ext: Any = None) -> str | None:
    """Format 10-digit North American business telephone cleanly."""
    raw = clean_str(value)
    if not raw:
        return None
    digits = _DIGITS_RE.sub('', raw)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    formatted = f'{digits[:3]}-{digits[3:6]}-{digits[6:]}' if len(digits) == 10 else raw
    clean_ext = clean_str(ext)
    if clean_ext:
        formatted = f'{formatted} ext. {clean_ext}'
    return formatted


def extract_postal_code(text: str) -> str | None:
    """Extract formatted Canadian postal code (A1A 1A1) if present."""
    match = _POSTAL_RE.search(text or '')
    if not match:
        return None
    return f'{match.group(1).upper()} {match.group(2).upper()}'


def sanitize_address(addr: str) -> str | None:
    """Return commercial street address, omitting masked residential placeholders."""
    cleaned = clean_str(addr)
    if not cleaned:
        return None
    lowered = cleaned.lower()
    if 'home based business' in lowered or 'non-resident business' in lowered:
        return None
    return cleaned


def is_newly_licensed_date(issue_date_iso: str, *, today: date, window_days: int) -> bool:
    """Return True when `issue_date_iso` falls within `[today - window_days, today + 7]`."""
    if not issue_date_iso:
        return False
    try:
        issued = date.fromisoformat(issue_date_iso)
    except ValueError:
        return False
    delta_days = (today - issued).days
    return -7 <= delta_days <= window_days


def classify_trade_category(raw_categories: str, *, source_registry: str, company_name: str = '') -> str:
    """Map heterogeneous registry categories into consistent normalized trade buckets."""
    if source_registry == 'qc_rena':
        return 'Public Debarment / Integrity'
    blob = f'{raw_categories} {company_name}'.lower()
    if re.search(r'\b(heating|hvac|furnace|heat\s*pump|refrigerat|ventilation|chauffage|climatisation)\b', blob):
        return 'HVAC / Heating'
    if re.search(r'\b(plumb\w*|drain|sewer|plomberie|aqueduc|[eé]gout)\b', blob):
        return 'Plumbing & Drain'
    if re.search(r'\b(paving|asphalt|driveway|pavage|roofing|toiture|siding|exterior|excavat\w*|landscap\w*)\b', blob):
        return 'Paving & Exterior'
    if re.search(r'\b(generale|g[eé]n[eé]rale|general\s+contractor|building\s+renovator|home\s+builder|construction,\s*contracting)\b', blob):
        return 'General / Renovation'
    if re.search(r'\b(specialisee|sp[eé]cialis[eé]e|trade\s+contractor|contractor|electrical|[eé]lectri\w*|masonry|concrete)\b', blob):
        return 'Specialty Trade'
    return 'General / Renovation'


def is_construction_related_rena(company_name: str, infraction: str) -> bool:
    """Return True when a Quebec RENA entry relates to construction laws or trade firms."""
    return bool(_CONSTRUCTION_RENA_RE.search(f'{company_name} {infraction}'))


def sql_escape_like(text: str) -> str:
    """Escape untrusted query text for safe single-quoted SQL / SoQL LIKE literals."""
    cleaned = re.sub(r'[\x00-\x1f;]+', ' ', text).strip()
    cleaned = cleaned.replace('--', ' ').replace('/*', ' ').replace('*/', ' ')
    return cleaned.replace("'", "''").replace('%', '').replace('_', '')


def coerce_int(value: Any, *, default: int, minimum: int, maximum: int) -> int:
    """Safely coerce an Actor input integer without raising on malformed strings."""
    if isinstance(value, bool) or value is None or value == '':
        return default
    try:
        parsed = int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def coerce_str_list(value: Any) -> list[str]:
    """Coerce a scalar string or JSON array input into a deduplicated list of strings."""
    if value is None:
        return []
    raw_items = [value] if isinstance(value, str) else (list(value) if isinstance(value, list) else [])
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        text = clean_str(item)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def build_socrata_url(base_url: str, params: dict[str, str]) -> str:
    """Build a Socrata SODA v2 URL keeping leading `$` operator parameter names unencoded."""
    query_str = '&'.join(f'{k}={quote(v, safe="")}' for k, v in params.items())
    return f'{base_url}?{query_str}'


async def http_get_json(client: httpx.AsyncClient, url: str, *, params: dict[str, str] | None = None, retries: int = 2) -> Any:
    """Perform a resilient GET JSON fetch with bounded exponential backoff."""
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
    raise RuntimeError(f'GET {url} failed after {retries + 1} attempts: {last_exc}')


def interleave_streams(streams: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Round-robin merge multiple ordered candidate lists for balanced multi-registry coverage."""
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


def _build_rena_infraction_summary(entry: dict[str, Any]) -> str:
    """Normalize Quebec RENA `Infraction` text (string or list of strings)."""
    raw = entry.get('Infraction')
    if isinstance(raw, list):
        parts = [clean_str(x) for x in raw if clean_str(x)]
        return ' | '.join(parts)[:600]
    return clean_str(raw)[:600]


async def load_rena_raw(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """Download the official Quebec AMP RENA public-contract debarment JSON feed (~1.6 MB)."""
    payload = await http_get_json(client, RENA_JSON_URL)
    rena_obj = payload.get('rena') if isinstance(payload, dict) else None
    inscriptions = rena_obj.get('inscription') if isinstance(rena_obj, dict) else None
    if isinstance(inscriptions, dict):
        return [inscriptions]
    if isinstance(inscriptions, list):
        return [x for x in inscriptions if isinstance(x, dict)]
    return []


def index_rena_by_neq(entries: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    """Build a NEQ -> latest debarment metadata index for cross-linking RBQ licences."""
    index: dict[str, dict[str, str]] = {}
    for entry in entries:
        neq = clean_str(entry.get('NEQ'))
        if not neq:
            continue
        start = parse_iso_date(entry.get('Inscription_registre'))
        end = parse_iso_date(entry.get('Fin_inadmissibilite'))
        reason = _build_rena_infraction_summary(entry)
        prev = index.get(neq)
        if prev is None or start >= prev.get('start', ''):
            index[neq] = {'start': start, 'end': end, 'reason': reason}
    return index


def _rbq_row_to_record(
    row: dict[str, Any],
    *,
    rena_index: dict[str, dict[str, str]],
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> dict[str, Any]:
    licence_no = clean_str(row.get('licence_no'))
    name = clean_str(row.get('name')) or clean_str(row.get('dba')) or f'RBQ Licence {licence_no}'
    dba = clean_str(row.get('dba'))
    if dba.lower() == name.lower():
        dba = ''
    neq = clean_str(row.get('neq'))
    raw_status = clean_str(row.get('raw_status')) or 'Active'
    is_restricted = clean_str(row.get('restricted')).lower().startswith('o')
    rena_hit = rena_index.get(neq) if neq else None
    is_debarred = rena_hit is not None

    issue_date = parse_iso_date(row.get('issued'))
    renewal_date = parse_iso_date(row.get('renewal'))
    res_start = parse_iso_date(row.get('res_start')) or (rena_hit['start'] if rena_hit else '')
    res_end = parse_iso_date(row.get('res_end')) or (rena_hit['end'] if rena_hit else '')
    newly_flag = (not is_restricted and not is_debarred) and is_newly_licensed_date(
        issue_date, today=today, window_days=newly_licensed_days
    )

    if is_restricted or is_debarred:
        norm_status = 'RESTRICTED' if is_restricted else 'DEBARRED'
        signal_type = 'RESTRICTED_PUBLIC_CONTRACTS' if is_restricted else 'DEBARRED_INELIGIBLE'
        is_flagged = True
        event_date = res_start or issue_date
    elif newly_flag:
        norm_status = 'ACTIVE'
        signal_type = 'NEWLY_LICENSED'
        is_flagged = False
        event_date = issue_date
    else:
        norm_status = 'ACTIVE'
        signal_type = 'ACTIVE_LICENSED'
        is_flagged = False
        event_date = issue_date

    cats = clean_str(row.get('cats'))
    subcats = clean_str(row.get('subcats'))
    raw_categories = f'{cats}: {subcats}' if cats and subcats else (cats or subcats or clean_str(row.get('ltype')))
    if len(raw_categories) > 400:
        raw_categories = raw_categories[:397].rstrip() + '...'

    addr = sanitize_address(clean_str(row.get('addr')))
    reason_parts: list[str] = []
    if is_restricted:
        reason_parts.append('Restricted from Quebec public contracts (RBQ Restriction = Oui).')
    if rena_hit and rena_hit.get('reason'):
        reason_parts.append(f'RENA cross-link: {rena_hit["reason"]}')

    return attach_license_and_sanitize(
        {
            'recordId': f'QC-RBQ-{licence_no}',
            'sourceRegistry': 'qc_rbq',
            'registryName': 'Régie du bâtiment du Québec (RBQ)',
            'companyName': name,
            'operatingName': dba or None,
            'licenceNumber': licence_no or None,
            'businessNumber': neq or None,
            'province': 'QC',
            'city': clean_str(row.get('city')) or None,
            'region': clean_str(row.get('region')) or None,
            'address': addr,
            'postalCode': extract_postal_code(addr or ''),
            'normalizedStatus': norm_status,
            'rawStatus': f'{raw_status} (Restriction: {"Oui" if is_restricted else "Non"})',
            'signalType': signal_type,
            'isFlagged': is_flagged,
            'isNewlyLicensed': newly_flag,
            'isDebarredOnRena': is_debarred,
            'tradeCategory': classify_trade_category(raw_categories, source_registry='qc_rbq', company_name=name),
            'rawCategories': raw_categories or None,
            'legalForm': clean_str(row.get('legal_form')) or clean_str(row.get('ltype')) or None,
            'issueDate': issue_date or None,
            'expiryOrRenewalDate': renewal_date or None,
            'eventDate': event_date or None,
            'restrictionStartDate': res_start or None,
            'restrictionEndDate': res_end or None,
            'enforcementReason': ' '.join(reason_parts) or None,
            'suretyBondProvider': clean_str(row.get('bond_co')) or None,
            'suretyBondAmountCad': parse_int_amount(row.get('bond_amt')),
            'businessPhone': format_phone(row.get('phone')),
            'contactEmail': clean_str(row.get('email')) or None,
            'sourceUrl': RBQ_VERIFY_URL,
            'extractedAt': extracted_at,
        },
        license_text=SOURCE_LICENSES['qc_rbq'],
    )


async def fetch_qc_rbq(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    since_date: str,
    limit: int,
    exclude_sole_prop: bool,
    rena_index: dict[str, dict[str, str]],
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    """Query the live daily Quebec RBQ CKAN SQL datastore grouped by distinct licence number."""
    select_cols = (
        '"Numero de licence" AS licence_no, '
        'MAX("Statut de la licence") AS raw_status, '
        'MAX("Nom de l\'intervenant") AS name, '
        'MAX("Autre nom") AS dba, '
        'MAX("NEQ") AS neq, '
        'MAX("Type de licence") AS ltype, '
        'MAX("Date de delivrance") AS issued, '
        'MAX("Date du paiement annuel") AS renewal, '
        'MAX("Restriction") AS restricted, '
        'MAX("Date de debut de la restriction") AS res_start, '
        'MAX("Date de fin de la restriction") AS res_end, '
        'MAX("Association ou compagnie fournissant le cautionnement") AS bond_co, '
        'MAX("Montant de la caution") AS bond_amt, '
        'MAX("Courriel") AS email, '
        'MAX("Numero de telephone") AS phone, '
        'MAX("Municipalite") AS city, '
        'MAX("Region administrative") AS region, '
        'MAX("Adresse") AS addr, '
        'MAX("Statut juridique") AS legal_form, '
        'STRING_AGG(DISTINCT "Categorie", \', \') AS cats, '
        'STRING_AGG(DISTINCT "Sous-categories", \' | \') AS subcats'
    )

    base_clauses: list[str] = []
    if exclude_sole_prop:
        base_clauses.append('"Statut juridique" != \'Personne physique\'')
        base_clauses.append('("NEQ" IS NULL OR "NEQ" NOT LIKE \'22%\')')
    safe_q = sql_escape_like(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        base_clauses.append(
            f'(UPPER("Nom de l\'intervenant") LIKE {like} '
            f'OR UPPER(COALESCE("Autre nom", \'\')) LIKE {like} '
            f'OR UPPER(COALESCE("Municipalite", \'\')) LIKE {like} '
            f'OR UPPER(COALESCE("Association ou compagnie fournissant le cautionnement", \'\')) LIKE {like} '
            f'OR "Numero de licence" LIKE {like} '
            f'OR COALESCE("NEQ", \'\') LIKE {like})'
        )

    async def run_branch(extra_clauses: list[str], order_by: str, branch_limit: int) -> list[dict[str, Any]]:
        where_sql = ' AND '.join([*base_clauses, *extra_clauses]) or '1=1'
        sql = (
            f'SELECT {select_cols} FROM "{RBQ_RESOURCE_ID}" '
            f'WHERE {where_sql} '
            f'GROUP BY "Numero de licence" '
            f'ORDER BY {order_by} '
            f'LIMIT {max(1, min(1000, branch_limit))}'
        )
        data = await http_get_json(client, DQ_DATASTORE_SQL_URL, params={'sql': sql})
        rows = data.get('result', {}).get('records', [])
        return [
            _rbq_row_to_record(
                r,
                rena_index=rena_index,
                today=today,
                newly_licensed_days=newly_licensed_days,
                extracted_at=extracted_at,
            )
            for r in rows
            if clean_str(r.get('licence_no'))
        ]

    cutoff_new = (today - timedelta(days=newly_licensed_days)).isoformat()
    effective_new_since = max(cutoff_new, since_date) if since_date else cutoff_new

    if mode == 'flagged_enforcement':
        extra = ['"Restriction" = \'Oui\'']
        if since_date:
            extra.append(f'"Date de debut de la restriction" >= \'{since_date}\'')
        return await run_branch(extra, 'MAX("Date de debut de la restriction") DESC NULLS LAST', limit)

    if mode == 'newly_licensed':
        extra = [
            '"Type de licence" = \'Entrepreneur\'',
            '"Date de delivrance" IS NOT NULL',
            f'"Date de delivrance" >= \'{effective_new_since}\'',
        ]
        return await run_branch(extra, 'MAX("Date de delivrance") DESC', limit)

    # all_signals: fetch both newly issued entrepreneurs AND restricted licences in parallel
    new_clauses = ['"Type de licence" = \'Entrepreneur\'', '"Date de delivrance" IS NOT NULL']
    res_clauses = ['"Restriction" = \'Oui\'']
    if since_date:
        new_clauses.append(f'"Date de delivrance" >= \'{since_date}\'')
        res_clauses.append(f'"Date de debut de la restriction" >= \'{since_date}\'')
    half_res = max(5, min(50, limit // 2))
    new_rows, res_rows = await asyncio.gather(
        run_branch(new_clauses, 'MAX("Date de delivrance") DESC', limit),
        run_branch(res_clauses, 'MAX("Date de debut de la restriction") DESC NULLS LAST', half_res),
    )
    return interleave_streams([new_rows, res_rows])[:limit]


def build_qc_rena_records(
    entries: list[dict[str, Any]],
    *,
    mode: str,
    construction_only: bool,
    exclude_sole_prop: bool,
    since_date: str,
    query: str,
    limit: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    """Convert raw Quebec AMP RENA debarment entries into PIPEDA-safe contractor records."""
    if mode == 'newly_licensed':
        return []

    q_lower = query.lower()
    records: list[dict[str, Any]] = []
    sorted_entries = sorted(
        entries,
        key=lambda e: (
            parse_iso_date(e.get('Inscription_registre')),
            1 if _CONSTRUCTION_RENA_RE.search(clean_str(e.get('Nom_entreprise'))) else 0,
            clean_str(e.get('NEQ')),
        ),
        reverse=True,
    )
    seen_ids: set[str] = set()
    for entry in sorted_entries:
        # PIPEDA guard: never read or emit individual-person / shareholder / residence fields
        company = clean_str(entry.get('Nom_entreprise'))
        person_name = clean_str(entry.get('Nom_personne_physique'))
        if not company:
            continue
        neq = clean_str(entry.get('NEQ'))
        is_sole_prop = neq.startswith('22') or (bool(person_name) and company.lower() == person_name.lower())
        if exclude_sole_prop and is_sole_prop:
            continue

        infraction = _build_rena_infraction_summary(entry)
        if construction_only and not is_construction_related_rena(company, infraction):
            continue

        start_date = parse_iso_date(entry.get('Inscription_registre'))
        end_date = parse_iso_date(entry.get('Fin_inadmissibilite'))
        if since_date and (not start_date or start_date < since_date):
            continue

        raw_addr = clean_str(entry.get('Adresse'))
        city = extract_rena_city(raw_addr)

        if q_lower:
            haystack = f'{company} {neq} {city} {raw_addr} {infraction}'.lower()
            if q_lower not in haystack:
                continue

        key_core = neq or re.sub(r'[^A-Z0-9]+', '-', company.upper()).strip('-')[:40]
        record_id = f'QC-RENA-{key_core}-{start_date or "ACTIVE"}'
        if record_id in seen_ids:
            continue
        seen_ids.add(record_id)

        records.append(
            attach_license_and_sanitize(
                {
                    'recordId': record_id,
                    'sourceRegistry': 'qc_rena',
                    'registryName': 'Autorité des marchés publics — RENA (Quebec Debarment Registry)',
                    'companyName': company,
                    'businessNumber': neq or None,
                    'province': 'QC',
                    'city': city or None,
                    'address': sanitize_address(raw_addr),
                    'postalCode': extract_postal_code(raw_addr),
                    'normalizedStatus': 'DEBARRED',
                    'rawStatus': 'Inadmissible aux contrats publics (RENA)',
                    'signalType': 'DEBARRED_INELIGIBLE',
                    'isFlagged': True,
                    'isNewlyLicensed': False,
                    'isDebarredOnRena': True,
                    'tradeCategory': 'Public Debarment / Integrity',
                    'rawCategories': 'Quebec Public Contracts Ineligibility Registry (RENA)',
                    'legalForm': 'Sole Proprietorship (NEQ 22)' if is_sole_prop else 'Registered Entity',
                    'eventDate': start_date or None,
                    'restrictionStartDate': start_date or None,
                    'restrictionEndDate': end_date or None,
                    'expiryOrRenewalDate': end_date or None,
                    'enforcementReason': infraction or 'Listed on Quebec RENA register of enterprises ineligible for public contracts.',
                    'sourceUrl': RENA_PORTAL_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['qc_rena'],
            )
        )
        if len(records) >= limit:
            break
    return records


def _toronto_row_to_record(
    row: dict[str, Any],
    *,
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> dict[str, Any]:
    licence_no = clean_str(row.get('Licence No.'))
    client_name = clean_str(row.get('Client Name'))
    operating_name = clean_str(row.get('Operating Name'))
    company_name = operating_name or client_name or f'Toronto Licence {licence_no}'
    dba = client_name if (operating_name and client_name and operating_name.lower() != client_name.lower()) else ''

    category = clean_str(row.get('Category'))
    endorsements = clean_str(row.get('Endorsements')).rstrip(';')
    raw_categories = f'{category} ({endorsements})' if (endorsements and endorsements.upper() != category.upper()) else category
    # PIPEDA note: intentionally omit Free Form Conditions Line 1/2 which may name individual exam-takers
    conditions = clean_str(row.get('Conditions')).rstrip(';')

    issue_date = parse_iso_date(row.get('Issued'))
    cancel_date = parse_iso_date(row.get('Cancel Date'))
    updated_date = parse_iso_date(row.get('Last Record Update'))
    newly_flag = (not cancel_date) and is_newly_licensed_date(issue_date, today=today, window_days=newly_licensed_days)

    if cancel_date:
        norm_status = 'CANCELLED'
        raw_status = f'Cancelled ({cancel_date})'
        signal_type = 'CANCELLED_REVOKED'
        is_flagged = True
        event_date = cancel_date
    elif newly_flag:
        norm_status = 'ACTIVE'
        raw_status = 'Issued'
        signal_type = 'NEWLY_LICENSED'
        is_flagged = False
        event_date = issue_date
    else:
        norm_status = 'ACTIVE'
        raw_status = 'Issued'
        signal_type = 'ACTIVE_LICENSED'
        is_flagged = False
        event_date = issue_date or updated_date

    addr_parts = [clean_str(row.get(k)) for k in ('Licence Address Line 1', 'Licence Address Line 2', 'Licence Address Line 3')]
    full_addr = ', '.join(p for p in addr_parts if p)
    line2 = clean_str(row.get('Licence Address Line 2'))
    city = clean_str(line2.split(',')[0]).title() if line2 else 'Toronto'
    ward = clean_str(row.get('Ward'))

    return attach_license_and_sanitize(
        {
            'recordId': f'ON-TOR-{licence_no}',
            'sourceRegistry': 'on_toronto',
            'registryName': 'City of Toronto Municipal Licensing & Standards',
            'companyName': company_name,
            'operatingName': dba or None,
            'licenceNumber': licence_no or None,
            'province': 'ON',
            'city': city or 'Toronto',
            'region': f'Ward {ward}' if ward else None,
            'address': sanitize_address(full_addr),
            'postalCode': extract_postal_code(clean_str(row.get('Licence Address Line 3')) or full_addr),
            'normalizedStatus': norm_status,
            'rawStatus': raw_status,
            'signalType': signal_type,
            'isFlagged': is_flagged,
            'isNewlyLicensed': newly_flag,
            'isDebarredOnRena': False,
            'tradeCategory': classify_trade_category(raw_categories, source_registry='on_toronto', company_name=company_name),
            'rawCategories': raw_categories or None,
            'issueDate': issue_date or None,
            'eventDate': event_date or None,
            'restrictionStartDate': cancel_date or None,
            'enforcementReason': conditions if (cancel_date and conditions) else (conditions[:300] if conditions else None),
            'businessPhone': format_phone(row.get('Business Phone'), row.get('Business Phone Ext.')),
            'sourceUrl': TORONTO_PORTAL_URL,
            'extractedAt': extracted_at,
        },
        license_text=SOURCE_LICENSES['on_toronto'],
    )


async def fetch_on_toronto(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    limit: int,
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    """Fetch newly issued and/or recently cancelled Toronto MLS trade contractor licences."""
    per_cat = max(4, min(200, (limit // 2) + 4))
    cats = TORONTO_CONTRACTOR_CATEGORIES if limit >= 6 else TORONTO_CONTRACTOR_CATEGORIES[:4]

    async def query_cat(category: str, sort_expr: str, row_limit: int) -> list[dict[str, Any]]:
        params: dict[str, str] = {
            'resource_id': TORONTO_RESOURCE_ID,
            'filters': json.dumps({'Category': category}),
            'sort': sort_expr,
            'limit': str(row_limit),
        }
        if query:
            params['q'] = query
        data = await http_get_json(client, TORONTO_DATASTORE_URL, params=params)
        recs = data.get('result', {}).get('records', [])
        return [
            _toronto_row_to_record(r, today=today, newly_licensed_days=newly_licensed_days, extracted_at=extracted_at)
            for r in recs
            if clean_str(r.get('Licence No.'))
        ]

    tasks: list[asyncio.Future[list[dict[str, Any]]] | Any] = []
    if mode == 'flagged_enforcement':
        for cat in cats:
            tasks.append(query_cat(cat, '"Cancel Date" desc nulls last', per_cat))
        batches = await asyncio.gather(*tasks)
        flagged = [r for batch in batches for r in batch if r['isFlagged']]
        flagged.sort(key=lambda r: r.get('eventDate') or '', reverse=True)
        return flagged[:limit]

    if mode == 'newly_licensed':
        for cat in cats:
            tasks.append(query_cat(cat, '"Issued" desc nulls last', per_cat))
        batches = await asyncio.gather(*tasks)
        fresh = [r for batch in batches for r in batch if r['isNewlyLicensed']]
        fresh.sort(key=lambda r: r.get('eventDate') or '', reverse=True)
        return fresh[:limit]

    # all_signals: interleave freshest issuances with freshest cancellations across Toronto categories
    issued_tasks = [query_cat(cat, '"Issued" desc nulls last', max(3, per_cat // 2)) for cat in cats]
    cancel_tasks = [query_cat(cat, '"Cancel Date" desc nulls last', max(3, per_cat // 2)) for cat in cats[:3]]
    all_batches = await asyncio.gather(*issued_tasks, *cancel_tasks)
    issued_rows = [r for b in all_batches[: len(issued_tasks)] for r in b if not r['isFlagged']]
    cancel_rows = [r for b in all_batches[len(issued_tasks) :] for r in b if r['isFlagged']]
    issued_rows.sort(key=lambda r: r.get('eventDate') or '', reverse=True)
    cancel_rows.sort(key=lambda r: r.get('eventDate') or '', reverse=True)
    return interleave_streams([issued_rows, cancel_rows])[:limit]


async def fetch_ab_calgary(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    since_date: str,
    limit: int,
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    """Fetch newly licensed and renewal-at-risk / closing contractors from City of Calgary SODA."""
    where_parts = ["upper(licencetypes) like '%CONTRACTOR%'"]
    if mode == 'flagged_enforcement':
        where_parts.append("jobstatusdesc in ('Close in Progress','Pending Renewal','Renewal Invoiced')")
    elif mode == 'newly_licensed':
        cutoff = (today - timedelta(days=newly_licensed_days)).isoformat()
        eff = max(cutoff, since_date) if since_date else cutoff
        where_parts.append(f"first_iss_dt >= '{eff}T00:00:00.000'")
    else:
        where_parts.append('first_iss_dt is not null')
        if since_date:
            where_parts.append(f"first_iss_dt >= '{since_date}T00:00:00.000'")

    safe_q = sql_escape_like(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(
            f"(upper(tradename) like {like} or upper(licencetypes) like {like} or upper(comdistnm) like {like})"
        )

    params = {
        '$where': ' AND '.join(where_parts),
        '$order': 'first_iss_dt DESC',
        '$limit': str(max(1, min(1000, limit))),
    }
    rows = await http_get_json(client, build_socrata_url(CALGARY_API_URL, params))
    out: list[dict[str, Any]] = []
    for row in rows:
        bus_id = clean_str(row.get('getbusid'))
        name = clean_str(row.get('tradename'))
        if not bus_id or not name:
            continue
        raw_status = clean_str(row.get('jobstatusdesc')) or 'Licensed'
        status_low = raw_status.lower()
        issue_date = parse_iso_date(row.get('first_iss_dt'))
        exp_date = parse_iso_date(row.get('exp_dt'))
        is_flagged_status = any(tok in status_low for tok in ('close', 'pending renewal', 'renewal invoiced'))
        newly_flag = (not is_flagged_status) and is_newly_licensed_date(
            issue_date, today=today, window_days=newly_licensed_days
        )

        if 'close' in status_low:
            norm_status, signal_type, is_flagged = 'CLOSING', 'CLOSING_IN_PROGRESS', True
        elif 'pending renewal' in status_low or 'renewal invoiced' in status_low:
            norm_status, signal_type, is_flagged = 'PENDING_RENEWAL', 'RENEWAL_AT_RISK', True
        elif newly_flag:
            norm_status, signal_type, is_flagged = 'ACTIVE', 'NEWLY_LICENSED', False
        else:
            norm_status, signal_type, is_flagged = 'ACTIVE', 'ACTIVE_LICENSED', False

        raw_types = clean_str(row.get('licencetypes'))
        home_occ = clean_str(row.get('homeoccind')).upper() == 'Y'
        addr = None if home_occ else sanitize_address(clean_str(row.get('address')))
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'AB-CGY-{bus_id}',
                    'sourceRegistry': 'ab_calgary',
                    'registryName': 'City of Calgary Business Licenses',
                    'companyName': name,
                    'licenceNumber': bus_id,
                    'province': 'AB',
                    'city': 'Calgary',
                    'region': clean_str(row.get('comdistnm')).title() or None,
                    'address': addr,
                    'postalCode': extract_postal_code(addr or ''),
                    'normalizedStatus': norm_status,
                    'rawStatus': raw_status,
                    'signalType': signal_type,
                    'isFlagged': is_flagged,
                    'isNewlyLicensed': newly_flag,
                    'isDebarredOnRena': False,
                    'tradeCategory': classify_trade_category(raw_types, source_registry='ab_calgary', company_name=name),
                    'rawCategories': raw_types or None,
                    'legalForm': 'Home Occupation' if home_occ else 'Commercial Premises',
                    'issueDate': issue_date or None,
                    'expiryOrRenewalDate': exp_date or None,
                    'eventDate': issue_date or exp_date or None,
                    'sourceUrl': CALGARY_PORTAL_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['ab_calgary'],
            )
        )
    return out


async def fetch_ab_edmonton(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    since_date: str,
    limit: int,
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    """Fetch newly licensed and active/expiring contractors from City of Edmonton SODA."""
    if mode == 'flagged_enforcement':
        # Edmonton's public dataset publishes valid active licences only (no cancelled/suspended rows)
        return []

    where_parts = [
        "(upper(business_licence_category) like '%CONTRACTING%' or upper(business_licence_category) like '%CONTRACTOR%')",
        'originalissuedate is not null',
    ]
    if mode == 'newly_licensed':
        cutoff = (today - timedelta(days=newly_licensed_days)).isoformat()
        eff = max(cutoff, since_date) if since_date else cutoff
        where_parts.append(f"originalissuedate >= '{eff}T00:00:00.000'")
    elif since_date:
        where_parts.append(f"originalissuedate >= '{since_date}T00:00:00.000'")

    safe_q = sql_escape_like(query)
    if safe_q:
        like = f"'%{safe_q.upper()}%'"
        where_parts.append(
            f"(upper(business_name) like {like} or upper(business_licence_category) like {like} or upper(neighbourhood) like {like})"
        )

    params = {
        '$where': ' AND '.join(where_parts),
        '$order': 'originalissuedate DESC',
        '$limit': str(max(1, min(1000, limit))),
    }
    rows = await http_get_json(client, build_socrata_url(EDMONTON_API_URL, params))
    out: list[dict[str, Any]] = []
    for row in rows:
        ext_id = clean_str(row.get('externalid'))
        name = clean_str(row.get('business_name'))
        if not ext_id or not name:
            continue
        orig_date = parse_iso_date(row.get('originalissuedate'))
        recent_date = parse_iso_date(row.get('most_recent_issue_date'))
        exp_date = parse_iso_date(row.get('expiry_date'))
        issue_date = orig_date or recent_date
        newly_flag = is_newly_licensed_date(issue_date, today=today, window_days=newly_licensed_days)
        raw_cat = clean_str(row.get('business_licence_category'))
        addr = sanitize_address(clean_str(row.get('business_address')))
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'AB-EDM-{ext_id}',
                    'sourceRegistry': 'ab_edmonton',
                    'registryName': 'City of Edmonton Business Licences',
                    'companyName': name,
                    'licenceNumber': ext_id,
                    'province': 'AB',
                    'city': 'Edmonton',
                    'region': clean_str(row.get('neighbourhood')) or clean_str(row.get('ward')) or None,
                    'address': addr,
                    'postalCode': extract_postal_code(addr or ''),
                    'normalizedStatus': 'ACTIVE',
                    'rawStatus': 'Issued',
                    'signalType': 'NEWLY_LICENSED' if newly_flag else 'ACTIVE_LICENSED',
                    'isFlagged': False,
                    'isNewlyLicensed': newly_flag,
                    'isDebarredOnRena': False,
                    'tradeCategory': classify_trade_category(raw_cat, source_registry='ab_edmonton', company_name=name),
                    'rawCategories': raw_cat or None,
                    'legalForm': clean_str(row.get('licencetype')) or None,
                    'issueDate': issue_date or None,
                    'expiryOrRenewalDate': exp_date or None,
                    'eventDate': issue_date or None,
                    'sourceUrl': EDMONTON_PORTAL_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['ab_edmonton'],
            )
        )
    return out


def _vancouver_row_to_record(
    row: dict[str, Any],
    *,
    exclude_sole_prop: bool,
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> dict[str, Any] | None:
    lic_no = clean_str(row.get('licencenumber')) or clean_str(row.get('licencersn'))
    legal_name = clean_str(row.get('businessname'))
    trade_name = clean_str(row.get('businesstradename'))
    if not lic_no or (not legal_name and not trade_name):
        return None
    is_paren_person = bool(_PAREN_PERSON_RE.match(legal_name))
    if exclude_sole_prop and is_paren_person and not trade_name:
        return None
    # PIPEDA guard: prefer commercial trade name when legal field is a parenthesized natural person
    if is_paren_person and trade_name:
        company_name = trade_name
        operating_name = ''
    else:
        company_name = trade_name or legal_name.strip('()')
        operating_name = legal_name if (trade_name and legal_name and not is_paren_person and trade_name.lower() != legal_name.lower()) else ''

    raw_status = clean_str(row.get('status')) or 'Issued'
    st_low = raw_status.lower()
    issue_date = parse_iso_date(row.get('issueddate'))
    exp_date = parse_iso_date(row.get('expireddate'))
    extract_date = parse_iso_date(row.get('extractdate'))
    newly_flag = st_low == 'issued' and is_newly_licensed_date(issue_date, today=today, window_days=newly_licensed_days)

    if st_low == 'cancelled':
        norm_status, signal_type, is_flagged = 'CANCELLED', 'CANCELLED_REVOKED', True
    elif st_low in ('inactive', 'gone out of business'):
        norm_status, signal_type, is_flagged = 'INACTIVE', 'INACTIVE_CLOSED', True
    elif st_low == 'pending':
        norm_status, signal_type, is_flagged = 'PENDING', 'PENDING_APPLICATION', False
    elif newly_flag:
        norm_status, signal_type, is_flagged = 'ACTIVE', 'NEWLY_LICENSED', False
    else:
        norm_status, signal_type, is_flagged = 'ACTIVE', 'ACTIVE_LICENSED', False

    btype = clean_str(row.get('businesstype'))
    bsub = clean_str(row.get('businesssubtype'))
    raw_cat = f'{btype} — {bsub}' if bsub else btype
    street_parts = [clean_str(row.get(k)) for k in ('unit', 'house', 'street')]
    street = ' '.join(p for p in street_parts if p)
    city = clean_str(row.get('city')) or 'Vancouver'
    postal = extract_postal_code(clean_str(row.get('postalcode')))
    addr = sanitize_address(', '.join(p for p in (street, city, clean_str(row.get('province')) or 'BC', postal or '') if p)) if street else None

    return attach_license_and_sanitize(
        {
            'recordId': f'BC-VAN-{lic_no}',
            'sourceRegistry': 'bc_vancouver',
            'registryName': 'City of Vancouver Business Licences',
            'companyName': company_name,
            'operatingName': operating_name or None,
            'licenceNumber': lic_no,
            'province': 'BC',
            'city': city,
            'region': clean_str(row.get('localarea')) or None,
            'address': addr,
            'postalCode': postal,
            'normalizedStatus': norm_status,
            'rawStatus': raw_status,
            'signalType': signal_type,
            'isFlagged': is_flagged,
            'isNewlyLicensed': newly_flag,
            'isDebarredOnRena': False,
            'tradeCategory': classify_trade_category(raw_cat, source_registry='bc_vancouver', company_name=company_name),
            'rawCategories': raw_cat or None,
            'issueDate': issue_date or None,
            'expiryOrRenewalDate': exp_date or None,
            'eventDate': issue_date or extract_date or None,
            'employeeCount': parse_int_amount(row.get('numberofemployees')),
            'sourceUrl': VANCOUVER_PORTAL_URL,
            'extractedAt': extracted_at,
        },
        license_text=SOURCE_LICENSES['bc_vancouver'],
    )


async def fetch_bc_vancouver(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    since_date: str,
    limit: int,
    exclude_sole_prop: bool,
    today: date,
    newly_licensed_days: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    """Fetch newly licensed and cancelled/inactive contractors from Vancouver Opendatasoft v2.1."""
    safe_q = sql_escape_like(query).replace('"', '')
    base_where = 'search(businesstype,"Contractor")'
    if safe_q:
        base_where += f' AND search("{safe_q}")'

    async def query_branch(extra_where: str, order_by: str, branch_limit: int) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        offset = 0
        target = max(1, min(1000, branch_limit))
        while len(collected) < target:
            page_size = min(100, target - len(collected))
            params = {
                'where': f'{base_where} AND {extra_where}',
                'order_by': order_by,
                'limit': str(page_size),
                'offset': str(offset),
            }
            data = await http_get_json(client, VANCOUVER_API_URL, params=params)
            rows = data.get('results', [])
            if not rows:
                break
            for row in rows:
                rec = _vancouver_row_to_record(
                    row,
                    exclude_sole_prop=exclude_sole_prop,
                    today=today,
                    newly_licensed_days=newly_licensed_days,
                    extracted_at=extracted_at,
                )
                if rec is not None:
                    collected.append(rec)
            offset += len(rows)
            if len(rows) < page_size:
                break
        return collected[:target]

    cutoff = (today - timedelta(days=newly_licensed_days)).isoformat()
    eff_new_since = max(cutoff, since_date) if since_date else cutoff

    if mode == 'flagged_enforcement':
        where = 'status in ("Cancelled","Inactive","Gone Out of Business")'
        if since_date:
            where += f" AND issueddate >= date'{since_date}'"
        else:
            where += ' AND issueddate is not null'
        return await query_branch(where, 'issueddate desc', limit)

    if mode == 'newly_licensed':
        where = f"status = \"Issued\" AND issueddate >= date'{eff_new_since}'"
        return await query_branch(where, 'issueddate desc', limit)

    new_where = 'status = "Issued" AND issueddate is not null'
    flag_where = 'status in ("Cancelled","Inactive","Gone Out of Business") AND issueddate is not null'
    if since_date:
        new_where += f" AND issueddate >= date'{since_date}'"
        flag_where += f" AND issueddate >= date'{since_date}'"
    new_rows, flag_rows = await asyncio.gather(
        query_branch(new_where, 'issueddate desc', limit),
        query_branch(flag_where, 'issueddate desc', max(5, limit // 2)),
    )
    return interleave_streams([new_rows, flag_rows])[:limit]


async def run_self_check(client: httpx.AsyncClient, sources: list[str]) -> dict[str, str]:
    """Probe selected upstream open-data APIs without emitting billable records."""
    checks: dict[str, tuple[str, dict[str, str] | None]] = {
        'qc_rbq': (DQ_DATASTORE_SEARCH_URL, {'resource_id': RBQ_RESOURCE_ID, 'limit': '1'}),
        'qc_rena': (RENA_JSON_URL, None),
        'on_toronto': (TORONTO_DATASTORE_URL, {'resource_id': TORONTO_RESOURCE_ID, 'limit': '1'}),
        'ab_calgary': (build_socrata_url(CALGARY_API_URL, {'$limit': '1'}), None),
        'ab_edmonton': (build_socrata_url(EDMONTON_API_URL, {'$limit': '1'}), None),
        'bc_vancouver': (VANCOUVER_API_URL, {'limit': '1'}),
    }
    report: dict[str, str] = {}
    for src in sources:
        url, params = checks[src]
        if src == 'qc_rena':
            resp = await client.head(url)
            status = resp.status_code if resp.status_code < 400 else (await client.get(url)).status_code
            report[src] = f'OK (HTTP {status})'
        else:
            await http_get_json(client, url, params=params, retries=1)
            report[src] = 'OK (HTTP 200 JSON)'
    return report


def build_offline_fixtures(count: int, *, today: date, extracted_at: str) -> list[dict[str, Any]]:
    """Generate deterministic offline fixtures for $0 PPE billing, delta, PIPEDA, and budget-cap tests."""
    templates = [
        ('qc_rbq', 'QC', 'Montréal', 'ACTIVE', 'NEWLY_LICENSED', False, True, False, 'General / Renovation', 40000),
        ('qc_rbq', 'QC', 'Québec', 'RESTRICTED', 'RESTRICTED_PUBLIC_CONTRACTS', True, False, True, 'Specialty Trade', 20000),
        ('qc_rena', 'QC', 'Laval', 'DEBARRED', 'DEBARRED_INELIGIBLE', True, False, True, 'Public Debarment / Integrity', None),
        ('on_toronto', 'ON', 'Toronto', 'CANCELLED', 'CANCELLED_REVOKED', True, False, False, 'General / Renovation', None),
        ('ab_calgary', 'AB', 'Calgary', 'PENDING_RENEWAL', 'RENEWAL_AT_RISK', True, False, False, 'Paving & Exterior', None),
        ('ab_edmonton', 'AB', 'Edmonton', 'ACTIVE', 'NEWLY_LICENSED', False, True, False, 'General / Renovation', None),
        ('bc_vancouver', 'BC', 'Vancouver', 'INACTIVE', 'INACTIVE_CLOSED', True, False, False, 'Plumbing & Drain', None),
    ]
    out: list[dict[str, Any]] = []
    for i in range(1, count + 1):
        src, prov, city, norm_st, sig, flagged, newly, debarred, trade, bond = templates[(i - 1) % len(templates)]
        ev_date = (today - timedelta(days=i)).isoformat()
        email = f'owner{i}@gmail.com' if i % 2 == 0 else f'estimating{i}@example-builders.ca'
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'{prov}-{src.upper()}-FIX-{i:04d}',
                    'sourceRegistry': src,
                    'registryName': f'Offline Fixture Registry ({src})',
                    'companyName': f'Maple Ridge Builders #{i} Inc.',
                    'licenceNumber': f'LIC-{202600 + i}',
                    'businessNumber': f'117800{i:04d}' if prov == 'QC' else None,
                    'province': prov,
                    'city': city,
                    'normalizedStatus': norm_st,
                    'rawStatus': norm_st.title(),
                    'signalType': sig,
                    'isFlagged': flagged,
                    'isNewlyLicensed': newly,
                    'isDebarredOnRena': debarred,
                    'tradeCategory': trade,
                    'rawCategories': trade,
                    'issueDate': ev_date,
                    'eventDate': ev_date,
                    'suretyBondAmountCad': bond,
                    'contactEmail': email,
                    'sourceUrl': RBQ_PORTAL_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES[src],
            )
        )
    return out


def matches_filters(
    record: dict[str, Any],
    *,
    mode: str,
    provinces: set[str],
    trade_categories: set[str],
    query: str,
    since_date: str,
) -> bool:
    """Apply consistent Python-side filters across all unified contractor records."""
    if provinces and record.get('province') not in provinces:
        return False
    if trade_categories and record.get('tradeCategory') not in trade_categories:
        return False
    if mode == 'newly_licensed' and not record.get('isNewlyLicensed'):
        return False
    if mode == 'flagged_enforcement' and not record.get('isFlagged'):
        return False
    ev_date = str(record.get('eventDate') or '')
    if since_date and (not ev_date or ev_date < since_date):
        return False
    if query:
        q_low = query.lower()
        haystack = ' '.join(
            str(record.get(k) or '')
            for k in (
                'companyName',
                'operatingName',
                'licenceNumber',
                'businessNumber',
                'city',
                'region',
                'tradeCategory',
                'rawCategories',
                'suretyBondProvider',
                'enforcementReason',
            )
        ).lower()
        if q_low not in haystack:
            return False
    return True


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

        provinces = {p.upper() for p in coerce_str_list(raw_input.get('provinces')) if p.upper() in VALID_PROVINCES}
        if provinces:
            sources = [s for s in sources if SOURCE_PROVINCE[s] in provinces]

        trade_categories = set(coerce_str_list(raw_input.get('tradeCategory')))
        query = clean_str(raw_input.get('query'))
        since_date = parse_iso_date(raw_input.get('sinceDate'))
        newly_licensed_days = coerce_int(raw_input.get('newlyLicensedDays'), default=90, minimum=1, maximum=3650)
        construction_only_rena = bool(raw_input.get('constructionOnlyRena', True))
        exclude_sole_prop = bool(raw_input.get('excludeSoleProprietors', False))
        max_items = coerce_int(raw_input.get('maxItems'), default=25, minimum=1, maximum=5000)
        default_per_source = max(25, max_items) if len(sources) == 1 else 25
        max_items_per_source = coerce_int(
            raw_input.get('maxItemsPerSource'),
            default=default_per_source,
            minimum=1,
            maximum=1000,
        )
        # If delta mode is active on a single source, expand fetch window cleanly to allow draining
        fetch_per_source = max(max_items_per_source, max_items) if len(sources) == 1 else max_items_per_source
        only_new = bool(raw_input.get('onlyNewSinceLastRun', False))
        state_key = clean_str(raw_input.get('stateKey') or 'ca-contractors-radar-delta')
        self_check = bool(raw_input.get('selfCheck', False))
        offline_mode = os.getenv('PPE_OFFLINE_FIXTURE') == '1'

        now_utc = datetime.now(UTC)
        today = now_utc.date()
        extracted_at = now_utc.replace(microsecond=0).isoformat()

        if self_check:
            if offline_mode:
                await Actor.set_status_message('Self-check OK (offline fixture mode; 0 billable items emitted).')
                return
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers={'User-Agent': USER_AGENT}) as client:
                report = await run_self_check(client, sources or list(ALL_SOURCES))
            await Actor.set_value('SELF_CHECK_REPORT', {'checkedAt': extracted_at, 'sources': report})
            await Actor.set_status_message(f'Self-check OK across {len(report)} official registries (0 billable items).')
            return

        if not sources and not offline_mode:
            await Actor.set_status_message('No official registries matched the selected sources and province filter.')
            return

        delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
        await delta.load()

        if offline_mode:
            candidates = build_offline_fixtures(max_items, today=today, extracted_at=extracted_at)
        else:
            timeout = httpx.Timeout(25.0, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={'User-Agent': USER_AGENT}) as client:
                rena_entries: list[dict[str, Any]] = []
                rena_index: dict[str, dict[str, str]] = {}
                if 'qc_rena' in sources or ('qc_rbq' in sources and mode != 'newly_licensed'):
                    try:
                        rena_entries = await load_rena_raw(client)
                        rena_index = index_rena_by_neq(rena_entries)
                        Actor.log.info(f'Loaded {len(rena_entries)} Quebec RENA entries ({len(rena_index)} unique NEQs).')
                    except Exception as exc:
                        Actor.log.warning(f'Quebec RENA feed unavailable ({exc}); proceeding without NEQ debarment cross-link.')

                async def run_source(src: str) -> list[dict[str, Any]]:
                    try:
                        if src == 'qc_rbq':
                            return await fetch_qc_rbq(
                                client,
                                mode=mode,
                                query=query,
                                since_date=since_date,
                                limit=fetch_per_source,
                                exclude_sole_prop=exclude_sole_prop,
                                rena_index=rena_index,
                                today=today,
                                newly_licensed_days=newly_licensed_days,
                                extracted_at=extracted_at,
                            )
                        if src == 'qc_rena':
                            return build_qc_rena_records(
                                rena_entries,
                                mode=mode,
                                construction_only=construction_only_rena,
                                exclude_sole_prop=exclude_sole_prop,
                                since_date=since_date,
                                query=query,
                                limit=fetch_per_source,
                                extracted_at=extracted_at,
                            )
                        if src == 'on_toronto':
                            return await fetch_on_toronto(
                                client,
                                mode=mode,
                                query=query,
                                limit=fetch_per_source,
                                today=today,
                                newly_licensed_days=newly_licensed_days,
                                extracted_at=extracted_at,
                            )
                        if src == 'ab_calgary':
                            return await fetch_ab_calgary(
                                client,
                                mode=mode,
                                query=query,
                                since_date=since_date,
                                limit=fetch_per_source,
                                today=today,
                                newly_licensed_days=newly_licensed_days,
                                extracted_at=extracted_at,
                            )
                        if src == 'ab_edmonton':
                            return await fetch_ab_edmonton(
                                client,
                                mode=mode,
                                query=query,
                                since_date=since_date,
                                limit=fetch_per_source,
                                today=today,
                                newly_licensed_days=newly_licensed_days,
                                extracted_at=extracted_at,
                            )
                        if src == 'bc_vancouver':
                            return await fetch_bc_vancouver(
                                client,
                                mode=mode,
                                query=query,
                                since_date=since_date,
                                limit=fetch_per_source,
                                exclude_sole_prop=exclude_sole_prop,
                                today=today,
                                newly_licensed_days=newly_licensed_days,
                                extracted_at=extracted_at,
                            )
                    except Exception as exc:
                        Actor.log.warning(f'Source "{src}" failed and was skipped: {exc}')
                    return []

                per_source_results = await asyncio.gather(*(run_source(s) for s in sources))
                for src, rows in zip(sources, per_source_results):
                    Actor.log.info(f'Source "{src}" returned {len(rows)} candidate records.')
                candidates = interleave_streams(per_source_results)

        emitted = 0
        skipped_delta = 0
        budget_stopped = False
        seen_in_run: set[str] = set()

        try:
            for record in candidates:
                if emitted >= max_items:
                    break
                if not offline_mode and not matches_filters(
                    record,
                    mode=mode,
                    provinces=provinces,
                    trade_categories=trade_categories,
                    query=query,
                    since_date=since_date,
                ):
                    continue

                record_id = str(record['recordId'])
                if record_id in seen_in_run:
                    continue
                seen_in_run.add(record_id)

                fingerprint = f"{record['normalizedStatus']}|{record.get('eventDate', '')}|{record['isDebarredOnRena']}"
                if not delta.is_new_or_changed(record_id, fingerprint):
                    skipped_delta += 1
                    continue

                outcome = await push_and_charge_item(record)
                if outcome.pushed:
                    emitted += 1
                    await delta.mark_emitted(record_id, fingerprint)
                if outcome.limit_reached:
                    budget_stopped = True
                    Actor.log.info('Actor spending cap reached; stopping gracefully with zero unbilled rows.')
                    break
        finally:
            await delta.flush()

        summary = f'Emitted {emitted} Canadian contractor radar records'
        if skipped_delta:
            summary += f' (skipped {skipped_delta} unchanged delta rows)'
        if budget_stopped:
            summary += ' [stopped cleanly at maxTotalChargeUsd]'
        await Actor.set_status_message(summary + '.')
        Actor.log.info(summary)
