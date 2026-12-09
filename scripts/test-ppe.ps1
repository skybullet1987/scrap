param(
    [string]$ActorDir = "templates/python-ppe-master"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$TargetPath = Join-Path $RepoRoot $ActorDir

if (-not (Test-Path $PythonExe)) {
    throw "Virtual environment not found at $PythonExe. Create .venv first."
}
if (-not (Test-Path $TargetPath)) {
    throw "Actor directory not found: $TargetPath"
}

function Invoke-LocalPpeCase {
    param(
        [string]$CaseName,
        [hashtable]$InputObj,
        [string]$MaxTotalChargeUsd = "",
        [bool]$PurgeStorage = $true
    )

    Write-Host "`n=== [$CaseName] ===" -ForegroundColor Cyan
    $StorageDir = Join-Path $TargetPath "storage"

    if ($PurgeStorage -and (Test-Path $StorageDir)) {
        Remove-Item $StorageDir -Recurse -Force
    } else {
        # Purge only default dataset & charging-log while keeping named delta KVS across runs
        foreach ($sub in @("datasets\default", "datasets\charging-log", "key_value_stores\default")) {
            $p = Join-Path $StorageDir $sub
            if (Test-Path $p) { Remove-Item $p -Recurse -Force }
        }
    }

    $DefaultKvsDir = Join-Path $StorageDir "key_value_stores\default"
    New-Item -ItemType Directory -Path $DefaultKvsDir -Force | Out-Null
    $InputJson = $InputObj | ConvertTo-Json -Depth 10
    $Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText((Join-Path $DefaultKvsDir "INPUT.json"), $InputJson, $Utf8NoBom)

    Push-Location $TargetPath
    try {
        $env:ACTOR_TEST_PAY_PER_EVENT = "true"
        $env:APIFY_LOCAL_STORAGE_DIR = $StorageDir
        $env:CRAWLEE_STORAGE_DIR = $StorageDir
        $env:APIFY_PURGE_ON_START = "0"
        $env:CRAWLEE_PURGE_ON_START = "0"
        $env:PPE_OFFLINE_FIXTURE = "1"
        if ($MaxTotalChargeUsd) {
            $env:ACTOR_MAX_TOTAL_CHARGE_USD = $MaxTotalChargeUsd
        } else {
            Remove-Item Env:\ACTOR_MAX_TOTAL_CHARGE_USD -ErrorAction SilentlyContinue
        }

        & $PythonExe -m src
        if ($LASTEXITCODE -ne 0) {
            throw "Actor exited with non-zero code $LASTEXITCODE during [$CaseName]"
        }
    } finally {
        Remove-Item Env:\ACTOR_TEST_PAY_PER_EVENT -ErrorAction SilentlyContinue
        Remove-Item Env:\APIFY_LOCAL_STORAGE_DIR -ErrorAction SilentlyContinue
        Remove-Item Env:\CRAWLEE_STORAGE_DIR -ErrorAction SilentlyContinue
        Remove-Item Env:\APIFY_PURGE_ON_START -ErrorAction SilentlyContinue
        Remove-Item Env:\CRAWLEE_PURGE_ON_START -ErrorAction SilentlyContinue
        Remove-Item Env:\PPE_OFFLINE_FIXTURE -ErrorAction SilentlyContinue
        Remove-Item Env:\ACTOR_MAX_TOTAL_CHARGE_USD -ErrorAction SilentlyContinue
        Pop-Location
    }

    $DefaultDatasetDir = Join-Path $StorageDir "datasets\default"
    $ChargingLogDir = Join-Path $StorageDir "datasets\charging-log"

    $Items = @()
    if (Test-Path $DefaultDatasetDir) {
        $Items = Get-ChildItem $DefaultDatasetDir -Filter "*.json" |
            Where-Object { $_.Name -ne "__metadata__.json" } |
            ForEach-Object { Get-Content $_.FullName -Raw | ConvertFrom-Json }
    }

    $Charges = @()
    if (Test-Path $ChargingLogDir) {
        $Charges = Get-ChildItem $ChargingLogDir -Filter "*.json" |
            Where-Object { $_.Name -ne "__metadata__.json" } |
            ForEach-Object { Get-Content $_.FullName -Raw | ConvertFrom-Json }
    }

    $ResultItemCharges = ($Charges | Where-Object { $_.event_name -eq "result-item" } | Measure-Object -Property charged_count -Sum).Sum
    if ($null -eq $ResultItemCharges) { $ResultItemCharges = 0 }

    Write-Host "Dataset items emitted : $($Items.Count)"
    Write-Host "'result-item' charges : $ResultItemCharges"

    return @{
        ItemsCount = $Items.Count
        ResultItemCharges = [int]$ResultItemCharges
        Items = $Items
        Charges = $Charges
    }
}

# Case 1: Default run with delta persistence enabled (5 items)
$case1 = Invoke-LocalPpeCase -CaseName "Case 1: Initial Run (5 items + Delta State Save)" -InputObj @{
    maxItems = 5
    onlyNewSinceLastRun = $true
    stateKey = "test-delta-kvs"
} -PurgeStorage $true

if ($case1.ItemsCount -ne 5 -or $case1.ResultItemCharges -ne 5) {
    throw "Case 1 FAILED: Expected 5 items and 5 result-item charges, got items=$($case1.ItemsCount), charges=$($case1.ResultItemCharges)"
}

# Verify PIPEDA consumer email scrubbing worked on even-numbered fixture items
$gmailLeaks = $case1.Items | Where-Object { $_.contactEmail -match "gmail\.com" }
if ($gmailLeaks) {
    throw "Case 1 FAILED: PIPEDA scrubber leaked personal gmail.com address!"
}

# Case 2: Second scheduled delta run on same stateKey -> 0 new items, 0 result-item charges
$case2 = Invoke-LocalPpeCase -CaseName "Case 2: Repeat Delta Run (Expect 0 items & 0 duplicate charges)" -InputObj @{
    maxItems = 5
    onlyNewSinceLastRun = $true
    stateKey = "test-delta-kvs"
} -PurgeStorage $false

if ($case2.ItemsCount -ne 0 -or $case2.ResultItemCharges -ne 0) {
    throw "Case 2 FAILED: Expected 0 items and 0 result-item charges on repeat delta run, got items=$($case2.ItemsCount), charges=$($case2.ResultItemCharges)"
}

# Case 3: Unbilled selfCheck run -> 0 items, 0 result-item charges
$case3 = Invoke-LocalPpeCase -CaseName "Case 3: Self-Check Mode (Expect 0 billable charges)" -InputObj @{
    selfCheck = $true
} -PurgeStorage $true

if ($case3.ItemsCount -ne 0 -or $case3.ResultItemCharges -ne 0) {
    throw "Case 3 FAILED: Expected 0 items and 0 charges in selfCheck mode, got items=$($case3.ItemsCount), charges=$($case3.ResultItemCharges)"
}

# Case 4: Budget-cap graceful shutdown (maxItems=20 with $4 mock budget -> stops early at <=3 items)
$case4 = Invoke-LocalPpeCase -CaseName "Case 4: Budget-Cap Shutdown (maxItems=20, maxTotalChargeUsd=4.00)" -InputObj @{
    maxItems = 20
    onlyNewSinceLastRun = $false
} -MaxTotalChargeUsd "4.00" -PurgeStorage $true

if ($case4.ItemsCount -lt 1 -or $case4.ItemsCount -ge 10 -or $case4.ItemsCount -ne $case4.ResultItemCharges) {
    throw "Case 4 FAILED: Expected early budget-cap stop with 1:1 item/charge parity, got items=$($case4.ItemsCount), charges=$($case4.ResultItemCharges)"
}

# Clean up temporary storage directory after test suite passes
$CleanupStorage = Join-Path $TargetPath "storage"
if (Test-Path $CleanupStorage) {
    Remove-Item $CleanupStorage -Recurse -Force
}

Write-Host "`nALL PPE BILLING, DELTA DEDUPE, PIPEDA & SELF-CHECK GATES PASSED!" -ForegroundColor Green
