"""
Dataset discovery, validation, deterministic stratified splitting and
tf.data pipeline construction.

NOTE on leakage: the public Alzheimer MRI datasets ship anonymised slices
without subject identifiers, so a subject-wise split is not possible. The
split is therefore stratified per image and deterministic (SEED); this is
documented as a known limitation in ml/README.md.
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image

from ml.config import (BATCH_SIZE, CLASS_NAME_MAP, IMG_SIZE, RAW_DIR, SEED,
                       SPLIT_FILE, TRAIN_RATIO, VAL_RATIO)

VALID_EXT = {".png", ".jpg", ".jpeg"}


def discover() -> dict[str, list[Path]]:
    """Return {raw_class_folder: [image paths]} after validating every file."""
    data: dict[str, list[Path]] = {}
    corrupt = 0
    for folder in sorted(p for p in RAW_DIR.iterdir() if p.is_dir()):
        files = []
        for f in sorted(folder.iterdir()):
            if f.suffix.lower() not in VALID_EXT:
                continue
            try:
                with Image.open(f) as im:
                    im.verify()
                files.append(f)
            except Exception:  # noqa: BLE001
                corrupt += 1
        if files:
            data[folder.name] = files
    if corrupt:
        print(f"[dataset] skipped {corrupt} unreadable files")
    if not data:
        raise RuntimeError(f"No images in {RAW_DIR}. Run: python -m ml.download_dataset")
    return data


def class_labels(raw_names: list[str]) -> list[str]:
    """Map raw folder names to UI labels, ordered by clinical severity."""
    order = ["Normal", "Very Mild Dementia", "Mild Dementia", "Moderate Dementia"]
    mapped = [CLASS_NAME_MAP.get(n, n) for n in raw_names]
    known = [c for c in order if c in mapped]
    extra = [c for c in mapped if c not in order]
    return known + extra


def build_splits(force: bool = False) -> dict:
    if SPLIT_FILE.exists() and not force:
        return json.loads(SPLIT_FILE.read_text())

    data = discover()
    labels = class_labels(list(data.keys()))
    label_index = {c: i for i, c in enumerate(labels)}

    rng = random.Random(SEED)
    splits = defaultdict(list)
    for raw, files in data.items():
        label = CLASS_NAME_MAP.get(raw, raw)
        paths = sorted(str(f) for f in files)
        rng.shuffle(paths)
        n = len(paths)
        n_train, n_val = int(n * TRAIN_RATIO), int(n * VAL_RATIO)
        parts = {"train": paths[:n_train],
                 "val": paths[n_train:n_train + n_val],
                 "test": paths[n_train + n_val:]}
        for split, items in parts.items():
            splits[split].extend([[p, label_index[label]] for p in items])

    for split in splits:
        rng.shuffle(splits[split])

    payload = {"labels": labels, "splits": dict(splits)}
    SPLIT_FILE.write_text(json.dumps(payload))
    return payload


def class_weights(split_items, n_classes: int) -> dict[int, float]:
    counts = Counter(int(y) for _, y in split_items)
    total = sum(counts.values())
    return {i: total / (n_classes * max(counts.get(i, 0), 1)) for i in range(n_classes)}


def _decode(path, label):
    img = tf.io.read_file(path)
    img = tf.io.decode_image(img, channels=3, expand_animations=False)
    img = tf.image.resize(img, (IMG_SIZE, IMG_SIZE), method="bilinear")
    img = tf.cast(img, tf.float32)
    img.set_shape((IMG_SIZE, IMG_SIZE, 3))
    return img, label


def make_dataset(items, training: bool, batch_size: int = BATCH_SIZE) -> tf.data.Dataset:
    paths = [p for p, _ in items]
    labels = np.array([int(y) for _, y in items], dtype="int32")
    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if training:
        ds = ds.shuffle(min(len(paths), 4096), seed=SEED, reshuffle_each_iteration=True)
    ds = ds.map(_decode, num_parallel_calls=tf.data.AUTOTUNE)
    return ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)


def summary() -> None:
    payload = build_splits()
    labels = payload["labels"]
    print("labels:", labels)
    for split, items in payload["splits"].items():
        c = Counter(labels[int(y)] for _, y in items)
        print(f"{split:<6} n={len(items):<6} {dict(c)}")


if __name__ == "__main__":
    summary()
