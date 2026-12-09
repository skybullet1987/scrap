param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-z0-9]+(-[a-z0-9]+)*$')]
    [string]$Slug,

    [Parameter(Mandatory = $true)]
    [string]$Title,

    [string]$Description = "Lightweight async HTTP Apify Pay-Per-Event (PPE) Actor."
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$TemplateDir = Join-Path $RepoRoot "templates\python-ppe-master"
$TargetDir = Join-Path $RepoRoot "actors\$Slug"

if (Test-Path $TargetDir) {
    throw "Target Actor directory already exists: $TargetDir"
}

New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
Copy-Item -Path (Join-Path $TemplateDir "*") -Destination $TargetDir -Recurse -Force

# Remove any local storage/pycache copied accidentally
foreach ($junk in @("storage", "__pycache__", "src\__pycache__")) {
    $p = Join-Path $TargetDir $junk
    if (Test-Path $p) { Remove-Item $p -Recurse -Force }
}

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

# Update .actor/actor.json with Slug, Title, and Description
$ActorJsonPath = Join-Path $TargetDir ".actor\actor.json"
$ActorJson = Get-Content $ActorJsonPath -Raw | ConvertFrom-Json
$ActorJson.name = $Slug
$ActorJson.title = $Title
$ActorJson.description = $Description
[System.IO.File]::WriteAllText($ActorJsonPath, ($ActorJson | ConvertTo-Json -Depth 10), $Utf8NoBom)

# Update MCP URL placeholder in Actor README.md
$ReadmePath = Join-Path $TargetDir "README.md"
$ReadmeContent = (Get-Content $ReadmePath -Raw) -replace 'python-ppe-master', $Slug -replace '# Python Pay-Per-Event \(PPE\) Master Actor Template', "# $Title"
[System.IO.File]::WriteAllText($ReadmePath, $ReadmeContent, $Utf8NoBom)

Write-Host "Scaffolded new PPE Actor at: actors/$Slug" -ForegroundColor Green
Write-Host "Apify Console Git URL: https://github.com/skybullet1987/scrap.git#main:actors/$Slug" -ForegroundColor Cyan
Write-Host "Test locally with: .\scripts\test-ppe.ps1 -ActorDir `"actors/$Slug`"" -ForegroundColor Yellow
