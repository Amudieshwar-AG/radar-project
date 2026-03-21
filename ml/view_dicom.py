"""
View and convert DICOM files to PNG for inspection.
"""

import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pydicom
from PIL import Image


def dicom_to_image(dicom_path: str, apply_windowing: bool = True) -> np.ndarray:
    """
    Load DICOM file and convert to viewable image array.

    Args:
        dicom_path: Path to .dcm file
        apply_windowing: Apply brain window (for better visualization)

    Returns:
        Image array (H, W, 3) in RGB format
    """
    dcm = pydicom.dcmread(dicom_path)
    img = dcm.pixel_array.astype(np.float32)

    # Apply rescale slope/intercept to get Hounsfield Units
    if hasattr(dcm, 'RescaleSlope') and hasattr(dcm, 'RescaleIntercept'):
        img = img * dcm.RescaleSlope + dcm.RescaleIntercept

    if apply_windowing:
        # Brain window: center=40, width=80 (standard for brain CT)
        center = 40
        width = 80
        min_val = center - width / 2
        max_val = center + width / 2
        img = np.clip(img, min_val, max_val)
        img = ((img - min_val) / (max_val - min_val) * 255).astype(np.uint8)
    else:
        # Simple normalization
        img = ((img - img.min()) / (img.max() - img.min()) * 255).astype(np.uint8)

    # Convert to RGB
    img_rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    return img_rgb


def preview_dicoms(dicom_folder: str, output_folder: str, max_samples: int = 10):
    """
    Convert sample DICOM files to PNG for preview.

    Args:
        dicom_folder: Folder containing .dcm files
        output_folder: Where to save PNG previews
        max_samples: Number of samples to convert
    """
    os.makedirs(output_folder, exist_ok=True)

    # Find DICOM files
    dicom_files = list(Path(dicom_folder).rglob("*.dcm"))[:max_samples]

    if not dicom_files:
        print(f"No DICOM files found in {dicom_folder}")
        return

    print(f"Converting {len(dicom_files)} DICOM files to PNG...")

    for i, dcm_path in enumerate(dicom_files):
        try:
            img_array = dicom_to_image(str(dcm_path))

            # Save as PNG
            output_name = f"sample_{i+1}_{dcm_path.stem}.png"
            output_path = os.path.join(output_folder, output_name)
            Image.fromarray(img_array).save(output_path)

            print(f"✓ Saved: {output_path}")
        except Exception as e:
            print(f"✗ Failed {dcm_path.name}: {e}")

    print(f"\n✅ Preview complete! Check {output_folder}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python view_dicom.py <dicom_folder> [output_folder] [num_samples]")
        print("Example: python view_dicom.py ./rsna-data ./preview 20")
        sys.exit(1)

    dicom_folder = sys.argv[1]
    output_folder = sys.argv[2] if len(sys.argv) > 2 else "./dicom_preview"
    max_samples = int(sys.argv[3]) if len(sys.argv) > 3 else 10

    preview_dicoms(dicom_folder, output_folder, max_samples)
