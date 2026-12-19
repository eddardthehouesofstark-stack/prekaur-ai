"""Content moderation using hosted assessments."""
import os
import time
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image
from app.hosted import GroqProvider, Decision, image_bytes

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
TEXT_MODEL = os.getenv("GROQ_TEXT_MODEL", "openai/gpt-oss-safeguard-20b")
IMAGE_MODEL = os.getenv("VISION_MODEL") or os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")
REVIEW = float(os.getenv("MODERATION_REVIEW_THRESHOLD", "0.55"))
BLOCK = float(os.getenv("MODERATION_BLOCK_THRESHOLD", "0.85"))

def decide(categories):
    peak = max((c["confidence"] for c in categories), default=0)
    return "unsafe" if peak >= BLOCK else "review" if peak >= REVIEW else "safe"

async def analyze_async(kind, value):
    start = time.perf_counter()
    model = TEXT_MODEL if kind == "text" else IMAGE_MODEL
    version = "groq/" + model
    try:
        if kind not in ("text", "image"):
            raise ValueError("Unknown content type")
        if kind == "image" and os.getenv("VISION_PROVIDER", "groq") != "groq":
            raise ValueError("Unsupported vision provider")
        provider = GroqProvider()
        assessment = await provider.assess(model, image_bytes(value) if kind == "image" else value, kind == "image")
        decision = "unsafe" if assessment.decision == Decision.block else assessment.decision.value
        categories = [{"name": c.value, "confidence": None} for c in dict.fromkeys(assessment.categories)]
        explanation = assessment.explanation
        status = "completed"
        if kind == "image" and assessment.extracted_text.strip():
            text_result = await analyze_async("text", assessment.extracted_text[:5000])
            version += " + " + text_result["model_version"]
            categories = list({c["name"]: c for c in categories + text_result["categories"]}.values())
            if text_result["status"] == "unavailable":
                decision, status = "review", "unavailable"
                explanation = "Embedded text analysis was unavailable. Content is held for review."
            elif "unsafe" in (decision, text_result["decision"]):
                decision = "unsafe"
            elif "review" in (decision, text_result["decision"]):
                decision = "review"
    except Exception:
        categories, decision = [], "review"
        explanation = "Analysis could not be completed. Content is held for review."
        status = "unavailable"
    return {"decision": decision, "categories": categories, "explanation": explanation,
            "model_version": version, "processing_time_ms": round((time.perf_counter()-start)*1000),
            "status": status}

def analyze(kind, value):
    # Synchronous entry point for the existing background video and report jobs.
    return asyncio.run(analyze_async(kind, value))

def analyze_video(path):
    import cv2
    import pytesseract
    start = time.perf_counter()
    cap = cv2.VideoCapture(str(path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or fps <= 0 or count <= 0 or count / fps > 120:
            raise ValueError("Video must be readable and at most 120 seconds long.")
        duration = count / fps
        results = []
        for second in range(max(1, int(duration + .999))):
            cap.set(cv2.CAP_PROP_POS_MSEC, second * 1000)
            ok, frame = cap.read()
            if not ok:
                raise ValueError("A video frame could not be read.")
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            results.append(analyze("image", image))
            # OCR failures hold the video, since embedded text has not been assessed.
            try:
                text = pytesseract.image_to_string(image, timeout=15).strip()
            except Exception as exc:
                raise ValueError("OCR is unavailable or failed.") from exc
            if text:
                results.append(analyze("text", text[:5000]))
        merged = {}
        for r in results:
            for c in r["categories"]:
                previous = merged.get(c["name"])
                score = c["confidence"]
                merged[c["name"]] = max(previous, score) if previous is not None and score is not None else score
        categories = [{"name": k, "confidence": v} for k,v in merged.items()]
        failed = any(r.get("status") == "unavailable" for r in results)
        decision = "review" if failed else max((r["decision"] for r in results), key={"safe":0,"review":1,"unsafe":2}.get)
        return {"decision": decision, "categories": categories,
                "explanation": "Frame and OCR analysis completed. Audio is not analyzed." if not failed else "A model failed. Video is held for review.",
                "model_version": " + ".join(dict.fromkeys(r["model_version"] for r in results)),
                "processing_time_ms": round((time.perf_counter()-start)*1000), "status": "unavailable" if failed else "completed"}
    finally:
        cap.release()
