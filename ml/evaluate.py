"""Honest evaluation on the held-out TEST split (never seen during training)."""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import seaborn as sns  # noqa: E402
from sklearn.metrics import (accuracy_score, classification_report,  # noqa: E402
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
import keras  # noqa: E402

import ml.model  # noqa: F401,E402  (registers the custom BackbonePreprocess layer)
from ml.config import HISTORY_PATH, METRICS_PATH, MODEL_PATH, REPORTS_DIR  # noqa: E402
from ml.dataset import build_splits, make_dataset  # noqa: E402


def evaluate(model=None, split: str = "test") -> dict:
    payload = build_splits()
    labels = payload["labels"]
    items = payload["splits"][split]
    ds = make_dataset(items, training=False)

    model = model or keras.models.load_model(MODEL_PATH)
    probs = model.predict(ds, verbose=0)
    y_true = np.array([int(y) for _, y in items])
    y_pred = probs.argmax(axis=1)

    try:
        auc = float(roc_auc_score(y_true, probs, multi_class="ovr", average="macro"))
    except ValueError:
        auc = None

    metrics = {
        "split": split,
        "n_samples": int(len(y_true)),
        "labels": labels,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro",
                                                 zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro",
                                           zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "roc_auc_macro_ovr": auc,
        "per_class": classification_report(y_true, y_pred, target_names=labels,
                                           output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }

    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    print(classification_report(y_true, y_pred, target_names=labels, zero_division=0))
    print("accuracy:", round(metrics["accuracy"], 4),
          "| macro-F1:", round(metrics["f1_macro"], 4), "| ROC-AUC:", auc)

    cm = np.array(metrics["confusion_matrix"])
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=labels, yticklabels=labels)
    plt.xlabel("Predicted"); plt.ylabel("True"); plt.title(f"Confusion matrix ({split})")
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "confusion_matrix.png", dpi=130)
    plt.close()

    if HISTORY_PATH.exists():
        hist = json.loads(HISTORY_PATH.read_text())
        plt.figure(figsize=(10, 4))
        plt.subplot(1, 2, 1)
        plt.plot(hist.get("accuracy", []), label="train")
        plt.plot(hist.get("val_accuracy", []), label="val")
        plt.title("Accuracy"); plt.xlabel("epoch"); plt.legend()
        plt.subplot(1, 2, 2)
        plt.plot(hist.get("loss", []), label="train")
        plt.plot(hist.get("val_loss", []), label="val")
        plt.title("Loss"); plt.xlabel("epoch"); plt.legend()
        plt.tight_layout()
        plt.savefig(REPORTS_DIR / "training_history.png", dpi=130)
        plt.close()

    return metrics


if __name__ == "__main__":
    evaluate()
