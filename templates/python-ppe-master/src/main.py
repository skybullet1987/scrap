from __future__ import annotations

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import httpx
from apify import Actor

from .billing import PRIMARY_RESULT_EVENT, push_and_charge_item
from .compliance import DEFAULT_OPEN_GOV_CANADA_LICENSE, attach_license_and_sanitize
from .delta_state import DeltaStateManager

DEFAULT_HEADERS = {
    'Accept': 'application/json, text/plain, */*',
    'User-Agent': 'Apify-PPE-Actor/1.0 (+https://apify.com)',
}


async def fetch_upstream_records(
    client: httpx.AsyncClient,
    *,
    query: str,
    limit: int,
) -> AsyncIterator[dict[str, object]]:
    """Template upstream adapter.

    Replace this generator in each cloned Actor (`actors/<slug>/src/main.py`) with your target
    portal's async JSON/XHR pagination loop. Includes a deterministic fixture dataset so the
    template passes local PPE billing, delta-dedupe, and budget-cap tests out of the box.
    """
    _ = client  # Ready for `await client.get(...)` in concrete Actors.
    now_iso = datetime.now(UTC).isoformat()
    sample_rows = [
        {
            'recordId': f'CA-SAMPLE-{idx:04d}',
            'title': f'Sample Canadian B2B Registry Record #{idx}',
            'status': 'ACTIVE',
            'organization': 'Public Services and Procurement Canada (Sample)',
            'sourceUrl': f'https://example.canada.ca/records/CA-SAMPLE-{idx:04d}',
            'updatedAt': '2026-12-09T00:00:00Z',
            'extractedAt': now_iso,
            'contactEmail': 'personal.owner@gmail.com' if idx % 2 == 0 else 'procurement@agency.gc.ca',
        }
        for idx in range(1, limit + 1)
    ]

    needle = query.strip().lower()
    for row in sample_rows:
        if needle and needle not in str(row['title']).lower() and needle not in str(row['recordId']).lower():
            continue
        yield row


async def run_self_check(client: httpx.AsyncClient) -> None:
    """Unbilled upstream health check (`selfCheck=true`).

    In concrete Actors, point this at the upstream JSON/HTML endpoint and assert expected keys
    or HTTP 200 status without calling `push_and_charge_item`.
    """
    if os.getenv('PPE_OFFLINE_FIXTURE') == '1':
        Actor.log.info('Self-check passed (offline fixture mode, 0 billable events emitted).')
        return

    resp = await client.get('https://docs.apify.com/llms.txt')
    resp.raise_for_status()
    Actor.log.info(f'Self-check passed (HTTP {resp.status_code}, {len(resp.text)} bytes, 0 billable events emitted).')


async def main() -> None:
    """Main async entrypoint for the Pay-Per-Event Actor."""
    async with Actor:
        actor_input = await Actor.get_input() or {}

        query = str(actor_input.get('query') or '').strip()
        max_items = max(1, int(actor_input.get('maxItems') or 25))
        only_new = bool(actor_input.get('onlyNewSinceLastRun', False))
        state_key = str(actor_input.get('stateKey') or 'ppe-delta-state').strip()
        self_check = bool(actor_input.get('selfCheck', False))

        async with httpx.AsyncClient(
            http2=True,
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
            timeout=httpx.Timeout(25.0, connect=10.0),
        ) as client:
            if self_check:
                await run_self_check(client)
                return

            delta = DeltaStateManager(enabled=only_new, store_name=state_key, checkpoint_interval=25)
            await delta.load()

            emitted_count = 0
            skipped_delta_count = 0

            try:
                async for raw_record in fetch_upstream_records(client, query=query, limit=max_items):
                    if emitted_count >= max_items:
                        break

                    record_id = str(raw_record['recordId'])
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
                f'Run finished: emitted={emitted_count}, skipped_unchanged_delta={skipped_delta_count}.'
            )
