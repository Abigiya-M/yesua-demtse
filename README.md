# HER Voice / Yesua Demtse

Support platform for survivors of gender-based violence (GBV) in Ethiopia.

| Directory | Role |
|-----------|------|
| [`backend/`](backend/) | FastAPI AI pipeline (triage, playbooks, retrieval, safety, eval) |
| [`web/`](web/) | Next.js survivor + staff frontend |

## Quick start (AI API)

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set GEMINI_API_KEY + exact model IDs
uvicorn app.main:app --reload --port 8000
```

Full run docs, design rules, and the **VERIFY placeholder checklist**: [`backend/README.md`](backend/README.md).

## Frontend

```bash
cd web
npm install
npm run dev
```

See [`web/README.md`](web/README.md).
