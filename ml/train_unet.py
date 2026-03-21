"""
Train U-Net for stroke lesion segmentation.
Uses preprocessed PNG images + masks from ISLES/CQ500 datasets.
"""

import json
import os
import sys
from pathlib import Path

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, random_split
from torchvision import transforms
from PIL import Image
import numpy as np
from tqdm import tqdm

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))
from models.unet import UNet


class StrokeSegmentationDataset(Dataset):
    """Dataset for stroke segmentation (image + mask pairs)."""

    def __init__(self, images_dir: str, masks_dir: str, transform=None):
        """
        Args:
            images_dir: Directory with CT/MRI images (.png)
            masks_dir: Directory with binary masks (.png)
            transform: Optional transforms
        """
        self.images_dir = Path(images_dir)
        self.masks_dir = Path(masks_dir)
        self.transform = transform

        # Get all image files
        self.image_files = sorted(list(self.images_dir.glob("*.png")))

        # Verify corresponding masks exist
        self.valid_pairs = []
        for img_path in self.image_files:
            mask_path = self.masks_dir / img_path.name
            if mask_path.exists():
                self.valid_pairs.append((img_path, mask_path))

        print(f"Found {len(self.valid_pairs)} valid image-mask pairs")

    def __len__(self):
        return len(self.valid_pairs)

    def __getitem__(self, idx):
        img_path, mask_path = self.valid_pairs[idx]

        # Load image
        image = Image.open(img_path).convert("RGB")

        # Load mask (grayscale, 0-255)
        mask = Image.open(mask_path).convert("L")

        if self.transform:
            image = self.transform(image)
            # Mask transform (resize + normalize to 0-1)
            mask = transforms.Resize((224, 224))(mask)
            mask = transforms.ToTensor()(mask)
            mask = (mask > 0.5).float()  # Binarize

        return image, mask


def dice_coefficient(pred, target, smooth=1e-6):
    """
    Dice coefficient (F1 score for segmentation).

    Args:
        pred: Predicted mask (B, 1, H, W)
        target: Ground truth mask (B, 1, H, W)
        smooth: Smoothing factor to avoid division by zero

    Returns:
        Dice score [0, 1]
    """
    pred_flat = pred.view(-1)
    target_flat = target.view(-1)

    intersection = (pred_flat * target_flat).sum()
    union = pred_flat.sum() + target_flat.sum()

    dice = (2.0 * intersection + smooth) / (union + smooth)
    return dice


def dice_loss(pred, target):
    """Dice loss = 1 - Dice coefficient."""
    return 1 - dice_coefficient(pred, target)


def combined_loss(pred, target, bce_weight=0.5):
    """
    Combined BCE + Dice loss for better segmentation.

    Args:
        pred: Predicted logits (B, 1, H, W)
        target: Ground truth mask (B, 1, H, W)
        bce_weight: Weight for BCE loss (vs Dice loss)

    Returns:
        Combined loss value
    """
    bce = nn.BCEWithLogitsLoss()(pred, target)
    pred_sigmoid = torch.sigmoid(pred)
    dice = dice_loss(pred_sigmoid, target)

    return bce_weight * bce + (1 - bce_weight) * dice


def train_epoch(model, dataloader, optimizer, device):
    """Train for one epoch."""
    model.train()
    total_loss = 0
    total_dice = 0

    pbar = tqdm(dataloader, desc="Training")
    for images, masks in pbar:
        images = images.to(device)
        masks = masks.to(device)

        # Forward pass
        optimizer.zero_grad()
        outputs = model(images)

        # Calculate loss
        loss = combined_loss(outputs, masks)

        # Backward pass
        loss.backward()
        optimizer.step()

        # Metrics
        with torch.no_grad():
            pred_masks = torch.sigmoid(outputs) > 0.5
            dice = dice_coefficient(pred_masks.float(), masks)

        total_loss += loss.item()
        total_dice += dice.item()

        pbar.set_postfix({"loss": loss.item(), "dice": dice.item()})

    return total_loss / len(dataloader), total_dice / len(dataloader)


def validate(model, dataloader, device):
    """Validate the model."""
    model.eval()
    total_loss = 0
    total_dice = 0

    with torch.no_grad():
        for images, masks in tqdm(dataloader, desc="Validating"):
            images = images.to(device)
            masks = masks.to(device)

            outputs = model(images)
            loss = combined_loss(outputs, masks)

            pred_masks = torch.sigmoid(outputs) > 0.5
            dice = dice_coefficient(pred_masks.float(), masks)

            total_loss += loss.item()
            total_dice += dice.item()

    return total_loss / len(dataloader), total_dice / len(dataloader)


def train_unet(
    data_dir: str,
    output_dir: str,
    epochs: int = 50,
    batch_size: int = 16,
    learning_rate: float = 1e-4,
    val_split: float = 0.2
):
    """
    Train U-Net for stroke segmentation.

    Args:
        data_dir: Directory with images/ and masks/ folders
        output_dir: Where to save trained model
        epochs: Number of training epochs
        batch_size: Batch size
        learning_rate: Learning rate
        val_split: Validation split ratio
    """
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # Create dataset
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    images_dir = Path(data_dir) / "images"
    masks_dir = Path(data_dir) / "masks"

    full_dataset = StrokeSegmentationDataset(images_dir, masks_dir, transform=transform)

    # Train/val split
    val_size = int(len(full_dataset) * val_split)
    train_size = len(full_dataset) - val_size
    train_dataset, val_dataset = random_split(full_dataset, [train_size, val_size])

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=4)

    print(f"Training samples: {len(train_dataset)}")
    print(f"Validation samples: {len(val_dataset)}")

    # Create model
    model = UNet(in_channels=3, out_channels=1).to(device)
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=5, factor=0.5)

    # Training loop
    best_dice = 0
    history = {"train_loss": [], "train_dice": [], "val_loss": [], "val_dice": []}

    for epoch in range(epochs):
        print(f"\nEpoch {epoch + 1}/{epochs}")

        # Train
        train_loss, train_dice = train_epoch(model, train_loader, optimizer, device)

        # Validate
        val_loss, val_dice = validate(model, val_loader, device)

        # Update learning rate
        scheduler.step(val_loss)

        # Save history
        history["train_loss"].append(train_loss)
        history["train_dice"].append(train_dice)
        history["val_loss"].append(val_loss)
        history["val_dice"].append(val_dice)

        print(f"Train Loss: {train_loss:.4f}, Train Dice: {train_dice:.4f}")
        print(f"Val Loss: {val_loss:.4f}, Val Dice: {val_dice:.4f}")

        # Save best model
        if val_dice > best_dice:
            best_dice = val_dice
            output_path = Path(output_dir) / "unet_best.pt"
            output_path.parent.mkdir(parents=True, exist_ok=True)

            torch.save({
                "model_state": model.state_dict(),
                "epoch": epoch,
                "best_dice": best_dice,
                "optimizer_state": optimizer.state_dict(),
            }, output_path)

            print(f"✓ Saved best model (Dice: {best_dice:.4f})")

    # Save final model
    final_path = Path(output_dir) / "unet_final.pt"
    torch.save({
        "model_state": model.state_dict(),
        "epoch": epochs,
        "best_dice": best_dice,
    }, final_path)

    # Save training history
    with open(Path(output_dir) / "training_history.json", "w") as f:
        json.dump(history, f, indent=2)

    print(f"\n✅ Training complete!")
    print(f"   Best Dice score: {best_dice:.4f}")
    print(f"   Model saved to: {output_dir}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train U-Net for stroke segmentation")
    parser.add_argument("--data_dir", type=str, required=True, help="Directory with images/ and masks/")
    parser.add_argument("--output_dir", type=str, default="ml/artifacts", help="Output directory")
    parser.add_argument("--epochs", type=int, default=50, help="Number of epochs")
    parser.add_argument("--batch_size", type=int, default=16, help="Batch size")
    parser.add_argument("--lr", type=float, default=1e-4, help="Learning rate")

    args = parser.parse_args()

    train_unet(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr
    )
