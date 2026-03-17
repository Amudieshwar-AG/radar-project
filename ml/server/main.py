from __future__ import annotations

import io
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


import torch
# Type checking in this repo is TS-focused; Python deps are installed in a venv (see ml/README.md).
from fastapi import FastAPI, File, HTTPException, UploadFile  # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore
from PIL import Image
from torchvision import transforms


app = FastAPI(title="Stroke/ICH Inference API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


MODEL_PATH = os.getenv("MODEL_PATH", "ml/artifacts/model.torchscript.pt")
CLASSES_PATH = os.getenv("CLASSES_PATH", "ml/artifacts/classes.json")

_model: Optional[torch.jit.RecursiveScriptModule] = None
_classes: Optional[list[str]] = None

_tfms = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)


def _ct_like_gate(img_rgb: Image.Image) -> tuple[bool, str | None]:
    """Heuristic gate to reject obvious non-medical photos.

    The model is trained on brain CT slices. For out-of-domain inputs (e.g., ID cards),
    any classifier will still output a label. We block those cases early.
    """

    img = img_rgb.resize((224, 224))
    pixels = list(img.getdata())
    total = len(pixels)
    if total == 0:
        return False, "Empty image."

    gray = 0
    high_sat = 0
    total_brightness = 0.0
    mid_tone = 0
    very_dark = 0

    for r, g, b in pixels:
        brightness = (r + g + b) / 3.0
        total_brightness += brightness

        if 50 <= brightness <= 200:
            mid_tone += 1
        if brightness < 25:
            very_dark += 1

        color_diff = max(abs(r - g), abs(g - b), abs(r - b))
        if color_diff < 15:
            gray += 1
        else:
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = 0.0 if mx == 0 else (mx - mn) / mx
            if sat > 0.3:
                high_sat += 1

    gray_pct = (gray / total) * 100.0
    sat_pct = (high_sat / total) * 100.0
    avg_brightness = total_brightness / total
    mid_pct = (mid_tone / total) * 100.0
    dark_pct = (very_dark / total) * 100.0

    if gray_pct < 80:
        return False, "This appears to be a regular photo (not grayscale like a CT scan)."
    if sat_pct > 10:
        return False, "Image contains too much color; CT scans are grayscale."
    if avg_brightness > 180:
        return False, "Image is too bright to be a CT scan slice."
    if dark_pct > 90 or mid_pct < 12:
        return False, "Image does not look like a CT brain scan slice (too dark / low structure)."

    return True, None


def _load_once() -> None:
    global _model, _classes

    if _model is not None and _classes is not None:
        return

    model_path = Path(MODEL_PATH)
    if not model_path.exists():
        _model = None
        _classes = None
        return

    _model = torch.jit.load(str(model_path), map_location="cpu")
    _model.eval()

    classes_path = Path(CLASSES_PATH)
    if classes_path.exists():
        payload = json.loads(classes_path.read_text())
        _classes = payload.get("classes")


@app.get("/health")
def health() -> Dict[str, Any]:
    _load_once()
    return {
        "ok": True,
        "model_loaded": _model is not None,
        "model_path": MODEL_PATH,
    }


@app.post("/predict")
async def predict(file: UploadFile = File(...)) -> Dict[str, Any]:
    _load_once()

    if _model is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Train + export first, then set MODEL_PATH to ml/artifacts/model.torchscript.pt",
        )

    if file.content_type is None or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")

    data = await file.read()
    try:
        img = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read image.")

    ok, reason = _ct_like_gate(img)
    if not ok:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid image type. Please upload a real brain CT scan. (MRI not yet supported) "
                f"Reason: {reason}"
            ),
        )

    x = _tfms(img).unsqueeze(0)
    with torch.no_grad():
        logits = _model(x)
        probs = torch.softmax(logits, dim=1).squeeze(0)

    conf, idx = torch.max(probs, dim=0)
    idx_i = int(idx.item())
    conf_f = float(conf.item())

    label = str(idx_i)
    if _classes and 0 <= idx_i < len(_classes):
        label = _classes[idx_i]

    label_l = label.lower().strip()
    has_stroke_like = label_l not in {"no_stroke", "no-stroke", "normal", "healthy"}

    return {
        "label": label,
        "confidence": conf_f,
        "hasStroke": bool(has_stroke_like),
        "strokeType": None if not has_stroke_like else label,
    }
