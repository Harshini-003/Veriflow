$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & docker compose --project-name veriflow stop
    if ($LASTEXITCODE -ne 0) { throw 'Veriflow could not be stopped.' }
} finally {
    Pop-Location
}
