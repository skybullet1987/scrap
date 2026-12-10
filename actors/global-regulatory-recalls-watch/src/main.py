from __future__ import annotations

import asyncio
import email.utils
import hashlib
import html
import os
import re
import xml.etree.ElementTree as ET
from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import quote

import httpx
from apify import Actor

from .billing import push_and_charge_item
from .compliance import attach_license_and_sanitize
from .delta_state import DeltaStateManager

OPENFDA_ENDPOINTS = {
    'us_fda_food': ('https://api.fda.gov/food/enforcement.json', 'US FDA (Food)', 'Food & Beverage', 'https://www.accessdata.fda.gov/scripts/ires/index.cfm'),
    'us_fda_drug': ('https://api.fda.gov/drug/enforcement.json', 'US FDA (Drugs)', 'Pharmaceuticals', 'https://www.accessdata.fda.gov/scripts/ires/index.cfm'),
    'us_fda_device': ('https://api.fda.gov/device/enforcement.json', 'US FDA (Devices)', 'Medical Devices', 'https://www.accessdata.fda.gov/scripts/ires/index.cfm'),
}
CPSC_API_URL = 'https://www.saferproducts.gov/RestWebServices/Recall'
CPSC_PORTAL_URL = 'https://www.cpsc.gov/Recalls'
USDA_FSIS_URL = 'https://www.fsis.usda.gov/fsis/api/recall/v/1'
USDA_PORTAL_URL = 'https://www.fsis.usda.gov/recalls'
CFIA_RSS_URL = 'https://recalls-rappels.canada.ca/en/feed/cfia-alerts-recalls'
CFIA_PORTAL_URL = 'https://recalls-rappels.canada.ca/en'
RENA_JSON_URL = (
    'https://www.donneesquebec.ca/recherche/dataset/14d93d62-16bf-48da-ae4f-4be21a32e2ad/'
    'resource/c8843f2e-16ef-4dfe-a5e3-4b4089fc3f9e/download/rena.json'
)
RENA_PORTAL_URL = 'https://www.donneesquebec.ca/recherche/dataset/registre-des-entreprises-non-admissibles-aux-contrats-publics-rena'

ALL_SOURCES = (
    'us_fda_food',
    'us_fda_drug',
    'us_fda_device',
    'us_cpsc',
    'us_usda_fsis',
    'ca_cfia_recalls',
    'ca_qc_rena',
)
SOURCE_LICENSES = {
    'us_fda_food': 'Public domain US federal open data — openFDA Enforcement API (CC0 1.0). Do not rely on openFDA to make clinical decisions.',
    'us_fda_drug': 'Public domain US federal open data — openFDA Enforcement API (CC0 1.0). Do not rely on openFDA to make clinical decisions.',
    'us_fda_device': 'Public domain US federal open data — openFDA Enforcement API (CC0 1.0). Do not rely on openFDA to make clinical decisions.',
    'us_cpsc': 'Public domain US federal open data — U.S. Consumer Product Safety Commission (saferproducts.gov).',
    'us_usda_fsis': 'Public domain US federal open data — USDA Food Safety and Inspection Service (fsis.usda.gov).',
    'ca_cfia_recalls': 'Contains information licensed under the Open Government Licence – Canada (CFIA Recalls & Safety Alerts).',
    'ca_qc_rena': 'Contains information licensed under CC BY 4.0 — Autorité des marchés publics (Données Québec RENA).',
}

USER_AGENT = 'global-regulatory-recalls-watch/0.1'
_ISO_RE = re.compile(r'(\d{4}-\d{2}-\d{2})')
_COMPACT_DATE_RE = re.compile(r'^(\d{4})(\d{2})(\d{2})$')
_TAG_RE = re.compile(r'<[^>]+>')
_EMAIL_FIND_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_RENA_CITY_RE = re.compile(
    r',\s*([^,()]+?)\s*(?:,\s*)?(?:\(\s*)?(?:Qu[eé]bec|QC|Ontario|ON)(?:\s*\))?(?:\s*,|\s+Canada|\s+[A-Z]\d[A-Z]|\s*$)',
    re.I,
)


def clean_str(value: Any, *, max_len: int = 0) -> str:
    if value is None:
        return ''
    text = html.unescape(_TAG_RE.sub(' ', str(value)))
    text = re.sub(r'\s+', ' ', text).strip()
    if max_len > 0 and len(text) > max_len:
        return text[: max_len - 3].rstrip() + '...'
    return text


def parse_any_date(value: Any) -> str:
    """Parse YYYYMMDD, YYYY-MM-DD..., or RFC-2822 pubDate strings into YYYY-MM-DD."""
    text = clean_str(value)
    if not text:
        return ''
    m_comp = _COMPACT_DATE_RE.match(text)
    if m_comp:
        try:
            return date(int(m_comp.group(1)), int(m_comp.group(2)), int(m_comp.group(3))).isoformat()
        except ValueError:
            return ''
    m_iso = _ISO_RE.search(text)
    if m_iso:
        try:
            date.fromisoformat(m_iso.group(1))
            return m_iso.group(1)
        except ValueError:
            return ''
    try:
        dt = email.utils.parsedate_to_datetime(text)
        return dt.date().isoformat()
    except (TypeError, ValueError, IndexError):
        return ''


def normalize_severity(raw_class: str, *, default: str = 'SAFETY_ALERT') -> str:
    low = clean_str(raw_class).lower()
    if 'class iii' in low or 'low - class iii' in low:
        return 'MODERATE_CLASS_III'
    if 'class ii' in low or 'low - class ii' in low:
        return 'HIGH_CLASS_II'
    if 'class i' in low or 'high - class i' in low:
        return 'CRITICAL_CLASS_I'
    if 'debar' in low or 'inadmiss' in low:
        return 'DEBARMENT'
    return default


def normalize_status(raw_status: str) -> str:
    low = clean_str(raw_status).lower()
    if any(k in low for k in ('terminat', 'complet', 'closed', 'archive')):
        return 'CLOSED'
    if 'pending' in low:
        return 'PENDING'
    if 'debar' in low or 'inadmiss' in low:
        return 'ACTIVE_DEBARMENT'
    return 'ONGOING'


def extract_first_email(text: str) -> str | None:
    m = _EMAIL_FIND_RE.search(text or '')
    return m.group(0) if m else None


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


def safe_uri(url: str, fallback: str) -> str:
    u = clean_str(url).replace(' ', '%20')
    if u.startswith(('http://', 'https://')):
        return u
    return fallback


async def http_get(client: httpx.AsyncClient, url: str, *, params: dict[str, str] | None = None, retries: int = 2) -> httpx.Response:
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params)
            if resp.status_code == 404 and 'api.fda.gov' in url:
                return resp  # openFDA returns HTTP 404 when search yields 0 matches
            resp.raise_for_status()
            return resp
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(0.6 * (2**attempt))
    raise RuntimeError(f'GET {url[:120]} failed: {last_exc}')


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


async def fetch_openfda(
    client: httpx.AsyncClient,
    *,
    source_key: str,
    query: str,
    since_date: str,
    only_ongoing: bool,
    limit: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    base_url, agency, sector, portal_url = OPENFDA_ENDPOINTS[source_key]
    search_parts: list[str] = []
    if only_ongoing:
        search_parts.append('status:"Ongoing"')
    if since_date:
        start_c = since_date.replace('-', '')
        end_c = (date.today() + timedelta(days=7)).strftime('%Y%m%d')
        search_parts.append(f'report_date:[{start_c}+TO+{end_c}]')
    if query:
        safe_q = re.sub(r'[^A-Za-z0-9\s\-]+', ' ', query).strip()
        if safe_q:
            search_parts.append(f'"{quote(safe_q)}"')

    url = f'{base_url}?sort=report_date:desc&limit={max(1, min(100, limit))}'
    if search_parts:
        url += '&search=' + '+AND+'.join(search_parts)
    resp = await http_get(client, url)
    if resp.status_code == 404:
        return []
    rows = resp.json().get('results', [])
    out: list[dict[str, Any]] = []
    for row in rows:
        ref = clean_str(row.get('recall_number')) or clean_str(row.get('event_id'))
        firm = clean_str(row.get('recalling_firm')) or 'Unknown Firm'
        if not ref:
            continue
        raw_class = clean_str(row.get('classification'))
        raw_status = clean_str(row.get('status')) or 'Ongoing'
        report_d = parse_any_date(row.get('report_date'))
        init_d = parse_any_date(row.get('recall_initiation_date'))
        prod_desc = clean_str(row.get('product_description'), max_len=280) or f'{sector} recall {ref}'
        reason = clean_str(row.get('reason_for_recall'), max_len=450) or 'Official FDA enforcement recall.'
        tag = source_key.replace('us_fda_', '').upper()
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-FDA-{tag}-{ref}',
                    'sourceFeed': source_key,
                    'agency': agency,
                    'jurisdiction': 'US',
                    'actionType': 'RECALL',
                    'sector': sector,
                    'severity': normalize_severity(raw_class, default='HIGH_CLASS_II'),
                    'rawClassification': raw_class or None,
                    'status': normalize_status(raw_status),
                    'rawStatus': raw_status,
                    'referenceNumber': ref,
                    'entityName': firm,
                    'title': prod_desc,
                    'hazardOrReason': reason,
                    'distributionPattern': clean_str(row.get('distribution_pattern'), max_len=320) or None,
                    'productQuantity': clean_str(row.get('product_quantity'), max_len=120) or None,
                    'voluntaryOrMandated': clean_str(row.get('voluntary_mandated')) or None,
                    'city': clean_str(row.get('city')) or None,
                    'stateOrProvince': clean_str(row.get('state')) or None,
                    'country': clean_str(row.get('country')) or 'United States',
                    'reportDate': report_d or init_d or None,
                    'initiationDate': init_d or None,
                    'sourceUrl': portal_url,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES[source_key],
            )
        )
    return out


async def fetch_cpsc(
    client: httpx.AsyncClient,
    *,
    query: str,
    since_date: str,
    limit: int,
    today: date,
    extracted_at: str,
) -> list[dict[str, Any]]:
    start_d = since_date or (today - timedelta(days=180)).isoformat()
    params: dict[str, str] = {'format': 'json', 'RecallDateStart': start_d}
    if query:
        params['RecallDescription'] = query
    resp = await http_get(client, CPSC_API_URL, params=params)
    data = resp.json()
    rows = data if isinstance(data, list) else []
    out: list[dict[str, Any]] = []
    for row in rows[:limit]:
        ref = clean_str(row.get('RecallNumber')) or clean_str(row.get('RecallID'))
        title = clean_str(row.get('Title'), max_len=280)
        if not ref or not title:
            continue
        mfgs = [clean_str(m.get('Name')) for m in (row.get('Manufacturers') or []) if isinstance(m, dict) and clean_str(m.get('Name'))]
        imps = [clean_str(m.get('Name')) for m in (row.get('Importers') or []) if isinstance(m, dict) and clean_str(m.get('Name'))]
        entity = ', '.join(mfgs or imps)[:160] or title.split(' Recalls ')[0][:120]
        hazards = [clean_str(h.get('Name')) for h in (row.get('Hazards') or []) if isinstance(h, dict) and clean_str(h.get('Name'))]
        reason = ' '.join(hazards)[:450] or clean_str(row.get('Description'), max_len=450) or 'Consumer product safety hazard.'
        units = [clean_str(p.get('NumberOfUnits')) for p in (row.get('Products') or []) if isinstance(p, dict) and clean_str(p.get('NumberOfUnits'))]
        rdate = parse_any_date(row.get('RecallDate')) or parse_any_date(row.get('LastPublishDate'))
        injuries = row.get('Injuries') or []
        inj_text = ' '.join(clean_str(i.get('Name')) for i in injuries if isinstance(i, dict)).lower()
        sev = 'CRITICAL_CLASS_I' if any(k in f'{reason} {inj_text}'.lower() for k in ('death', 'fire', 'choking', 'fatal', 'electrocution', 'carbon monoxide', 'burn')) else 'HIGH_CLASS_II'
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-CPSC-{ref}',
                    'sourceFeed': 'us_cpsc',
                    'agency': 'US CPSC',
                    'jurisdiction': 'US',
                    'actionType': 'RECALL',
                    'sector': 'Consumer Products',
                    'severity': sev,
                    'rawClassification': 'CPSC Safety Recall',
                    'status': 'ONGOING',
                    'rawStatus': 'Published Recall',
                    'referenceNumber': ref,
                    'entityName': entity,
                    'title': title,
                    'hazardOrReason': reason,
                    'distributionPattern': 'United States (check notice for Canada/Mexico conjunctions)',
                    'productQuantity': '; '.join(units)[:120] or None,
                    'country': 'United States',
                    'reportDate': rdate or None,
                    'contactEmail': extract_first_email(clean_str(row.get('ConsumerContact'))),
                    'sourceUrl': safe_uri(clean_str(row.get('URL')), CPSC_PORTAL_URL),
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_cpsc'],
            )
        )
    return out


async def fetch_usda_fsis(
    client: httpx.AsyncClient,
    *,
    query: str,
    since_date: str,
    only_ongoing: bool,
    limit: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    resp = await http_get(client, USDA_FSIS_URL, params=None)
    rows = resp.json()
    if not isinstance(rows, list):
        return []
    q_low = query.lower()
    out: list[dict[str, Any]] = []
    for row in rows:
        ref = clean_str(row.get('field_recall_number_export'))
        title = clean_str(row.get('field_title'), max_len=280)
        if not ref or not title:
            continue
        is_archive = clean_str(row.get('field_archive_recall')).lower() == 'true' or bool(clean_str(row.get('field_closed_year')))
        if only_ongoing and is_archive:
            continue
        rdate = parse_any_date(row.get('field_recall_date')) or parse_any_date(row.get('field_last_modified_date'))
        if since_date and (not rdate or rdate < since_date):
            continue
        est = row.get('field_establishment')
        entity = clean_str(est[0] if isinstance(est, list) and est else est) or 'USDA Regulated Establishment'
        risk = clean_str(row.get('field_risk_level')) or 'Public Health Alert'
        reason_raw = row.get('field_recall_reason')
        reason = clean_str(', '.join(reason_raw) if isinstance(reason_raw, list) else reason_raw, max_len=400) or title
        states = row.get('field_states')
        distro = clean_str(', '.join(states) if isinstance(states, list) else states, max_len=280) or 'United States'
        media_raw = row.get('field_company_media_contact')
        media_txt = clean_str(' '.join(media_raw) if isinstance(media_raw, list) else media_raw)
        if q_low and q_low not in f'{ref} {entity} {title} {reason} {distro}'.lower():
            continue
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'US-FSIS-{ref}',
                    'sourceFeed': 'us_usda_fsis',
                    'agency': 'USDA FSIS',
                    'jurisdiction': 'US',
                    'actionType': 'PUBLIC_HEALTH_ALERT' if 'alert' in risk.lower() else 'RECALL',
                    'sector': 'Meat / Poultry / Egg',
                    'severity': normalize_severity(risk, default='SAFETY_ALERT'),
                    'rawClassification': risk,
                    'status': 'CLOSED' if is_archive else 'ONGOING',
                    'rawStatus': 'Closed / Archived' if is_archive else 'Active Notice',
                    'referenceNumber': ref,
                    'entityName': entity,
                    'title': title,
                    'hazardOrReason': reason,
                    'distributionPattern': distro,
                    'country': 'United States',
                    'reportDate': rdate or None,
                    'contactEmail': extract_first_email(media_txt),
                    'sourceUrl': safe_uri(clean_str(row.get('field_recall_url')).replace('http://', 'https://'), USDA_PORTAL_URL),
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['us_usda_fsis'],
            )
        )
        if len(out) >= limit:
            break
    return out


async def fetch_cfia_rss(
    client: httpx.AsyncClient,
    *,
    query: str,
    since_date: str,
    limit: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    resp = await http_get(client, CFIA_RSS_URL)
    root = ET.fromstring(resp.text)
    items = root.findall('.//item')
    q_low = query.lower()
    out: list[dict[str, Any]] = []
    for node in items:
        title = clean_str(node.findtext('title'), max_len=280)
        link = safe_uri(clean_str(node.findtext('link')), CFIA_PORTAL_URL)
        desc = clean_str(node.findtext('description'), max_len=450)
        pub = parse_any_date(node.findtext('pubDate'))
        guid = clean_str(node.findtext('guid')) or link or title
        if not title:
            continue
        if since_date and (not pub or pub < since_date):
            continue
        if q_low and q_low not in f'{title} {desc}'.lower():
            continue
        ref = hashlib.sha1(guid.encode('utf-8')).hexdigest()[:10].upper()
        entity = title.split(' brand ')[0][:120] if ' brand ' in title.lower() else 'See Official CFIA Notice'
        low_blob = f'{title} {desc}'.lower()
        sev = 'CRITICAL_CLASS_I' if any(k in low_blob for k in ('salmonella', 'listeria', 'e. coli', 'botulinum', 'undeclared', 'class 1', 'class i', 'metal', 'glass')) else 'SAFETY_ALERT'
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'CA-CFIA-{ref}',
                    'sourceFeed': 'ca_cfia_recalls',
                    'agency': 'CFIA Canada',
                    'jurisdiction': 'CA',
                    'actionType': 'RECALL',
                    'sector': 'Food & Beverage',
                    'severity': sev,
                    'rawClassification': 'CFIA Food Recall / Alert',
                    'status': 'ONGOING',
                    'rawStatus': 'Active Alert',
                    'referenceNumber': f'CFIA-{ref}',
                    'entityName': entity,
                    'title': title,
                    'hazardOrReason': desc or title,
                    'distributionPattern': 'Canada (see official CFIA alert)',
                    'country': 'Canada',
                    'reportDate': pub or None,
                    'sourceUrl': link,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['ca_cfia_recalls'],
            )
        )
        if len(out) >= limit:
            break
    return out


async def fetch_qc_rena(
    client: httpx.AsyncClient,
    *,
    query: str,
    since_date: str,
    limit: int,
    extracted_at: str,
) -> list[dict[str, Any]]:
    resp = await http_get(client, RENA_JSON_URL)
    ins = (resp.json().get('rena') or {}).get('inscription') or []
    if isinstance(ins, dict):
        ins = [ins]
    entries = sorted(ins, key=lambda e: (parse_any_date(e.get('Inscription_registre')), clean_str(e.get('NEQ'))), reverse=True)
    q_low = query.lower()
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for e in entries:
        company = clean_str(e.get('Nom_entreprise'))
        if not company:
            continue
        neq = clean_str(e.get('NEQ'))
        person_name = clean_str(e.get('Nom_personne_physique'))
        if neq.startswith('22') or (person_name and company.lower() == person_name.lower()):
            continue
        start_d = parse_any_date(e.get('Inscription_registre'))
        end_d = parse_any_date(e.get('Fin_inadmissibilite'))
        if since_date and (not start_d or start_d < since_date):
            continue
        raw_inf = e.get('Infraction')
        reason = clean_str(' | '.join(raw_inf) if isinstance(raw_inf, list) else raw_inf, max_len=450) or 'Debarred from Quebec public contracts.'
        addr = clean_str(e.get('Adresse'))
        cm = _RENA_CITY_RE.search(addr)
        city = clean_str(cm.group(1)) if cm else ''
        if q_low and q_low not in f'{company} {neq} {city} {reason}'.lower():
            continue
        ref = f'{neq or "ENTITY"}-{start_d or "ACT"}'
        if ref in seen:
            continue
        seen.add(ref)
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'CA-RENA-{ref}',
                    'sourceFeed': 'ca_qc_rena',
                    'agency': 'Quebec AMP (RENA)',
                    'jurisdiction': 'QC',
                    'actionType': 'DEBARMENT',
                    'sector': 'Public Procurement Debarment',
                    'severity': 'DEBARMENT',
                    'rawClassification': 'Inadmissible aux contrats publics',
                    'status': 'ACTIVE_DEBARMENT',
                    'rawStatus': 'Debarred / Ineligible',
                    'referenceNumber': neq or ref,
                    'entityName': company,
                    'businessId': neq or None,
                    'title': f'Public contract debarment: {company}',
                    'hazardOrReason': reason,
                    'distributionPattern': 'Quebec public sector contracts',
                    'city': city or None,
                    'stateOrProvince': 'QC',
                    'country': 'Canada',
                    'reportDate': start_d or None,
                    'initiationDate': start_d or None,
                    'endDate': end_d or None,
                    'sourceUrl': RENA_PORTAL_URL,
                    'extractedAt': extracted_at,
                },
                license_text=SOURCE_LICENSES['ca_qc_rena'],
            )
        )
        if len(out) >= limit:
            break
    return out


async def run_self_check(client: httpx.AsyncClient, sources: list[str]) -> dict[str, str]:
    report: dict[str, str] = {}
    for src in sources:
        if src in OPENFDA_ENDPOINTS:
            r = await http_get(client, f'{OPENFDA_ENDPOINTS[src][0]}?limit=1', retries=1)
        elif src == 'us_cpsc':
            r = await http_get(client, CPSC_API_URL, params={'format': 'json', 'RecallDateStart': (date.today() - timedelta(days=30)).isoformat()}, retries=1)
        elif src == 'us_usda_fsis':
            async with client.stream('GET', USDA_FSIS_URL, headers={'Accept': 'application/json'}) as sr:
                sr.raise_for_status()
                report[src] = f'OK (HTTP {sr.status_code})'
                continue
        elif src == 'ca_cfia_recalls':
            r = await http_get(client, CFIA_RSS_URL, retries=1)
        else:
            r = await client.head(RENA_JSON_URL)
        report[src] = f'OK (HTTP {r.status_code})'
    return report


def build_offline_fixtures(count: int, *, today: date, extracted_at: str) -> list[dict[str, Any]]:
    tpl = [
        ('us_fda_food', 'US FDA (Food)', 'US', 'RECALL', 'Food & Beverage', 'CRITICAL_CLASS_I', 'ONGOING'),
        ('us_fda_drug', 'US FDA (Drugs)', 'US', 'RECALL', 'Pharmaceuticals', 'HIGH_CLASS_II', 'ONGOING'),
        ('us_fda_device', 'US FDA (Devices)', 'US', 'RECALL', 'Medical Devices', 'CRITICAL_CLASS_I', 'ONGOING'),
        ('us_cpsc', 'US CPSC', 'US', 'RECALL', 'Consumer Products', 'HIGH_CLASS_II', 'ONGOING'),
        ('us_usda_fsis', 'USDA FSIS', 'US', 'PUBLIC_HEALTH_ALERT', 'Meat / Poultry / Egg', 'SAFETY_ALERT', 'ONGOING'),
        ('ca_cfia_recalls', 'CFIA Canada', 'CA', 'RECALL', 'Food & Beverage', 'CRITICAL_CLASS_I', 'ONGOING'),
        ('ca_qc_rena', 'Quebec AMP (RENA)', 'QC', 'DEBARMENT', 'Public Procurement Debarment', 'DEBARMENT', 'ACTIVE_DEBARMENT'),
    ]
    out: list[dict[str, Any]] = []
    for i in range(1, count + 1):
        src, ag, jur, atype, sec, sev, st = tpl[(i - 1) % len(tpl)]
        d = (today - timedelta(days=i)).isoformat()
        out.append(
            attach_license_and_sanitize(
                {
                    'recordId': f'REG-FIX-{i:04d}',
                    'sourceFeed': src,
                    'agency': ag,
                    'jurisdiction': jur,
                    'actionType': atype,
                    'sector': sec,
                    'severity': sev,
                    'status': st,
                    'referenceNumber': f'REF-2026-{i:04d}',
                    'entityName': f'Sample Regulated Corp #{i}',
                    'title': f'Sample {sec} safety notice #{i}',
                    'hazardOrReason': 'Offline fixture compliance event.',
                    'reportDate': d,
                    'contactEmail': f'user{i}@gmail.com' if i % 2 == 0 else f'quality{i}@regulatedcorp.com',
                    'sourceUrl': CPSC_PORTAL_URL,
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

        req_sources = [s for s in coerce_str_list(raw_input.get('sources')) if s in ALL_SOURCES]
        sources = req_sources or list(ALL_SOURCES)
        severities = set(coerce_str_list(raw_input.get('severities')))
        sectors = set(coerce_str_list(raw_input.get('sectors')))
        only_ongoing = bool(raw_input.get('onlyOngoing', False))
        query = clean_str(raw_input.get('query'))
        since_date = parse_any_date(raw_input.get('sinceDate'))
        max_items = coerce_int(raw_input.get('maxItems'), default=25, minimum=1, maximum=5000)
        max_per_src = coerce_int(
            raw_input.get('maxItemsPerSource'),
            default=max(20, max_items) if len(sources) == 1 else 20,
            minimum=1,
            maximum=500,
        )
        fetch_n = max(max_per_src, max_items) if len(sources) == 1 else max_per_src
        only_new = bool(raw_input.get('onlyNewSinceLastRun', False))
        state_key = clean_str(raw_input.get('stateKey') or 'global-regulatory-recalls-delta')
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
                report = await run_self_check(client, sources)
            await Actor.set_value('SELF_CHECK_REPORT', {'checkedAt': extracted_at, 'sources': report})
            await Actor.set_status_message(f'Self-check OK across {len(report)} regulatory feeds (0 billable items).')
            return

        delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
        await delta.load()

        if offline_mode:
            candidates = build_offline_fixtures(max_items, today=today, extracted_at=extracted_at)
        else:
            timeout = httpx.Timeout(25.0, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'}) as client:
                async def run_src(src: str) -> list[dict[str, Any]]:
                    try:
                        if src in OPENFDA_ENDPOINTS:
                            return await fetch_openfda(client, source_key=src, query=query, since_date=since_date, only_ongoing=only_ongoing, limit=fetch_n, extracted_at=extracted_at)
                        if src == 'us_cpsc':
                            return await fetch_cpsc(client, query=query, since_date=since_date, limit=fetch_n, today=today, extracted_at=extracted_at)
                        if src == 'us_usda_fsis':
                            return await fetch_usda_fsis(client, query=query, since_date=since_date, only_ongoing=only_ongoing, limit=fetch_n, extracted_at=extracted_at)
                        if src == 'ca_cfia_recalls':
                            return await fetch_cfia_rss(client, query=query, since_date=since_date, limit=fetch_n, extracted_at=extracted_at)
                        if src == 'ca_qc_rena':
                            return await fetch_qc_rena(client, query=query, since_date=since_date, limit=fetch_n, extracted_at=extracted_at)
                    except Exception as exc:
                        Actor.log.warning(f'Source "{src}" failed and was skipped: {exc}')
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
                    if severities and rec.get('severity') not in severities:
                        continue
                    if sectors and rec.get('sector') not in sectors:
                        continue
                    if only_ongoing and rec.get('status') == 'CLOSED':
                        continue
                    rdate = str(rec.get('reportDate') or '')
                    if since_date and (not rdate or rdate < since_date):
                        continue
                    if q_low:
                        hay = ' '.join(str(rec.get(k) or '') for k in ('entityName', 'title', 'hazardOrReason', 'referenceNumber', 'businessId', 'distributionPattern')).lower()
                        if q_low not in hay:
                            continue

                rid = str(rec['recordId'])
                if rid in seen_ids:
                    continue
                seen_ids.add(rid)

                fp = f"{rec['status']}|{rec['severity']}"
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

        await Actor.set_status_message(f'Emitted {emitted} regulatory recall & debarment records' + (f' (skipped {skipped_delta} unchanged delta rows).' if skipped_delta else '.'))
