# Alzheimer MRI deep-learning pipeline

Real end-to-end pipeline: dataset download -> preprocessing -> augmentation ->
two-stage transfer learning -> honest held-out evaluation -> Flask inference.
There is **no random / hardcoded prediction logic anywhere in the app**.

## Files

| File | Purpose |
| --- | --- |
| `config.py` | Paths, image size, batch size, epochs, learning rates, backbone, class map |
| `download_dataset.py` | Downloads the MRI dataset automatically (Hugging Face `Falah/Alzheimer_MRI`, Apache-2.0; Kaggle fallback) |
| `dataset.py` | Deterministic stratified train/val/test split (70/15/15), tf.data pipelines, class weights |
| `preprocess.py` | The single shared image loader used by BOTH training and Flask inference |
| `model.py` | EfficientNetB0 / ResNet50 transfer model + in-graph augmentation + serializable preprocessing layer |
| `train.py` | Stage 1 (frozen backbone) + Stage 2 (fine-tuning), class-weighted, resumable after every epoch |
| `evaluate.py` | Accuracy / precision / recall / F1 / ROC-AUC + confusion matrix and history plots on the TEST split |
| `predict.py` | Loads `models_ml/alzheimer_cnn.keras` once and runs a real forward pass |

Artifacts are written to `models_ml/`:
`alzheimer_cnn.keras`, `labels.json`, `metrics.json`, `history.json`,
`reports/confusion_matrix.png`, `reports/training_history.png`.

## Windows commands (PowerShell or CMD, from the project root)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

REM 1) download the real MRI dataset (~6,400 images, no credentials needed)
python -m ml.download_dataset

REM 2) train (two-stage transfer learning; resumable - just re-run if interrupted)
python -m ml.train

REM 3) evaluate on the held-out test split and write metrics + plots
python -m ml.evaluate

REM 4) run the web app
python app.py
```

Optional single-image check:

```bat
python -m ml.predict path\to\scan.jpg
```

## Tuning (environment variables)

```bat
set ALZ_BACKBONE=ResNet50
set ALZ_IMG_SIZE=224
set ALZ_BATCH_SIZE=32
set ALZ_EPOCHS_S1=8
set ALZ_EPOCHS_S2=12
set ALZ_DATA_DIR=D:\alz_data
```

On a CPU-only machine use `set ALZ_IMG_SIZE=160`; on a GPU keep 224 for the best
accuracy. `python -m ml.train --max-epochs 3` trains a limited budget and
resumes from the saved checkpoint on the next run.

## Honest limitations

* The public dataset ships pre-extracted 2D slices with **no subject IDs**, so
  the split is per-image, not per-subject: some slice-level leakage between
  splits is possible and reported metrics are optimistic relative to a true
  subject-wise split.
* Class imbalance (50:1 between `Non_Demented` and `Moderate_Demented`) is
  handled with class weights, not resampling.
* Clinical-only predictions are an explicitly labelled **rule-based MMSE/CDR
  triage**, not machine learning; hybrid predictions fuse the CNN (0.75) with
  that triage (0.25).
* This is a research/education project and is **not** a medical device.

## Shipped trained model (CPU run)

`models_ml/alzheimer_cnn.keras` in this package was trained here on CPU with
`ALZ_IMG_SIZE=160`, EfficientNetB0, 8 frozen + 12 fine-tuning epochs.
Real held-out TEST metrics (962 images, `models_ml/metrics.json`):
accuracy 0.5676 · macro-precision 0.4538 · macro-recall 0.6026 ·
macro-F1 0.4797 · ROC-AUC (macro OvR) 0.8009.

Because the artifacts were trained at 160px, re-run evaluation with the same size:

```bat
set ALZ_IMG_SIZE=160
python -m ml.evaluate
```

For a stronger model on your GPU machine (Windows):

```bat
python -m ml.download_dataset
set ALZ_IMG_SIZE=224
set ALZ_EPOCHS_S1=15
set ALZ_EPOCHS_S2=25
python -m ml.train
python -m ml.evaluate
python app.py
```
