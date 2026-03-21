"""
Grad-CAM (Gradient-weighted Class Activation Mapping) for stroke localization.
Highlights the regions in CT scans that the model focuses on for prediction.
"""

from __future__ import annotations

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from typing import Tuple


class GradCAM:
    """Generate Grad-CAM heatmap for visualizing model attention."""

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        """
        Initialize Grad-CAM.

        Args:
            model: The neural network model
            target_layer: The layer to compute gradients for (typically last conv layer)
        """
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None

        # Register hooks
        self.target_layer.register_forward_hook(self._save_activation)
        self.target_layer.register_backward_hook(self._save_gradient)

    def _save_activation(self, module, input, output):
        """Hook to save forward pass activations."""
        self.activations = output.detach()

    def _save_gradient(self, module, grad_input, grad_output):
        """Hook to save backward pass gradients."""
        self.gradients = grad_output[0].detach()

    def generate_heatmap(self, input_tensor: torch.Tensor, target_class: int) -> np.ndarray:
        """
        Generate Grad-CAM heatmap for the target class.

        Args:
            input_tensor: Input image tensor [1, 3, H, W]
            target_class: Target class index for Grad-CAM

        Returns:
            Heatmap as numpy array [H, W] with values in [0, 1]
        """
        self.model.eval()

        # Forward pass
        output = self.model(input_tensor)

        # Zero gradients
        self.model.zero_grad()

        # Backward pass for target class
        target = output[0, target_class]
        target.backward()

        # Get gradients and activations
        gradients = self.gradients[0]  # [C, H, W]
        activations = self.activations[0]  # [C, H, W]

        # Global average pooling of gradients
        weights = gradients.mean(dim=(1, 2))  # [C]

        # Weighted combination of activations
        cam = torch.zeros(activations.shape[1:], dtype=torch.float32)
        for i, w in enumerate(weights):
            cam += w * activations[i]

        # ReLU to keep only positive influences
        cam = torch.relu(cam)

        # Normalize to [0, 1]
        cam = cam.cpu().numpy()
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

        return cam


def find_stroke_region(heatmap: np.ndarray, threshold: float = 0.4) -> Tuple[int, int, int]:
    """
    Find the center and radius of the stroke region from heatmap.

    Args:
        heatmap: Heatmap array [H, W] with values in [0, 1]
        threshold: Threshold for considering a region as stroke area

    Returns:
        Tuple of (center_x, center_y, radius)
    """
    # Use lower threshold to capture more of the activation area
    binary_mask = (heatmap > threshold).astype(np.uint8) * 255

    # Find contours
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        # If no high-confidence region, use center of mass of top 30% of heatmap
        threshold_lower = 0.3
        binary_mask_lower = (heatmap > threshold_lower).astype(np.uint8) * 255
        contours, _ = cv2.findContours(binary_mask_lower, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if not contours:
            # Fall back to weighted center of mass
            h, w = heatmap.shape
            y_indices, x_indices = np.indices(heatmap.shape)
            total_weight = heatmap.sum()
            if total_weight > 0:
                center_x = int((heatmap * x_indices).sum() / total_weight)
                center_y = int((heatmap * y_indices).sum() / total_weight)
            else:
                center_x, center_y = w // 2, h // 2

            # Use adaptive radius based on heatmap spread
            radius = int(min(h, w) * 0.2)
            return center_x, center_y, radius

    # Find the largest contour (main stroke region)
    largest_contour = max(contours, key=cv2.contourArea)

    # Get the minimum enclosing circle
    (center_x, center_y), radius = cv2.minEnclosingCircle(largest_contour)

    # Ensure minimum radius for visibility
    radius = max(int(radius), 30)

    return int(center_x), int(center_y), int(radius)


def annotate_stroke_region(
    original_image: Image.Image,
    heatmap: np.ndarray,
    label: str,
    confidence: float,
) -> Image.Image:
    """
    Mark stroke location with circle and compact label showing type and score.

    Args:
        original_image: Original PIL Image
        heatmap: Heatmap array [H, W] with values in [0, 1]
        label: Stroke type label
        confidence: Confidence score (0-1)

    Returns:
        PIL Image with stroke location marked
    """
    # Convert to numpy array
    img_array = np.array(original_image)
    h, w = img_array.shape[:2]

    # Resize heatmap to match original image size
    heatmap_resized = cv2.resize(heatmap, (w, h))

    # Find stroke location from heatmap
    max_val = heatmap_resized.max()
    if max_val > 0.2:
        # Threshold to find activation region
        threshold = max_val * 0.5
        binary = (heatmap_resized > threshold).astype(np.uint8) * 255

        # Find contours
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contours:
            # Get largest contour (main stroke region)
            largest = max(contours, key=cv2.contourArea)
            (cx, cy), radius = cv2.minEnclosingCircle(largest)
            center = (int(cx), int(cy))
            radius = int(radius) + 15
        else:
            # Fallback: weighted center
            y_idx, x_idx = np.indices(heatmap_resized.shape)
            total = heatmap_resized.sum()
            if total > 0:
                cx = int((heatmap_resized * x_idx).sum() / total)
                cy = int((heatmap_resized * y_idx).sum() / total)
                center = (cx, cy)
                radius = min(w, h) // 8
            else:
                center = (w // 2, h // 2)
                radius = min(w, h) // 8
    else:
        center = (w // 2, h // 2)
        radius = min(w, h) // 8

    # Ensure circle stays within bounds
    radius = min(radius, center[0] - 5, center[1] - 5, w - center[0] - 5, h - center[1] - 5)
    radius = max(radius, 30)

    # Draw circle on image
    img_annotated = img_array.copy()
    cv2.circle(img_annotated, center, radius, (255, 255, 255), 3)  # White outline
    cv2.circle(img_annotated, center, radius, (0, 255, 255), 2)    # Cyan circle

    # Prepare compact label
    stroke_type = label.replace("_", " ").title() if label else "Stroke"
    score = int(confidence * 100)
    text = f"{stroke_type} {score}%"

    # Text position (below circle, centered)
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    thickness = 1
    (text_w, text_h), baseline = cv2.getTextSize(text, font, font_scale, thickness)

    text_x = center[0] - text_w // 2
    text_y = center[1] + radius + text_h + 10

    # Keep text within bounds
    text_x = max(5, min(text_x, w - text_w - 5))
    text_y = max(text_h + 5, min(text_y, h - 5))

    # Draw text background
    padding = 3
    cv2.rectangle(
        img_annotated,
        (text_x - padding, text_y - text_h - padding),
        (text_x + text_w + padding, text_y + padding),
        (0, 0, 0),
        -1
    )

    # Draw text
    cv2.putText(img_annotated, text, (text_x, text_y), font, font_scale, (255, 255, 255), thickness)

    return Image.fromarray(img_annotated)


def create_comparison_image(
    original: Image.Image,
    annotated: Image.Image,
    label: str,
    confidence: float
) -> Image.Image:
    """
    Create side-by-side comparison image (no text labels).

    Args:
        original: Original CT scan image
        annotated: Image with Grad-CAM heatmap overlay
        label: Prediction label (unused, kept for API compatibility)
        confidence: Confidence score (unused, kept for API compatibility)

    Returns:
        Combined PIL Image with both original and heatmap views
    """
    # Resize images to consistent size
    target_size = (512, 512)
    original_resized = original.resize(target_size)
    annotated_resized = annotated.resize(target_size)

    # Create canvas for side-by-side comparison (clean, no text)
    padding = 40
    canvas_w = target_size[0] * 2 + padding * 3
    canvas_h = target_size[1] + padding * 2

    canvas = Image.new('RGB', (canvas_w, canvas_h), color=(30, 30, 35))

    # Paste images side-by-side
    canvas.paste(original_resized, (padding, padding))
    canvas.paste(annotated_resized, (padding * 2 + target_size[0], padding))

    return canvas


def get_efficientnet_target_layer(model: nn.Module) -> nn.Module:
    """Get the target layer for Grad-CAM from EfficientNet model."""
    # For EfficientNet, use the last convolutional layer before the classifier
    return model.features[-1]

