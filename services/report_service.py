"""Report generation service (DB-backed report records + printable views)."""
import uuid
from datetime import datetime, timedelta

from sqlalchemy import func

from models import db, Report, Prediction, Patient, MRIImage, Doctor
from services.prediction_service import CLASS_LABELS

REPORT_TYPES = ["prediction", "patient", "mri", "doctor", "daily", "monthly"]


def _code(prefix="RPT"):
    return f"{prefix}-{datetime.utcnow():%Y%m%d}-{uuid.uuid4().hex[:5].upper()}"


def create_report(title, report_type, user_id, patient_id=None,
                  prediction_id=None, summary="") -> Report:
    report = Report(code=_code(), title=title, report_type=report_type,
                    patient_id=patient_id, prediction_id=prediction_id,
                    generated_by=user_id, summary=summary)
    db.session.add(report)
    db.session.commit()
    return report


def report_payload(report: Report) -> dict:
    """Collect every dataset a printable report template may need."""
    data = {"report": report, "generated_at": datetime.utcnow()}
    if report.report_type == "prediction" and report.prediction:
        data["prediction"] = report.prediction
        data["patient"] = report.prediction.patient
    elif report.report_type == "patient" and report.patient:
        data["patient"] = report.patient
        data["predictions"] = report.patient.predictions
        data["mri_images"] = report.patient.mri_images
    elif report.report_type == "mri":
        data["mri_images"] = MRIImage.query.order_by(MRIImage.uploaded_at.desc()).limit(50).all()
    elif report.report_type == "doctor":
        data["doctors"] = Doctor.query.all()
    elif report.report_type == "daily":
        since = datetime.utcnow() - timedelta(days=1)
        data["predictions"] = Prediction.query.filter(Prediction.created_at >= since).all()
    elif report.report_type == "monthly":
        since = datetime.utcnow() - timedelta(days=30)
        data["predictions"] = Prediction.query.filter(Prediction.created_at >= since).all()
    return data


# ------------------------------------------------------------------- analytics
def analytics_data() -> dict:
    """Aggregations consumed by Chart.js on the analytics & dashboard pages."""
    dist = {label: 0 for label in CLASS_LABELS}
    for label, count in db.session.query(Prediction.result_label,
                                         func.count(Prediction.id)).group_by(Prediction.result_label):
        dist[label] = count

    gender = {"Male": 0, "Female": 0, "Other": 0}
    for g, count in db.session.query(Patient.gender, func.count(Patient.id)).group_by(Patient.gender):
        if g in gender:
            gender[g] = count

    buckets = {"<50": 0, "50-59": 0, "60-69": 0, "70-79": 0, "80+": 0}
    for (age,) in db.session.query(Patient.age).all():
        age = age or 0
        if age < 50:
            buckets["<50"] += 1
        elif age < 60:
            buckets["50-59"] += 1
        elif age < 70:
            buckets["60-69"] += 1
        elif age < 80:
            buckets["70-79"] += 1
        else:
            buckets["80+"] += 1

    months, monthly_preds, monthly_mri = [], [], []
    today = datetime.utcnow().replace(day=1)
    for i in range(5, -1, -1):
        month = (today - timedelta(days=31 * i)).replace(day=1)
        nxt = (month + timedelta(days=31)).replace(day=1)
        months.append(month.strftime("%b %Y"))
        monthly_preds.append(Prediction.query.filter(
            Prediction.created_at >= month, Prediction.created_at < nxt).count())
        monthly_mri.append(MRIImage.query.filter(
            MRIImage.uploaded_at >= month, MRIImage.uploaded_at < nxt).count())

    return {
        "labels": CLASS_LABELS,
        "distribution": [dist[c] for c in CLASS_LABELS],
        "gender_labels": list(gender.keys()),
        "gender_values": list(gender.values()),
        "age_labels": list(buckets.keys()),
        "age_values": list(buckets.values()),
        "months": months,
        "monthly_predictions": monthly_preds,
        "monthly_mri": monthly_mri,
    }
