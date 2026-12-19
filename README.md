# PreKaur AI

Safety. Intelligence. Freedom.

A local MVP for exploring AI-assisted social content moderation. The Next.js interface connects to a FastAPI service and stores decisions and posts in SQLite or PostgreSQL.

## What works

- Responsive landing page, moderation lab, feed, explore, post creation and local profile.
- Hosted Groq text and image assessments. Unavailable or incomplete assessments hold content for review.
- Video frame sampling with OpenCV, OCR with Tesseract, and background processing with result polling. Audio is outside scope.
- Persistent likes, comments, reports, appeals, notifications and moderation history for a single local demo member.
- Feed filtering and a reset that clears recommendation events while preserving posts.
- OpenAPI documentation at `/docs`.

## Run locally

Requirements include Node.js 20 or newer and Python 3.11. The existing video path also uses Tesseract and OpenCV.

In one terminal, from the repository root

```powershell
python -m venv backend/.venv
./backend/.venv/Scripts/python.exe -m pip install -r backend/requirements-dev.txt
Set-Location backend
./.venv/Scripts/python.exe -m uvicorn main:app --reload --port 8000
```

In another terminal

```powershell
Set-Location frontend
npm install
npm run dev
```

Open http://localhost:3000. Configure the backend using `backend/.env.example` as the template. Hosted inference requires a Groq account and available model quota. See [hosted moderation](docs/hosted-moderation.md) for configuration and limitations.

## Configuration

Set environment variables in the process environment. `.env.example` lists the available values. Set `NEXT_PUBLIC_API_URL` in the frontend environment before building. Set `FRONTEND_ORIGIN` to the frontend origin for browser requests. Set `DATABASE_URL` to a Supabase PostgreSQL connection string to use PostgreSQL. Without it, data is stored in `backend/prekaur.sqlite3`. The schema is initialized on startup and is also provided in `database/`.

The current media store is local disk. This needs a persistent storage integration before using an ephemeral hosting environment. Hosted model IDs are configurable through the backend environment.

## Verification

```powershell
Set-Location frontend
npm run check
npm run build
Set-Location ../backend
./.venv/Scripts/python.exe -m pytest tests
```

The automated API tests use mocked inference and HTTP responses. They verify application behavior and do not establish model accuracy. From `backend`, `python smoke_models.py` makes live hosted text and image requests. The optional video smoke test also consumes hosted quota and requires Tesseract.

## Demo sequence

1. Open the landing page and explore the moderation lab.
2. Analyze a short message, then try a benign image.
3. Open the workspace and create a post. Its result determines whether it appears in the feed.
4. Open the safety dashboard and inspect stored submission decisions.
5. Confirm a feed reset and verify the post remains available.
6. Report a post and use its moderation result ID to submit an appeal.
7. Open the API documentation to inspect the request and response formats.

## Scope and limitations

This is a single-member demonstration. Authentication, moderator authorization, multi-user following, Supabase Storage, and production deployment are not implemented. The app is not ready for public use. Hosted model judgments can be wrong, and the vision model is a general-purpose model. No calibrated confidence scores are available. Review the evaluation notes before use.

## Deployment preparation

The frontend can be built on Vercel and the API can run on Render. The Render commands are in [hosted moderation](docs/hosted-moderation.md). Persistent media storage and durable background jobs remain outstanding. No cloud resources have been created.
