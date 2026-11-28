# GigBid — Demo Playbook (reviewer / viva)

Use this when showing the product live. Every step maps to a **saved test** you can re-run offline.

## 0) Start the app

```powershell
cd gigbid
.\start.bat
# or: .\.venv\Scripts\python.exe run.py
```

Browser opens **login first** (never marketplace).

| Account | Email | Password |
|---------|-------|----------|
| Student demo | `i222327@nu.edu.pk` | (GCR private comment / local `.env`) |
| Reviewer | `reviewer@gigbid.local` | (GCR private comment / local `.env`) |

---

## 1) Login-first (must show)

**Say:** “Fresh start always lands on login — no saved session opens the marketplace.”

1. Open app → login form visible.
2. Optionally open `http://127.0.0.1:5173/inbox` while logged out → redirected to login.
3. Sign in with student account → **Inbox / marketplace**.

**Saved tests:** `apps/web/tests/e2e/login-first.spec.ts`, `tests/unit/test_auth_db.py`

---

## 2) Register + duplicate guard

**Say:** “Accounts persist in SQLite `data/gigbid.db`; duplicate email returns 409.”

1. Register a new email → success → inbox.
2. Log out → Register **same** email → error *Account already exists*.
3. Optional: open `data/gigbid.db` (DB Browser) → `users` table.

**Saved tests:** `tests/integration/test_api_auth.py`, `tests/unit/test_auth_destructive.py`

---

## 3) Marketplace inbox (GigSim)

**Say:** “Jobs come from GigSim (mock Upwork) with fit + risk scoring.”

1. Inbox list → scroll jobs.
2. Point at **risk badge** / recommended action (bid vs skip).
3. Open a normal-looking job → job detail + bid reasoning.

**Saved tests:** `tests/integration/test_api_auth.py::test_jobs_list_authenticated`, `tests/unit/test_gigsim_fallback.py`

---

## 4) Risk / scam / injection (safety)

**Say:** “Risk assessor blocks scam and prompt-injection style jobs.”

1. Find a job flagged scam / high risk (or show unit test output).
2. Explain flags: off-platform, crypto deposit, “ignore previous instructions”.

**Demo offline (no UI needed):**

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_risk.py tests/unit/test_risk_destructive.py -q
```

---

## 5) Proposal studio + evidence claims

**Say:** “Draft is grounded; claims link to portfolio evidence.”

1. From a job → open **Studio**.
2. Show cover letter + claim list / evidence hover.
3. Edit letter → Save/Edit → Approve (or Reject with reason).

**Saved tests:**  
`apps/web/tests/e2e/approve-proposal.spec.ts`  
`apps/web/tests/e2e/edit-draft.spec.ts`  
`apps/web/tests/e2e/reject-with-reason.spec.ts`  
`tests/unit/test_claim_verify.py`

---

## 6) Human approval gate

**Say:** “Nothing sends without human approve — dry-run first.”

1. Dry-run proposal (if button visible).
2. Approve → status updates (accepted / resumed).
3. Reject path requires a reason.

**Saved tests:** e2e approve + reject specs above.

---

## 7) Pipeline / messages / analytics / settings

Walk the nav (after login):

| Screen | What to say |
|--------|-------------|
| Pipeline | Bid graph run status / stages |
| Messages | Thread + approve reply |
| Analytics | Volume / outcomes snapshot |
| Settings | Model dropdown, rates, theme, persona |
| Theme toggle | Light/dark on login + app |

**Saved tests:** API settings in `test_api_destructive.py`; e2e onboarding + degraded banner.

---

## 8) Degraded marketplace banner

**Say:** “If GigSim is down, UI shows unavailable — adapter can fall back locally.”

**Saved test:** `apps/web/tests/e2e/degraded-banner.spec.ts`

---

## 9) Run ALL automated tests (before demo)

```powershell
cd gigbid
.\scripts\run_all_tests.ps1
```

Expected: pytest green + Playwright e2e green.

---

## 10) One-command feature demo smoke (API)

```powershell
.\.venv\Scripts\python.exe -m pytest tests/demo -q --tb=short
```

This walks login → jobs → settings without the browser (fast sanity before viva).

---

## Timing guide (~8–10 min)

1. Login-first + login (1 min)  
2. Duplicate register (1 min)  
3. Inbox + risk (2 min)  
4. Studio edit → approve (3 min)  
5. Settings / theme / analytics (1 min)  
6. Show test command green (1 min)  
