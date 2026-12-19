import json
import logging
import os
import shutil
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app import store
from app.moderation import analyze, analyze_async, analyze_video

logging.basicConfig(level=logging.INFO)
MEDIA = Path(__file__).resolve().parent / "media"
MEDIA.mkdir(exist_ok=True)
MAX_BYTES = 20 * 1024 * 1024

@asynccontextmanager
async def lifespan(app):
    store.open_pool()
    try:
        store.init()
        yield
    finally:
        store.close_pool()

app = FastAPI(title="PreKaur AI moderation", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("FRONTEND_ORIGIN","http://localhost:3000").split(","),
                   allow_methods=["GET","POST"], allow_headers=["Content-Type"])
app.mount("/media", StaticFiles(directory=MEDIA), name="media")

@app.middleware("http")
async def request_timing(request, call_next):
    import time
    started = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - started
    logging.info(
        "REQUEST TIMING %s %s %.3fs",
        request.method,
        request.url.path,
        elapsed,
    )
    return response


class TextInput(BaseModel):
    text: str = Field(min_length=1,max_length=5000)

class ActionInput(BaseModel):
    text: str = Field(default="",max_length=1000)

class AppealInput(BaseModel):
    result_id: str
    reason: str = Field(min_length=1,max_length=1000)

async def read_file(file):
    data = await file.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise HTTPException(400,"File must be between 1 byte and 20 MB.")
    return data

def image_from(data):
    import io
    try:
        image = Image.open(io.BytesIO(data))
        if image.width * image.height > 25_000_000:
            raise ValueError("Image dimensions are too large.")
        image.load()
        return image.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(400,"Choose a readable image within the size limit.") from exc

def combine(results):
    categories = {}
    for r in results:
        for c in r["categories"]:
            categories[c["name"]] = c["confidence"]
    rows = [{"name":k,"confidence":v} for k,v in categories.items()]
    failed = any(r.get("status") == "unavailable" or "could not be completed" in r["explanation"] or "A model failed" in r["explanation"] for r in results)
    decision = "review" if failed else max((r["decision"] for r in results), key={"safe":0,"review":1,"unsafe":2}.get)
    return {"decision":decision,"categories":rows,
            "explanation": "Analysis could not be completed. Content is held for review." if failed else
              {"safe":"No model category crossed the review threshold.","review":"Content requires further review.","unsafe":"Content crossed the blocking threshold."}[decision],
            "model_version":" + ".join(dict.fromkeys(r["model_version"] for r in results)),
            "processing_time_ms":sum(r["processing_time_ms"] for r in results),"status":"unavailable" if failed else "completed"}

@app.get("/api/v1/health")
def health(): return {"status":"ok"}

@app.get("/api/v1/models")
def models():
    from app.moderation import TEXT_MODEL, IMAGE_MODEL, REVIEW, BLOCK
    return {"text":{"id":TEXT_MODEL,"provider":"groq"},"image":{"id":IMAGE_MODEL,"provider":"groq"},
            "thresholds":{"review":REVIEW,"block":BLOCK}}

@app.post("/api/v1/moderate/text")
async def moderate_text(body: TextInput):
    return store.save_result(await analyze_async("text",body.text))

@app.post("/api/v1/moderate/image")
async def moderate_image(file: UploadFile = File(...)):
    image = image_from(await read_file(file))
    try:
        return store.save_result(await analyze_async("image",image))
    finally:
        image.close()

def update_result(result_id, result):
    result = {**result,"id":result_id}
    store.execute("UPDATE moderation_results SET decision=?,payload=? WHERE id=?",
                  (result["decision"],json.dumps(result),result_id))
    return result

def pending_result():
    return store.save_result({"decision":"review","categories":[],"explanation":"Video analysis is queued.",
        "model_version":"pending","processing_time_ms":0,"status":"queued"})

def video_job(path, result_id, post_id=None, caption=None):
    try:
        result = analyze_video(path)
        if caption: result = combine([result,analyze("text",caption)])
        update_result(result_id,result)
        if post_id and result["decision"] == "safe":
            destination = MEDIA / (post_id + path.suffix)
            shutil.move(str(path),str(destination))
            store.execute("UPDATE posts SET media_url=?,media_type=? WHERE id=?",
                          ("/media/"+destination.name,"video",post_id))
            store.notify("Your video post has been published.")
    except Exception as exc:
        logging.exception("Video analysis failed")
        update_result(result_id,{"decision":"review","categories":[],"explanation":str(exc) if isinstance(exc,ValueError) else "Video analysis could not be completed.",
            "model_version":"video","processing_time_ms":0,"status":"completed"})
    finally:
        path.unlink(missing_ok=True)

def temporary_video(data, file):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".mp4",".mov",".webm",".avi"):
        raise HTTPException(400,"Choose an MP4, MOV, WebM or AVI video.")
    with tempfile.NamedTemporaryFile(suffix=suffix,delete=False) as tmp:
        tmp.write(data)
        return Path(tmp.name)

@app.post("/api/v1/moderate/video")
async def moderate_video(tasks: BackgroundTasks, file: UploadFile = File(...)):
    path = temporary_video(await read_file(file),file)
    result = pending_result()
    tasks.add_task(video_job,path,result["id"])
    return result

@app.get("/api/v1/moderation/result/{result_id}")
def result_by_id(result_id: str):
    rows = store.execute("SELECT payload FROM moderation_results WHERE id=?",(result_id,),True)
    if not rows: raise HTTPException(404,"Result not found.")
    return json.loads(rows[0]["payload"])

@app.get("/api/v1/moderation/history")
def history():
    return [json.loads(r["payload"]) for r in store.execute("SELECT payload FROM moderation_results ORDER BY created_at DESC LIMIT 100",fetch=True)]

@app.post("/api/v1/posts")
async def create_post(tasks: BackgroundTasks, caption: str = Form(...), file: UploadFile | None = File(None)):
    if not caption.strip() or len(caption)>5000: raise HTTPException(400,"Caption must contain 1–5000 characters.")
    post_id = store.uid()
    media_url = media_type = None
    data = await read_file(file) if file else None
    is_video = bool(file and (file.content_type or "").startswith("video/"))
    if is_video:
        path = temporary_video(data,file)
        result = pending_result()
    else:
        results = [await analyze_async("text",caption)]
        if data is not None:
            with image_from(data) as image:
                results.append(await analyze_async("image",image))
        result = store.save_result(combine(results))
        if result["decision"] == "safe" and data is not None:
            filename = post_id + ".png"
            image_from(data).save(MEDIA / filename,format="PNG")
            media_url,media_type = "/media/"+filename,"image"
    store.execute("INSERT INTO posts(id,author_id,caption,media_url,media_type,result_id,created_at) VALUES(?,?,?,?,?,?,?)",
                  (post_id,"local",caption,media_url,media_type,result["id"],store.now()))
    if is_video: tasks.add_task(video_job,path,result["id"],post_id,caption)
    return {"result":result,"published":result["decision"]=="safe"}

@app.get("/api/v1/posts")
def posts(view: str = "feed", q: str = ""):
    rows = store.execute("""
        WITH candidates AS (
            SELECT p.*, m.payload
            FROM posts p
            JOIN moderation_results m ON p.result_id = m.id
            WHERE m.decision = 'safe'
            ORDER BY p.created_at DESC
            LIMIT 200
        )
        SELECT
            c.*,
            (SELECT COUNT(*) FROM likes l
             WHERE l.post_id = c.id) AS likes,
            CASE WHEN EXISTS (
                SELECT 1 FROM likes l
                WHERE l.post_id = c.id AND l.profile_id = ?
            ) THEN 1 ELSE 0 END AS liked,
            (SELECT COUNT(*) FROM comments cm
             WHERE cm.post_id = c.id) AS comments,
            (SELECT COUNT(*) FROM feed_events fe
             WHERE fe.post_id = c.id AND fe.kind = 'like') AS feed_weight,
            CASE WHEN EXISTS (
                SELECT 1 FROM reports r
                WHERE r.post_id = c.id
            ) THEN 1 ELSE 0 END AS hidden
        FROM candidates c
    """, ("local",), fetch=True)

    out = []

    for p in rows:
        if p["hidden"] or q.lower() not in p["caption"].lower():
            continue

        out.append({
            "id": p["id"],
            "author_id": p["author_id"],
            "caption": p["caption"],
            "media_url": p["media_url"],
            "media_type": p["media_type"],
            "result_id": p["result_id"],
            "created_at": p["created_at"],
            "result": json.loads(p["payload"]),
            "likes": p["likes"],
            "liked": bool(p["liked"]),
            "comments": p["comments"],
            "_feed_weight": p["feed_weight"],
        })

    if view == "feed":
        out.sort(
            key=lambda p: (p["_feed_weight"], p["created_at"]),
            reverse=True
        )

    for post in out:
        post.pop("_feed_weight", None)

    return out

def require_post(post_id):
    if not store.execute("SELECT id FROM posts WHERE id=?",(post_id,),True): raise HTTPException(404,"Post not found.")

@app.post("/api/v1/posts/{post_id}/like")
def like(post_id: str, body: ActionInput):
    require_post(post_id)
    if store.execute("SELECT post_id FROM likes WHERE post_id=? AND profile_id=?",(post_id,"local"),True):
        store.execute("DELETE FROM likes WHERE post_id=? AND profile_id=?",(post_id,"local"))
    else:
        store.execute("INSERT INTO likes(post_id,profile_id) VALUES(?,?)",(post_id,"local"))
        store.execute("INSERT INTO feed_events(id,post_id,kind,created_at) VALUES(?,?,?,?)",(store.uid(),post_id,"like",store.now()))
    return {"ok":True}

@app.get("/api/v1/posts/{post_id}/comments")
def comments(post_id: str):
    return store.execute("SELECT text FROM comments WHERE post_id=? ORDER BY created_at",(post_id,),True)

@app.post("/api/v1/posts/{post_id}/comment")
def comment(post_id: str, body: ActionInput):
    require_post(post_id)
    if not body.text.strip(): raise HTTPException(400,"Comment cannot be empty.")
    result = store.save_result(analyze("text",body.text))
    if result["decision"] != "safe": raise HTTPException(400,"Comment held by moderation.")
    store.execute("INSERT INTO comments(id,post_id,text,created_at) VALUES(?,?,?,?)",(store.uid(),post_id,body.text,store.now()))
    store.notify("A comment was added to your post.")
    return {"ok":True}

@app.post("/api/v1/posts/{post_id}/report")
def report(post_id: str, body: ActionInput, tasks: BackgroundTasks):
    require_post(post_id)
    report_id = store.uid()
    store.execute("INSERT INTO reports(id,post_id,reason,status,created_at) VALUES(?,?,?,?,?)",
                  (report_id,post_id,body.text or "Requested review","pending",store.now()))
    tasks.add_task(reanalyze_report,post_id,report_id)
    store.notify("Report recorded. The post is hidden from this feed.")
    return {"ok":True}

def reanalyze_report(post_id, report_id):
    try:
        rows = store.execute("SELECT caption,media_url,media_type FROM posts WHERE id=?",(post_id,),True)
        if not rows: return
        post = rows[0]
        results = [analyze("text",post["caption"])]
        if post["media_url"]:
            path = MEDIA / Path(post["media_url"]).name
            if post["media_type"] == "video": results.append(analyze_video(path))
            else: results.append(analyze("image",image_from(path.read_bytes())))
        result = store.save_result(combine(results))
        # Reports remain pending for a human decision.
        store.notify("Report analysis completed. Result ID: " + result["id"])
    except Exception:
        logging.exception("Report re-analysis failed")

@app.post("/api/v1/appeals")
def appeal(body: AppealInput):
    result_by_id(body.result_id)
    store.execute("INSERT INTO appeals(id,result_id,reason,status,created_at) VALUES(?,?,?,?,?)",
                  (store.uid(),body.result_id,body.reason,"pending",store.now()))
    store.notify("Appeal recorded for review.")
    return {"ok":True}

@app.get("/api/v1/notifications")
def notifications():
    return store.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 100",fetch=True)

@app.get("/api/v1/feed/analyzer")
def analyzer():
    from datetime import datetime, timedelta, timezone
    from app.moderation import REVIEW
    rows = store.execute("SELECT m.decision,m.payload,p.created_at FROM posts p JOIN moderation_results m ON p.result_id=m.id",fetch=True)
    counts = {k:sum(r["decision"]==k for r in rows) for k in ("safe","review","unsafe")}
    categories = {}
    weights = {"severe_toxic":1.0,"threat":1.0,"identity_hate":.9,"nsfw":.9,"toxic":.7,"insult":.6,"obscene":.5}
    risks = []
    for row in rows:
        flagged = [c for c in json.loads(row["payload"])["categories"]
                   if (c["confidence"] is None and row["decision"] != "safe") or
                      (c["confidence"] is not None and c["confidence"] >= REVIEW)]
        for c in flagged: categories[c["name"]] = categories.get(c["name"],0)+1
        risk = max((weights.get(c["name"],.75)*(c["confidence"] if c["confidence"] is not None else 1) for c in flagged),default=0)
        if row["decision"] == "review" and not flagged: risk = .5
        risks.append(risk)
    repeated = sum(n-1 for n in categories.values() if n>1)
    penalty = (sum(risks) + .1*repeated) / len(rows) if rows else 0
    score = max(0,round(100*(1-penalty))) if rows else None
    today = datetime.now(timezone.utc).date()
    trend = []
    for days in range(6,-1,-1):
        date = (today-timedelta(days=days)).isoformat()
        day_rows = [r for r in rows if r["created_at"][:10] == date]
        trend.append({"date":date,"safe":sum(r["decision"]=="safe" for r in day_rows),
                      "held":sum(r["decision"]!="safe" for r in day_rows)})
    return {"score":score,"total":len(rows),**counts,"categories":categories,"trend":trend}

@app.post("/api/v1/feed/reset")
def reset():
    store.execute("DELETE FROM feed_events")
    store.execute("INSERT INTO feed_resets(id,created_at) VALUES(?,?)",(store.uid(),store.now()))
    store.notify("Recommendations reset. Your posts were preserved.")
    return {"ok":True}
