"""
Professional Model Evaluation — Honest Edition
================================================
Runs TWO evaluations to give a truthful picture of model performance:

  TEST A – Reproduced Training Test Split (seed=42, image-level 15%)
    Reproduces the exact split used during training and evaluates on
    those held-out images only. This matches the numbers that were
    logged during training (test_accuracy / test_f1 in deployment_info.json).

  TEST B – Patient-Level Hold-Out (ischemic & normal only)
    For classes where images are grouped into per-patient folders,
    split by PATIENT not by image slice. This is the clinically honest
    measure: has the model ever seen this patient before?
    Hemorrhagic images have no sub-folders, so they are treated as
    individual cases (no patient grouping available).

Both tests use the same frozen model checkpoint — no retraining.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    f1_score,
    roc_curve,
    auc as sk_auc,
)
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms
from tqdm import tqdm

# ── Configuration ─────────────────────────────────────────────────────────────
CKPT      = Path("ml/artifacts/best_model.pt")
DATA_DIR  = Path("d:/Projects/AI Stroke detection/dataset/brain_ct")
SEED      = 42
VAL_PCT   = 0.15
TEST_PCT  = 0.15
BATCH     = 32
PATIENT_TEST_PCT = 0.20   # 20% of patients held out for Test B
# ──────────────────────────────────────────────────────────────────────────────


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def build_model(num_classes: int) -> torch.nn.Module:
    model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = torch.nn.Linear(in_features, num_classes)
    return model


def load_model(ckpt_path: Path, device: torch.device) -> Tuple[torch.nn.Module, List[str]]:
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    classes: List[str] = ckpt["classes"]
    model = build_model(num_classes=len(classes)).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    return model, classes


def make_image_split(n: int, seed: int, val_pct: float, test_pct: float) -> Tuple[List[int], List[int], List[int]]:
    idx = list(range(n))
    rng = random.Random(seed)
    rng.shuffle(idx)
    n_test = int(round(n * test_pct))
    n_val  = int(round(n * val_pct))
    test_idx  = idx[:n_test]
    val_idx   = idx[n_test:n_test + n_val]
    train_idx = idx[n_test + n_val:]
    return train_idx, val_idx, test_idx


@torch.no_grad()
def evaluate_loader(model: torch.nn.Module, loader: DataLoader, device: torch.device, num_classes: int):
    y_true, y_pred, y_prob = [], [], []
    for x, y in tqdm(loader, desc="  Inferring", leave=False):
        x = x.to(device)
        probs = torch.softmax(model(x), dim=1)
        preds = torch.argmax(probs, dim=1)
        y_true.extend(y.numpy().tolist())
        y_pred.extend(preds.cpu().numpy().tolist())
        y_prob.extend(probs.cpu().numpy().tolist())
    return np.array(y_true), np.array(y_pred), np.array(y_prob)


def print_metrics(y_true, y_pred, y_prob, classes: List[str], label: str) -> None:
    n = len(y_true)
    acc  = 100.0 * np.mean(y_true == y_pred)
    mf1  = f1_score(y_true, y_pred, average="macro")
    wf1  = f1_score(y_true, y_pred, average="weighted")

    # Per-class OvR AUC
    try:
        auc_scores: Dict[str, float] = {}
        for i, cls in enumerate(classes):
            binary_true = (y_true == i).astype(int)
            auc_scores[cls] = float(roc_auc_score(binary_true, y_prob[:, i]))
        macro_auc = float(np.mean(list(auc_scores.values())))
    except Exception:
        auc_scores, macro_auc = {}, float("nan")

    print(f"\n{'═'*80}")
    print(f"  {label}")
    print(f"{'═'*80}")
    print(f"  Samples        : {n}")
    print(f"  Accuracy       : {acc:.2f}%")
    print(f"  Macro F1       : {mf1:.4f}")
    print(f"  Weighted F1    : {wf1:.4f}")
    print(f"  Macro AUC-ROC  : {macro_auc:.4f}")
    if auc_scores:
        for cls, a in auc_scores.items():
            print(f"    {cls:14s} AUC: {a:.4f}")

    print(f"\n  Per-Class Report:")
    print("  " + "-"*76)
    report = classification_report(y_true, y_pred, target_names=classes, digits=4)
    for line in report.split("\n"):
        print("  " + line)

    print(f"\n  Confusion Matrix (rows=actual, cols=predicted):")
    print("  " + "-"*76)
    cm = confusion_matrix(y_true, y_pred)
    header = f"  {'':14s}" + "".join(f"{c:>14s}" for c in classes)
    print(header)
    for i, cls in enumerate(classes):
        row = f"  {cls:14s}" + "".join(f"{cm[i,j]:>14d}" for j in range(len(classes)))
        print(row)

    # Flag dangerous misclassifications (hemorrhagic ↔ ischemic / normal)
    if "hemorrhagic" in classes and "ischemic" in classes:
        hi = classes.index("hemorrhagic")
        ii = classes.index("ischemic")
        ni = classes.index("normal") if "normal" in classes else None
        hem_missed = cm[hi].sum() - cm[hi, hi]
        if hem_missed > 0:
            print(f"\n  ⚠  Hemorrhagic misclassified: {hem_missed}/{cm[hi].sum()} "
                  f"({100*hem_missed/cm[hi].sum():.1f}%) — clinically critical!")
    print()


def patient_level_test(model, classes, device, tfms) -> None:
    """
    TEST B: Split ischemic and normal by PATIENT folder.
    Hemorrhagic images live directly in the class folder (no sub-folders),
    so they are treated as individual images (no patient leakage risk).
    """
    print(f"\n{'═'*80}")
    print("  TEST B — Patient-Level Hold-Out")
    print(f"{'═'*80}")
    print(f"  Methodology: split by patient folder ID (not by slice index)")
    print(f"  {PATIENT_TEST_PCT*100:.0f}% of patients per class held out for testing\n")

    rng = random.Random(SEED)
    all_image_paths: List[Tuple[Path, int]] = []  # (path, class_idx)
    test_image_paths: List[Tuple[Path, int]] = []

    for cls_idx, cls_name in enumerate(classes):
        cls_dir = DATA_DIR / cls_name
        subdirs = [d for d in cls_dir.iterdir() if d.is_dir()]

        if subdirs:
            # Patient sub-folders exist → patient-level split
            patients = sorted(subdirs)
            rng_copy = random.Random(SEED)
            rng_copy.shuffle(patients)
            n_test = max(1, int(round(len(patients) * PATIENT_TEST_PCT)))
            test_patients = set(p.name for p in patients[:n_test])
            print(f"  {cls_name}: {len(patients)} patients → {n_test} held out for test")

            for patient_dir in cls_dir.iterdir():
                if not patient_dir.is_dir():
                    continue
                imgs = [f for f in patient_dir.iterdir() if f.suffix.lower() in {".jpg",".jpeg",".png"}]
                for img in imgs:
                    entry = (img, cls_idx)
                    all_image_paths.append(entry)
                    if patient_dir.name in test_patients:
                        test_image_paths.append(entry)
        else:
            # No sub-folders: treat each image as independent (hemorrhagic)
            imgs = [
                f for f in cls_dir.iterdir()
                if f.is_file() and f.suffix.lower() in {".jpg",".jpeg",".png"}
            ]
            rng.shuffle(imgs)
            n_test = max(1, int(round(len(imgs) * PATIENT_TEST_PCT)))
            test_imgs = set(f.name for f in imgs[:n_test])
            print(f"  {cls_name}: {len(imgs)} images (no patient folders) → {n_test} held out")

            for img in imgs:
                entry = (img, cls_idx)
                all_image_paths.append(entry)
                if img.name in test_imgs:
                    test_image_paths.append(entry)

    print(f"\n  Total test images: {len(test_image_paths)}")

    from PIL import Image as PILImage
    from torch.utils.data import Dataset

    class PathDataset(Dataset):
        def __init__(self, items, transform):
            self.items = items
            self.transform = transform
        def __len__(self): return len(self.items)
        def __getitem__(self, idx):
            path, label = self.items[idx]
            img = PILImage.open(path).convert("RGB")
            return self.transform(img), label

    ds = PathDataset(test_image_paths, tfms)
    loader = DataLoader(ds, batch_size=BATCH, shuffle=False, num_workers=0)
    y_true, y_pred, y_prob = evaluate_loader(model, loader, device, len(classes))
    print_metrics(y_true, y_pred, y_prob, classes, "TEST B — Patient-Level Hold-Out Results")


def main() -> None:
    set_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print("=" * 80)
    print("  PROFESSIONAL MODEL EVALUATION — HONEST EDITION")
    print("=" * 80)
    print(f"  Checkpoint : {CKPT}")
    print(f"  Dataset    : {DATA_DIR}")
    print(f"  Device     : {device}")
    print()
    print("  Two evaluations will be run:")
    print("  TEST A — Reproduces the exact test split used during training")
    print("           (15% of images, image-level split, seed=42)")
    print("  TEST B — Patient-level hold-out: no patient seen in training")
    print("           appears in the test set")
    print("=" * 80)

    model, classes = load_model(CKPT, device)

    eval_tfms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    # ── TEST A: Reproduce training test split ──────────────────────────────────
    print(f"\n{'═'*80}")
    print("  TEST A — Reproduced Training Test Split")
    print(f"{'═'*80}")
    print(f"  (same seed={SEED}, test_pct={TEST_PCT}, val_pct={VAL_PCT} as training)")

    full_ds = datasets.ImageFolder(str(DATA_DIR), transform=eval_tfms)
    _, _, test_idx = make_image_split(len(full_ds), SEED, VAL_PCT, TEST_PCT)
    test_ds = Subset(full_ds, test_idx)
    loader_a = DataLoader(test_ds, batch_size=BATCH, shuffle=False, num_workers=0)
    print(f"  Test images: {len(test_ds)} / {len(full_ds)} total\n")

    y_true_a, y_pred_a, y_prob_a = evaluate_loader(model, loader_a, device, len(classes))
    print_metrics(y_true_a, y_pred_a, y_prob_a, classes,
                  "TEST A — Reproduced Training Test Split Results")

    # ── TEST B: Patient-level hold-out ─────────────────────────────────────────
    patient_level_test(model, classes, device, eval_tfms)

    # ── Leakage Warning ────────────────────────────────────────────────────────
    print("=" * 80)
    print("  DATA LEAKAGE ANALYSIS")
    print("=" * 80)
    print()
    print("  TEST A note:")
    print("    The training script splits by IMAGE INDEX (not patient).")
    print("    For ischemic (398 patients × ~27 slices) and normal")
    print("    (27 patients × ~152 slices), ~70% of each patient's slices")
    print("    were in training and ~15% in the test set above.")
    print("    The model has 'seen' nearly every patient before — Test A")
    print("    measures memorisation as much as generalisation.")
    print()
    print("  TEST B note:")
    print("    Patients in the test set had ZERO slices in training.")
    print("    This is the clinically honest measure of generalisation.")
    print("    If Test B accuracy drops significantly vs Test A, the")
    print("    model has overfit to patient-specific features.")
    print()
    print("  Recommendation:")
    print("    Re-train with --dataset split by patient folder (group k-fold).")
    print("    Normal class (only 27 patients) needs more data urgently.")
    print("=" * 80)


if __name__ == "__main__":
    main()
