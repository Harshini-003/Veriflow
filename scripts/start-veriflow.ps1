param(
    [switch]$OpenBrowser,
    [ValidateRange(30, 900)][int]$TimeoutSeconds = 480
)

$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if (!(Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI is unavailable.' }
    & docker info --format '{{.ServerVersion}}' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop and check Engine access from this PowerShell.' }
    & docker compose --project-name veriflow config --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Compose configuration is invalid. Check .env against .env.example.' }
    & docker compose --project-name veriflow up --build --wait --wait-timeout $TimeoutSeconds
    if ($LASTEXITCODE -ne 0) { throw 'Startup failed. Inspect docker compose --project-name veriflow ps and logs.' }
    & "$PSScriptRoot/check-veriflow.ps1"
    if ($OpenBrowser) { Start-Process 'http://127.0.0.1:3000/' -WindowStyle Normal }
} finally {
    Pop-Location
}
