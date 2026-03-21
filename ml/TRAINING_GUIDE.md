# Stroke Segmentation Training Guide

## Overview

This guide explains how to train a U-Net model for **accurate stroke localization**.

**Two models work together:**
- **EfficientNet** (existing): Classifies stroke type (Normal/Ischemic/Hemorrhagic)
- **U-Net** (new): Segments exact stroke location with pixel-level accuracy

---

## Step 1: Download Datasets

### For Ischemic Stroke (with masks):

**ISLES 2022 Dataset** (Recommended - 400+ cases with masks)
1. Go to: https://www.isles-challenge.org/
2. Register and download the dataset
3. Format: NIfTI (.nii.gz) with segmentation masks

**ATLAS v2.0** (1,271 cases with masks)
1. Go to: https://fcon_1000.projects.nitrc.org/indi/retro/atlas.html
2. Request access and download
3. Format: NIfTI with manual lesion tracings

### For Hemorrhagic Stroke (with masks):

**PhysioNet ICH** (82 CT volumes with masks)
1. Go to: https://physionet.org/content/ct-ich/1.3.1/
2. Sign data use agreement
3. Download: `wget -r -N -c -np https://physionet.org/files/ct-ich/1.3.1/`

**CQ500** (491 CT scans with annotations)
1. Go to: http://headctstudy.qure.ai/dataset
2. Fill form to get download link
3. Format: DICOM with bounding boxes

---

## Step 2: Preprocess Data

Convert NIfTI/DICOM to PNG format with masks:

```bash
cd ml

# For ISLES dataset (NIfTI format)
python preprocess_data.py nifti ./ISLES_dataset ./processed_data

# For DICOM datasets
python preprocess_data.py dicom ./CQ500_dataset ./processed_data
```

This creates:
```
processed_data/
├── images/       # CT scan slices (PNG)
│   ├── case_001_slice_010.png
│   └── ...
└── masks/        # Binary stroke masks (PNG)
    ├── case_001_slice_010.png
    └── ...
```

---

## Step 3: Train U-Net

Train the segmentation model:

```bash
cd ml

# Basic training (50 epochs)
python train_unet.py --data_dir ./processed_data --output_dir ./artifacts

# Full training with custom settings
python train_unet.py \
    --data_dir ./processed_data \
    --output_dir ./artifacts \
    --epochs 100 \
    --batch_size 16 \
    --lr 0.0001
```

**Training outputs:**
- `ml/artifacts/unet_best.pt` - Best model (highest Dice score)
- `ml/artifacts/unet_final.pt` - Final model
- `ml/artifacts/training_history.json` - Loss/Dice curves

**Expected results:**
- Training time: ~2-4 hours (GPU) / ~12-24 hours (CPU)
- Target Dice score: >0.75 (good), >0.85 (excellent)

---

## Step 4: Run Inference

Once trained, the backend automatically uses U-Net:

```bash
# Start backend (from project root)
python -m uvicorn ml.server.main:app --reload --host 0.0.0.0 --port 8000
```

Check health endpoint to verify:
```bash
curl http://localhost:8000/health
```

Response should show:
```json
{
  "unet_available": true,
  "localization_method": "unet"
}
```

---

## Dataset Summary

| Dataset | Type | Cases | Format | Masks | Download |
|---------|------|-------|--------|-------|----------|
| ISLES 2022 | Ischemic | 400+ | NIfTI | ✅ Pixel-level | isles-challenge.org |
| ATLAS v2.0 | Ischemic | 1,271 | NIfTI | ✅ Pixel-level | nitrc.org |
| PhysioNet ICH | Hemorrhagic | 82 | DICOM/NIfTI | ✅ Pixel-level | physionet.org |
| CQ500 | Hemorrhagic | 491 | DICOM | ✅ Bounding boxes | qure.ai |

---

## Troubleshooting

**"No CUDA available"**
- Training will use CPU (slower but works)
- For GPU: Install PyTorch with CUDA support

**"Module not found: nibabel"**
```bash
pip install nibabel
```

**"Low Dice score (<0.5)"**
- Increase training epochs
- Check if masks are properly aligned with images
- Try data augmentation (rotation, flipping)

**"Circle still in wrong location"**
- Ensure U-Net model is loaded (check /health endpoint)
- Verify `unet_best.pt` exists in `ml/artifacts/`
- Retrain with more data if accuracy is low
