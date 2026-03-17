from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pydicom
from PIL import Image


def window_image(img: np.ndarray, level: float, width: float) -> np.ndarray:
    low = level - (width / 2)
    high = level + (width / 2)
    img = np.clip(img, low, high)
    img = (img - low) / (high - low + 1e-8)
    img = (img * 255.0).astype(np.uint8)
    return img


def dicom_to_hu(ds: pydicom.Dataset) -> np.ndarray:
    img = ds.pixel_array.astype(np.float32)
    slope = float(getattr(ds, "RescaleSlope", 1.0))
    intercept = float(getattr(ds, "RescaleIntercept", 0.0))
    return img * slope + intercept


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dicom-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    dicom_dir = Path(args.dicom_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    dcm_files = sorted([p for p in dicom_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".dcm", ""}])
    if not dcm_files:
        raise SystemExit(f"No DICOM files found in {dicom_dir}")

    for i, p in enumerate(dcm_files):
        try:
            ds = pydicom.dcmread(str(p), force=True)
            hu = dicom_to_hu(ds)

            # 3-channel windowing commonly used for brain CT
            brain = window_image(hu, level=40, width=80)
            subdural = window_image(hu, level=75, width=215)
            bone = window_image(hu, level=600, width=2800)

            rgb = np.stack([brain, subdural, bone], axis=-1)
            img = Image.fromarray(rgb)

            img.save(out_dir / f"slice_{i:04d}.png")
        except Exception:
            # Skip unreadable files
            continue

    print(f"Wrote PNG slices to: {out_dir}")


if __name__ == "__main__":
    main()
