from __future__ import annotations

import re

DEFAULT_OPEN_GOV_CANADA_LICENSE = 'Contains information licensed under the Open Government Licence – Canada.'

_CONSUMER_EMAIL_DOMAINS = frozenset(
    {
        'gmail.com',
        'yahoo.com',
        'yahoo.ca',
        'hotmail.com',
        'hotmail.ca',
        'outlook.com',
        'icloud.com',
        'live.com',
        'live.ca',
        'aol.com',
        'proton.me',
        'protonmail.com',
    }
)

_EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})$')


def sanitize_business_email(email: str | None) -> str | None:
    """Retain strictly organizational/commercial mailboxes and strip personal consumer webmail (PIPEDA)."""
    if not email:
        return None
    candidate = email.strip()
    match = _EMAIL_RE.match(candidate)
    if not match:
        return None
    domain = match.group(1).lower()
    if domain in _CONSUMER_EMAIL_DOMAINS:
        return None
    return candidate


def attach_license_and_sanitize(
    record: dict[str, object],
    *,
    license_text: str = DEFAULT_OPEN_GOV_CANADA_LICENSE,
) -> dict[str, object]:
    """Attach mandatory open-data licence attribution, strip consumer PII, and omit None values.

    Omitting top-level `None` keys prevents Apify Cloud's strict server-side `dataset_schema.json`
    validator from rejecting optional integer/string fields that have no value on a given record.
    """
    cleaned = {k: v for k, v in record.items() if v is not None}
    if 'contactEmail' in cleaned:
        sanitized = sanitize_business_email(str(cleaned['contactEmail']) if cleaned['contactEmail'] else None)
        if sanitized:
            cleaned['contactEmail'] = sanitized
        else:
            cleaned.pop('contactEmail', None)
    cleaned['dataLicense'] = str(cleaned.get('dataLicense') or license_text)
    return cleaned
