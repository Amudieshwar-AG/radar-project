"""
Professional Model Evaluation - Hospital Grade
===============================================
Evaluates trained EfficientNet-B0 model on test/validation data
Provides comprehensive metrics and confusion matrix analysis
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, f1_score
from torchvision import datasets, models, transforms
from torch.utils.data import DataLoader
from tqdm import tqdm


def build_model(num_classes: int) -> torch.nn.Module:
    model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = torch.nn.Linear(in_features, num_classes)
    return model


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate trained stroke detection model")
    parser.add_argument("--data-dir", required=True, help="Path to dataset with class subfolders")
    parser.add_argument("--ckpt", default="ml/artifacts/best.pt", help="Path to model checkpoint")
    parser.add_argument("--batch-size", type=int, default=32, help="Batch size for evaluation")
    args = parser.parse_args()

    print("="*80)
    print("🔬 PROFESSIONAL MODEL EVALUATION")
    print("="*80)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")
    print(f"Checkpoint: {args.ckpt}")
    print(f"Data directory: {args.data_dir}")
    print("="*80)

    tfms = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )

    ds = datasets.ImageFolder(args.data_dir, transform=tfms)
    loader = DataLoader(ds, batch_size=args.batch_size, shuffle=False, num_workers=2)

    ckpt = torch.load(args.ckpt, map_location=device, weights_only=False)
    num_classes = len(ckpt["classes"])

    model = build_model(num_classes=num_classes).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    y_true: List[int] = []
    y_pred: List[int] = []
    y_prob_pos: List[float] = []
    
    print(f"\n🔍 Evaluating on {len(ds)} images...")

    with torch.no_grad():
        for x, y in tqdm(loader, desc="Evaluating"):
            x = x.to(device)
            logits = model(x)
            probs = torch.softmax(logits, dim=1)
            pred = torch.argmax(probs, dim=1)

            y_true.extend(y.numpy().tolist())
            y_pred.extend(pred.detach().cpu().numpy().tolist())
            if num_classes == 2:
                y_prob_pos.extend(probs[:, 1].detach().cpu().numpy().tolist())
    
    # Calculate metrics
    accuracy = 100. * np.mean(np.array(y_pred) == np.array(y_true))
    macro_f1 = f1_score(y_true, y_pred, average='macro')
    
    print("\n" + "="*80)
    print("📊 EVALUATION RESULTS")
    print("="*80)
    print(f"Classes: {ckpt['classes']}")
    print(f"Total samples: {len(y_true)}")
    print(f"\n✓ Overall Accuracy: {accuracy:.2f}%")
    print(f"✓ Macro F1-Score: {macro_f1:.4f}")
    
    if num_classes == 2 and len(set(y_true)) == 2:
        auc = float(roc_auc_score(y_true, y_prob_pos))
        print(f"✓ AUC-ROC: {auc:.4f}")
    
    print("\n📋 Detailed Classification Report:")
    print("-"*80)
    print(classification_report(y_true, y_pred, target_names=ckpt["classes"], digits=4))
    
    print("🔢 Confusion Matrix:")
    print("-"*80)
    cm = confusion_matrix(y_true, y_pred)
    print(f"{'':12s} ", end="")
    for class_name in ckpt["classes"]:
        print(f"{class_name:12s}", end=" ")
    print()
    for i, class_name in enumerate(ckpt["classes"]):
        print(f"{class_name:12s}:", end=" ")
        for j in range(len(ckpt["classes"])):
            print(f"{cm[i,j]:12d}", end=" ")
        print()
    
    print("="*80)
    print("✅ Evaluation complete!")
    print("="*80)


if __name__ == "__main__":
    main()
