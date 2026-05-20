#!/usr/bin/env pwsh
<#
.SYNOPSIS
  Convenience runner. Usage: ./scripts/run.ps1 <app>
.EXAMPLE
  ./scripts/run.ps1 dash
#>
param(
  [Parameter(Mandatory=$true, Position=0)]
  [ValidateSet("django","flask","fastapi","nicegui","reflex","dash","panel","flet","all")]
  [string]$App
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$appDir = Join-Path $repoRoot "apps/${App}_app"

if (-not (Test-Path $appDir)) {
  Write-Error "App directory not found: $appDir"
  exit 1
}

Push-Location $appDir
try {
  python -m uv sync
  if ($App -eq "django") {
    python -m uv run python manage.py runserver 8001
  } else {
    python -m uv run python app.py
  }
} finally {
  Pop-Location
}
