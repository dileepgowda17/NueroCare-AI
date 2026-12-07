"""
Automatic dataset acquisition for the Alzheimer MRI classifier.

Primary source : Hugging Face  "Falah/Alzheimer_MRI"  (Apache-2.0, no credentials)
Fallback       : Kaggle "tourist55/alzheimers-dataset-4-class-of-images"
                 (requires ~/.kaggle/kaggle.json)

Result: data/raw/<Class_Name>/*.png
Run:    python -m ml.download_dataset
"""
from __future__ import annotations

import shutil
import sys
from collections import Counter

from ml.config import RAW_DIR

HF_DATASET = "Falah/Alzheimer_MRI"
KAGGLE_DATASET = "tourist55/alzheimers-dataset-4-class-of-images"


def _existing_counts() -> Counter:
    counts = Counter()
    for d in sorted(p for p in RAW_DIR.iterdir() if p.is_dir()):
        counts[d.name] = sum(1 for f in d.iterdir() if f.suffix.lower() in
                             {".png", ".jpg", ".jpeg"})
    return counts


def download_from_huggingface() -> Counter:
    from datasets import load_dataset

    print(f"[hf] downloading {HF_DATASET} ...", flush=True)
    ds = load_dataset(HF_DATASET)
    names = None
    idx = 0
    for split in ds:
        feat = ds[split].features["label"]
        names = names or list(feat.names)
        for row in ds[split]:
            cls = names[row["label"]]
            out_dir = RAW_DIR / cls
            out_dir.mkdir(parents=True, exist_ok=True)
            row["image"].convert("RGB").save(out_dir / f"{split}_{idx:06d}.png")
            idx += 1
        print(f"[hf] split '{split}' exported ({idx} images so far)", flush=True)
    return _existing_counts()


def download_from_kaggle() -> Counter:
    import os
    import zipfile

    if not os.path.exists(os.path.expanduser("~/.kaggle/kaggle.json")):
        raise RuntimeError(
            "Kaggle fallback needs ~/.kaggle/kaggle.json (Kaggle > Account > "
            "Create New API Token).")
    os.system(f"kaggle datasets download -d {KAGGLE_DATASET} -p {RAW_DIR.parent}")
    zip_path = RAW_DIR.parent / (KAGGLE_DATASET.split("/")[1] + ".zip")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(RAW_DIR.parent / "kaggle_tmp")
    tmp = RAW_DIR.parent / "kaggle_tmp"
    for folder in tmp.rglob("*"):
        if folder.is_dir() and any(f.suffix.lower() in {".jpg", ".png"}
                                   for f in folder.iterdir() if f.is_file()):
            target = RAW_DIR / folder.name
            target.mkdir(parents=True, exist_ok=True)
            for f in folder.iterdir():
                if f.is_file():
                    shutil.copy(f, target / f"{folder.parent.name}_{f.name}")
    return _existing_counts()


def main() -> None:
    counts = _existing_counts()
    if sum(counts.values()) > 0:
        print("[skip] dataset already present.")
    else:
        try:
            counts = download_from_huggingface()
        except Exception as exc:  # noqa: BLE001
            print(f"[hf] failed: {exc}\n[kaggle] trying fallback ...", file=sys.stderr)
            counts = download_from_kaggle()

    total = sum(counts.values())
    print("\n================ DATASET SUMMARY ================")
    print(f"location : {RAW_DIR}")
    print(f"classes  : {len(counts)}")
    for name, n in counts.items():
        print(f"  {name:<22} {n:>6}  ({n / max(total, 1):.2%})")
    print(f"total    : {total}")
    if counts:
        print("imbalance ratio (max/min): "
              f"{max(counts.values()) / max(min(counts.values()), 1):.1f}")
    print("=================================================")


if __name__ == "__main__":
    main()
