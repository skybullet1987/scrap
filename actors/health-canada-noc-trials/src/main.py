from __future__ import annotations

import asyncio
import gc
import os
import re
from collections import defaultdict
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

import httpx
from apify import Actor

from .billing import PRIMARY_RESULT_EVENT, push_and_charge_item
from .compliance import DEFAULT_OPEN_GOV_CANADA_LICENSE, attach_license_and_sanitize
from .delta_state import DeltaStateManager

HC_API_BASE = 'https://health-products.canada.ca/api'
NOC_MAIN_URL = f'{HC_API_BASE}/notice-of-compliance/noticeofcompliancemain/?lang=en&type=json'
NOC_DRUG_URL = f'{HC_API_BASE}/notice-of-compliance/drugproduct/?lang=en&type=json'
NOC_INGR_URL = f'{HC_API_BASE}/notice-of-compliance/medicinalingredient/?lang=en&type=json'
CT_STATUS_URL = f'{HC_API_BASE}/clinical-trial/status/?lang=en&type=json'
CT_DRUG_URL = f'{HC_API_BASE}/clinical-trial/drugproduct/?lang=en&type=json'
CT_PROTOCOL_URL = f'{HC_API_BASE}/clinical-trial/protocol/?lang=en&type=json'

NOC_WEB_BASE = 'https://health-products.canada.ca/noc-ac/nocInfo?no='
CT_WEB_BASE = 'https://health-products.canada.ca/api/clinical-trial/protocol/?lang=en&type=json&id='

DEFAULT_HEADERS = {
    'Accept': 'application/json',
    'User-Agent': 'Apify-HealthCanada-NOC-Trials/1.0 (+https://apify.com)',
}

_STOP_TOKENS = frozenset(
    {
        'TABLET', 'TABLETS', 'CAPSULE', 'CAPSULES', 'INJECTION', 'SOLUTION', 'ORAL', 'FOR', 'AND',
        'WITH', 'HYDROCHLORIDE', 'SODIUM', 'POTASSIUM', 'CALCIUM', 'SULFATE', 'ACETATE', 'CITRATE',
        'FUMARATE', 'MALEATE', 'TARTRATE', 'MESYLATE', 'PHOSPHATE', 'MONOHYDRATE', 'DIHYDRATE',
        'INC', 'LTD', 'CANADA', 'PHARMA', 'PHARMACEUTICALS', 'LABORATORIES', 'CORP', 'LIMITED',
        'JAMP', 'APO', 'TEVA', 'MINT', 'PMS', 'SANDOZ', 'ACCEL', 'TARO', 'ACH', 'AURO', 'MAR',
        'RIVA', 'PRO', 'MYLAN', 'RED', 'NRA', 'M', 'G', 'MG', 'ML', 'MCG',
    }
)


def normalize_tokens(text: str | None) -> set[str]:
    """Extract normalized drug/brand/ingredient tokens for cross-linking NOC and Clinical Trials."""
    if not text:
        return set()
    cleaned = re.sub(r'[^A-Za-z0-9]+', ' ', text.upper())
    tokens = set()
    for tok in cleaned.split():
        if len(tok) >= 4 and not tok.isdigit() and tok not in _STOP_TOKENS:
            tokens.add(tok)
    return tokens


def classify_noc_category(noc_row: dict[str, Any]) -> str:
    """Classify Health Canada NOC submission into pharma intelligence categories."""
    sub_type = str(noc_row.get('noc_on_submission_type') or '').upper()
    sub_class = str(noc_row.get('noc_submission_class') or '').upper()
    is_supp = str(noc_row.get('noc_is_suppliment') or '').upper() == 'Y'
    if 'BIOSIMILAR' in sub_type or 'BIOSIMILAR' in sub_class or 'SEB' in sub_class:
        return 'Biosimilar'
    if 'ABBREVIATED' in sub_type or 'ANDS' in sub_type:
        return 'Supplement (SANDS)' if is_supp else 'Generic (ANDS)'
    if 'NEW DRUG' in sub_type or 'NDS' in sub_type:
        return 'Supplement (SNDS)' if is_supp else 'New Drug (NDS)'
    return 'Other'


async def _fetch_json(client: httpx.AsyncClient, url: str, params: dict[str, Any] | None = None) -> Any:
    """Fetch JSON with lightweight retry on transient 5xx/timeout errors."""
    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            last_exc = exc
            if attempt < 2:
                await asyncio.sleep(0.6 * (attempt + 1))
    raise RuntimeError(f'Failed fetching Health Canada endpoint {url}: {last_exc}')


async def run_self_check(client: httpx.AsyncClient) -> None:
    """Unbilled upstream verification across NOC and Clinical Trials endpoints."""
    if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
        Actor.log.info('Self-check passed (offline fixture mode, 0 billable events emitted).')
        return

    noc_sample, ct_statuses = await asyncio.gather(
        _fetch_json(client, NOC_MAIN_URL, params={'id': 13000}),
        _fetch_json(client, CT_STATUS_URL),
    )
    if not isinstance(noc_sample, dict) or 'noc_number' not in noc_sample:
        raise RuntimeError('Health Canada NOC endpoint returned unexpected payload structure.')
    if not isinstance(ct_statuses, list) or not ct_statuses:
        raise RuntimeError('Health Canada Clinical Trials status endpoint returned empty payload.')

    Actor.log.info(
        f'Self-check passed: NOC sample #{noc_sample["noc_number"]} + {len(ct_statuses)} CTDB statuses verified (0 billable events).'
    )


def _offline_fixture_records(limit: int, query: str) -> list[dict[str, Any]]:
    """Deterministic fixture records used only when PPE_OFFLINE_FIXTURE=1 during local billing gate tests."""
    now_iso = datetime.now(UTC).isoformat()
    rows = [
        {
            'recordId': f'NOC-3900{idx}',
            'recordType': 'NOC_APPROVAL',
            'title': f'SAMPLE-MAB-{idx} (Generic / Biosimilar Fixture)',
            'status': 'NOC_WITH_CONDITIONS' if idx % 2 == 0 else 'NOC_ISSUED',
            'organization': 'MINT PHARMACEUTICALS INC',
            'nocNumber': 39000 + idx,
            'nocDate': '2026-11-27',
            'submissionType': 'New Drug Submission (NDS)',
            'approvalCategory': 'New Drug (NDS)',
            'statusWithConditions': idx % 2 == 0,
            'brandNames': [f'SAMPLE-MAB-{idx}'],
            'dins': [f'0259000{idx}'],
            'medicinalIngredients': ['SAMPLEMAB 100 MG'],
            'matchedCrossLinkCount': 1,
            'matchedCrossLinks': [
                {
                    'protocolId': 79320 + idx,
                    'protocolNo': f'CA26-00{idx}',
                    'status': 'ONGOING',
                    'nolDate': '2026-06-02',
                }
            ],
            'sourceUrl': f'{NOC_WEB_BASE}3900{idx}',
            'updatedAt': '2026-11-27',
            'extractedAt': now_iso,
            'contactEmail': 'personal.rep@gmail.com' if idx % 2 == 0 else 'regulatory@mintpharma.ca',
        }
        for idx in range(1, limit + 1)
    ]
    needle = query.strip().lower()
    if needle:
        rows = [r for r in rows if needle in str(r['title']).lower() or needle in str(r['organization']).lower()]
    return rows


async def stream_health_canada_records(
    client: httpx.AsyncClient,
    *,
    mode: str,
    query: str,
    manufacturer_filter: str,
    noc_date_from: str,
    trial_status_filter: set[str],
    only_with_joined_match: bool,
    max_items: int,
    delta: DeltaStateManager | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Fetch, join, and stream Health Canada NOC and Clinical Trials records with low peak RAM.

    Fetches bulk JSON endpoints sequentially and immediately discards raw payloads via gc.collect()
    so peak RSS stays well inside 256-512 MB Apify containers.
    """
    if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
        for row in _offline_fixture_records(max_items, query):
            yield row
        return

    q_lower = query.strip().lower()
    mfg_lower = manufacturer_filter.strip().lower()

    Actor.log.info('Fetching Health Canada CTDB statuses and drug products (memory-lean sequential load)...')
    ct_statuses_list = await _fetch_json(client, CT_STATUS_URL)
    status_map: dict[int, str] = {
        int(row['status_id']): str(row.get('status') or 'UNKNOWN').upper()
        for row in ct_statuses_list
        if isinstance(row, dict) and row.get('status_id') is not None
    }
    del ct_statuses_list

    # Index CTDB drug products compactly (only needed fields -> low RAM)
    ct_drugs_list = await _fetch_json(client, CT_DRUG_URL)
    ct_by_token: dict[str, list[tuple[int, str, str]]] = defaultdict(list)
    ct_by_protocol: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for ct_dp in ct_drugs_list:
        proto_id = ct_dp.get('protocol_id')
        if proto_id is None:
            continue
        pid = int(proto_id)
        sponsor = str(ct_dp.get('manufacturer_name') or '').strip()
        brand = str(ct_dp.get('brand_name') or '').strip()
        ct_by_protocol[pid].append((sponsor, brand))
        for tok in normalize_tokens(brand):
            if len(ct_by_token[tok]) < 15:
                ct_by_token[tok].append((pid, sponsor, brand))
    del ct_drugs_list
    gc.collect()

    # Index NOC drug products (brand names & DINs) compactly, then immediately free raw 79k-row list
    Actor.log.info('Loading Health Canada NOC drug product index...')
    noc_drugs_list = await _fetch_json(client, NOC_DRUG_URL)
    noc_brands_by_num: dict[int, list[str]] = defaultdict(list)
    noc_dins_by_num: dict[int, list[str]] = defaultdict(list)
    for dp in noc_drugs_list:
        noc_num = dp.get('noc_number')
        if noc_num is None:
            continue
        noc_num_int = int(noc_num)
        brand = str(dp.get('noc_br_brandname') or '').strip()
        din = str(dp.get('noc_br_din') or '').strip()
        if brand and brand not in noc_brands_by_num[noc_num_int]:
            noc_brands_by_num[noc_num_int].append(brand)
        if din and din.upper() != 'N/A' and din not in noc_dins_by_num[noc_num_int]:
            noc_dins_by_num[noc_num_int].append(din)
    del noc_drugs_list
    gc.collect()

    # Bulk-load medicinal ingredients ONLY when keyword query is set (needed for O(1) ingredient search);
    # otherwise fetch per-NOC ingredients lazily for only the emitted NOCs (saves ~80 MB RAM!).
    noc_ingrs_by_num: dict[int, list[str]] = defaultdict(list)
    bulk_ingredients_loaded = False
    if q_lower and mode in ('joined_noc_approvals', 'both'):
        Actor.log.info('Loading bulk NOC medicinal ingredients for keyword search...')
        noc_ingr_list = await _fetch_json(client, NOC_INGR_URL)
        for ingr in noc_ingr_list:
            noc_num = ingr.get('noc_number')
            if noc_num is None:
                continue
            noc_num_int = int(noc_num)
            name = str(ingr.get('noc_pi_medic_ingr_name') or '').strip()
            if not name:
                continue
            strength = ingr.get('noc_pi_strength')
            unit = str(ingr.get('noc_pi_unit') or '').strip()
            label = f'{name} {strength} {unit}'.strip() if strength is not None else name
            if label not in noc_ingrs_by_num[noc_num_int]:
                noc_ingrs_by_num[noc_num_int].append(label)
        del noc_ingr_list
        gc.collect()
        bulk_ingredients_loaded = True

    # Load NOC main table compactly (keep only fields we use) and free raw list immediately
    Actor.log.info('Loading Health Canada NOC main approvals...')
    noc_main_raw = await _fetch_json(client, NOC_MAIN_URL)
    noc_sorted: list[dict[str, Any]] = [
        {
            'noc_number': int(r['noc_number']),
            'noc_date': str(r.get('noc_date') or '').strip(),
            'noc_manufacturer_name': str(r.get('noc_manufacturer_name') or '').strip(),
            'noc_on_submission_type': str(r.get('noc_on_submission_type') or ''),
            'noc_submission_class': str(r.get('noc_submission_class') or ''),
            'noc_is_suppliment': str(r.get('noc_is_suppliment') or ''),
            'noc_status_with_conditions': str(r.get('noc_status_with_conditions') or ''),
        }
        for r in noc_main_raw
        if isinstance(r, dict) and r.get('noc_number') is not None
    ]
    del noc_main_raw
    gc.collect()
    noc_sorted.sort(key=lambda r: (r['noc_date'], r['noc_number']), reverse=True)

    # Build NOC token lookup ONLY if clinical_trials or both mode is requested
    noc_by_token: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if mode in ('clinical_trials', 'both'):
        for noc in noc_sorted:
            noc_num = noc['noc_number']
            seed_texts = noc_brands_by_num.get(noc_num, []) + noc_ingrs_by_num.get(noc_num, [])[:3]
            for text_val in seed_texts:
                for tok in normalize_tokens(text_val):
                    if len(noc_by_token[tok]) < 10:
                        noc_by_token[tok].append(noc)

    sem = asyncio.Semaphore(8)
    protocol_cache: dict[int, dict[str, Any]] = {}

    async def get_protocol(proto_id: int) -> dict[str, Any]:
        if proto_id in protocol_cache:
            return protocol_cache[proto_id]
        async with sem:
            data = await _fetch_json(client, CT_PROTOCOL_URL, params={'id': proto_id})
            protocol_cache[proto_id] = data if isinstance(data, dict) else {}
            return protocol_cache[proto_id]

    async def get_ingredients_for_noc(noc_num: int) -> list[str]:
        if bulk_ingredients_loaded:
            return noc_ingrs_by_num.get(noc_num, [])
        async with sem:
            data = await _fetch_json(client, NOC_INGR_URL, params={'id': noc_num})
            if not isinstance(data, list):
                return []
            out: list[str] = []
            for row in data:
                name = str(row.get('noc_pi_medic_ingr_name') or '').strip()
                if not name:
                    continue
                strength = row.get('noc_pi_strength')
                unit = str(row.get('noc_pi_unit') or '').strip()
                label = f'{name} {strength} {unit}'.strip() if strength is not None else name
                if label not in out:
                    out.append(label)
            return out

    yielded = 0
    now_iso = datetime.now(UTC).isoformat()

    # Branch 1: Joined NOC Drug Approvals (newest first)
    if mode in ('joined_noc_approvals', 'both'):
        noc_quota = max_items if mode == 'joined_noc_approvals' else max(1, (max_items + 1) // 2)
        for noc in noc_sorted:
            if yielded >= noc_quota:
                break

            noc_date = noc['noc_date']
            if noc_date_from and noc_date and noc_date < noc_date_from:
                break

            noc_num = noc['noc_number']
            manufacturer = noc['noc_manufacturer_name']
            if mfg_lower and mfg_lower not in manufacturer.lower():
                continue

            with_conditions = noc['noc_status_with_conditions'].upper() == 'Y'
            status_val = 'NOC_WITH_CONDITIONS' if with_conditions else 'NOC_ISSUED'
            if delta and not delta.is_new_or_changed(f'NOC-{noc_num}', status_val):
                continue

            brands = noc_brands_by_num.get(noc_num, [])
            dins = noc_dins_by_num.get(noc_num, [])
            ingredients = noc_ingrs_by_num.get(noc_num, []) if bulk_ingredients_loaded else []

            if q_lower:
                full_blob = f'{noc_num} {manufacturer} {" ".join(brands)} {" ".join(dins)} {" ".join(ingredients)}'.lower()
                if q_lower not in full_blob:
                    continue

            # Candidate clinical trial matches via shared brand (and bulk ingredient) tokens
            candidate_protos: dict[int, tuple[str, str]] = {}
            for text_val in brands + ingredients:
                for tok in normalize_tokens(text_val):
                    for pid, sp, br in ct_by_token.get(tok, ()):
                        if pid not in candidate_protos:
                            candidate_protos[pid] = (sp, br)
                        if len(candidate_protos) >= 5:
                            break
                    if len(candidate_protos) >= 5:
                        break
                if len(candidate_protos) >= 5:
                    break

            if only_with_joined_match and not candidate_protos:
                continue

            # Lazily fetch per-NOC medicinal ingredients only for emitted records (saves ~80 MB RAM)
            if not bulk_ingredients_loaded:
                ingredients = await get_ingredients_for_noc(noc_num)
                if not candidate_protos and ingredients:
                    for text_val in ingredients:
                        for tok in normalize_tokens(text_val):
                            for pid, sp, br in ct_by_token.get(tok, ()):
                                if pid not in candidate_protos:
                                    candidate_protos[pid] = (sp, br)
                                if len(candidate_protos) >= 5:
                                    break
                            if len(candidate_protos) >= 5:
                                break
                        if len(candidate_protos) >= 5:
                            break

            # Enrich top matched clinical trials (if any) concurrently
            matched_trials: list[dict[str, Any]] = []
            if candidate_protos:
                top_pids = sorted(candidate_protos.keys(), reverse=True)[:3]
                proto_details = await asyncio.gather(*(get_protocol(pid) for pid in top_pids))
                for pid, pdetail in zip(top_pids, proto_details, strict=False):
                    if not pdetail or not pdetail.get('protocol_id'):
                        continue
                    st_id = pdetail.get('status_id')
                    st_label = status_map.get(int(st_id), 'UNKNOWN') if st_id is not None else 'UNKNOWN'
                    sp, br = candidate_protos[pid]
                    matched_trials.append(
                        {
                            'protocolId': pid,
                            'protocolNo': pdetail.get('protocol_no'),
                            'status': st_label,
                            'nolDate': pdetail.get('nol_date'),
                            'startDate': pdetail.get('start_date'),
                            'endDate': pdetail.get('end_date'),
                            'protocolTitle': pdetail.get('protocol_title'),
                            'sponsor': sp,
                            'trialBrandName': br,
                        }
                    )

            title_val = ', '.join(brands[:3]) if brands else f'Health Canada NOC #{noc_num}'

            yield {
                'recordId': f'NOC-{noc_num}',
                'recordType': 'NOC_APPROVAL',
                'title': title_val,
                'status': status_val,
                'organization': manufacturer or 'Unknown Manufacturer',
                'nocNumber': noc_num,
                'nocDate': noc_date,
                'submissionType': noc['noc_on_submission_type'],
                'approvalCategory': classify_noc_category(noc),
                'statusWithConditions': with_conditions,
                'brandNames': brands,
                'dins': dins,
                'medicinalIngredients': ingredients,
                'matchedCrossLinkCount': len(matched_trials),
                'matchedCrossLinks': matched_trials,
                'sourceUrl': f'{NOC_WEB_BASE}{noc_num}',
                'updatedAt': noc_date or now_iso,
                'extractedAt': now_iso,
            }
            yielded += 1

    # Branch 2: Clinical Trials enriched with matching NOC Approvals (newest protocol_id first)
    if mode in ('clinical_trials', 'both') and yielded < max_items:
        sorted_pids = sorted(ct_by_protocol.keys(), reverse=True)
        candidate_ct_pids: list[int] = []
        for pid in sorted_pids:
            ct_entries = ct_by_protocol[pid]
            sponsors = [sp for sp, _ in ct_entries if sp]
            brands = [br for _, br in ct_entries if br]
            if mfg_lower and not any(mfg_lower in s.lower() for s in sponsors):
                continue
            if q_lower:
                fast_blob = f'{pid} {" ".join(sponsors)} {" ".join(brands)}'.lower()
                if q_lower not in fast_blob:
                    continue
            candidate_ct_pids.append(pid)
            if len(candidate_ct_pids) >= max(max_items * 6, 120):
                break

        for pid in candidate_ct_pids:
            if yielded >= max_items:
                break

            ct_entries = ct_by_protocol[pid]
            sponsors = list(dict.fromkeys(sp for sp, _ in ct_entries if sp))
            brands = list(dict.fromkeys(br for _, br in ct_entries if br))
            primary_sponsor = sponsors[0] if sponsors else 'Unknown Sponsor'

            matched_nocs: list[dict[str, Any]] = []
            seen_noc_nums: set[int] = set()
            for brand in brands:
                for tok in normalize_tokens(brand):
                    for noc in noc_by_token.get(tok, ()):
                        nnum = noc['noc_number']
                        if nnum not in seen_noc_nums:
                            seen_noc_nums.add(nnum)
                            matched_nocs.append(
                                {
                                    'nocNumber': nnum,
                                    'nocDate': noc['noc_date'],
                                    'manufacturer': noc['noc_manufacturer_name'],
                                    'submissionType': noc['noc_on_submission_type'],
                                    'dins': noc_dins_by_num.get(nnum, []),
                                }
                            )
                        if len(matched_nocs) >= 5:
                            break
                    if len(matched_nocs) >= 5:
                        break
                if len(matched_nocs) >= 5:
                    break

            if only_with_joined_match and not matched_nocs:
                continue

            pdetail = await get_protocol(pid)
            if not pdetail or not pdetail.get('protocol_id'):
                continue

            st_id = pdetail.get('status_id')
            st_label = status_map.get(int(st_id), 'UNKNOWN') if st_id is not None else 'UNKNOWN'
            if trial_status_filter and st_label not in trial_status_filter:
                continue
            if delta and not delta.is_new_or_changed(f'CT-{pid}', st_label):
                continue

            med_conditions = [
                str(mc.get('med_condition') or '').strip()
                for mc in (pdetail.get('medConditionList') or [])
                if isinstance(mc, dict) and mc.get('med_condition')
            ]
            proto_title = str(pdetail.get('protocol_title') or '').strip() or f'Clinical Trial Protocol #{pid}'

            yield {
                'recordId': f'CT-{pid}',
                'recordType': 'CLINICAL_TRIAL',
                'title': proto_title,
                'status': st_label,
                'organization': primary_sponsor,
                'approvalCategory': 'Clinical Trial',
                'brandNames': brands,
                'protocolId': pid,
                'protocolNo': str(pdetail.get('protocol_no') or ''),
                'nolDate': str(pdetail.get('nol_date') or ''),
                'medicalConditions': med_conditions,
                'matchedCrossLinkCount': len(matched_nocs),
                'matchedCrossLinks': matched_nocs,
                'sourceUrl': f'{CT_WEB_BASE}{pid}',
                'updatedAt': str(pdetail.get('nol_date') or pdetail.get('start_date') or now_iso),
                'extractedAt': now_iso,
            }
            yielded += 1


async def main() -> None:
    """Main async entrypoint for Health Canada NOC & Clinical Trials Joined Monitor."""
    async with Actor:
        actor_input = await Actor.get_input() or {}

        raw_mode = str(actor_input.get('mode') or 'joined_noc_approvals').strip()
        mode = raw_mode if raw_mode in ('joined_noc_approvals', 'clinical_trials', 'both') else 'joined_noc_approvals'
        query = str(actor_input.get('query') or '').strip()
        manufacturer_filter = str(actor_input.get('manufacturerFilter') or '').strip()
        noc_date_from = str(actor_input.get('nocDateFrom') or '').strip().replace('/', '-')
        raw_statuses = actor_input.get('trialStatusFilter') or []
        if isinstance(raw_statuses, str):
            raw_statuses = [raw_statuses]
        trial_status_filter = {str(s).strip().upper() for s in raw_statuses if str(s).strip()}
        only_with_joined_match = bool(actor_input.get('onlyWithJoinedMatch', False))
        try:
            max_items = min(50000, max(1, int(actor_input.get('maxItems') or 25)))
        except (TypeError, ValueError):
            max_items = 25
        only_new = bool(actor_input.get('onlyNewSinceLastRun', False))
        state_key = str(actor_input.get('stateKey') or 'hc-noc-trials-delta').strip() or 'hc-noc-trials-delta'
        self_check = bool(actor_input.get('selfCheck', False))

        async with httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
            timeout=httpx.Timeout(45.0, connect=15.0),
        ) as client:
            if self_check:
                await run_self_check(client)
                return

            delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
            await delta.load()

            emitted_count = 0
            skipped_delta_count = 0
            seen_in_run: set[str] = set()

            try:
                async for raw_record in stream_health_canada_records(
                    client,
                    mode=mode,
                    query=query,
                    manufacturer_filter=manufacturer_filter,
                    noc_date_from=noc_date_from,
                    trial_status_filter=trial_status_filter,
                    only_with_joined_match=only_with_joined_match,
                    max_items=max_items,
                    delta=delta,
                ):
                    if emitted_count >= max_items:
                        break

                    record_id = str(raw_record['recordId'])
                    if record_id in seen_in_run:
                        continue
                    seen_in_run.add(record_id)
                    status = str(raw_record.get('status') or 'UNKNOWN')

                    if not delta.is_new_or_changed(record_id, status):
                        skipped_delta_count += 1
                        continue

                    clean_item = attach_license_and_sanitize(
                        raw_record,
                        license_text=DEFAULT_OPEN_GOV_CANADA_LICENSE,
                    )

                    outcome = await push_and_charge_item(clean_item, event_name=PRIMARY_RESULT_EVENT)
                    if outcome.pushed:
                        emitted_count += 1
                        await delta.mark_emitted(record_id, status)

                    if outcome.limit_reached:
                        Actor.log.info(
                            f'Customer maxTotalChargeUsd reached after {emitted_count} items; exiting cleanly.'
                        )
                        break
            finally:
                await delta.flush()

            Actor.log.info(
                f'Health Canada run finished: emitted={emitted_count}, skipped_unchanged_delta={skipped_delta_count}.'
            )
