# GigBid — re-runnable harsh test suite
# Usage (from gigbid/):  .\scripts\run_tests.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$py = Join-Path $PWD ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
  Write-Host "[tests] creating .venv…"
  python -m venv .venv
  $py = Join-Path $PWD ".venv\Scripts\python.exe"
  & $py -m pip install -U pip
  & $py -m pip install -e ".[dev]"
}

Write-Host "[tests] interpreter: $py"
& $py -c "import uvicorn, gigsim; print('deps-ok')"
if ($LASTEXITCODE -ne 0) {
  & $py -m pip install -e ".[dev]"
}

Write-Host "[tests] running pytest (unit + integration + contract + destructive)…"
& $py -m pytest tests -q --tb=short
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[tests] running Playwright login-first e2e…"
Push-Location (Join-Path $PWD "apps\web")
try {
  npx playwright test tests/e2e/login-first.spec.ts --reporter=list
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
