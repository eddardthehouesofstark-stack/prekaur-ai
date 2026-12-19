"""Run hosted inference on benign fixtures. This consumes provider quota."""
import json
from PIL import Image
from app.moderation import analyze

for kind, value in [("text","The library opens at nine tomorrow."),("image",Image.new("RGB",(224,224),(110,150,180)))]:
    result = analyze(kind,value)
    print(kind, json.dumps(result), flush=True)
    if result["status"] == "unavailable":
        raise SystemExit(1)
