from __future__ import annotations

import asyncio
import html
import os
import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

import httpx
from apify import Actor

from .billing import PRIMARY_RESULT_EVENT, push_and_charge_item
from .compliance import attach_license_and_sanitize
from .delta_state import DeltaStateManager
from .portals import PORTALS_BY_SUBDOMAIN, VERIFIED_PORTALS, MunicipalPortal

BIDS_LICENSE_ATTRIBUTION = 'Public municipal procurement notice aggregated from official Canadian *.bidsandtenders.ca portals.'

DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept-Language': 'en-CA,en;q=0.9',
}

_GUID_RE = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
_AF_TOKEN_RE = re.compile(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"')
_MS_DATE_RE = re.compile(r'/Date\((-?\d+)\)/')
_TAG_RE = re.compile(r'<[^>]+>')
_BID_NUM_RE = re.compile(r'^([A-Z0-9]{1,8}[-/\s][A-Z0-9-]{2,20})\s*[-–:]\s*(.+)$')
_BID_TYPE_RE = re.compile(r'\b(RFPQ|RFTC|NRFP|RFP|RFQ|RFT|RFI|RFSO|EOI|ITQ|ITT|TENDER)\b', re.I)

_DOMESTIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('Buy Ontario', re.compile(r'\bbuy\s+ontario\b|\bbuilding\s+ontario\b', re.I)),
    ('Ontario Domestic Content', re.compile(r'\bontario\s+(?:content|preference|business|supplier|made)\b', re.I)),
    ('Canadian Domestic Content', re.compile(r'\bcanadian\s+(?:content|preference|supplier|manufactured|origin|made)\b|\bbuy\s+canadian\b', re.I)),
    ('CFTA / Trade Agreement', re.compile(r'\bCFTA\b|\bCETA\b|\btrade\s+agreement\b', re.I)),
)


def parse_ms_date(raw_value: Any) -> str:
    """Convert ASP.NET `/Date(1796929259000)/` strings to ISO-8601 UTC timestamps."""
    if not raw_value:
        return ''
    match = _MS_DATE_RE.search(str(raw_value))
    if not match:
        return ''
    millis = int(match.group(1))
    return datetime.fromtimestamp(millis / 1000.0, tz=UTC).isoformat()


def strip_html(raw_html: str | None, max_len: int = 1200) -> str:
    """Clean HTML bid descriptions to concise plain text."""
    if not raw_html:
        return ''
    text = html.unescape(_TAG_RE.sub(' ', raw_html))
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:max_len]


def extract_bid_number_and_type(title: str) -> tuple[str, str]:
    """Parse structured bid reference code and solicitation type (RFP/RFQ/RFT/etc.) from title."""
    bid_number = ''
    m_num = _BID_NUM_RE.match(title.strip())
    if m_num:
        bid_number = m_num.group(1).strip()

    m_type = _BID_TYPE_RE.search(title)
    if m_type:
        bid_type = m_type.group(1).upper()
    elif re.search(r'\bproposal\b', title, re.I):
        bid_type = 'RFP'
    elif re.search(r'\bquot(?:ation|e)\b', title, re.I):
        bid_type = 'RFQ'
    elif re.match(r'^T\d{2,4}[-/]', title.strip(), re.I):
        bid_type = 'RFT'
    else:
        bid_type = 'Tender'
    return bid_number, bid_type


def detect_domestic_content_signals(title: str, description_text: str) -> list[str]:
    """Identify Buy Ontario / Canadian domestic-content procurement clauses."""
    haystack = f'{title} {description_text}'
    return [label for label, pattern in _DOMESTIC_PATTERNS if pattern.search(haystack)]


def _normalize_subdomain(raw_value: str) -> str:
    """Normalize plain subdomains or pasted full portal URLs to bare subdomain slug."""
    cleaned = raw_value.strip().lower()
    if not cleaned:
        return ''
    if '://' in cleaned:
        host = urlparse(cleaned).hostname or ''
    else:
        host = cleaned.split('/')[0]
    if host.endswith('.bidsandtenders.ca'):
        host = host[: -len('.bidsandtenders.ca')]
    return re.sub(r'[^a-z0-9-]', '', host)


def resolve_portals(
    subdomains: list[str],
    provinces: set[str],
    agency_types: set[str],
) -> list[MunicipalPortal]:
    """Resolve explicit subdomains or filter the 55-portal verified Canadian registry."""
    if subdomains:
        resolved: list[MunicipalPortal] = []
        seen: set[str] = set()
        for raw_sub in subdomains:
            sub = _normalize_subdomain(raw_sub)
            if not sub or sub in seen:
                continue
            seen.add(sub)
            if sub in PORTALS_BY_SUBDOMAIN:
                resolved.append(PORTALS_BY_SUBDOMAIN[sub])
            else:
                resolved.append(MunicipalPortal(sub, f'{sub.title()} Public Procurement', 'CA', 'Municipality'))
        return resolved

    selected = list(VERIFIED_PORTALS)
    if provinces:
        selected = [p for p in selected if p.province.upper() in provinces]
    if agency_types:
        selected = [p for p in selected if p.agency_type in agency_types]
    return selected


async def fetch_portal_bids(
    sem: asyncio.Semaphore,
    portal: MunicipalPortal,
    *,
    status: str,
    max_items_per_portal: int,
) -> list[dict[str, Any]]:
    """Fetch open/closed/awarded bids from a single *.bidsandtenders.ca portal over pure HTTP XHR.

    Uses a dedicated per-portal AsyncClient (isolating parent-domain ASP.NET anti-forgery cookies),
    automatic 2-attempt retry on transient network errors, and multi-page offset pagination.
    """
    base = f'https://{portal.subdomain}.bidsandtenders.ca'
    landing_url = f'{base}/Module/Tenders/en'
    search_status = '' if status.lower() == 'all' else status
    page_size = min(50, max(1, max_items_per_portal))

    async with sem:
        raw_rows: list[dict[str, Any]] = []
        for attempt in range(2):
            async with httpx.AsyncClient(
                headers=DEFAULT_HEADERS,
                follow_redirects=True,
                timeout=httpx.Timeout(18.0, connect=8.0),
            ) as portal_client:
                try:
                    landing_resp = await portal_client.get(landing_url, timeout=15.0)
                    if landing_resp.status_code != 200:
                        Actor.log.warning(f'Portal {portal.subdomain} returned HTTP {landing_resp.status_code}; skipping.')
                        return []

                    guids = list(dict.fromkeys(_GUID_RE.findall(landing_resp.text)))
                    if not guids:
                        Actor.log.warning(f'Portal {portal.subdomain} had no agency search GUID; skipping.')
                        return []

                    guid = guids[0]
                    tok_match = _AF_TOKEN_RE.search(landing_resp.text)
                    form_data = {'__RequestVerificationToken': tok_match.group(1)} if tok_match else {}

                    collected: list[dict[str, Any]] = []
                    start_offset = 0
                    while len(collected) < max_items_per_portal:
                        batch_limit = min(page_size, max_items_per_portal - len(collected))
                        search_resp = await portal_client.post(
                            f'{base}/Module/Tenders/en/Tender/Search/{guid}',
                            params={
                                'status': search_status,
                                'limit': str(batch_limit),
                                'start': str(start_offset),
                                'dir': 'ASC',
                                'from': '',
                                'to': '',
                                'sort': 'DateClosing ASC,Id',
                            },
                            data=form_data,
                            headers={
                                'X-Requested-With': 'XMLHttpRequest',
                                'Accept': 'application/json, text/javascript, */*; q=0.01',
                                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                                'Referer': landing_url,
                                'Origin': base,
                            },
                            timeout=15.0,
                        )
                        search_resp.raise_for_status()
                        payload = search_resp.json()
                        page_rows = payload.get('data') if isinstance(payload, dict) else []
                        if not isinstance(page_rows, list) or not page_rows:
                            break
                        collected.extend(r for r in page_rows if isinstance(r, dict))
                        if len(page_rows) < batch_limit:
                            break
                        start_offset += len(page_rows)

                    raw_rows = collected
                    break
                except Exception as exc:
                    if attempt == 0:
                        await asyncio.sleep(0.75)
                        continue
                    Actor.log.warning(f'Error fetching portal {portal.subdomain}: {type(exc).__name__}: {exc}')
                    return []

    if not raw_rows:
        return []

    now_iso = datetime.now(UTC).isoformat()
    normalized: list[dict[str, Any]] = []
    for row in raw_rows:
        if not isinstance(row, dict) or not row.get('Id'):
            continue
        tender_id = str(row['Id']).strip()
        title = str(row.get('Title') or '').strip()
        bid_status = str(row.get('Status') or status or 'Open').strip()
        desc_text = strip_html(row.get('Description'))
        bid_number, bid_type = extract_bid_number_and_type(title)
        domestic_signals = detect_domestic_content_signals(title, desc_text)
        closing_iso = parse_ms_date(row.get('DateClosing'))
        published_iso = parse_ms_date(row.get('DateAvailable'))
        tz_label = str(row.get('TimeZoneLabel') or '').strip()
        closing_display = f"{str(row.get('DateClosingDisplay') or '').strip()} {tz_label}".strip()
        detail_url = f'{base}/Module/Tenders/en/Tender/Detail/{tender_id}'

        addendums_count = int(row.get('Addendums') or 0)
        documents_count = int(row.get('Documents') or 0)
        plan_takers_count = int(row.get('PlanTakers') or 0)
        days_left = int(row.get('DaysLeft')) if row.get('DaysLeft') is not None else None

        normalized.append(
            {
                'recordId': f'{portal.subdomain}:{tender_id}',
                'bidNumber': bid_number,
                'bidType': bid_type,
                'title': title,
                'status': bid_status,
                'organization': portal.organization,
                'subdomain': portal.subdomain,
                'province': portal.province,
                'agencyType': portal.agency_type,
                'scope': str(row.get('Scope') or 'Public'),
                'publishedAt': published_iso,
                'closingAt': closing_iso,
                'closingDisplay': closing_display,
                'daysLeft': days_left,
                'documentsCount': documents_count,
                'addendumsCount': addendums_count,
                'planTakersCount': plan_takers_count,
                'buyOntarioMentioned': bool(domestic_signals),
                'domesticContentSignals': domestic_signals,
                'descriptionText': desc_text,
                'sourceUrl': detail_url,
                'documentsUrl': f'{detail_url}/#Document',
                'addendumsUrl': f'{detail_url}/#Addendum',
                'updatedAt': published_iso or now_iso,
                'extractedAt': now_iso,
                '_deltaFingerprint': f'{bid_status}|addendums:{addendums_count}|closing:{closing_iso}',
            }
        )
    return normalized


def _offline_fixture_bids(limit: int) -> list[dict[str, Any]]:
    """Deterministic local fixture records used only when PPE_OFFLINE_FIXTURE=1."""
    now_iso = datetime.now(UTC).isoformat()
    return [
        {
            'recordId': f'oakville:fixture-000{idx}',
            'bidNumber': f'RFP-2026-0{idx}',
            'bidType': 'RFP',
            'title': f'RFP-2026-0{idx} - Municipal Infrastructure & Buy Ontario Supply',
            'status': 'Open',
            'organization': 'Town of Oakville',
            'subdomain': 'oakville',
            'province': 'ON',
            'agencyType': 'Municipality',
            'scope': 'Public',
            'publishedAt': '2026-12-01T14:00:00+00:00',
            'closingAt': '2026-12-20T19:00:00+00:00',
            'closingDisplay': 'Sun Dec 20, 2026 2:00:00 PM (EST)',
            'daysLeft': 11,
            'documentsCount': 3,
            'addendumsCount': idx % 2,
            'planTakersCount': 8,
            'buyOntarioMentioned': True,
            'domesticContentSignals': ['Buy Ontario'],
            'descriptionText': 'Electronic submissions only. Buy Ontario domestic preference applies.',
            'sourceUrl': f'https://oakville.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/fixture-000{idx}',
            'documentsUrl': f'https://oakville.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/fixture-000{idx}/#Document',
            'addendumsUrl': f'https://oakville.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/fixture-000{idx}/#Addendum',
            'updatedAt': '2026-12-01T14:00:00+00:00',
            'extractedAt': now_iso,
            'contactEmail': 'buyer.personal@gmail.com' if idx % 2 == 0 else 'purchasing@oakville.ca',
            '_deltaFingerprint': f'Open|addendums:{idx % 2}|closing:2026-12-20T19:00:00+00:00',
        }
        for idx in range(1, limit + 1)
    ]


async def run_self_check() -> None:
    """Unbilled live health probe against oakville.bidsandtenders.ca."""
    if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
        Actor.log.info('Self-check passed (offline fixture mode, 0 billable events emitted).')
        return

    sem = asyncio.Semaphore(1)
    rows = await fetch_portal_bids(
        sem,
        PORTALS_BY_SUBDOMAIN['oakville'],
        status='Open',
        max_items_per_portal=3,
    )
    if not rows:
        raise RuntimeError('Self-check failed: oakville.bidsandtenders.ca returned 0 open bids.')
    Actor.log.info(f'Self-check passed: verified {len(rows)} live open bids on oakville.bidsandtenders.ca (0 billable events).')


async def main() -> None:
    """Main async entrypoint for Canadian Municipal bids&tenders Multi-Portal Aggregator."""
    async with Actor:
        actor_input = await Actor.get_input() or {}

        raw_subdomains = actor_input.get('subdomains') or []
        if isinstance(raw_subdomains, str):
            raw_subdomains = [raw_subdomains]
        subdomains = [str(s) for s in raw_subdomains if str(s).strip()]
        provinces = {str(p).strip().upper() for p in (actor_input.get('provinces') or []) if str(p).strip()}
        agency_types = {str(a).strip() for a in (actor_input.get('agencyTypes') or []) if str(a).strip()}
        raw_status = str(actor_input.get('status') or 'Open').strip()
        status = raw_status if raw_status in ('Open', 'Closed', 'Awarded', 'All') else 'Open'
        query = str(actor_input.get('query') or '').strip().lower()
        only_buy_ontario = bool(actor_input.get('onlyBuyOntario', False))
        closing_within_days = actor_input.get('closingWithinDays')
        try:
            closing_within_int = (
                max(1, int(closing_within_days))
                if closing_within_days not in (None, '')
                else None
            )
        except (TypeError, ValueError):
            closing_within_int = None
        try:
            max_per_portal = min(200, max(1, int(actor_input.get('maxItemsPerPortal') or 25)))
        except (TypeError, ValueError):
            max_per_portal = 25
        try:
            max_items = min(50000, max(1, int(actor_input.get('maxItems') or 25)))
        except (TypeError, ValueError):
            max_items = 25
        only_new = bool(actor_input.get('onlyNewSinceLastRun', False))
        state_key = str(actor_input.get('stateKey') or 'ca-bids-tenders-delta').strip() or 'ca-bids-tenders-delta'
        self_check = bool(actor_input.get('selfCheck', False))

        if self_check:
            await run_self_check()
            return

        delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
        await delta.load()

        if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
            all_bids = _offline_fixture_bids(max_items)
        else:
            target_portals = resolve_portals(subdomains, provinces, agency_types)
            Actor.log.info(f'Querying {len(target_portals)} Canadian *.bidsandtenders.ca portals concurrently...')
            sem = asyncio.Semaphore(10)
            portal_batches = await asyncio.gather(
                *(
                    fetch_portal_bids(
                        sem,
                        portal,
                        status=status,
                        max_items_per_portal=max_per_portal,
                    )
                    for portal in target_portals
                )
            )
            all_bids = [row for batch in portal_batches for row in batch]
            # Sort urgent soonest-closing bids first
            all_bids.sort(key=lambda r: (r.get('closingAt') or '9999-12-31', r.get('recordId') or ''))

        emitted_count = 0
        skipped_delta_count = 0
        seen_in_run: set[str] = set()

        try:
            for raw_bid in all_bids:
                if emitted_count >= max_items:
                    break

                if only_buy_ontario and not raw_bid.get('buyOntarioMentioned'):
                    continue

                if closing_within_int is not None:
                    days_left = raw_bid.get('daysLeft')
                    if days_left is None or int(days_left) > closing_within_int or int(days_left) < 0:
                        continue

                if query:
                    blob = f"{raw_bid.get('bidNumber')} {raw_bid.get('title')} {raw_bid.get('organization')} {raw_bid.get('descriptionText')}".lower()
                    if query not in blob:
                        continue

                record_id = str(raw_bid['recordId'])
                if record_id in seen_in_run:
                    continue
                seen_in_run.add(record_id)
                fingerprint = str(raw_bid.pop('_deltaFingerprint', raw_bid.get('status') or 'Open'))

                if not delta.is_new_or_changed(record_id, fingerprint):
                    skipped_delta_count += 1
                    continue

                clean_item = attach_license_and_sanitize(
                    raw_bid,
                    license_text=BIDS_LICENSE_ATTRIBUTION,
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
            f'bids&tenders run finished: emitted={emitted_count}, skipped_unchanged_delta={skipped_delta_count}.'
        )
