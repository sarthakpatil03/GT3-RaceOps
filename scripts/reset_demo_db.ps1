<#
.SYNOPSIS
    Safely resets the local GT3 RaceOps SQLite demo database.

.DESCRIPTION
    Deletes backend\instance\raceops.db ONLY when manually executed by the user.
    WARNING: This permanently removes all locally recorded race sessions,
    telemetry samples, and lap summaries. Stop the Flask backend before running.

.PARAMETER Force
    Skip interactive confirmation prompt.
#>
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$DbPath = Join-Path $RepoRoot "backend\instance\raceops.db"

if (-not (Test-Path $DbPath)) {
    Write-Host "No local demo database found at $DbPath. Nothing to delete." -ForegroundColor Yellow
    exit 0
}

if (-not $Force) {
    Write-Host "WARNING: This will permanently delete all local race, telemetry, and lap history in:" -ForegroundColor Yellow
    Write-Host "  $DbPath" -ForegroundColor Cyan
    $confirm = Read-Host "Type YES to confirm reset"
    if ($confirm -ne "YES") {
        Write-Host "Database reset cancelled." -ForegroundColor Gray
        exit 0
    }
}

try {
    Remove-Item -Path $DbPath -Force
    Write-Host "Local demo database deleted: $DbPath" -ForegroundColor Green
    Write-Host "A fresh empty SQLite database will be created the next time the Flask backend starts." -ForegroundColor Gray
}
catch {
    Write-Error "Failed to remove $DbPath. Make sure the Flask backend server is stopped first. Details: $_"
    exit 1
}
