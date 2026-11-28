# GigBid — run EVERY saved automated test (pytest + full Playwright e2e)
# Usage:  cd gigbid; .\scripts\run_all_tests.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$py = Join-Path $PWD ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
  Write-Host "[all-tests] creating .venv…"
  python -m venv .venv
  $py = Join-Path $PWD ".venv\Scripts\python.exe"
  & $py -m pip install -U pip
  & $py -m pip install -e ".[dev]"
}

Write-Host "`n=== 1/3 pytest (unit + integration + contract + destructive + demo) ==="
& $py -m pytest tests -q --tb=short
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n=== 2/3 demo API walk only ==="
& $py -m pytest tests/demo -q --tb=short
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n=== 3/3 Playwright e2e (login-first + features + demo walkthrough) ==="
Push-Location (Join-Path $PWD "apps\web")
try {
  if (-not (Test-Path "node_modules")) { npm install }
  npx playwright test --reporter=list
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
