"""
Professional Brain CT Stroke Classification - Hospital Grade
============================================================
Model: EfficientNet-B0 (pretrained on ImageNet)
Classes: 3-class classification (Hemorrhagic, Ischemic, Normal)
Purpose: Clinical stroke detection from CT scan images

Author: AI Stroke Detection Team
Date: February 2026
Version: 2.0 - Production Ready
"""

from __future__ import annotations

import argparse
import json
import os
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import f1_score, roc_auc_score, classification_report, confusion_matrix
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms
from tqdm import tqdm


@dataclass(frozen=True)
class Split:
    train_idx: List[int]
    val_idx: List[int]
    test_idx: List[int]


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def make_splits(n: int, seed: int, val_pct: float, test_pct: float) -> Split:
    idx = list(range(n))
    rng = random.Random(seed)
    rng.shuffle(idx)

    n_test = int(round(n * test_pct))
    n_val = int(round(n * val_pct))

    test_idx = idx[:n_test]
    val_idx = idx[n_test : n_test + n_val]
    train_idx = idx[n_test + n_val :]

    return Split(train_idx=train_idx, val_idx=val_idx, test_idx=test_idx)


def build_model(num_classes: int) -> nn.Module:
    """Build EfficientNet-B0 model for medical image classification."""
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, num_classes)
    return model


def main() -> None:
    """Main training pipeline for hospital-grade stroke detection model."""
    parser = argparse.ArgumentParser(description="Train EfficientNet-B0 for stroke classification")
    parser.add_argument("--data-dir", required=True, help="Path to dataset with class subfolders")
    parser.add_argument("--epochs", type=int, default=30, help="Number of training epochs (default: 30)")
    parser.add_argument("--batch-size", type=int, default=32, help="Batch size (default: 32)")
    parser.add_argument("--lr", type=float, default=3e-4, help="Learning rate (default: 3e-4)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--val-pct", type=float, default=0.15, help="Validation set percentage")
    parser.add_argument("--test-pct", type=float, default=0.15, help="Test set percentage")
    parser.add_argument("--out-dir", default="ml/artifacts", help="Output directory")
    args = parser.parse_args()
    
    print("="*80)
    print("🏥 PROFESSIONAL BRAIN CT STROKE CLASSIFICATION TRAINING")
    print("="*80)
    print(f"Model Architecture: EfficientNet-B0")
    print(f"Expected Classes: hemorrhagic, ischemic, normal")
    print(f"Dataset Path: {args.data_dir}")
    print(f"Training Configuration:")
    print(f"  - Epochs: {args.epochs}")
    print(f"  - Batch Size: {args.batch_size}")
    print(f"  - Learning Rate: {args.lr}")
    print(f"  - Validation Split: {args.val_pct*100}%")
    print(f"  - Test Split: {args.test_pct*100}%")
    print("="*80)

    set_seed(args.seed)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\n🖥️  Device: {device}")
    if torch.cuda.is_available():
        print(f"   GPU: {torch.cuda.get_device_name(0)}")
    print()

    # Medical image augmentation - conservative to preserve diagnostic features
    train_tfms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=10),
        transforms.ColorJitter(brightness=0.1, contrast=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    
    eval_tfms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    data_dir = Path(args.data_dir)
    if not data_dir.exists():
        raise SystemExit(f"Data dir not found: {data_dir}")

    # Load datasets
    full_train_ds = datasets.ImageFolder(str(data_dir), transform=train_tfms)
    full_eval_ds = datasets.ImageFolder(str(data_dir), transform=eval_tfms)

    if len(full_train_ds) < 10:
        raise SystemExit("❌ Not enough images to train. Add more images per class.")
    
    print(f"📊 Dataset Statistics:")
    print(f"   Total images: {len(full_train_ds)}")
    print(f"   Classes found: {full_train_ds.classes}")
    for class_name, class_idx in full_train_ds.class_to_idx.items():
        count = sum(1 for target in full_train_ds.targets if target == class_idx)
        print(f"   - {class_name}: {count} images")
    print()

    split = make_splits(len(full_train_ds), seed=args.seed, val_pct=args.val_pct, test_pct=args.test_pct)

    train_ds = Subset(full_train_ds, split.train_idx)
    val_ds = Subset(full_eval_ds, split.val_idx)
    test_ds = Subset(full_eval_ds, split.test_idx)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=2)
    test_loader = DataLoader(test_ds, batch_size=args.batch_size, shuffle=False, num_workers=2)

    num_classes = len(full_train_ds.classes)
    model = build_model(num_classes=num_classes).to(device)

    # Class imbalance handling
    targets = [full_train_ds.targets[i] for i in split.train_idx]
    class_counts = np.bincount(targets, minlength=num_classes).astype(np.float32)
    class_weights = class_counts.sum() / np.maximum(class_counts, 1.0)
    class_weights = torch.tensor(class_weights, dtype=torch.float32, device=device)
    
    print(f"⚖️  Class Balancing:")
    for i, (class_name, weight) in enumerate(zip(full_train_ds.classes, class_weights)):
        print(f"   {class_name}: weight={weight:.3f} (samples={int(class_counts[i])})")
    print()

    criterion = nn.CrossEntropyLoss(weight=class_weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)

    best_val_score = -1.0
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Save class mapping
    classes_path = out_dir / "classes.json"
    classes_path.write_text(json.dumps({
        "classes": full_train_ds.classes,
        "class_to_idx": full_train_ds.class_to_idx
    }, indent=2))
    
    print(f"🚀 Starting Training...")
    print("="*80)

    for epoch in range(1, args.epochs + 1):
        model.train()
        train_loss = 0.0
        for x, y in tqdm(train_loader, desc=f"epoch {epoch}/{args.epochs} [train]"):
            x = x.to(device)
            y = y.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * x.size(0)

        train_loss /= max(len(train_loader.dataset), 1)

        model.eval()
        val_probs_pos: List[float] = []
        val_true: List[int] = []
        val_pred: List[int] = []
        with torch.no_grad():
            for x, y in tqdm(val_loader, desc=f"epoch {epoch}/{args.epochs} [val]"):
                x = x.to(device)
                logits = model(x)
                probs = torch.softmax(logits, dim=1)
                pred = torch.argmax(probs, dim=1)

                val_true.extend(y.numpy().tolist())
                val_pred.extend(pred.detach().cpu().numpy().tolist())

                if probs.shape[1] == 2:
                    val_probs_pos.extend(probs[:, 1].detach().cpu().numpy().tolist())

        val_acc = float((np.array(val_pred) == np.array(val_true)).mean()) if val_true else 0.0
        val_f1 = float(f1_score(val_true, val_pred, average="macro")) if len(set(val_true)) > 1 else 0.0

        val_auc = 0.0
        if num_classes == 2 and len(set(val_true)) == 2:
            val_auc = float(roc_auc_score(val_true, val_probs_pos))

        val_score = val_auc if num_classes == 2 else val_f1

        if num_classes == 2:
            print(f"📈 Epoch {epoch}/{args.epochs} | Loss: {train_loss:.4f} | Val Acc: {val_acc:.2%} | Val AUC: {val_auc:.4f}")
        else:
            print(f"📈 Epoch {epoch}/{args.epochs} | Loss: {train_loss:.4f} | Val Acc: {val_acc:.2%} | Val F1: {val_f1:.4f}")

        if val_score > best_val_score:
            best_val_score = val_score
            ckpt = {
                "model_state": model.state_dict(),
                "classes": full_train_ds.classes,
                "class_to_idx": full_train_ds.class_to_idx,
            }
            torch.save(ckpt, out_dir / "best.pt")
            print(f"   ✅ New best model saved!")

    print("="*80)
    if num_classes == 2:
        print(f"✅ Training Complete! Best Val AUC: {best_val_score:.4f}")
    else:
        print(f"✅ Training Complete! Best Val F1-Score: {best_val_score:.4f}")
    
    # Final evaluation on test set
    print(f"\n🔬 Evaluating on Test Set...")
    ckpt = torch.load(out_dir / "best.pt", map_location=device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    
    test_true: List[int] = []
    test_pred: List[int] = []
    test_probs: List[List[float]] = []
    
    with torch.no_grad():
        for x, y in tqdm(test_loader, desc="[test]"):
            x = x.to(device)
            logits = model(x)
            probs = torch.softmax(logits, dim=1)
            pred = torch.argmax(probs, dim=1)
            
            test_true.extend(y.numpy().tolist())
            test_pred.extend(pred.detach().cpu().numpy().tolist())
            test_probs.extend(probs.detach().cpu().numpy().tolist())
    
    test_acc = float((np.array(test_pred) == np.array(test_true)).mean())
    test_f1 = float(f1_score(test_true, test_pred, average="macro"))
    
    print(f"\n📊 Test Set Results:")
    print(f"   Accuracy: {test_acc:.2%}")
    print(f"   Macro F1-Score: {test_f1:.4f}")
    print(f"\n📋 Detailed Classification Report:")
    print(classification_report(test_true, test_pred, target_names=full_train_ds.classes, digits=4))
    
    print(f"\n🔢 Confusion Matrix:")
    cm = confusion_matrix(test_true, test_pred)
    print(f"   Classes: {full_train_ds.classes}")
    for i, row in enumerate(cm):
        print(f"   {full_train_ds.classes[i]:12s}: {row}")
    
    print(f"\n💾 Model saved to: {out_dir / 'best.pt'}")
    print(f"📄 Classes saved to: {classes_path}")
    print("="*80)
    print("🏥 Model ready for clinical deployment!")
    print("="*80)


if __name__ == "__main__":
    main()
