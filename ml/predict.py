"""
Inference entry point used by the Flask app.

The trained Keras model is loaded lazily once per process and reused.
Preprocessing is the SAME code path as training (ml.preprocess).
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

import numpy as np

from ml.config import IMG_SIZE, LABELS_PATH, METRICS_PATH, MODEL_PATH
from ml.preprocess import load_image_array

_model = None
_labels: list[str] | None = None
_img_size: int | None = None
_lock = threading.Lock()


class ModelNotTrained(RuntimeError):
    """Raised when no trained model artifact exists yet."""


def model_available() -> bool:
    return MODEL_PATH.exists() and LABELS_PATH.exists()


def model_info() -> dict:
    info = {"available": model_available(), "model_path": str(MODEL_PATH)}
    if LABELS_PATH.exists():
        info.update(json.loads(LABELS_PATH.read_text()))
    if METRICS_PATH.exists():
        m = json.loads(METRICS_PATH.read_text())
        info["test_metrics"] = {k: m[k] for k in
                               ("accuracy", "precision_macro", "recall_macro",
                                "f1_macro", "roc_auc_macro_ovr", "n_samples")
                               if k in m}
    return info


def load():
    global _model, _labels, _img_size
    if _model is None:
        with _lock:
            if _model is None:
                if not model_available():
                    raise ModelNotTrained(
                        "No trained model found. Run: python -m ml.download_dataset "
                        "then python -m ml.train")
                import keras
                import ml.model  # registers custom layers for deserialization
                _model = keras.models.load_model(MODEL_PATH)
                meta = json.loads(LABELS_PATH.read_text())
                _labels = meta["labels"]
                # the image size the model was actually trained with
                _img_size = int(meta.get("img_size") or IMG_SIZE)
    return _model, _labels, _img_size


def predict_image(image_path: str | Path) -> dict:
    """Return {'label', 'confidence', 'probabilities'} from a real forward pass."""
    import time

    total_start = time.perf_counter()

    model, labels, img_size = load()
    load_end = time.perf_counter()

    arr = load_image_array(image_path, img_size)[None, ...]
    preprocess_end = time.perf_counter()

    probs = model.predict(arr, verbose=0)[0].astype(float)
    predict_end = time.perf_counter()

    idx = int(np.argmax(probs))

    result = {
        "label": labels[idx],
        "confidence": round(float(probs[idx]) * 100, 2),
        "probabilities": {
            labels[i]: round(float(p) * 100, 2)
            for i, p in enumerate(probs)
        },
    }

    end = time.perf_counter()

    print("\n========== MRI TIMING ==========")
    print(f"Model load/check : {load_end - total_start:.4f} sec")
    print(f"Preprocessing    : {preprocess_end - load_end:.4f} sec")
    print(f"AI prediction    : {predict_end - preprocess_end:.4f} sec")
    print(f"Post processing  : {end - predict_end:.4f} sec")
    print(f"TOTAL            : {end - total_start:.4f} sec")
    print("================================\n")

    return result
