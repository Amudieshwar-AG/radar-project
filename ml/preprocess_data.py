"""
Preprocess medical imaging datasets (NIfTI/DICOM) to PNG format for training.
Handles ISLES (ischemic), CQ500 (hemorrhagic), and other datasets.
"""

import os
import sys
from pathlib import Path
from typing import Tuple, Optional

import cv2
import nibabel as nib
import numpy as np
from PIL import Image
from tqdm import tqdm


def load_nifti_as_2d(nifti_path: str) -> list[np.ndarray]:
    """
    Load 3D NIfTI volume and extract 2D slices.

    Args:
        nifti_path: Path to .nii or .nii.gz file

    Returns:
        List of 2D numpy arrays (one per slice)
    """
    nii = nib.load(nifti_path)
    volume = nii.get_fdata()

    # NIfTI is (W, H, D) or (H, W, D) - extract along last axis
    slices = []
    for i in range(volume.shape[2]):
        slice_2d = volume[:, :, i]
        slices.append(slice_2d)

    return slices


def normalize_ct_slice(slice_array: np.ndarray, window_center: int = 40, window_width: int = 80) -> np.ndarray:
    """
    Normalize CT slice using brain window (Hounsfield Units).

    Args:
        slice_array: 2D array with HU values
        window_center: Center of window (40 for brain)
        window_width: Width of window (80 for brain)

    Returns:
        Normalized array [0, 255] as uint8
    """
    min_val = window_center - window_width / 2
    max_val = window_center + window_width / 2

    clipped = np.clip(slice_array, min_val, max_val)
    normalized = ((clipped - min_val) / (max_val - min_val) * 255).astype(np.uint8)

    return normalized


def normalize_mask(mask_array: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """
    Convert mask to binary (0 = background, 255 = stroke).

    Args:
        mask_array: 2D array with mask values
        threshold: Threshold for binarization

    Returns:
        Binary mask [0, 255]
    """
    binary_mask = (mask_array > threshold).astype(np.uint8) * 255
    return binary_mask


def preprocess_isles_dataset(
    input_folder: str,
    output_folder: str,
    min_slice_area: int = 100
):
    """
    Preprocess ISLES dataset (NIfTI format) to PNG images + masks.

    Expected structure:
        input_folder/
            case_001/
                imaging.nii.gz (CT/MRI scan)
                segmentation.nii.gz (stroke mask)
            case_002/
                ...

    Output structure:
        output_folder/
            images/
                case_001_slice_010.png
                case_002_slice_015.png
                ...
            masks/
                case_001_slice_010.png
                case_002_slice_015.png
                ...

    Args:
        input_folder: Path to ISLES dataset root
        output_folder: Where to save PNG files
        min_slice_area: Minimum stroke area (pixels) to keep slice
    """
    img_out = Path(output_folder) / "images"
    mask_out = Path(output_folder) / "masks"
    img_out.mkdir(parents=True, exist_ok=True)
    mask_out.mkdir(parents=True, exist_ok=True)

    cases = list(Path(input_folder).iterdir())
    print(f"Found {len(cases)} cases in {input_folder}")

    total_slices = 0

    for case_dir in tqdm(cases, desc="Processing cases"):
        if not case_dir.is_dir():
            continue

        case_name = case_dir.name

        # Find imaging and segmentation files
        img_file = None
        mask_file = None

        for f in case_dir.iterdir():
            fname_lower = f.name.lower()
            if "imaging" in fname_lower or "t1" in fname_lower or "flair" in fname_lower:
                img_file = f
            elif "segmentation" in fname_lower or "mask" in fname_lower or "lesion" in fname_lower:
                mask_file = f

        if img_file is None or mask_file is None:
            print(f"⚠️  Skipping {case_name}: missing imaging or mask file")
            continue

        try:
            # Load NIfTI volumes
            img_slices = load_nifti_as_2d(str(img_file))
            mask_slices = load_nifti_as_2d(str(mask_file))

            if len(img_slices) != len(mask_slices):
                print(f"⚠️  Skipping {case_name}: slice count mismatch")
                continue

            # Process each slice
            for slice_idx, (img_slice, mask_slice) in enumerate(zip(img_slices, mask_slices)):
                # Skip slices with no stroke annotation
                if mask_slice.sum() < min_slice_area:
                    continue

                # Normalize image
                img_normalized = normalize_ct_slice(img_slice)

                # Normalize mask
                mask_normalized = normalize_mask(mask_slice)

                # Save as PNG
                slice_name = f"{case_name}_slice_{slice_idx:03d}.png"
                Image.fromarray(img_normalized).save(img_out / slice_name)
                Image.fromarray(mask_normalized).save(mask_out / slice_name)

                total_slices += 1

        except Exception as e:
            print(f"✗ Error processing {case_name}: {e}")
            continue

    print(f"\n✅ Preprocessing complete!")
    print(f"   Total slices extracted: {total_slices}")
    print(f"   Images saved to: {img_out}")
    print(f"   Masks saved to: {mask_out}")


def preprocess_dicom_dataset(
    input_folder: str,
    output_folder: str,
    labels_csv: Optional[str] = None
):
    """
    Preprocess DICOM dataset (like RSNA or CQ500) to PNG format.

    Args:
        input_folder: Path to DICOM files
        output_folder: Where to save PNG files
        labels_csv: Optional CSV with labels (image_id, label, bbox, etc.)
    """
    try:
        import pydicom
    except ImportError:
        print("pydicom not installed. Run: pip install pydicom")
        return

    img_out = Path(output_folder) / "images"
    img_out.mkdir(parents=True, exist_ok=True)

    dicom_files = list(Path(input_folder).rglob("*.dcm"))
    print(f"Found {len(dicom_files)} DICOM files")

    for dcm_path in tqdm(dicom_files[:1000], desc="Processing DICOM"):  # Limit for testing
        try:
            dcm = pydicom.dcmread(dcm_path)
            img = dcm.pixel_array.astype(np.float32)

            # Apply rescale for HU
            if hasattr(dcm, 'RescaleSlope') and hasattr(dcm, 'RescaleIntercept'):
                img = img * dcm.RescaleSlope + dcm.RescaleIntercept

            # Apply brain windowing
            img_normalized = normalize_ct_slice(img)

            # Save as PNG
            output_name = f"{dcm_path.stem}.png"
            Image.fromarray(img_normalized).save(img_out / output_name)

        except Exception as e:
            print(f"✗ Error: {dcm_path.name}: {e}")
            continue

    print(f"\n✅ DICOM preprocessing complete!")
    print(f"   Images saved to: {img_out}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage:")
        print("  NIfTI:  python preprocess_data.py nifti <input_folder> <output_folder>")
        print("  DICOM:  python preprocess_data.py dicom <input_folder> <output_folder>")
        print("\nExample:")
        print("  python preprocess_data.py nifti ./ISLES_dataset ./processed_data")
        sys.exit(1)

    dataset_type = sys.argv[1].lower()
    input_folder = sys.argv[2]
    output_folder = sys.argv[3]

    if dataset_type == "nifti":
        preprocess_isles_dataset(input_folder, output_folder)
    elif dataset_type == "dicom":
        preprocess_dicom_dataset(input_folder, output_folder)
    else:
        print(f"Unknown dataset type: {dataset_type}")
        print("Use 'nifti' or 'dicom'")
