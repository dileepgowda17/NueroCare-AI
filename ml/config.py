"""Central configuration for the real Alzheimer MRI deep-learning pipeline."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = Path(os.environ.get("ALZ_DATA_DIR", BASE_DIR / "data"))
RAW_DIR = DATA_DIR / "raw"           # raw downloaded dataset (class sub-folders)
SPLIT_FILE = DATA_DIR / "splits.json"

ARTIFACTS_DIR = BASE_DIR / "models_ml"
MODEL_PATH = ARTIFACTS_DIR / "alzheimer_cnn.keras"
LABELS_PATH = ARTIFACTS_DIR / "labels.json"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
HISTORY_PATH = ARTIFACTS_DIR / "history.json"
STATE_PATH = ARTIFACTS_DIR / "train_state.json"
REPORTS_DIR = ARTIFACTS_DIR / "reports"

# ------------------------------------------------------------------ hyper-params
BACKBONE = os.environ.get("ALZ_BACKBONE", "EfficientNetB0")  # or ResNet50
IMG_SIZE = int(os.environ.get("ALZ_IMG_SIZE", 224))
BATCH_SIZE = int(os.environ.get("ALZ_BATCH_SIZE", 32))
EPOCHS_STAGE1 = int(os.environ.get("ALZ_EPOCHS_S1", 8))
EPOCHS_STAGE2 = int(os.environ.get("ALZ_EPOCHS_S2", 6))
LR_STAGE1 = float(os.environ.get("ALZ_LR1", 1e-3))
LR_STAGE2 = float(os.environ.get("ALZ_LR2", 1e-5))
UNFREEZE_LAST = int(os.environ.get("ALZ_UNFREEZE", 40))
SEED = 42

TRAIN_RATIO, VAL_RATIO, TEST_RATIO = 0.70, 0.15, 0.15

# Raw dataset folder names -> clinical labels shown in the Flask UI.
CLASS_NAME_MAP = {
    "Non_Demented": "Normal",
    "NonDemented": "Normal",
    "Very_Mild_Demented": "Very Mild Dementia",
    "VeryMildDemented": "Very Mild Dementia",
    "Mild_Demented": "Mild Dementia",
    "MildDemented": "Mild Dementia",
    "Moderate_Demented": "Moderate Dementia",
    "ModerateDemented": "Moderate Dementia",
}

for _d in (DATA_DIR, RAW_DIR, ARTIFACTS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
