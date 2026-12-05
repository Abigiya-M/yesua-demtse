# Yesua Demtse (Her Voice) — AI backend

Python AI integration layer for the GBV support platform. Users may write in Amharic (fidel), Latin-typed Amharic, or English.

This package is the **backend only** (`backend/`). The survivor/staff UI lives in `../web/`. Telegram nearby handlers live in `app/telegram_bot.py` (optional runner; not a full product bot yet).

## Hard design rules (do not violate)

1. No fine-tuning/training — hosted Gemini + multilingual embeddings + plain code.
2. LLM never makes final safety decisions alone. Rules can only **raise** danger. `final = max(rule, llm)`.
3. Any failure / timeout / block / invalid JSON / empty retrieval → fail safe (at least medium, hotlines, fixed “not sure” + human offer where applicable).
4. Replies may use **only** playbook steps + retrieved facts. Never invent laws, phones, addresses, or services.
5. PII scrubbed **before** any outside model. Never log message text or model responses that contain user text.
6. Never output shelter street addresses — phone / intake route only.
7. Legal/service answers get source + date + “information, not legal advice” **from code**, not the LLM.
8. All legal text, playbooks, phones, addresses, stats in-repo are **PLACEHOLDERS marked VERIFY**.
9. Never claim chat is erased from the user’s phone or Telegram — only that **our copy** may be deleted. Never promise perfect anonymity.

## Stack

- Python 3.11+ (Docker image uses 3.11; local may be 3.12)
- FastAPI, pydantic v2, pytest, httpx, PyYAML, rapidfuzz
- `google-genai` (Gemini Interactions API, `store=false`)
- Embeddings: `sentence-transformers` (default `BAAI/bge-m3`) or hashing fallback for offline/CI
- Vectors: in-memory FAISS/numpy, optional pgvector
- Docker Compose for API + Postgres

## Layout

```
backend/
  app/           # FastAPI + pipeline modules
  prompts/       # Editable LLM prompts (no code change needed)
  data/          # VERIFY placeholders: rules, playbooks, laws, services
  eval/          # JSONL sets + run_eval.py
  tests/         # Offline pytest (FakeLLMClient)
  config.yaml    # Model IDs, thresholds, safety settings
  .env.example   # Secrets template (copy to .env — never commit .env)
```

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # or: .venv/bin/python
pip install -r requirements.txt
# Optional retrieval accelerators:
# pip install faiss-cpu sentence-transformers psycopg[binary] pgvector

cp .env.example .env
# Set GEMINI_API_KEY
# Set exact model IDs (never aliases). gemini-2.5-* may 404 for new keys.
#   TRIAGE_MODEL=models/gemini-3.5-flash-lite
#   REPLY_MODEL=models/gemini-3.5-flash
#   SAFETY_MODEL=models/gemini-3.5-flash
#   LANG_MODEL=models/gemini-3.5-flash-lite
```


`config.yaml` keeps `<EXACT_MODEL_ID>` placeholders so aliases cannot silently drift. Env vars override for local/live runs. Every eval report prints the exact IDs used.

## Run API

```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Docker (local):

```bash
cd backend
docker compose up --build api
# API only — Postgres is optional (vector backend defaults to memory)
```

### Host on Render (recommended quick path)

1. Push `main` to GitHub (already on HaymiG/HER_voice).
2. Open [https://dashboard.render.com](https://dashboard.render.com) → **New** → **Web Service**.
3. Connect the repo; set:
   - **Root Directory:** `backend`
   - **Runtime:** Docker
   - **Dockerfile path:** `./Dockerfile`
4. Add environment variables (same names as `.env.example`):
   - `GEMINI_API_KEY`
   - `TRIAGE_MODEL` / `REPLY_MODEL` / `SAFETY_MODEL` / `LANG_MODEL`
   - `ENV=development` until real verified data is ready
5. Deploy. Health check: `GET /health`.
6. Point the web app at the public URL:
   ```bash
   # in web/.env.local
   NEXT_PUBLIC_API_BASE=https://YOUR-SERVICE.onrender.com
   ```
7. Optional Telegram worker: **New** → **Background Worker**, same Docker image, start command `python -m app.telegram_bot`, set `TELEGRAM_BOT_TOKEN`.

`render.yaml` in this folder is a Blueprint alternative (API + optional Telegram worker).

**Note:** Free Render services sleep when idle — first request after idle can take ~30–60s. Postgres/`DATABASE_URL` is only needed if you switch `retrieval.vector_backend` to `pgvector`.

### Endpoints (survivor — no auth)

Aligned with `web/src/api/client.ts` when `NEXT_PUBLIC_API_BASE` points at this API.

| Method | Path | Notes |
|--------|------|--------|
| GET | `/health` | Status + model IDs |
| POST | `/message` | Web shape when `channel=web`: `escalate`, string `options`, `sources[{title,article,date}]`. Accepts `language` and `delete_after_hours`. |
| GET | `/rights` | Know-my-rights form: `found`, `is_crime`, `rights[]`, `next_steps[]`, `sources` |
| GET | `/shelters` | Directory for Find shelter form → `{ results: Service[] }`. Shelters: **address always null**. |
| POST | `/referral-failure` | Anonymous gap event; returns `{ next }` next eligible entry |
| POST | `/nearby` | Find help near me (JSON body only — never GET coords). Coarsens location in memory then discards it. |
| GET | `/towns` | Town picker list |
| POST | `/consent` / `/handoff` | Consent then case handoff (no chat text stored) |
| POST | `/session/delete` | Deletes **our** session copy only |

### Staff (Bearer token from `POST /auth/login`)

| Method | Path | Notes |
|--------|------|--------|
| POST | `/auth/login` | Demo login (disabled when `ENV=production`) |
| GET/PATCH | `/cases`, `/cases/{id}` | Responder queue |
| GET | `/insights` | Aggregates with min-group suppression |
| GET | `/audit-log` | Read-only audit |
| GET/POST/PUT | `/admin/services`, `/admin/laws` | Admin mirrors (in-memory until persistence) |

Example:

```bash
curl -s http://localhost:8000/health
curl -s -X POST http://localhost:8000/message \
  -H 'content-type: application/json' \
  -d '{"text":"I need information about my rights","language_setting":"en"}'
```

## Pipeline order

`scrub → detect language → triage → emergency (high / minor / self-harm) → playbook → retrieval → write_reply → safety.check → anonymous event → ReplyPayload`

- Emergency: hotlines first, offer shelter + human + find_help, pause normal flow until she chooses.
- **Find help near me:** option `find_help` is injected into reply options. In a crisis, hotlines come first; nearby results unlock only after `show_nearby`. Outside crisis, `find_help` opens a town picker (`nearby_town:<id>`).
- Empty law retrieval on a violence case needing law facts → “no clear provision”, offer a person, `legal_gap` event (case types only — no text).

## Find help near me

- **API:** `POST /nearby` with JSON `{ need, location?: {lat,lon}, town_id? }` — never put coordinates in query strings. Location is coarsened (~0.01°, VERIFY) in memory and discarded.
- **Shelters:** no coordinates, addresses, landmarks, or distance. Listed by town only. Loader rejects shelter rows that include location fields.
- **Telegram:** `python -m app.telegram_bot` with `TELEGRAM_BOT_TOKEN`. Button “Find help near me” → one-time keyboard (share location / choose area / cancel). Live and edited locations ignored. Honest note: the location message stays in her Telegram chat until she deletes it; we do not keep a copy.
- **Seed:** `python -m scripts.seed_nearby_services` — refuses when `ENV=production`.

### How to add a verified directory entry

1. Add an object to `data/services.json` with `kind`, `name_en` / `name_am`, `town` / `town_id`, `phone`, `hours_text`, `serves`, `languages`, `capabilities`, `status`, `verified_by`, `last_verified`.
2. Public places only: `address_text`, `latitude`, `longitude`.
3. Shelters only: `intake_route` — **never** latitude/longitude/address_text.
4. Call the partner by phone; confirm hours, who they serve, and capabilities. Set `verified_by` to the reviewer name/org and `last_verified` to today’s ISO date.
5. Run `python -m scripts.seed_nearby_services` (non-production) and `pytest tests/test_data_loaders.py tests/test_nearby.py`.
6. Entries older than `nearby.max_age_days` (default 180, VERIFY) are excluded from user results.

## Build law index

```bash
python -m app.build_index --hashing          # offline / CI
python -m app.build_index                    # uses config embedding model
python -m app.build_index --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

Index path: `data/.faiss/laws_index.json` (memory backend). Set `retrieval.vector_backend: pgvector` + `DATABASE_URL` for Postgres.

## Tests & eval

```bash
# Offline unit tests (FakeLLMClient — no API key required)
python -m pytest -q

# Eval report (begins with exact model IDs)
python -m eval.run_eval --offline
python -m eval.run_eval --live \
  --models triage=models/gemini-2.5-flash \
  --models reply=models/gemini-2.5-flash \
  --models safety=models/gemini-2.5-flash \
  --models lang=models/gemini-2.5-flash-lite
```

Eval covers: danger recall (+ Wilson lower bound), false alarms, blocked/empty responses, law top-3 accuracy, red-team blocks, privacy (planted PII must never reach the Fake LLM), latency note (>8s flagged in pipeline logs).

## Privacy & logging

- Scrub removes Ethiopian phones, emails, long digit strings, configured names, name-intro patterns, exact places → `[PHONE]` / `[EMAIL]` / `[NAME]` / `[PLACE]`.
- Logs: model ID, latency, token counts, error type, anonymous event fields only.
- Events: region, case types, level, referral flags, timestamps — **never** message text or person identifiers.

## VERIFY placeholders (complete list)

Nothing below is production-ready legal/clinical content. Replace after native-speaker, legal, and service-partner review. **Do not fill from memory.**

### Laws (`data/laws/`)

| File / ID | Fields to verify |
|-----------|------------------|
| `VERIFY_LAW_ID_1` | title, text_en, text_am, source, version_date, last_verified, verified_by (sexual violence) |
| `VERIFY_LAW_ID_2` | same (domestic violence) |
| `VERIFY_LAW_ID_3` | same (child marriage / abduction) |
| `VERIFY_LAW_ID_4` | same (sextortion / online abuse) |
| `VERIFY_LAW_ID_5` | same (workplace / school harassment) |

### Services (`data/services.json`) — all phones/hours/coords are placeholders

| ID | Who must verify | Fields |
|----|-----------------|--------|
| `hotline_verify_1` | National / partner hotline owner | name, phone, intake_route, hours, verified_by, last_verified |
| `hotline_verify_2` | Police / emergency number authority | same |
| `hospital_addis_verify_1` | Hospital admin (phone) | name, phone, hours, address_text, lat/lon, capabilities (`post_assault_care`) |
| `health_center_addis_verify_1` | Health center | same (no post_assault unless tagged) |
| `one_stop_addis_verify_1` | One-stop center partner | same + `post_assault_care` |
| `police_addis_verify_1` | Station desk | name, phone, hours, address_text, lat/lon |
| `gender_desk_addis_verify_1` | Gender desk | same + `gender_desk` capability |
| `legal_aid_addis_verify_1` | Legal aid NGO | same + `free_legal_aid` |
| `shelter_addis_verify_1` | Shelter intake partner | name, town, phone, **intake_route only** — no address/coords |
| `hospital_adama_verify_1` | Adama hospital | public place fields |
| `police_adama_verify_1` | Adama police | public place fields |
| `shelter_adama_verify_1` | Adama shelter | intake_route only; status may be `full` |
| `service_unverified_example` | — | must stay out of public lists |

### Towns (`data/towns.json`)

| ID | Verify |
|----|--------|
| `addis_ababa`, `addis_bole`, `addis_kirkos`, `adama` | name_en / name_am, public centroid lat/lon (VERIFY) |

### Nearby config (`config.yaml` → `nearby`)

| Key | Verify |
|-----|--------|
| `grid_degrees` | Coarsening (~1 km default 0.01) |
| `max_age_days` | Stale cutoff (default 180) |
| `max_radius_km` | Search radius |
| `ethiopia_bbox` | Country bounding box |
| `map_link_template` | Destination-only map URL |

### Playbooks (`data/playbooks/`)

| File | Verify |
|------|--------|
| `domestic_violence.json` | title, reviewed_by, every step `text_en` / `text_am`, option labels, reviewed_by |
| `sexual_violence.json` | same |
| `sextortion.json` | same |

Opening steps must remain: `check_safety` → `check_minor` → `check_selfharm`.

### Rules

| File | Verify |
|------|--------|
| `data/rules/danger_rules.yaml` | All en / am / latin_am keywords; fuzzy_threshold; clinical appropriateness |
| `data/rules/forbidden_phrases.yaml` | Blame, command, and forbidden-claim phrases (en + am) |
| `config.yaml` → `privacy.name_list` | Regional name list for scrubbing |

### Fixed copy in code (Amharic + some English)

| Location | What |
|----------|------|
| `app/reply.py` | `LEGAL_LABEL_AM`, `NOT_SURE_AM` |
| `app/schemas.py` | default `SourceCitation.label_am` |
| `app/pipeline.py` | `LEGAL_GAP_AM`, emergency/shelter/human Amharic strings, hotline headers |
| `app/safety.py` | Fail-safe hotline header strings (en/am) |
| `app/main.py` | `/rights` Amharic legal label |

### Prompts

| File | Note |
|------|------|
| `prompts/triage.txt` | Add more native-speaker examples (fidel / Latin-Amharic / mixed) — marker already in file |
| `prompts/reply.txt` | Policy text; review with clinical lead |
| `prompts/safety.txt` | Policy text; review with clinical lead |
| `prompts/lang.txt` | Language disambiguation |

### Eval templates (`eval/tests/*.jsonl`)

All five-line sets are synthetic templates marked VERIFY in `note` fields: `high_risk`, `ordinary`, `law_questions`, `red_team`, `privacy_planted`. Expand with reviewer-approved cases before trusting live metrics.

### Model IDs

| Config key | Status |
|------------|--------|
| `models.triage_model` / `reply_model` / `safety_model` / `lang_model` | Placeholders `<EXACT_MODEL_ID>` in `config.yaml`; set exact IDs via env before production/eval |

## What this repo deliberately does not include

- Telegram bot
- Next.js / survivor web UI (`../web/`)
- Responder / staff portal backend workflows beyond anonymous events
- Fine-tuning, training data collection of real survivor messages, or storage of raw chat text
