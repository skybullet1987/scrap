from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from apify import Actor

PRIMARY_RESULT_EVENT = 'result-item'
READINESS_PROBE_HEADER = 'x-apify-container-server-readiness-probe'
REQUEST_ID_HEADER = 'x-actor-request-id'


@dataclass(frozen=True)
class PushChargeOutcome:
    """Outcome of pushing and charging a single record."""

    pushed: bool
    limit_reached: bool


async def push_and_charge_item(
    item: dict[str, object],
    *,
    event_name: str = PRIMARY_RESULT_EVENT,
) -> PushChargeOutcome:
    """Atomically push a single record to the default dataset and charge `event_name`.

    Uses `Actor.push_data(..., charged_event_name=event_name)` so the SDK's charge lock
    reserves budget first and never writes unbilled items past the user's spending cap.
    """
    result = await Actor.push_data(item, charged_event_name=event_name)
    return PushChargeOutcome(
        pushed=result.charged_count > 0 or not Actor.get_charging_manager().get_pricing_info().is_pay_per_event,
        limit_reached=result.event_charge_limit_reached,
    )


async def charge_idempotent_event(
    record_uid: str,
    *,
    event_name: str = PRIMARY_RESULT_EVENT,
    count: int = 1,
    request_id: str | None = None,
) -> bool:
    """Charge an event with 3-minute retry idempotency and Multi-Tenant Standby attribution.

    In Multi-Tenant Standby runs, `idempotency_key` is scoped across the whole container run,
    so we prefix it with `request_id` to isolate distinct callers querying the same record.
    Returns True when the user's spending limit has been reached.
    """
    clean_uid = record_uid.strip()
    if not clean_uid:
        raise ValueError('record_uid must not be empty for idempotent PPE charging')

    scoped_key = f'{request_id}:{clean_uid}' if request_id else clean_uid
    result = await Actor.charge(
        event_name=event_name,
        count=count,
        idempotency_key=scoped_key,
        request_id=request_id,
    )
    return result.event_charge_limit_reached


def is_standby_readiness_probe(headers: Mapping[str, str]) -> bool:
    """Return True when an incoming Standby HTTP request is Apify's container readiness probe."""
    lowered = {k.lower(): v for k, v in headers.items()}
    return READINESS_PROBE_HEADER in lowered


def extract_standby_request_id(headers: Mapping[str, str]) -> str | None:
    """Extract `X-Actor-Request-ID` for Multi-Tenant Standby per-caller billing."""
    lowered = {k.lower(): v for k, v in headers.items()}
    value = lowered.get(REQUEST_ID_HEADER)
    return value.strip() if value and value.strip() else None
