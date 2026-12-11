from __future__ import annotations

import asyncio
import hashlib
import html
import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import quote, urljoin

import httpx
from apify import Actor

from .billing import PRIMARY_RESULT_EVENT, push_and_charge_item
from .compliance import DEFAULT_OPEN_GOV_CANADA_LICENSE, attach_license_and_sanitize
from .delta_state import DeltaStateManager

ONTARIO_GRANTS_URL = 'https://www.ontario.ca/page/available-funding-opportunities-ontario-government'
AGCANADA_PROGRAMS_URL = 'https://agriculture.canada.ca/en/programs'
OPEN_CANADA_BBF_API = 'https://open.canada.ca/data/api/action/package_show?id=4e75337e-70d0-4ed7-92d1-3b85192ec6b1'

ONTARIO_LICENSE = 'Contains information licensed under the Open Government Licence – Ontario.'

DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept-Language': 'en-CA,en;q=0.9',
}

_TAG_RE = re.compile(r'<[^>]+>')
_DOLLAR_RE = re.compile(
    r'(?:up\s+to\s+|maximum\s+of\s+)?\$[\d,]+(?:\.\d+)?(?:\s*(?:million|billion|thousand|M|B|K))?(?:\s*(?:per\s+\w+|in\s+\w+))?',
    re.I,
)
_DATE_RE = re.compile(
    r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:\s*(?:st|nd|rd|th))?\s*,?\s+(20\d{2})\b',
    re.I,
)
_WAGE_SUBSIDY_RE = re.compile(r'\bwage\s+subsid|\bhiring\b|\binterns?\b|\binternships?\b|\bapprentice', re.I)
_TAX_CREDIT_RE = re.compile(r'\btax\s+credit|\bsr&ed\b|\brebate\b', re.I)
_LOAN_RE = re.compile(
    r'\bloans?\b|\bfinancing\b|\bventure\s+capital\b|\bcredit\s+facility\b|\brepayable\b|\brepaid\b|\bcash\s+advance|\blow-interest\b',
    re.I,
)
_DEADLINE_CONTEXT_RE = re.compile(
    r'\b(?:deadline|due|closes?|closing|apply\s+by|submit\s+by|submissions?\s+(?:by|until)|ends?|until|intake\s+closes)\b',
    re.I,
)
_GRANT_RE = re.compile(r'\bgrants?\b|\bfund(?:ing|s)?\b|\bcontribution\b|\bnon-repayable\b|\bprogram\b', re.I)

_PROVINCE_HINTS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('ON', re.compile(r'\bOntario\b|\bFedDev Ontario\b|\bNOHFC\b', re.I)),
    ('BC', re.compile(r'\bBritish Columbia\b|\bPacifiCan\b|\bInnovate BC\b', re.I)),
    ('AB', re.compile(r'\bAlberta\b|\bPrairiesCan\b', re.I)),
    ('QC', re.compile(r'\bQuebec\b|\bQuébec\b|\bInvestissement Québec\b|\bDEC\b', re.I)),
    ('SK', re.compile(r'\bSaskatchewan\b', re.I)),
    ('MB', re.compile(r'\bManitoba\b', re.I)),
    ('NS', re.compile(r'\bNova Scotia\b', re.I)),
    ('NB', re.compile(r'\bNew Brunswick\b', re.I)),
    ('NL', re.compile(r'\bNewfoundland\b|\bLabrador\b', re.I)),
    ('PE', re.compile(r'\bPrince Edward Island\b', re.I)),
    ('YT', re.compile(r'\bYukon\b', re.I)),
    ('NT', re.compile(r'\bNorthwest Territories\b', re.I)),
    ('NU', re.compile(r'\bNunavut\b', re.I)),
)


def sanitize_uri(raw_url: str | None, fallback: str) -> str:
    """Return a clean, RFC-valid HTTP(S) URI with spaces percent-encoded for strict JSON Schema checks."""
    candidate = (raw_url or '').strip()
    if not candidate.startswith(('http://', 'https://')):
        return fallback
    return quote(candidate, safe=":/?#[]@!$&'()*+,;=%-_~.")


def clean_html_text(fragment: str | None, max_len: int = 1200) -> str:
    """Strip HTML tags, separate list items cleanly, and normalize punctuation spacing."""
    if not fragment:
        return ''
    text = re.sub(r'</(?:li|p|div)\s*>\s*<(?:li|p|div)[^>]*>', '; ', fragment, flags=re.I)
    text = re.sub(r'<br\s*/?>', '; ', text, flags=re.I)
    text = html.unescape(_TAG_RE.sub(' ', text))
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'\s+([.,;:!?)])', r'\1', text)
    text = re.sub(r'\(\s+', '(', text)
    text = re.sub(r'\s*-\s*(?=\d{4}\b)', '-', text)
    return text[:max_len]


def make_stable_id(prefix: str, key_text: str) -> str:
    """Create a deterministic short record ID."""
    digest = hashlib.sha1(key_text.strip().lower().encode('utf-8')).hexdigest()[:12]
    return f'{prefix}-{digest}'


def infer_jurisdiction(organization: str, title: str, default: str = 'Federal') -> str:
    """Infer Federal vs. Canadian province/territory from administering agency & title."""
    combined = f'{organization} {title}'
    if 'government of canada' in organization.lower():
        for code, pat in _PROVINCE_HINTS:
            if pat.search(organization):
                return code
        return 'Federal'
    for code, pat in _PROVINCE_HINTS:
        if pat.search(combined):
            return code
    return default


def classify_funding_type(title: str, summary: str) -> str:
    """Classify business funding program instrument type using word boundaries."""
    haystack = f'{title} {summary}'
    if _TAX_CREDIT_RE.search(haystack):
        return 'Tax Credit'
    if _WAGE_SUBSIDY_RE.search(haystack):
        return 'Wage Subsidy'
    if _LOAN_RE.search(haystack) and not re.search(r'\bnon-repayable\b', haystack, re.I):
        return 'Loan / Financing'
    if _GRANT_RE.search(haystack):
        return 'Grant / Non-Repayable'
    return 'Advisory / Support'


def extract_funding_cap(text: str) -> str:
    """Extract the most informative dollar funding highlight from program text."""
    matches = [m.group(0).strip() for m in _DOLLAR_RE.finditer(text)]
    if not matches:
        return ''
    return '; '.join(dict.fromkeys(matches[:2]))


def parse_deadline(deadline_text: str, *, require_deadline_context: bool = False) -> tuple[str, int | None, bool]:
    """Parse calendar deadline dates and compute <=14-day urgency flag.

    When `require_deadline_context=True` (used on free-text program summaries), only upcoming
    dates near explicit deadline keywords are accepted so historical program start dates
    (e.g. 'effective March 23, 2017') are never misreported as deadlines.
    """
    today = datetime.now(UTC).date()
    source = deadline_text or ''
    parsed_dates: list[date] = []
    for m in _DATE_RE.finditer(source):
        if require_deadline_context:
            window = source[max(0, m.start() - 90) : min(len(source), m.end() + 40)]
            if not _DEADLINE_CONTEXT_RE.search(window):
                continue
        try:
            dt = datetime.strptime(f'{m.group(1)} {m.group(2)} {m.group(3)}', '%B %d %Y').date()
            if require_deadline_context and dt < today:
                continue
            parsed_dates.append(dt)
        except ValueError:
            continue

    if not parsed_dates:
        return '', None, False

    upcoming = [d for d in parsed_dates if d >= today]
    chosen = min(upcoming) if upcoming else max(parsed_dates)
    days_left = (chosen - today).days
    closing_soon = 0 <= days_left <= 14
    return chosen.isoformat(), days_left, closing_soon


async def _get_with_retry(client: httpx.AsyncClient, url: str, *, timeout: float = 25.0) -> httpx.Response:
    """GET with 2-attempt retry on transient network or 5xx errors."""
    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            resp = await client.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt == 0:
                await asyncio.sleep(0.8)
    raise RuntimeError(f'Failed fetching {url}: {last_exc}')


async def fetch_ontario_grants(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """Parse live Government of Ontario funding opportunities with status badges and deadlines."""
    resp = await _get_with_retry(client, ONTARIO_GRANTS_URL, timeout=25.0)
    page_html = resp.text

    # Split page on <h2> blocks; keep only blocks containing a real Status badge
    h2_matches = list(re.finditer(r'<h2[^>]*>(.*?)</h2>', page_html, re.S | re.I))
    now_iso = datetime.now(UTC).isoformat()
    grants: list[dict[str, Any]] = []

    for idx, match in enumerate(h2_matches):
        title = clean_html_text(match.group(1), max_len=240)
        if not title or title.lower() in ('overview', 'on this page'):
            continue

        start = match.end()
        end = h2_matches[idx + 1].start() if idx + 1 < len(h2_matches) else min(len(page_html), start + 12000)
        section = page_html[start:end]

        status_m = re.search(r'Status:\s*<span[^>]*>(.*?)</span>', section, re.I | re.S)
        if not status_m:
            continue

        raw_status = clean_html_text(status_m.group(1), max_len=60).upper()
        # Extract administering Ontario Ministry right after the status paragraph
        ministry_m = re.search(r'Status:.*?</p>\s*<p[^>]*>(.*?)</p>', section, re.I | re.S)
        ministry = clean_html_text(ministry_m.group(1), max_len=160) if ministry_m else 'Government of Ontario'
        if not ministry or ministry.lower().startswith('deadline'):
            ministry = 'Government of Ontario'

        def extract_h3(heading: str) -> str:
            pat = re.compile(rf'<h3[^>]*>\s*{re.escape(heading)}\s*</h3>(.*?)(?=<h3[^>]*>|$)', re.I | re.S)
            hm = pat.search(section)
            return clean_html_text(hm.group(1), max_len=900) if hm else ''

        deadline_text = extract_h3('Deadline')
        desc_text = extract_h3('Description')
        elig_text = extract_h3('Eligibility')
        deadline_iso, days_until, closing_soon = parse_deadline(deadline_text)
        if raw_status == 'OPEN' and days_until is not None and days_until < 0:
            raw_status = 'EXPIRED'

        # Find best official link inside section (prefer /document/ or /page/ guideline URL)
        hrefs = re.findall(r'href="([^"]+)"', section)
        prog_url = ONTARIO_GRANTS_URL
        for href in hrefs:
            if href.startswith('mailto:') or href.startswith('tel:') or 'get-funding-ontario-government' in href:
                continue
            prog_url = urljoin(ONTARIO_GRANTS_URL, href)
            break

        grants.append(
            {
                'recordId': make_stable_id('ON-GRANT', title),
                'sourceBoard': 'ontario',
                'title': title,
                'status': raw_status,
                'organization': ministry,
                'jurisdiction': 'ON',
                'fundingType': classify_funding_type(title, desc_text),
                'fundingCapSummary': extract_funding_cap(f'{desc_text} {elig_text}'),
                'deadlineText': deadline_text,
                'deadlineDate': deadline_iso,
                'daysUntilDeadline': days_until,
                'closingWithin14Days': closing_soon,
                'summary': desc_text,
                'eligibilitySummary': elig_text,
                'sourceUrl': sanitize_uri(prog_url, ONTARIO_GRANTS_URL),
                'updatedAt': deadline_iso or now_iso,
                'extractedAt': now_iso,
                'dataLicense': ONTARIO_LICENSE,
                '_deltaFingerprint': f'{raw_status}|deadline:{deadline_iso or deadline_text[:40]}',
            }
        )
    return grants


async def fetch_agcanada_grants(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """Parse live Agriculture and Agri-Food Canada federal programs & grants table."""
    resp = await _get_with_retry(client, AGCANADA_PROGRAMS_URL, timeout=25.0)
    page_html = resp.text

    now_iso = datetime.now(UTC).isoformat()
    grants: list[dict[str, Any]] = []
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', page_html, re.S | re.I)

    for row_html in rows[1:]:
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row_html, re.S | re.I)
        if len(cells) < 3:
            continue

        # Cell 0 contains anchor link + optional status badge; prefer anchor text when present
        anchor_m = re.search(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', cells[0], re.S | re.I)
        if anchor_m:
            prog_url = urljoin(AGCANADA_PROGRAMS_URL, anchor_m.group(1))
            title = clean_html_text(anchor_m.group(2), max_len=240)
        else:
            href_m = re.search(r'href="([^"]+)"', cells[0])
            prog_url = urljoin(AGCANADA_PROGRAMS_URL, href_m.group(1)) if href_m else AGCANADA_PROGRAMS_URL
            title = clean_html_text(cells[0], max_len=240)

        if not title:
            continue

        # Verified AgCanada table columns: [0]=Program/Service, [1]=What it offers, [2]=Intake period, [3]=Purpose, [4]=Who are you
        offer_text = clean_html_text(cells[1], max_len=900)
        intake_raw = clean_html_text(cells[2], max_len=120)
        purpose_text = clean_html_text(cells[3], max_len=400) if len(cells) > 3 else ''
        elig_text = clean_html_text(cells[4], max_len=600) if len(cells) > 4 else ''

        intake_upper = intake_raw.upper()
        if 'CLOSED' in intake_upper or 'NOT ACCEPTING' in intake_upper:
            norm_status = 'CLOSED'
        elif 'OPEN' in intake_upper or 'ACCEPTING' in intake_upper or 'CONTINUOUS' in intake_upper:
            norm_status = 'OPEN'
        elif 'UPCOMING' in intake_upper or 'SOON' in intake_upper:
            norm_status = 'UPCOMING'
        else:
            norm_status = intake_upper or 'ACTIVE'

        full_offer = f'{offer_text} ({purpose_text})'.strip() if purpose_text else offer_text
        deadline_iso, days_until, closing_soon = parse_deadline(
            f'{intake_raw} {offer_text}',
            require_deadline_context=True,
        )

        grants.append(
            {
                'recordId': make_stable_id('AAFC-GRANT', title),
                'sourceBoard': 'agcanada',
                'title': title,
                'status': norm_status,
                'organization': 'Agriculture and Agri-Food Canada',
                'jurisdiction': 'Federal',
                'fundingType': classify_funding_type(title, full_offer),
                'fundingCapSummary': extract_funding_cap(offer_text),
                'deadlineText': intake_raw or 'See program page',
                'deadlineDate': deadline_iso,
                'daysUntilDeadline': days_until,
                'closingWithin14Days': closing_soon,
                'summary': full_offer[:1200],
                'eligibilitySummary': elig_text,
                'sourceUrl': sanitize_uri(prog_url, AGCANADA_PROGRAMS_URL),
                'updatedAt': deadline_iso or now_iso,
                'extractedAt': now_iso,
                'dataLicense': DEFAULT_OPEN_GOV_CANADA_LICENSE,
                '_deltaFingerprint': f'{norm_status}|deadline:{deadline_iso or intake_raw[:40]}',
            }
        )
    return grants


def _parse_xlsx_rows(xlsx_bytes: bytes) -> list[dict[str, str]]:
    """Zero-dependency pure-stdlib XLSX parser for ISED Business Benefits Finder workbook."""
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    col_letter_re = re.compile(r'^([A-Z]+)')

    with zipfile.ZipFile(io.BytesIO(xlsx_bytes)) as zf:
        shared_strings: list[str] = []
        if 'xl/sharedStrings.xml' in zf.namelist():
            ss_root = ET.fromstring(zf.read('xl/sharedStrings.xml'))
            for si in ss_root.findall('m:si', ns):
                shared_strings.append(''.join(t.text or '' for t in si.findall('.//m:t', ns)))

        sheet_root = ET.fromstring(zf.read('xl/worksheets/sheet1.xml'))
        xml_rows = sheet_root.findall('.//m:sheetData/m:row', ns)

        parsed_rows: list[dict[str, str]] = []
        for xml_row in xml_rows:
            row_map: dict[str, str] = {}
            for cell in xml_row.findall('m:c', ns):
                ref = cell.get('r') or ''
                m_col = col_letter_re.match(ref)
                if not m_col:
                    continue
                col = m_col.group(1)
                cell_type = cell.get('t')
                val_el = cell.find('m:v', ns)
                if val_el is not None and val_el.text is not None:
                    row_map[col] = shared_strings[int(val_el.text)] if cell_type == 's' else val_el.text
                else:
                    inline_el = cell.find('m:is', ns)
                    if inline_el is not None:
                        row_map[col] = ''.join(t.text or '' for t in inline_el.findall('.//m:t', ns))
            if row_map:
                parsed_rows.append(row_map)
        return parsed_rows


async def fetch_ised_bbf_catalog(client: httpx.AsyncClient) -> list[dict[str, Any]]:
    """Dynamically resolve and parse the latest Open Canada ISED Business Benefits Finder XLSX."""
    pkg_resp = await _get_with_retry(client, OPEN_CANADA_BBF_API, timeout=20.0)
    resources = pkg_resp.json().get('result', {}).get('resources', [])
    xlsx_resources = [r for r in resources if str(r.get('url') or '').lower().endswith('.xlsx')]
    if not xlsx_resources:
        return []

    latest_res = sorted(xlsx_resources, key=lambda r: str(r.get('created') or ''), reverse=True)[0]
    xlsx_url = str(latest_res['url'])
    res_updated = str(latest_res.get('last_modified') or latest_res.get('created') or '')

    xlsx_resp = await _get_with_retry(client, xlsx_url, timeout=30.0)
    rows = _parse_xlsx_rows(xlsx_resp.content)

    now_iso = datetime.now(UTC).isoformat()
    grants: list[dict[str, Any]] = []
    # Skip bilingual header rows (Row 0 English header, Row 1 French header)
    for row in rows[2:]:
        title = (row.get('A') or '').strip()
        if not title or title.lower().startswith('title') or title.lower().startswith('titre'):
            continue
        short_desc = (row.get('C') or '').strip()
        long_desc = (row.get('E') or '').strip()
        org = (row.get('G') or 'Innovation, Science and Economic Development Canada').strip()
        prog_url = (row.get('I') or 'https://innovation.ised-isde.canada.ca/s/?language=en_CA').strip()

        full_summary = f'{short_desc} {long_desc}'.strip()[:1200]
        deadline_iso, days_until, closing_soon = parse_deadline(full_summary, require_deadline_context=True)
        jurisdiction = infer_jurisdiction(org, title, default='Federal')

        grants.append(
            {
                'recordId': make_stable_id('ISED-BBF', f'{title}|{org}'),
                'sourceBoard': 'ised_catalog',
                'title': title,
                'status': 'ACTIVE',
                'organization': org,
                'jurisdiction': jurisdiction,
                'fundingType': classify_funding_type(title, full_summary),
                'fundingCapSummary': extract_funding_cap(full_summary),
                'deadlineText': 'Ongoing / Check program portal' if not deadline_iso else f'Deadline mentioned: {deadline_iso}',
                'deadlineDate': deadline_iso,
                'daysUntilDeadline': days_until,
                'closingWithin14Days': closing_soon,
                'summary': full_summary,
                'eligibilitySummary': short_desc,
                'sourceUrl': sanitize_uri(prog_url, 'https://innovation.ised-isde.canada.ca/s/?language=en_CA'),
                'updatedAt': res_updated or now_iso,
                'extractedAt': now_iso,
                'dataLicense': DEFAULT_OPEN_GOV_CANADA_LICENSE,
                '_deltaFingerprint': f'ACTIVE|deadline:{deadline_iso}|org:{org[:40]}',
            }
        )
    return grants


def _offline_fixture_grants(limit: int) -> list[dict[str, Any]]:
    """Deterministic local fixture records used only when PPE_OFFLINE_FIXTURE=1."""
    now_iso = datetime.now(UTC).isoformat()
    return [
        {
            'recordId': f'ON-GRANT-fixture0{idx}',
            'sourceBoard': 'ontario',
            'title': f'Ontario SME Innovation & Manufacturing Grant #{idx}',
            'status': 'OPEN',
            'organization': 'Ontario Ministry of Economic Development',
            'jurisdiction': 'ON',
            'fundingType': 'Grant / Non-Repayable',
            'fundingCapSummary': 'up to $500,000',
            'deadlineText': 'December 22, 2026',
            'deadlineDate': '2026-12-22',
            'daysUntilDeadline': 13,
            'closingWithin14Days': True,
            'summary': 'Non-repayable grant supporting advanced manufacturing and R&D scaling in Ontario.',
            'eligibilitySummary': 'Incorporated Canadian for-profit businesses operating in Ontario.',
            'sourceUrl': ONTARIO_GRANTS_URL,
            'updatedAt': '2026-12-22',
            'extractedAt': now_iso,
            'dataLicense': ONTARIO_LICENSE,
            'contactEmail': 'applicant.home@gmail.com' if idx % 2 == 0 else 'grants@ontario.ca',
            '_deltaFingerprint': 'OPEN|deadline:2026-12-22',
        }
        for idx in range(1, limit + 1)
    ]


async def run_self_check(client: httpx.AsyncClient) -> None:
    """Unbilled live health verification across Ontario and Open Canada grant sources."""
    if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
        Actor.log.info('Self-check passed (offline fixture mode, 0 billable events emitted).')
        return

    on_grants, pkg_resp = await asyncio.gather(
        fetch_ontario_grants(client),
        client.get(OPEN_CANADA_BBF_API, timeout=15.0),
    )
    pkg_resp.raise_for_status()
    if not on_grants:
        raise RuntimeError('Self-check failed: Ontario funding page parsed 0 grant records.')
    Actor.log.info(
        f'Self-check passed: {len(on_grants)} Ontario grants + Open Canada BBF API HTTP {pkg_resp.status_code} verified (0 billable events).'
    )


async def main() -> None:
    """Main async entrypoint for Canadian Federal & Provincial Business Grants Watch."""
    async with Actor:
        actor_input = await Actor.get_input() or {}

        raw_sources = actor_input.get('sources') or ['ontario', 'agcanada', 'ised_catalog']
        if isinstance(raw_sources, str):
            raw_sources = [raw_sources]
        sources = [str(s).strip().lower() for s in raw_sources if str(s).strip()]
        if not sources:
            sources = ['ontario', 'agcanada', 'ised_catalog']
        jurisdictions = {str(j).strip() for j in (actor_input.get('jurisdictions') or []) if str(j).strip()}
        funding_types = {str(f).strip() for f in (actor_input.get('fundingTypes') or []) if str(f).strip()}
        query = str(actor_input.get('query') or '').strip().lower()
        only_open = bool(actor_input.get('onlyOpen', True))
        only_closing_soon = bool(actor_input.get('onlyClosingWithin14Days', False))
        try:
            max_items = min(5000, max(1, int(actor_input.get('maxItems') or 25)))
        except (TypeError, ValueError):
            max_items = 25
        only_new = bool(actor_input.get('onlyNewSinceLastRun', False))
        state_key = str(actor_input.get('stateKey') or 'ca-business-grants-delta').strip() or 'ca-business-grants-delta'
        self_check = bool(actor_input.get('selfCheck', False))

        async with httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
            timeout=httpx.Timeout(30.0, connect=10.0),
        ) as client:
            if self_check:
                await run_self_check(client)
                return

            delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
            await delta.load()

            if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
                all_grants = _offline_fixture_grants(max_items)
            else:
                tasks = []
                if 'ontario' in sources:
                    tasks.append(fetch_ontario_grants(client))
                if 'agcanada' in sources:
                    tasks.append(fetch_agcanada_grants(client))
                if 'ised_catalog' in sources:
                    tasks.append(fetch_ised_bbf_catalog(client))

                Actor.log.info(f'Fetching Canadian business grants from sources: {sources}...')
                results = await asyncio.gather(*tasks, return_exceptions=True)
                all_grants: list[dict[str, Any]] = []
                for src_result in results:
                    if isinstance(src_result, Exception):
                        Actor.log.warning(f'Grant source fetch warning: {type(src_result).__name__}: {src_result}')
                    elif isinstance(src_result, list):
                        all_grants.extend(src_result)

                # Prioritize closing-within-14-days and explicit OPEN grants first
                all_grants.sort(
                    key=lambda g: (
                        0 if g.get('closingWithin14Days') else 1,
                        0 if g.get('status') == 'OPEN' else 1,
                        g.get('deadlineDate') or '9999-12-31',
                        str(g.get('title') or ''),
                    )
                )

            emitted_count = 0
            skipped_delta_count = 0
            seen_in_run: set[str] = set()

            try:
                for raw_grant in all_grants:
                    if emitted_count >= max_items:
                        break

                    status_val = str(raw_grant.get('status') or 'ACTIVE').upper()
                    if only_open and status_val in ('CLOSED', 'EXPIRED', 'INACTIVE'):
                        continue

                    if only_closing_soon and not raw_grant.get('closingWithin14Days'):
                        continue

                    if jurisdictions and str(raw_grant.get('jurisdiction') or '') not in jurisdictions:
                        continue

                    if funding_types and str(raw_grant.get('fundingType') or '') not in funding_types:
                        continue

                    if query:
                        blob = f"{raw_grant.get('title')} {raw_grant.get('organization')} {raw_grant.get('summary')} {raw_grant.get('eligibilitySummary')}".lower()
                        if query not in blob:
                            continue

                    record_id = str(raw_grant['recordId'])
                    if record_id in seen_in_run:
                        continue
                    seen_in_run.add(record_id)
                    fingerprint = str(raw_grant.pop('_deltaFingerprint', status_val))

                    if not delta.is_new_or_changed(record_id, fingerprint):
                        skipped_delta_count += 1
                        continue

                    clean_item = attach_license_and_sanitize(
                        raw_grant,
                        license_text=str(raw_grant.get('dataLicense') or DEFAULT_OPEN_GOV_CANADA_LICENSE),
                    )

                    outcome = await push_and_charge_item(clean_item, event_name=PRIMARY_RESULT_EVENT)
                    if outcome.pushed:
                        emitted_count += 1
                        await delta.mark_emitted(record_id, fingerprint)

                    if outcome.limit_reached:
                        Actor.log.info(
                            f'Customer maxTotalChargeUsd reached after {emitted_count} items; exiting cleanly.'
                        )
                        break
            finally:
                await delta.flush()

            Actor.log.info(
                f'Business Grants run finished: emitted={emitted_count}, skipped_unchanged_delta={skipped_delta_count}.'
            )
