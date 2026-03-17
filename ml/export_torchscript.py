from __future__ import annotations

import json
from pathlib import Path

import torch
from torchvision import models


def build_model(num_classes: int) -> torch.nn.Module:
    model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier[1] = torch.nn.Linear(in_features, num_classes)
    return model


def main() -> None:
    out_dir = Path("ml/artifacts")
    ckpt_path = out_dir / "best.pt"
    if not ckpt_path.exists():
        raise SystemExit("Missing ml/artifacts/best.pt. Train first.")

    device = torch.device("cpu")
    ckpt = torch.load(ckpt_path, map_location=device)

    num_classes = len(ckpt["classes"])
    model = build_model(num_classes=num_classes)
    model.load_state_dict(ckpt["model_state"])
    model.eval()

    example = torch.randn(1, 3, 224, 224)
    scripted = torch.jit.trace(model, example)

    out_path = out_dir / "model.torchscript.pt"
    scripted.save(str(out_path))

    # keep classes.json if already present
    classes_path = out_dir / "classes.json"
    if not classes_path.exists():
        classes_path.write_text(json.dumps({"classes": ckpt["classes"], "class_to_idx": ckpt["class_to_idx"]}, indent=2))

    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
