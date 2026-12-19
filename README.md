# PreKaur AI

Safety. Intelligence. Freedom.

A local MVP for exploring AI-assisted social content moderation. The Next.js interface connects to a FastAPI service and stores decisions and posts in SQLite or PostgreSQL.

## What works

- Responsive landing page, moderation lab, feed, explore, post creation and local profile.
- Real lazy-loaded Hugging Face text and image classifiers. Model failures hold content for review.
- Video frame sampling with OpenCV, OCR with Tesseract, and background processing with result polling. Audio is outside scope.
- Persistent likes, comments, reports, appeals, notifications and moderation history for a single local demo member.
- Feed filtering and a reset that clears recommendation events while preserving posts.
- OpenAPI documentation at `/docs`.

## Run locally

Requirements include Node.js 20 or newer, Python 3.11, and the Tesseract executable for video OCR. OpenCV wheels include video decoding support on common platforms. Install FFmpeg if your environment needs additional codecs.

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

Open http://localhost:3000. The first analysis downloads model weights and may take several minutes. Model inference runs on CPU and requires substantial memory. If Tesseract is not on PATH, add its installation directory to the process PATH before running video analysis. For this workspace, the local installation is in `.runtime/tesseract-local`.

## Configuration

Set environment variables in the process environment. `.env.example` lists the available values. Set `NEXT_PUBLIC_API_URL` in the frontend environment before building. Set `FRONTEND_ORIGIN` to the frontend origin for browser requests. Set `DATABASE_URL` to a Supabase PostgreSQL connection string to use PostgreSQL. Without it, data is stored in `backend/prekaur.sqlite3`. The schema is initialized on startup and is also provided in `database/`.

The current media store is local disk. This needs a persistent storage integration before using an ephemeral hosting environment. Model revisions can be pinned with `TEXT_MODEL_REVISION` and `IMAGE_MODEL_REVISION`. Thresholds are configurable with `MODERATION_REVIEW_THRESHOLD` and `MODERATION_BLOCK_THRESHOLD`.

## Verification

```powershell
Set-Location frontend
npm run check
npm run build
Set-Location ../backend
./.venv/Scripts/python.exe -m pytest tests
```

The automated API tests use explicit test doubles for inference. They verify application behavior and do not establish model accuracy. Run the live moderation lab to verify inference on your machine. From `backend`, `python smoke_models.py` exercises real text and image inference, and `python smoke_video.py` exercises video sampling and OCR. The smoke tests require model downloads on first use and Tesseract for video.

## Demo sequence

1. Open the landing page and explore the moderation lab.
2. Analyze a short message, then try a benign image.
3. Open the workspace and create a post. Its result determines whether it appears in the feed.
4. Open the safety dashboard and inspect stored submission decisions.
5. Confirm a feed reset and verify the post remains available.
6. Report a post and use its moderation result ID to submit an appeal.
7. Open the API documentation to inspect the request and response formats.

## Scope and limitations

This is a single-member local demonstration. Authentication, moderator authorization, multi-user following, Supabase Storage, and production deployment are not implemented. The app is not ready for public use. The current models cover toxicity and visual NSFW classification. They do not reliably cover violence, self-harm, drugs, scams, or all forms of harassment. Scores are uncalibrated model outputs. Review the model cards and the evaluation notes before use.

## Deployment preparation

The frontend can be built on Vercel and the API can run on Render. A production deployment requires a reviewed access model, persistent media storage, an appropriate model-serving machine, and a durable job queue. The in-process video tasks here do not survive a restart. No cloud resources have been created.
