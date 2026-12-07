"""
Prediction module.

The routes here never contain prediction logic - they only collect validated
input, call `services.prediction_service` (real EfficientNetB0 CNN for MRI,
rule-based triage for clinical values), and persist the result.
"""
import json

from flask import (Blueprint, render_template, request, redirect, url_for, flash,
                   abort)

from models import db, Patient, ClinicalData, Prediction, MRIImage
from services import prediction_service
from utils.decorators import login_required, staff_required
from utils.helpers import current_user, log_activity, paginate, notify
from utils.validators import validate_clinical_form, clean

prediction_bp = Blueprint("prediction", __name__, url_prefix="/prediction")


def _persist(patient, result, clinical_id=None, mri_id=None):
    user = current_user()
    prediction = Prediction(
        patient_id=patient.id,
        doctor_id=user.doctor.id if user.doctor else patient.doctor_id,
        clinical_data_id=clinical_id, mri_image_id=mri_id,
        source=result.source, result_label=result.label, confidence=result.confidence,
        risk_level=result.risk_level, probabilities=json.dumps(result.probabilities),
        recommendation=result.recommendation, model_version=result.model_version)
    db.session.add(prediction)
    db.session.commit()
    log_activity("Prediction Generated",
                 f"{patient.code}: {result.label} ({result.confidence}%)")
    if patient.user_id:
        notify(patient.user_id, "New prediction available",
               f"Result: {result.label} ({result.confidence}%)", "fa-notes-medical")
    return prediction


@prediction_bp.route("/clinical", methods=["GET", "POST"])
@staff_required
def clinical():
    user = current_user()
    patients = (Patient.query.filter_by(doctor_id=user.doctor.id).all()
                if user.role_name == "doctor" and user.doctor else Patient.query.all())
    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        patient = db.session.get(Patient, patient_id) if patient_id else None
        data, errors = validate_clinical_form(request.form)
        if not patient:
            errors.insert(0, "Please select a registered patient.")
        mri_id = request.form.get("mri_image_id", type=int)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("prediction/clinical.html", patients=patients,
                                   form=request.form, selected=patient_id)

        record = ClinicalData(patient_id=patient.id, recorded_by=user.id, **data)
        db.session.add(record)
        db.session.commit()

        # ---- single integration point for the AI model ----
        try:
            if mri_id:
                mri = db.session.get(MRIImage, mri_id)
                result = prediction_service.predict_hybrid(
                    data, image_path=mri.filename if mri else None)
            else:
                result = prediction_service.predict_from_clinical(data)
        except prediction_service.ModelNotTrained:
            flash("The MRI model is not trained yet. Run `python -m ml.train` first.",
                  "warning")
            return redirect(url_for("prediction.clinical"))
        except (FileNotFoundError, ValueError) as exc:
            flash(str(exc), "danger")
            return redirect(url_for("prediction.clinical"))

        prediction = _persist(patient, result, clinical_id=record.id, mri_id=mri_id or None)
        flash("Prediction generated successfully.", "success")
        return redirect(url_for("prediction.result", prediction_id=prediction.id))
    return render_template("prediction/clinical.html", patients=patients,
                           form={}, selected=request.args.get("patient_id", type=int))


@prediction_bp.route("/mri/<int:image_id>", methods=["POST"])
@staff_required
def from_mri(image_id):
    """Run the trained CNN classifier on a stored scan."""
    image = db.get_or_404(MRIImage, image_id)
    try:
        result = prediction_service.predict_from_mri(image.filename)
    except prediction_service.ModelNotTrained:
        flash("The MRI model is not trained yet. Run `python -m ml.train` first.",
              "warning")
        return redirect(url_for("mri.view_image", image_id=image.id))
    except (FileNotFoundError, ValueError) as exc:
        flash(str(exc), "danger")
        return redirect(url_for("mri.view_image", image_id=image.id))
    prediction = _persist(image.patient, result, mri_id=image.id)
    flash("MRI-based prediction generated.", "success")
    return redirect(url_for("prediction.result", prediction_id=prediction.id))


@prediction_bp.route("/result/<int:prediction_id>")
@login_required
def result(prediction_id):
    prediction = db.get_or_404(Prediction, prediction_id)
    user = current_user()
    if user.role_name == "patient" and (not user.patient or
                                        user.patient.id != prediction.patient_id):
        abort(403)
    from ml import predict as ml_predict
    return render_template("prediction/result.html", prediction=prediction,
                           labels=prediction_service.CLASS_LABELS,
                           model_info=ml_predict.model_info())


@prediction_bp.route("/history")
@login_required
def history():
    user = current_user()
    q = clean(request.args.get("q"), 80)
    label = clean(request.args.get("label"), 40)
    risk = clean(request.args.get("risk"), 20)
    query = Prediction.query.join(Prediction.patient)
    if user.role_name == "patient":
        query = query.filter(Prediction.patient_id == (user.patient.id if user.patient else -1))
    elif user.role_name == "doctor" and user.doctor:
        query = query.filter(Prediction.doctor_id == user.doctor.id)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Patient.full_name.ilike(like), Patient.code.ilike(like)))
    if label:
        query = query.filter(Prediction.result_label == label)
    if risk:
        query = query.filter(Prediction.risk_level == risk)
    return render_template("prediction/history.html",
                           page=paginate(query.order_by(Prediction.created_at.desc())),
                           q=q, label=label, risk=risk,
                           labels=prediction_service.CLASS_LABELS)


@prediction_bp.route("/<int:prediction_id>/delete", methods=["POST"])
@staff_required
def delete(prediction_id):
    prediction = db.get_or_404(Prediction, prediction_id)
    db.session.delete(prediction)
    db.session.commit()
    log_activity("Prediction Deleted", f"#{prediction_id}")
    flash("Prediction record deleted.", "success")
    return redirect(url_for("prediction.history"))
