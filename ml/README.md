# ML (Professional Training + Inference)

This folder contains a **professional** baseline pipeline:
- Train a CT **hemorrhage vs no-hemorrhage** classifier (best MVP starting point)
- Export a TorchScript model
- Run a FastAPI inference server your React app can call

## Why start with hemorrhage?
- Public datasets exist (RSNA ICH)
- CT hemorrhage has strong visual signal
- Fast to reach real-world useful performance

Ischemic stroke detection is possible, but usually needs **series context**, follow-up labels, CTA/CTP, or segmentation.

## 1) Create Python env

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r ml\requirements.txt
```

## 2) Dataset structure (PNG/JPG slices from Kaggle)

Put your images in a simple folder structure. For your goal (hemorrhage + ischemic), use **3 classes**:

```
<DATA_DIR>/
  no_stroke/
    img1.png
    img2.png
  hemorrhage/
    img3.png
    img4.png
  ischemic/
    img5.png
    img6.png
```

Example:
- `D:\Projects\AI Stroke detection\datasets\brain_ct\`

Notes:
- Folder names become class labels.
- Keep them consistent (exact spelling).

## 3) Train

```powershell
python ml\train_ct_classifier.py --data-dir "D:\Projects\AI Stroke detection\datasets\brain_ct" --epochs 20
```

Outputs:
- `ml/artifacts/best.pt`
- `ml/artifacts/classes.json`

## 4) Evaluate

```powershell
python ml\evaluate.py --data-dir "D:\Projects\AI Stroke detection\datasets\brain_ct"
```

## 5) Export TorchScript

```powershell
python ml\export_torchscript.py
```

Creates:
- `ml/artifacts/model.torchscript.pt`

## 6) Run inference API

```powershell
$env:MODEL_PATH = "ml/artifacts/model.torchscript.pt"
uvicorn ml.server.main:app --host 127.0.0.1 --port 8000
```

Test quickly:
- Open http://127.0.0.1:8000/docs

## 7) Connect frontend

Add to your `.env` (Vite needs restart after edit):

```env
VITE_INFERENCE_API_URL=http://127.0.0.1:8000
```

Now the app will use the backend model when you upload a real file.

## DICOM (professional next step)

If you have DICOM series, convert slices with windowing first:

```powershell
python ml\dicom_to_png.py --dicom-dir "D:\path\to\dicom_series" --out-dir "D:\out\series_png"
```

Then train from the PNGs.
