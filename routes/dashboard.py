"""Role-aware dashboard with KPI widgets, charts, timeline and notifications."""
from datetime import datetime, timedelta

from flask import Blueprint, render_template, session

from models import db, Patient, Doctor, Prediction, MRIImage, ActivityLog, Notification, User
from services.report_service import analytics_data
from utils.decorators import login_required
from utils.helpers import current_user

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def index():
    user = current_user()
    role = user.role_name
    today = datetime.utcnow().date()

    pred_q = Prediction.query
    patient_q = Patient.query
    mri_q = MRIImage.query

    if role == "doctor" and user.doctor:
        pred_q = pred_q.filter_by(doctor_id=user.doctor.id)
        patient_q = patient_q.filter_by(doctor_id=user.doctor.id)

    elif role == "patient":
        pid = user.patient.id if user.patient else -1
        pred_q = pred_q.filter_by(patient_id=pid)
        patient_q = patient_q.filter_by(id=pid)
        mri_q = mri_q.filter_by(patient_id=pid)

    stats = {
        "total_patients": patient_q.count(),
        "total_predictions": pred_q.count(),
        "today_predictions": pred_q.filter(
            Prediction.created_at >= datetime.combine(
                today, datetime.min.time()
            )
        ).count(),
        "mri_uploads": mri_q.count(),
        "total_doctors": Doctor.query.count(),
        "total_users": User.query.count(),
        "high_risk": pred_q.filter_by(risk_level="High").count(),

        "normal_predictions": pred_q.filter_by(
            result_label="Normal"
        ).count(),

        "very_mild_predictions": pred_q.filter_by(
            result_label="Very Mild Dementia"
        ).count(),

        "mild_predictions": pred_q.filter_by(
            result_label="Mild Dementia"
        ).count(),

        "moderate_predictions": pred_q.filter_by(
            result_label="Moderate Dementia"
        ).count(),
    }

    return render_template(
        "dashboard.html",
        stats=stats,
        charts=analytics_data(),
        recent_patients=patient_q.order_by(
            Patient.created_at.desc()
        ).limit(5).all(),
        recent_predictions=pred_q.order_by(
            Prediction.created_at.desc()
        ).limit(6).all(),
        timeline=ActivityLog.query.order_by(
            ActivityLog.created_at.desc()
        ).limit(7).all(),
        notifications=Notification.query.filter_by(
            user_id=user.id
        ).order_by(
            Notification.created_at.desc()
        ).limit(5).all(),
        previous_login=session.get("previous_login"),
    )