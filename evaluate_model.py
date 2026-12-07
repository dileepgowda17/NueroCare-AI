
"""
NeuroCare AI - Alzheimer MRI Model Evaluation
Evaluates the existing saved model using the exact test split.
Does not modify the model, dataset, database, or Flask application.
"""

import json
from pathlib import Path
from collections import Counter

import numpy as np
import tensorflow as tf
import keras

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    balanced_accuracy_score
)

from PIL import Image

from ml.model import BackbonePreprocess


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models_ml" / "alzheimer_cnn.keras"
SPLIT_PATH = BASE_DIR / "data" / "splits.json"


# --------------------------------------------------
# LOAD SAVED MODEL
# --------------------------------------------------

print("\nLoading trained Alzheimer MRI model...")

model = keras.models.load_model(
    MODEL_PATH,
    custom_objects={
        "BackbonePreprocess": BackbonePreprocess,
        "alz>BackbonePreprocess": BackbonePreprocess
    },
    compile=False
)

IMG_SIZE = int(model.input_shape[1])
print("Model loaded successfully.")
print("Expected image size:", IMG_SIZE)
print("Model output classes:", model.output_shape[-1])


# --------------------------------------------------
# LOAD ORIGINAL DATASET SPLIT
# --------------------------------------------------

print("\nLoading original dataset test split...")

with open(SPLIT_PATH, "r", encoding="utf-8") as file:
    split_data = json.load(file)

class_names = split_data["labels"]
test_items = split_data["splits"]["test"]

print("Class labels:", class_names)
print("Total test images:", len(test_items))


# --------------------------------------------------
# LOAD AND PREPARE TEST IMAGES
# --------------------------------------------------

print("\nPreparing test images...")

images = []
true_labels = []

for index, (image_path, label) in enumerate(test_items):

    image_path = Path(image_path)

    # Resolve old absolute paths using the relative path
    # beginning at the data directory.
    if not image_path.exists():
        parts = image_path.parts
        try:
            data_index = parts.index("data")
            image_path = BASE_DIR.joinpath(*parts[data_index:])
        except ValueError:
            image_path = BASE_DIR / image_path.name

    if not image_path.exists():
        raise FileNotFoundError(
            f"Test image not found: {image_path}"
        )

    with Image.open(image_path) as image:
        image = image.convert("RGB")
        image = image.resize(
            (IMG_SIZE, IMG_SIZE),
            Image.Resampling.BILINEAR
        )

        image_array = np.asarray(image, dtype=np.float32)

    images.append(image_array)
    true_labels.append(int(label))

    if (index + 1) % 100 == 0:
        print(f"Prepared {index + 1}/{len(test_items)} images")

X_test = np.asarray(images, dtype=np.float32)
y_true = np.asarray(true_labels, dtype=np.int32)

print("\nTest data preparation completed.")
print("X_test shape:", X_test.shape)
print("y_true shape:", y_true.shape)


# --------------------------------------------------
# MODEL PREDICTION
# --------------------------------------------------

print("\nRunning model predictions...")

predictions = model.predict(
    X_test,
    batch_size=16,
    verbose=1
)

y_pred = np.argmax(predictions, axis=1)


# --------------------------------------------------
# EVALUATION METRICS
# --------------------------------------------------

accuracy = accuracy_score(y_true, y_pred)

balanced_accuracy = balanced_accuracy_score(
    y_true,
    y_pred
)

print("\n" + "=" * 65)
print("       NEUROCARE AI - MODEL EVALUATION RESULTS")
print("=" * 65)

print(f"\nTotal test images : {len(y_true)}")
print(f"Accuracy          : {accuracy * 100:.2f}%")
print(f"Balanced Accuracy : {balanced_accuracy * 100:.2f}%")

print("\nCLASSIFICATION REPORT")
print("-" * 65)

print(
    classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
        target_names=class_names,
        zero_division=0,
        digits=4
    )
)


# --------------------------------------------------
# CONFUSION MATRIX
# --------------------------------------------------

cm = confusion_matrix(
    y_true,
    y_pred,
    labels=list(range(len(class_names)))
)

print("\nCONFUSION MATRIX")
print("-" * 65)

print("Rows = Actual classes")
print("Columns = Predicted classes")
print()

print(" " * 23 + " ".join(f"{name[:8]:>10}" for name in class_names))

for name, row in zip(class_names, cm):
    print(f"{name[:20]:<22}", end="")
    for value in row:
        print(f"{value:>10}", end="")
    print()


# --------------------------------------------------
# PER-CLASS TEST IMAGE COUNTS
# --------------------------------------------------

print("\nTEST DATA CLASS DISTRIBUTION")
print("-" * 65)

counts = Counter(y_true)

for index, name in enumerate(class_names):
    print(f"{name:<25}: {counts.get(index, 0)}")


# --------------------------------------------------
# COMPLETED
# --------------------------------------------------

print("\n" + "=" * 65)
print("MODEL EVALUATION COMPLETED SUCCESSFULLY")
print("=" * 65)

print("\nNote:")
print("These metrics are calculated from the saved model")
print("using the test split stored in data/splits.json.")
print("No model training or application files were changed.")
