# GigBid — demo-focused tests only (fast pre-viva check)
# Usage:  cd gigbid; .\scripts\run_demo_tests.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$py = Join-Path $PWD ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Error "Missing .venv — run .\scripts\run_all_tests.ps1 once first." }

Write-Host "[demo] API feature walk…"
& $py -m pytest tests/demo tests/unit/test_risk.py tests/integration/test_api_auth.py -q --tb=short
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[demo] Playwright demo walkthrough + login-first…"
Push-Location (Join-Path $PWD "apps\web")
try {
  npx playwright test tests/e2e/demo-walkthrough.spec.ts tests/e2e/login-first.spec.ts --reporter=list
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
