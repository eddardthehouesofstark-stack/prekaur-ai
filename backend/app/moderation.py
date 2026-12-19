"""Local, lazy-loaded content classifiers. Scores are model outputs, not calibrated probabilities."""
import os
import threading
import time
import logging
from functools import lru_cache
from PIL import Image

log = logging.getLogger(__name__)
TEXT_MODEL = "unitary/toxic-bert"
IMAGE_MODEL = "Falconsai/nsfw_image_detection"
# Revisions are pinned for reproducible inference and can be overridden.
TEXT_REVISION = os.getenv("TEXT_MODEL_REVISION", "4d6c22e74ba2fdd26bc4f7238f50766b045a0d94")
IMAGE_REVISION = os.getenv("IMAGE_MODEL_REVISION", "96cb0d0342c7afb80cab76ecc58b265fa44da256")
REVIEW = float(os.getenv("MODERATION_REVIEW_THRESHOLD", "0.55"))
BLOCK = float(os.getenv("MODERATION_BLOCK_THRESHOLD", "0.85"))
_lock = threading.Lock()

@lru_cache(maxsize=2)
def classifier(kind):
    from transformers import pipeline
    if kind == "text":
        return pipeline("text-classification", model=TEXT_MODEL, revision=TEXT_REVISION, top_k=None, device=-1)
    return pipeline("image-classification", model=IMAGE_MODEL, revision=IMAGE_REVISION, device=-1)

def decide(categories):
    peak = max((c["confidence"] for c in categories), default=0)
    return "unsafe" if peak >= BLOCK else "review" if peak >= REVIEW else "safe"

def analyze(kind, value):
    start = time.perf_counter()
    version = f"{TEXT_MODEL}@{TEXT_REVISION}" if kind == "text" else f"{IMAGE_MODEL}@{IMAGE_REVISION}"
    try:
        with _lock:
            output = classifier(kind)(value, **({"truncation": True, "max_length": 512} if kind == "text" else {}))
        if output and isinstance(output[0], list):
            output = output[0]
        categories = [{"name": row["label"].lower(), "confidence": round(float(row["score"]), 5)}
                      for row in output if row["label"].lower() not in ("normal", "safe")]
        decision = decide(categories)
        explanation = {"safe": "No model category crossed the review threshold.",
                       "review": "The model flagged content for further review.",
                       "unsafe": "The model flagged content above the blocking threshold."}[decision]
    except Exception:
        log.exception("Classifier unavailable")
        categories, decision = [], "review"
        explanation = "Analysis could not be completed. Content is held for review."
    return {"decision": decision, "categories": categories, "explanation": explanation,
            "model_version": version, "processing_time_ms": round((time.perf_counter()-start)*1000),
            "status": "completed"}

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
                merged[c["name"]] = max(merged.get(c["name"], 0), c["confidence"])
        categories = [{"name": k, "confidence": v} for k,v in merged.items()]
        failed = any("could not be completed" in r["explanation"] for r in results)
        decision = "review" if failed else decide(categories)
        return {"decision": decision, "categories": categories,
                "explanation": "Frame and OCR analysis completed. Audio is not analyzed." if not failed else "A model failed. Video is held for review.",
                "model_version": f"{IMAGE_MODEL}@{IMAGE_REVISION} + {TEXT_MODEL}@{TEXT_REVISION}",
                "processing_time_ms": round((time.perf_counter()-start)*1000), "status": "completed"}
    finally:
        cap.release()
