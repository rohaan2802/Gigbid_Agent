# GigBid test suite (saved)

Full catalog: **`docs/TEST_CATALOG.md`**  
Live demo steps: **`docs/DEMO_PLAYBOOK.md`**

## Run

```powershell
cd gigbid
.\scripts\run_all_tests.ps1      # everything
.\scripts\run_demo_tests.ps1     # demo/viva fast check
.\scripts\run_tests.ps1          # pytest + login-first e2e
```

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests/demo -q
cd apps\web; npx playwright test
```

## Folders

| Path | Contents |
|------|----------|
| `tests/unit/` | Auth, DB, risk, claims, handoffs, GigSim fallback |
| `tests/integration/` | HTTP API + smoke bid graph |
| `tests/contract/` | Schema snapshot |
| `tests/demo/` | Feature walk for demo/viva |
| `apps/web/tests/e2e/` | Browser: login-first, studio, approve/edit/reject, demo walkthrough |
