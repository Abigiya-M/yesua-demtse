# Yesua Demtse (Her Voice) — AI backend

Python AI integration layer for the GBV support platform. Users may write in Amharic (fidel), Latin-typed Amharic, or English.

This package is the **backend only** (`backend/`). The survivor/staff UI lives in `../web/`. This module does **not** include the Telegram bot, web UI, or responder portal.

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

Docker:

```bash
cd backend
docker compose up --build
```

### Endpoints (survivor — no auth)

| Method | Path | Notes |
|--------|------|--------|
| GET | `/health` | Status + model IDs |
| POST | `/message` | Body: `text`, optional `session_id`, `language_setting` (`am`\|`en`), `option`, `region`, `channel` |
| GET | `/rights` | Verified law facts + legal-info label |
| GET | `/shelters` | Verified shelters only; **no street addresses** |

Example:

```bash
curl -s http://localhost:8000/health
curl -s -X POST http://localhost:8000/message \
  -H 'content-type: application/json' \
  -d '{"text":"I need information about my rights","language_setting":"en"}'
```

## Pipeline order

`scrub → detect language → triage → emergency (high / minor / self-harm) → playbook → retrieval → write_reply → safety.check → anonymous event → ReplyPayload`

- Emergency: hotlines first, offer shelter + human, pause normal flow until she chooses.
- Empty law retrieval on a violence case needing law facts → “no clear provision”, offer a person, `legal_gap` event (case types only — no text).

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

### Services (`data/services.json`)

| ID | Fields to verify |
|----|------------------|
| `hotline_verify_1` | name, phone, intake_route, verified_by, last_verified |
| `hotline_verify_2` | name, phone, intake_route, verified_by, last_verified |
| `shelter_verify_addis_1` | name, town, phone, intake_route, verified_by, last_verified; `address` is **INTERNAL ONLY** — never expose via API |
| `service_unverified_example` | intentionally unverified; must stay out of public lists |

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
