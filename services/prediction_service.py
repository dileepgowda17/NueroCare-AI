"""
====================================================================
 PREDICTION SERVICE  (REAL DEEP-LEARNING INFERENCE)
====================================================================

MRI predictions are produced by a trained CNN (transfer learning on
EfficientNetB0 / ResNet50) living in `ml/`. There is no random,
hardcoded or simulated output anywhere in this module.

Public contract (unchanged, so routes/templates keep working)
------------------------------------------------------------
CLASS_LABELS                          -> list[str]
predict_from_mri(image_path)          -> PredictionResult
predict_from_clinical(features)       -> PredictionResult   (rule-based triage)
predict_hybrid(features, image_path)  -> PredictionResult   (CNN + clinical)
model_status()                        -> dict with real test metrics

Clinical-only scoring is an explicitly labelled *rule-based triage score*
(MMSE / CDR thresholds from the literature), NOT a machine-learning model,
because no clinical tabular dataset ships with this project. The MRI path is
the machine-learning path.
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field

from ml import predict as ml_predict
from ml.predict import ModelNotTrained

CLASS_LABELS = ["Normal", "Very Mild Dementia", "Mild Dementia", "Moderate Dementia"]

RISK_BY_LABEL = {
    "Normal": "Low",
    "Very Mild Dementia": "Moderate",
    "Mild Dementia": "High",
    "Moderate Dementia": "High",
}

RECOMMENDATIONS = {
    "Normal": ("No indication of dementia in the supplied data. Maintain an active "
               "lifestyle, a Mediterranean-style diet and schedule a routine "
               "cognitive screening in 12 months."),
    "Very Mild Dementia": ("Early cognitive changes suggested. Recommend a detailed "
                           "neuropsychological assessment, vitamin B12/thyroid panel "
                           "and a follow-up MMSE in 3 months."),
    "Mild Dementia": ("Findings consistent with mild dementia. Refer to a neurologist, "
                      "begin caregiver counselling, review medication and repeat "
                      "structural MRI in 6 months."),
    "Moderate Dementia": ("Findings consistent with moderate dementia. Immediate "
                          "specialist referral, daily-living support plan and family "
                          "counselling are advised."),
}


def _model_version() -> str:
    info = ml_predict.model_info()
    backbone = info.get("backbone", "cnn")
    acc = (info.get("test_metrics") or {}).get("accuracy")
    return f"{backbone}-tl" + (f"-acc{acc * 100:.1f}" if acc else "")


@dataclass
class PredictionResult:
    label: str
    confidence: float
    risk_level: str
    probabilities: dict = field(default_factory=dict)
    recommendation: str = ""
    model_version: str = "untrained"
    source: str = "mri"

    def to_dict(self) -> dict:
        return asdict(self)


def _result(label: str, confidence: float, probs: dict, source: str,
            version: str) -> PredictionResult:
    return PredictionResult(
        label=label,
        confidence=round(float(confidence), 2),
        risk_level=RISK_BY_LABEL.get(label, "Moderate"),
        probabilities={c: round(float(probs.get(c, 0.0)), 2) for c in CLASS_LABELS},
        recommendation=RECOMMENDATIONS.get(label, ""),
        model_version=version,
        source=source,
    )


def model_status() -> dict:
    """Real model metadata + honest held-out test metrics (or availability=False)."""
    return ml_predict.model_info()


def resolve_upload_path(filename: str) -> str:
    """Map a stored MRI filename to an absolute path inside the uploads folder."""
    if os.path.isabs(filename) and os.path.exists(filename):
        return filename
    try:
        from flask import current_app
        folder = current_app.config["UPLOAD_FOLDER"]
    except Exception:  # noqa: BLE001  - allow use outside an app context
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "uploads")
    return os.path.join(folder, filename)


# ------------------------------------------------------------------- public API
def predict_from_mri(image_path: str | None = None) -> PredictionResult:
    """Real CNN forward pass on a stored MRI scan."""
    if not image_path:
        raise ValueError("An MRI image is required for an MRI-based prediction.")
    path = resolve_upload_path(image_path)
    if not os.path.exists(path):
        raise FileNotFoundError(f"MRI file not found: {path}")
    out = ml_predict.predict_image(path)
    return _result(out["label"], out["confidence"], out["probabilities"],
                   "mri", _model_version())


def predict_from_clinical(features: dict) -> PredictionResult:
    """
    Rule-based clinical triage score (NOT machine learning).

    Uses published MMSE / CDR staging thresholds; probabilities are a
    transparent, deterministic distribution around the staged label.
    """
    f = features or {}
    mmse, cdr = f.get("mmse"), f.get("cdr")

    if cdr is not None:
        label = ("Normal" if cdr == 0 else "Very Mild Dementia" if cdr <= 0.5
                 else "Mild Dementia" if cdr <= 1 else "Moderate Dementia")
        margin = 0.80
    elif mmse is not None:
        label = ("Normal" if mmse >= 27 else "Very Mild Dementia" if mmse >= 24
                 else "Mild Dementia" if mmse >= 19 else "Moderate Dementia")
        margin = 0.70
    else:
        raise ValueError("Clinical triage needs at least an MMSE or CDR value.")

    i = CLASS_LABELS.index(label)
    probs = {}
    for j, c in enumerate(CLASS_LABELS):
        d = abs(i - j)
        probs[c] = margin * 100 if d == 0 else (1 - margin) * 100 / max(
            len(CLASS_LABELS) - 1, 1) * (1.5 if d == 1 else 0.75)
    total = sum(probs.values())
    probs = {c: v / total * 100 for c, v in probs.items()}
    return _result(label, probs[label], probs, "clinical", "clinical-rule-based-v1")


def predict_hybrid(features: dict | None = None,
                   image_path: str | None = None) -> PredictionResult:
    """
    CNN probabilities (weight 0.75) fused with the clinical triage distribution
    (weight 0.25). Falls back to whichever signal is available.
    """
    mri = clinical = None
    if image_path:
        try:
            mri = predict_from_mri(image_path)
        except (ModelNotTrained, FileNotFoundError, ValueError):
            mri = None
    if features:
        try:
            clinical = predict_from_clinical(features)
        except ValueError:
            clinical = None

    if mri and not clinical:
        return mri
    if clinical and not mri:
        return clinical
    if not mri and not clinical:
        raise ValueError("Neither a usable MRI scan nor clinical values were supplied.")

    fused = {c: 0.75 * mri.probabilities.get(c, 0.0) +
                0.25 * clinical.probabilities.get(c, 0.0) for c in CLASS_LABELS}
    label = max(fused, key=fused.get)
    return _result(label, fused[label], fused, "hybrid",
                   f"hybrid({_model_version()}+clinical-rule-based-v1)")
