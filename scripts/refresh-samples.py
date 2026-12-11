"""Refresh live sanitized 25-row sample CSVs for all 8 Apify PPE Actors.

Used locally and inside `.github/workflows/pages-seo.yml` (Mon & Thu cron) so
public dataset previews and Schema.org `dateModified` metadata stay fresh without
manual intervention. If an individual upstream portal fails transiently, the
previously committed sample CSV is kept intact and a warning is logged.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import importlib.util
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / 'examples' / 'samples'

SAMPLE_SPECS: list[dict[str, Any]] = [
    {
        'slug': 'health-canada-noc-trials',
        'file': 'health-canada-noc-trials-sample.csv',
        'input': {'mode': 'joined_noc_approvals', 'maxItems': 25, 'onlyNewSinceLastRun': False},
        'cols': [
            'recordId', 'recordType', 'title', 'status', 'organization', 'approvalCategory',
            'dins', 'matchedCrossLinkCount', 'updatedAt', 'nocNumber', 'nocDate',
            'submissionType', 'statusWithConditions', 'medicinalIngredients', 'sourceUrl',
        ],
    },
    {
        'slug': 'ca-municipal-bids-tenders',
        'file': 'ca-municipal-bids-sample.csv',
        'input': {
            'subdomains': ['oakville', 'hamilton', 'york', 'mississauga', 'london'],
            'status': 'Open',
            'maxItemsPerPortal': 15,
            'maxItems': 25,
        },
        'cols': [
            'bidNumber', 'bidType', 'title', 'organization', 'province', 'status',
            'closingDisplay', 'daysLeft', 'addendumsCount', 'buyOntarioMentioned',
            'agencyType', 'publishedAt', 'documentsCount', 'planTakersCount',
            'domesticContentSignals', 'descriptionText', 'sourceUrl',
        ],
    },
    {
        'slug': 'ca-business-grants',
        'file': 'ca-business-grants-sample.csv',
        'input': {'sources': ['ontario', 'agcanada', 'ised_catalog'], 'onlyOpen': True, 'maxItems': 25},
        'cols': [
            'title', 'jurisdiction', 'status', 'fundingType', 'fundingCapSummary',
            'deadlineDate', 'closingWithin14Days', 'organization', 'sourceBoard',
            'daysUntilDeadline', 'deadlineText', 'summary', 'eligibilitySummary',
            'recordId', 'sourceUrl',
        ],
    },
    {
        'slug': 'ca-contractors-radar',
        'file': 'ca-contractors-sample.csv',
        'input': {'mode': 'all_signals', 'maxItemsPerSource': 25, 'maxItems': 25},
        'cols': [
            'companyName', 'province', 'city', 'signalType', 'normalizedStatus',
            'tradeCategory', 'eventDate', 'licenceNumber', 'isDebarredOnRena',
            'suretyBondAmountCad', 'sourceRegistry', 'suretyBondProvider',
            'issueDate', 'expiryOrRenewalDate', 'enforcementReason',
            'businessPhone', 'contactEmail', 'sourceUrl',
        ],
    },
    {
        'slug': 'na-building-permits-radar',
        'file': 'na-building-permits-sample.csv',
        'input': {'minValuation': 50000, 'maxItemsPerSource': 15, 'maxItems': 25},
        'cols': [
            'country', 'city', 'stateOrProvince', 'estimatedValuation', 'currency',
            'valuationTier', 'propertyClass', 'signalTags', 'contractorName',
            'contractorPhone', 'address', 'permitNumber', 'issueDate',
            'description', 'sourceUrl',
        ],
    },
    {
        'slug': 'us-contractors-license-radar',
        'file': 'us-contractors-sample.csv',
        'input': {'mode': 'all_signals', 'maxItemsPerSource': 25, 'maxItems': 25},
        'cols': [
            'licensingState', 'sourceRegistry', 'companyName', 'licenceNumber',
            'signalType', 'normalizedStatus', 'tradeCategory', 'bondCompany',
            'bondAmountUsd', 'bondCancelDate', 'insuranceCompany', 'insuranceAmountUsd',
            'issueDate', 'expirationDate', 'city', 'state', 'businessPhone', 'sourceUrl',
        ],
    },
    {
        'slug': 'global-regulatory-recalls-watch',
        'file': 'regulatory-recalls-sample.csv',
        'input': {'maxItemsPerSource': 20, 'maxItems': 25},
        'cols': [
            'agency', 'jurisdiction', 'severity', 'status', 'sector', 'entityName',
            'referenceNumber', 'reportDate', 'title', 'hazardOrReason',
            'distributionPattern', 'sourceUrl',
        ],
    },
    {
        'slug': 'us-federal-contract-awards-radar',
        'file': 'us-federal-contracts-sample.csv',
        'input': {'mode': 'all_signals', 'maxItemsPerSource': 25, 'maxItems': 25},
        'cols': [
            'governmentLevel', 'sourcePortal', 'signalType', 'recipientName',
            'recipientUei', 'awardingAgency', 'awardAmountUsd', 'naicsCode',
            'state', 'startDate', 'endDate', 'daysUntilExpiration',
            'recompeteWindow', 'description', 'sourceUrl',
        ],
    },
]

_BLOCKED_EMAIL_DOMAINS = (
    '@gmail.com', '@hotmail.com', '@hotmail.ca', '@yahoo.com',
    '@yahoo.ca', '@outlook.com', '@icloud.com',
)


def _load_qa_module() -> Any:
    spec = importlib.util.spec_from_file_location('qa_all', ROOT / 'scripts' / 'qa-all.py')
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def refresh_one(qa_mod: Any, job: dict[str, Any]) -> tuple[str, bool, str]:
    slug = job['slug']
    fname = job['file']
    cols = job['cols']
    try:
        items, _, elapsed = qa_mod.run_actor(f'actors/{slug}', f'Refresh {fname}', job['input'])
        if not items:
            return slug, False, 'returned 0 items; preserved prior CSV'
        tmp_path = OUT_DIR / f'.{fname}.tmp'
        with tmp_path.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
            writer.writeheader()
            for row in items:
                flat: dict[str, str] = {}
                for c in cols:
                    val = row.get(c, '')
                    if isinstance(val, list):
                        text = '; '.join(str(x) for x in val)
                    elif val is None:
                        text = ''
                    else:
                        text = str(val)
                    text = ' '.join(text.replace('\r', ' ').replace('\n', ' ').split())
                    if len(text) > 1200:
                        text = text[:1197].rstrip() + '...'
                    if c == 'contactEmail' and any(d in text.lower() for d in _BLOCKED_EMAIL_DOMAINS):
                        text = ''
                    flat[c] = text
                writer.writerow(flat)
        tmp_path.replace(OUT_DIR / fname)
        return slug, True, f'{len(items)} rows ({len(cols)} cols) in {elapsed:.1f}s'
    except Exception as exc:
        return slug, False, f'{type(exc).__name__}: {exc}; preserved prior CSV'
    finally:
        storage_dir = ROOT / 'actors' / slug / 'storage'
        if storage_dir.exists():
            shutil.rmtree(storage_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description='Refresh sanitized 25-row live sample CSVs.')
    parser.add_argument('--only', type=str, default=None, help='Refresh only a single Actor slug.')
    parser.add_argument('--strict', action='store_true', help='Exit non-zero if any Actor fails to refresh.')
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    selected = [j for j in SAMPLE_SPECS if not args.only or j['slug'] == args.only]
    if not selected:
        raise SystemExit(f'Unknown slug: {args.only}')

    qa_mod = _load_qa_module()
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(selected))) as pool:
        for slug, ok, detail in pool.map(lambda j: refresh_one(qa_mod, j), selected):
            tag = 'OK  ' if ok else 'WARN'
            print(f'[{tag}] {slug:34s} -> {detail}')
            if not ok:
                failures += 1

    if failures and (args.strict or failures == len(selected)):
        sys.exit(1)


if __name__ == '__main__':
    main()
