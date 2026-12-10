param(
    [Parameter(Mandatory = $true)]
    [ValidateSet(
        "health-canada-noc-trials",
        "ca-municipal-bids-tenders",
        "ca-business-grants",
        "ca-contractors-radar",
        "na-building-permits-radar",
        "us-contractors-license-radar",
        "global-regulatory-recalls-watch",
        "us-federal-contract-awards-radar"
    )]
    [string]$Slug,

    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$IconPath = Join-Path $RepoRoot "assets\icons\$Slug.png"

if (-not (Test-Path $PythonExe)) {
    throw "Virtual environment not found at $PythonExe"
}

if (-not $env:APIFY_TOKEN) {
    $sec = Read-Host "Paste your APIFY_TOKEN (cached for this PowerShell session)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
        $env:APIFY_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim()
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
}

Push-Location $RepoRoot
try {
    # Check whether this Actor already has pricingInfos configured so re-runs never append duplicates
    $env:DEPLOY_SLUG = $Slug
    $hasPricing = @'
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ['APIFY_TOKEN'])
slug = os.environ['DEPLOY_SLUG']
found = None
for item in client.actors().list().items:
    d = item.model_dump(by_alias=True, mode='json') if hasattr(item, 'model_dump') else dict(item)
    if d.get('name') == slug:
        found = d.get('id')
        break
if not found:
    print('MISSING')
else:
    raw = client.actor(found).get()
    ad = raw.model_dump(by_alias=True, mode='json') if hasattr(raw, 'model_dump') else dict(raw)
    print('PRICED' if (ad.get('pricingInfos') or []) else 'UNPRICED')
'@ | & $PythonExe -
    if ($LASTEXITCODE -ne 0) { throw "Failed to inspect existing Apify Actor state for $Slug" }
    $hasPricing = ($hasPricing | Select-Object -Last 1).Trim()

    $syncArgs = @(".\scripts\sync-apify-actors.py", "--only", $Slug, "--build")
    if ($hasPricing -ne "PRICED") {
        Write-Host "`n[1/3] Creating/updating $Slug, applying 6-tier PPE pricing & building on Apify Cloud..." -ForegroundColor Cyan
        $syncArgs += "--apply-pricing"
    } else {
        Write-Host "`n[1/3] Updating $Slug & rebuilding on Apify Cloud (pricing already configured; skipping --apply-pricing)..." -ForegroundColor Cyan
    }

    & $PythonExe @syncArgs
    if ($LASTEXITCODE -ne 0) { throw "sync-apify-actors.py failed for $Slug (exit code $LASTEXITCODE)" }

    Write-Host "`n[2/3] Running default 25-item cloud smoke test & checking PPE events..." -ForegroundColor Cyan
    $pubUrl = @'
import json, os, sys
from collections import Counter
from apify_client import ApifyClient
sys.path.insert(0, os.path.abspath('scripts'))
import importlib.util

spec = importlib.util.spec_from_file_location('sync_mod', os.path.abspath('scripts/sync-apify-actors.py'))
sync_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_mod)

def to_dict(obj):
    return obj.model_dump(by_alias=True, mode='json') if hasattr(obj, 'model_dump') else dict(obj)

slug = os.environ['DEPLOY_SLUG']
cfg = next(c for c in sync_mod.ACTOR_CATALOG if c['slug'] == slug)
client = ApifyClient(os.environ['APIFY_TOKEN'])
me = to_dict(client.user().get())
actor = to_dict(client.actor(f"{me['username']}/{slug}").get())
actor_id = actor['id']

run = to_dict(client.actor(actor_id).call(
    run_input=cfg['example_input'],
    memory_mbytes=int(cfg.get('default_memory_mbytes', 256)),
))
items = client.dataset(run['defaultDatasetId']).list_items().items
src_key = next((k for k in ('sourceMetro', 'sourceRegistry', 'sourceFeed', 'sourcePortal', 'sourceBoard') if items and k in items[0]), None)
breakdown = dict(Counter(r.get(src_key) for r in items)) if src_key else {}

print(f"Actor           : {me['username']}/{slug} ({actor_id})")
print(f"Run ID          : {run['id']} | Status: {run['status']}")
print(f"Items emitted   : {len(items)}" + (f" | {src_key}: {breakdown}" if breakdown else ""))
print(f"Charged events  : {run.get('chargedEventCounts')}")
print(f"Permissions     : {actor.get('actorPermissionLevel')} | Public: {actor.get('isPublic')}")

pricing_infos = actor.get('pricingInfos') or []
if pricing_infos:
    latest = pricing_infos[-1]
    ev_keys = list((latest.get('pricingPerEvent') or {}).get('actorChargeEvents', {}).keys())
    print(f"Pricing model   : {latest.get('pricingModel')} | Usage paid by user: {latest.get('isPPEPlatformUsagePaidByUser')} | Events: {ev_keys}")
else:
    print("Pricing model   : NONE (check KYC / run with --apply-pricing)")

print(f"PUB_URL=https://console.apify.com/actors/{actor_id}/publication")
'@ | & $PythonExe -
    if ($LASTEXITCODE -ne 0) { throw "Cloud smoke test failed for $Slug (exit code $LASTEXITCODE)" }

    $resolvedUrl = ""
    foreach ($line in $pubUrl) {
        if ($line -like "PUB_URL=*") {
            $resolvedUrl = $line.Substring(8).Trim()
        } else {
            Write-Host $line
        }
    }

    Write-Host "`n[3/3] Upload icon : $IconPath" -ForegroundColor Green
    if ($resolvedUrl) {
        Write-Host "      Publish URL : $resolvedUrl" -ForegroundColor Green
        if (-not $NoBrowser) {
            Start-Process $resolvedUrl
        }
    }
} finally {
    Remove-Item Env:\DEPLOY_SLUG -ErrorAction SilentlyContinue
    Pop-Location
}
