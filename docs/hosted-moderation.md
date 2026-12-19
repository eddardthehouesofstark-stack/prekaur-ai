# Hosted moderation

The backend now sends text and image content to Groq for assessment. No model
weights are loaded by the API process. The default text model is
`openai/gpt-oss-safeguard-20b`, a policy-following safety model. The default
vision model is `qwen/qwen3.8-27b`. It is a general-purpose vision model,
not a dedicated safety classifier. Groq lists it as a preview model.

Groq documents [content moderation](https://console.groq.com/docs/content-moderation),
[image inputs](https://console.groq.com/docs/vision), and
[structured outputs](https://console.groq.com/docs/structured-outputs).
The text model uses best-effort schema output and the vision model requests
strict schema output. The application validates both responses. Model availability
and account access can change.

## Decisions and history

The API keeps the existing `safe`, `review`, and `unsafe` response values.
The provider's `block` maps to `unsafe` for frontend compatibility. An unavailable,
incomplete, or invalid response becomes `review` with status `unavailable`.
The result is stored in the existing moderation history. No database schema
changes were made.

The vision model transcribes visible text, which is then assessed by the text
model. This is model-generated transcription and can miss text or visual details.
The provider does not return calibrated category scores here, so confidence
is null. Existing historical numeric scores remain readable. The legacy
threshold settings apply to historical numeric scores and the legacy decision
helper. New decisions use the provider's categorical assessment.

The dashboard score is a heuristic over submissions. Unscored flagged
categories use their severity weight as a penalty. This score has not been
validated as a measure of actual exposure or accuracy.

## Local configuration

Use `backend/.env.example` as the backend configuration template. The backend
loads `backend/.env` for local development. Existing process environment
variables take precedence.

- `DATABASE_URL` selects PostgreSQL when configured. The existing store also
  supports SQLite for local development.
- `FRONTEND_ORIGIN` is the existing frontend origin setting.
- `GROQ_API_KEY` is required for hosted requests.
- `GROQ_TEXT_MODEL` selects the text model.
- `GROQ_VISION_MODEL` selects the Groq vision model. `VISION_MODEL` can
  override it.
- `VISION_PROVIDER` currently accepts `groq`. `VISION_API_KEY` optionally
  selects a separate Groq key for vision requests.
- `MODERATION_REVIEW_THRESHOLD` and `MODERATION_BLOCK_THRESHOLD` remain
  available for legacy numeric scores.

## Local checks

From the repository root in PowerShell

```powershell
Set-Location backend
if (!(Test-Path .venv)) { python -m venv .venv }
./.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
./.venv/Scripts/python.exe -m pytest tests -q
./.venv/Scripts/python.exe -m uvicorn main:app --reload --port 8000
```

In another terminal

```powershell
Set-Location frontend
npm run check
npm run build
npm run dev
```

The automated tests use mocked provider responses. To make an optional live
text and image request after configuring the provider

```powershell
Set-Location backend
./.venv/Scripts/python.exe smoke_models.py
```

## Render

Root directory `backend`

Build command `pip install -r requirements.txt`

Start command `uvicorn main:app --host 0.0.0.0 --port $PORT`

Health path `/api/v1/health` does not call the model provider.

The existing video path remains available in code and can make many hosted
requests per clip. Video is outside this refactor's scope and has not been
verified against the hosted provider. Its OCR still requires Tesseract.
The application still uses local disk for published media and in-process
background jobs. Those are limitations on ephemeral hosting.

Free hosting capacity and provider quotas vary. Groq lists model pricing and
limits by plan. No free or paid entitlement is assumed, and no live quota was
used for the automated tests. Actual memory usage on Render and live model
quality have not been measured.
