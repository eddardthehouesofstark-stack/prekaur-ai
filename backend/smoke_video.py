"""Exercise real video sampling, OCR and classifiers on a generated benign clip."""
import json
import tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from app.moderation import analyze_video

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "fixture.avi"
    writer = cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"MJPG"),1,(480,240))
    if not writer.isOpened(): raise RuntimeError("MJPG encoder unavailable")
    image = Image.new("RGB",(480,240),"white")
    ImageDraw.Draw(image).text((35,90),"Library opens at nine",font=ImageFont.load_default(size=32),fill="black")
    frame = cv2.cvtColor(np.asarray(image),cv2.COLOR_RGB2BGR)
    for _ in range(2): writer.write(frame)
    writer.release()
    result = analyze_video(path)
    print(json.dumps(result,indent=2))
    if result["decision"] != "safe": raise SystemExit(1)
