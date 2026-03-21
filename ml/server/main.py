from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

import torch
import torch.nn as nn
# Type checking in this repo is TS-focused; Python deps are installed in a venv (see ml/README.md).
from fastapi import FastAPI, File, HTTPException, UploadFile  # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore
from fastapi.responses import JSONResponse  # type: ignore
from PIL import Image
from torchvision import models, transforms

from gradcam import (
    GradCAM,
    annotate_stroke_region,
    create_comparison_image,
    get_efficientnet_target_layer,
)

# Import U-Net for segmentation (optional - uses Grad-CAM fallback if not available)
try:
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from models.unet import UNet
    UNET_AVAILABLE = True
except ImportError:
    UNET_AVAILABLE = False
    UNet = None


app = FastAPI(title="Stroke/ICH Inference API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


MODEL_PATH = os.getenv("MODEL_PATH", "ml/artifacts/model.torchscript.pt")
PYTORCH_MODEL_PATH = os.getenv("PYTORCH_MODEL_PATH", "ml/artifacts/best.pt")
UNET_MODEL_PATH = os.getenv("UNET_MODEL_PATH", "ml/artifacts/unet_best.pt")
CLASSES_PATH = os.getenv("CLASSES_PATH", "ml/artifacts/classes.json")

_model: Optional[torch.jit.RecursiveScriptModule] = None
_pytorch_model: Optional[nn.Module] = None
_unet_model: Optional[nn.Module] = None
_gradcam: Optional[GradCAM] = None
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
    global _model, _pytorch_model, _unet_model, _gradcam, _classes

    if _model is not None and _classes is not None:
        return

    # Load TorchScript model for fast inference
    model_path = Path(MODEL_PATH)
    if not model_path.exists():
        _model = None
        _classes = None
        return

    _model = torch.jit.load(str(model_path), map_location="cpu")
    _model.eval()

    # Load PyTorch model for Grad-CAM visualization
    pytorch_path = Path(PYTORCH_MODEL_PATH)
    if pytorch_path.exists():
        try:
            ckpt = torch.load(str(pytorch_path), map_location="cpu")
            num_classes = len(ckpt.get("classes", ["unknown"]))

            # Rebuild EfficientNet-B0 architecture
            _pytorch_model = models.efficientnet_b0(weights=None)
            in_features = _pytorch_model.classifier[1].in_features
            _pytorch_model.classifier[1] = nn.Linear(in_features, num_classes)
            _pytorch_model.load_state_dict(ckpt["model_state"])
            _pytorch_model.eval()

            # Initialize Grad-CAM
            target_layer = get_efficientnet_target_layer(_pytorch_model)
            _gradcam = GradCAM(_pytorch_model, target_layer)
        except Exception as e:
            print(f"Warning: Could not load PyTorch model for Grad-CAM: {e}")
            _pytorch_model = None
            _gradcam = None

    # Load U-Net model for segmentation (if available)
    unet_path = Path(UNET_MODEL_PATH)
    if UNET_AVAILABLE and unet_path.exists():
        try:
            ckpt = torch.load(str(unet_path), map_location="cpu")
            _unet_model = UNet(in_channels=3, out_channels=1)
            _unet_model.load_state_dict(ckpt["model_state"])
            _unet_model.eval()
            print(f"✓ U-Net segmentation model loaded (Dice: {ckpt.get('best_dice', 'N/A')})")
        except Exception as e:
            print(f"Warning: Could not load U-Net model: {e}")
            _unet_model = None
    else:
        _unet_model = None
        if not UNET_AVAILABLE:
            print("U-Net module not available, using Grad-CAM for localization")
        elif not unet_path.exists():
            print(f"U-Net model not found at {unet_path}, using Grad-CAM for localization")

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
        "gradcam_available": _gradcam is not None,
        "unet_available": _unet_model is not None,
        "model_path": MODEL_PATH,
        "localization_method": "unet" if _unet_model is not None else "gradcam",
    }


@app.post("/predict")
async def predict(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Standard prediction endpoint - returns JSON with classification results."""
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


@app.post("/predict-visualized")
async def predict_visualized(file: UploadFile = File(...)) -> JSONResponse:
    """
    Prediction endpoint with Grad-CAM visualization.
    Returns JSON with:
    - Classification results
    - Base64-encoded comparison image (original vs annotated)
    - Base64-encoded heatmap overlay
    """
    _load_once()

    if _model is None or _pytorch_model is None or _gradcam is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded or Grad-CAM not available. Ensure best.pt exists.",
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

    # Prepare input tensor
    x = _tfms(img).unsqueeze(0)

    # Get prediction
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

    # Generate localization (U-Net if available, otherwise Grad-CAM)
    if _unet_model is not None and has_stroke_like:
        # Use U-Net segmentation for accurate stroke location
        with torch.no_grad():
            x_unet = _tfms(img).unsqueeze(0)
            mask_logits = _unet_model(x_unet)
            mask = torch.sigmoid(mask_logits).squeeze().cpu().numpy()

        # Use mask as heatmap for annotation
        heatmap = mask
        localization_method = "unet"
    elif _gradcam is not None:
        # Fallback to Grad-CAM
        x_grad = _tfms(img).unsqueeze(0)
        x_grad.requires_grad = True
        heatmap = _gradcam.generate_heatmap(x_grad, idx_i)
        localization_method = "gradcam"
    else:
        # No localization available
        heatmap = None
        localization_method = "none"

    # Create annotated image with circle around stroke region
    if heatmap is not None:
        annotated_img = annotate_stroke_region(img, heatmap, label, conf_f)
    else:
        annotated_img = img

    # Create comparison image (side-by-side)
    comparison_img = create_comparison_image(img, annotated_img, label, conf_f)

    # Convert images to base64
    def img_to_base64(image: Image.Image) -> str:
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode()

    comparison_b64 = img_to_base64(comparison_img)
    annotated_b64 = img_to_base64(annotated_img)

    return JSONResponse({
        "label": label,
        "confidence": conf_f,
        "hasStroke": bool(has_stroke_like),
        "strokeType": None if not has_stroke_like else label,
        "comparisonImage": f"data:image/png;base64,{comparison_b64}",
        "annotatedImage": f"data:image/png;base64,{annotated_b64}",
        "localizationMethod": localization_method,
    })

