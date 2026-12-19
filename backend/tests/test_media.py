import cv2
import numpy as np
import pytest
from PIL import Image
from app import moderation

def test_video_sampling_and_ocr(tmp_path, monkeypatch):
    path = tmp_path / "fixture.avi"
    writer = cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"MJPG"),2,(64,64))
    if not writer.isOpened(): pytest.skip("MJPG encoder unavailable")
    for _ in range(4): writer.write(np.full((64,64,3),128,dtype=np.uint8))
    writer.release()
    calls = []
    def fake(kind, value):
        calls.append(kind)
        return {"decision":"safe","categories":[],"explanation":"Fixture.","model_version":"test","processing_time_ms":1}
    monkeypatch.setattr(moderation,"analyze",fake)
    monkeypatch.setattr("pytesseract.image_to_string",lambda *a, **kw:"A sign")
    result = moderation.analyze_video(path)
    assert result["decision"] == "safe"
    assert calls.count("image") == 2
    assert calls.count("text") == 2

def test_video_ocr_failure(tmp_path, monkeypatch):
    path = tmp_path / "fixture.avi"
    writer = cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*"MJPG"),1,(64,64))
    if not writer.isOpened(): pytest.skip("MJPG encoder unavailable")
    writer.write(np.zeros((64,64,3),dtype=np.uint8))
    writer.release()
    def fail(*a, **kw): raise RuntimeError("OCR unavailable")
    monkeypatch.setattr("pytesseract.image_to_string",fail)
    monkeypatch.setattr(moderation,"analyze",lambda *a:{"decision":"safe","categories":[],"explanation":"Fixture.","model_version":"test","processing_time_ms":1})
    with pytest.raises(ValueError,match="OCR"):
        moderation.analyze_video(path)
