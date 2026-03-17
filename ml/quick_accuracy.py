import torch
import numpy as np
from pathlib import Path
from torchvision import datasets, models, transforms
from torch.utils.data import DataLoader, Subset
import random

CKPT     = Path("ml/artifacts/best_model.pt")
DATA_DIR = Path("d:/Projects/AI Stroke detection/dataset/brain_ct")
SEED     = 42

random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

ckpt = torch.load(CKPT, map_location=device, weights_only=False)
model = models.efficientnet_b0(weights=None)
model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, len(ckpt["classes"]))
model.load_state_dict(ckpt["model_state"])
model.eval().to(device)

tfms = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485,0.456,0.406],[0.229,0.224,0.225]),
])

full_ds = datasets.ImageFolder(str(DATA_DIR), transform=tfms)
n = len(full_ds)
idx = list(range(n)); random.Random(SEED).shuffle(idx)
test_idx = idx[:int(round(n * 0.15))]
loader = DataLoader(Subset(full_ds, test_idx), batch_size=32, shuffle=False, num_workers=0)

correct = total = 0
with torch.no_grad():
    for x, y in loader:
        preds = torch.argmax(model(x.to(device)), dim=1).cpu()
        correct += (preds == y).sum().item()
        total += y.size(0)

accuracy = correct / total
print("=" * 30)
print(f"Model Accuracy : {accuracy*100:.2f}%")
print("=" * 30)
