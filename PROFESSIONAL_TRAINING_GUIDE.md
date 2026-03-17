# 🎯 Professional Model Training Guide

## Current Status: ✅ Image Validation Working

Your app now correctly rejects regular photos. **Next step: Train a real stroke detection model.**

---

## 🚀 Quick Start (Choose Your Path)

### **Option 1: Google Colab (Recommended - Free GPU)**
✅ No local setup needed  
✅ Free Tesla T4 GPU  
✅ Takes 30-60 minutes  

**Steps:**
1. Prepare your dataset (see below)
2. Upload to Google Drive
3. Open [ml/train_colab.ipynb](ml/train_colab.ipynb) in Colab
4. Follow the notebook (run all cells)
5. Download trained model
6. Deploy to your app

### **Option 2: Local Training (Windows)**
Requires: Python 3.8+, 16GB RAM, NVIDIA GPU (optional but faster)

**Steps:**
1. Prepare dataset
2. Install dependencies: `pip install -r ml\requirements.txt`
3. Train: `python ml\train_ct_classifier.py --data-dir "path\to\dataset" --epochs 20`
4. Export: `python ml\export_torchscript.py`
5. Deploy backend + connect frontend

### **Option 3: Hugging Face Spaces (Cloud Deploy)**
Coming soon - one-click deployment to HF Spaces

---

## 📊 Step 1: Dataset Preparation

### **Required Structure:**
```
datasets/
└── brain_ct/
    ├── no_stroke/      # Normal brain scans
    │   ├── img001.jpg
    │   ├── img002.jpg
    │   └── ...
    ├── hemorrhage/     # Hemorrhagic stroke (bleeding)
    │   ├── img001.jpg
    │   ├── img002.jpg
    │   └── ...
    └── ischemic/       # Ischemic stroke (clot)
        ├── img001.jpg
        ├── img002.jpg
        └── ...
```

### **Dataset Sources:**

#### **Option A: Kaggle (Recommended)**
1. **RSNA Intracranial Hemorrhage**: https://www.kaggle.com/c/rsna-intracranial-hemorrhage-detection
2. **Brain CT Hemorrhage**: https://www.kaggle.com/datasets/felipekitamura/head-ct-hemorrhage
3. **CQ500**: https://www.kaggle.com/datasets/trainingdatapro/computed-tomography-ct-images

**How to download:**
- Create free Kaggle account
- Join competition / download dataset
- Extract ZIP
- Organize into 3 folders

#### **Option B: Public Datasets**
- **NIH Stroke Dataset**: https://wiki.cancerimagingarchive.net/
- **TCIA Collections**: Medical imaging archives

#### **Option C: Generate Synthetic (Testing)**
For initial testing only (not production):
```python
# Coming soon - synthetic data generator
```

### **Minimum Requirements:**
- **50+ images per class** (150+ total)
- **Recommended: 200+ per class** (600+ total)
- **Professional: 1000+ per class** (3000+ total)

---

## 🔧 Step 2: Training (Detailed)

### **A. Colab Training (Easiest)**

1. **Upload dataset to Google Drive:**
   - Compress your `brain_ct` folder → `stroke_dataset.zip`
   - Upload to `My Drive/stroke_dataset.zip`

2. **Open Colab notebook:**
   - Go to: https://colab.research.google.com/
   - Upload `ml/train_colab.ipynb`
   - **IMPORTANT**: Runtime > Change runtime type > **T4 GPU**

3. **Run all cells** (⌘/Ctrl + F9)
   - Mount Drive when prompted
   - Training takes 20-40 minutes
   - Watch metrics: aim for val_f1 > 0.85

4. **Download trained files:**
   - `model.torchscript.pt`
   - `classes.json`

### **B. Local Training (Advanced)**

#### **Setup (one-time):**
```powershell
# 1. Create Python environment
python -m venv .venv

# 2. Activate
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r ml\requirements.txt
```

#### **Train:**
```powershell
# Basic (fast)
python ml\train_ct_classifier.py `
  --data-dir "D:\Projects\AI Stroke detection\datasets\brain_ct" `
  --epochs 20 `
  --batch-size 32

# Production (better accuracy)
python ml\train_ct_classifier.py `
  --data-dir "D:\Projects\AI Stroke detection\datasets\brain_ct" `
  --epochs 50 `
  --batch-size 16 `
  --lr 1e-4
```

**Expected output:**
```
epoch=1 train_loss=1.2345 val_acc=0.65 val_f1_macro=0.62
epoch=2 train_loss=0.9876 val_acc=0.72 val_f1_macro=0.70
...
epoch=20 train_loss=0.3456 val_acc=0.89 val_f1_macro=0.87

Best val macro-F1: 0.8723
```

#### **Evaluate:**
```powershell
python ml\evaluate.py --data-dir "D:\Projects\AI Stroke detection\datasets\brain_ct"
```

**Expected output:**
```
Classes: ['hemorrhage', 'ischemic', 'no_stroke']

Confusion Matrix:
 [[45  2  1]
  [ 3 42  2]
  [ 1  2 46]]

              precision    recall  f1-score   support
  hemorrhage       0.92      0.94      0.93        48
    ischemic       0.91      0.89      0.90        47
   no_stroke       0.94      0.94      0.94        49

    accuracy                           0.92       144
   macro avg       0.92      0.92      0.92       144
weighted avg       0.92      0.92      0.92       144
```

#### **Export:**
```powershell
python ml\export_torchscript.py
```

Creates:
- `ml/artifacts/model.torchscript.pt`
- `ml/artifacts/classes.json`

---

## 🌐 Step 3: Deploy to Your App

### **Start Backend API:**
```powershell
# Set model path
$env:MODEL_PATH="ml/artifacts/model.torchscript.pt"

# Start server
uvicorn ml.server.main:app --host 127.0.0.1 --port 8000
```

**Test it works:**
- Open: http://127.0.0.1:8000/docs
- Try `/health` endpoint
- Should show: `{"ok": true, "model_loaded": true}`

### **Connect Frontend:**

1. **Add to `.env`:**
```env
VITE_INFERENCE_API_URL=http://127.0.0.1:8000
```

2. **Restart frontend:**
```powershell
npm run dev
```

3. **Test:**
- Upload a brain CT scan
- Click "Analyze Scan"
- Should show real predictions (hemorrhage/ischemic/no_stroke)

---

## 📈 Step 4: Improve Performance

### **If accuracy is low (<80%):**

1. **More data**
   - Get 500+ images per class
   - Balance classes

2. **Better augmentation**
   - Add to training: brightness, contrast, zoom

3. **Longer training**
   - Increase `--epochs` to 50-100

4. **Try different model**
   - Change `build_model()` to use ResNet50 or DenseNet

### **If model overfits (train acc >> val acc):**

1. **Add regularization**
   - Dropout, weight decay

2. **More augmentation**

3. **Reduce model complexity**

### **If some classes perform poorly:**

1. **Check class balance**
   - Should have similar counts

2. **Check data quality**
   - Remove corrupted images
   - Verify labels are correct

3. **Adjust class weights**

---

## 🎯 Professional Metrics to Track

### **During Training:**
- **Macro-F1 score**: Should be > 0.85 (excellent > 0.90)
- **Val accuracy**: Should be within 5% of train accuracy
- **Loss**: Should decrease smoothly

### **Final Evaluation:**
- **Sensitivity (Recall)**: Most important for medical! Should be > 0.90 for stroke classes
- **Specificity**: Should be > 0.85
- **AUC-ROC**: Should be > 0.92

### **Red Flags:**
- ❌ Val accuracy << train accuracy → Overfitting
- ❌ One class has recall < 0.70 → Class imbalance
- ❌ Loss not decreasing → Learning rate too high/low

---

## 🏆 Success Criteria

Your model is **production-ready** when:
- ✅ Macro-F1 > 0.85 on test set
- ✅ Sensitivity > 0.90 for hemorrhage and ischemic
- ✅ Correctly rejects non-medical images
- ✅ Backend API running stable
- ✅ Frontend shows real predictions

---

## 🐛 Troubleshooting

### **"CUDA out of memory"**
- Reduce `--batch-size` to 16 or 8
- Use Colab instead

### **"Not enough images"**
- Need minimum 50 per class
- Download more from Kaggle

### **"Model not loading"**
- Check `MODEL_PATH` environment variable
- Verify files exist: `ml/artifacts/model.torchscript.pt`

### **"Backend not responding"**
- Check API is running: http://127.0.0.1:8000/docs
- Verify CORS (should allow all origins in dev)
- Check `.env` has correct URL

---

## 🚀 Next Steps After Training

1. **Deploy to cloud**
   - AWS, Azure, or Railway
   - Use Docker

2. **Add features**
   - Batch processing
   - DICOM support
   - Report generation

3. **Improve model**
   - 3D CNN for series
   - Ensemble models
   - Active learning

4. **Clinical validation**
   - Test with real radiologists
   - Collect feedback
   - Iterate

---

## 📞 Need Help?

Common issues:
- Dataset organization
- Training errors
- Deployment problems

Post in issues with:
- Error message
- Training logs
- Dataset info (# images per class)

---

**You're now ready to train a professional stroke detection model! 🎉**

**Start with Option 1 (Colab) for fastest results.**
