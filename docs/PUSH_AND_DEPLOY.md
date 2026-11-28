# Push + Render (you do these)

**Repo name:** `Gigbid_Agent`

---

## A) GitHub (commit + push)

```powershell
cd C:\Users\CodeTech\Desktop\Agentic\gigbid
git init
git add .
git status
# confirm: NO .env, NO .venv, NO node_modules, NO data/external CSV
git commit -m "GigBid AI-4016: freelancer bidding copilot with X3 portfolio builder"
git branch -M main
git remote add origin https://github.com/<YOUR_USER>/Gigbid_Agent.git
git push -u origin main
```

---

## B) Render deploy — **manual Web Service** (Blueprint mat use karo)

### 1) New service banao
1. [https://dashboard.render.com](https://dashboard.render.com) login
2. **New +** → **Web Service** (Blueprint / YAML mat choose karo)
3. **Connect GitHub** → repo **`Gigbid_Agent`** select

### 2) Settings (form pe)
| Field | Value |
|--------|--------|
| Name | `gidbid-agent` |
| Region | any (Singapore / Oregon) |
| Branch | `main` |
| Runtime | **Docker** |
| Root Directory | *(empty / blank)* |
| Dockerfile Path | `./Dockerfile` |
| Docker Context | `.` |
| Instance type | **Free** |

Docker select karte hi Render khud `Dockerfile` build karega — Start Command blank chhor do.

### 3) Environment variables (Add Environment Variable)

Pehle ye set karo, phir Create:

| Key | Value |
|-----|--------|
| `APP_ENV` | `production` |
| `MARKETPLACE_MODE` | `gigsim` |
| `EMBEDDING_BACKEND` | `hash` |
| `RAG_VARIANT` | `v2_hybrid` |
| `MODEL_PROFILE` | `open` |
| `REVIEWER_EMAIL` | `reviewer@gigbid.local` |
| `REVIEWER_PASSWORD` | *(GCR wala password)* |
| `DEMO_EMAIL` | `i222327@nu.edu.pk` |
| `DEMO_PASSWORD` | *(GCR wala password)* |
| `GIGSIM_API_TOKEN` | `gigsim-demo-token` |
| `OPENROUTER_API_KEY` | tumhari OpenRouter key |
| `GEMINI_API_KEY` | tumhari Gemini key |
| `LLM_PRIMARY` | `openrouter` (pehle OpenRouter, fail → Gemini → offline) |

### 4) Create Web Service
**Create Web Service** dabao → pehla build 5–15 min lag sakta hai (Docker + npm).

### 5) URL milne ke baad (important)
Deploy green hone ke baad URL milegi, jaise:
`https://gidbid-agent.onrender.com`

Phir **Environment** mein add/update:
| Key | Value |
|-----|--------|
| `GIGSIM_BASE_URL` | `https://gidbid-agent.onrender.com/gigsim` |

(Apni asli service URL use karo.) → **Save** → **Manual Deploy** → **Deploy latest commit**.

### 6) Test
- Open: `https://<your-service>.onrender.com/` → **login page**
- Health: `https://<your-service>.onrender.com/health`
- Live URL GCR pe paste karo

---

## C) After live
- Free tier sleep karta hai — pehli request slow ho sakti hai; service on rakho.
- Passwords public README mein mat dalo.
