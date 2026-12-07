"""Patient module: CRUD, search, pagination, profile with full medical history."""

from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, abort
)

from models import db, Patient, Doctor, Prediction, MRIImage, ClinicalData
from utils.decorators import login_required, staff_required
from utils.helpers import current_user, log_activity, paginate, delete_upload
from utils.validators import validate_patient_form, clean


patients_bp = Blueprint("patients", __name__, url_prefix="/patients")


def _next_code():
    return f"PT-{1001 + Patient.query.count()}"


@patients_bp.route("/")
@staff_required
def list_patients():
    q = clean(request.args.get("q"), 80)
    gender = clean(request.args.get("gender"), 10)

    query = Patient.query
    user = current_user()

    # Doctors can see only their own patients
    if user.role_name == "doctor" and user.doctor:
        query = query.filter_by(doctor_id=user.doctor.id)

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Patient.full_name.ilike(like),
                Patient.code.ilike(like),
                Patient.phone.ilike(like),
                Patient.email.ilike(like)
            )
        )

    if gender in ("Male", "Female", "Other"):
        query = query.filter_by(gender=gender)

    page = paginate(
        query.order_by(Patient.created_at.desc())
    )

    return render_template(
        "patients/list.html",
        page=page,
        q=q,
        gender=gender
    )


@patients_bp.route("/new", methods=["GET", "POST"])
@staff_required
def create_patient():

    user = current_user()

    # Admin can assign a patient to any doctor.
    # Doctor can only create a patient under their own account.
    doctors = (
        Doctor.query.all()
        if user.role_name == "admin"
        else [user.doctor]
    )

    if request.method == "POST":

        data, errors = validate_patient_form(request.form)

        if errors:
            for e in errors:
                flash(e, "danger")

            return render_template(
                "patients/form.html",
                patient=None,
                form=data,
                doctors=doctors,
                mode="Register"
            )

        # Doctor-created patients are always assigned
        # to the currently logged-in doctor.
        if user.role_name == "doctor":
            doctor_id = user.doctor.id
        else:
            doctor_id = request.form.get("doctor_id", type=int)

        patient = Patient(
            code=_next_code(),
            doctor_id=doctor_id,
            **data
        )

        db.session.add(patient)
        db.session.commit()

        log_activity(
            "Patient Created",
            f"{patient.code} - {patient.full_name}"
        )

        flash(
            f"Patient {patient.full_name} registered as {patient.code}.",
            "success"
        )

        return redirect(
            url_for(
                "patients.view_patient",
                patient_id=patient.id
            )
        )

    return render_template(
        "patients/form.html",
        patient=None,
        form={},
        doctors=doctors,
        mode="Register"
    )


@patients_bp.route("/<int:patient_id>")
@login_required
def view_patient(patient_id):

    patient = db.get_or_404(Patient, patient_id)
    user = current_user()

    # Patient can only view their own profile.
    if user.role_name == "patient" and (
        not user.patient or user.patient.id != patient.id
    ):
        abort(403)

    # Doctor can only view patients assigned to that doctor.
    if user.role_name == "doctor" and (
        not user.doctor or patient.doctor_id != user.doctor.id
    ):
        abort(403)

    return render_template(
        "patients/profile.html",
        patient=patient,

        predictions=(
            Prediction.query
            .filter_by(patient_id=patient.id)
            .order_by(Prediction.created_at.desc())
            .all()
        ),

        mri_images=(
            MRIImage.query
            .filter_by(patient_id=patient.id)
            .order_by(MRIImage.uploaded_at.desc())
            .all()
        ),

        clinical=(
            ClinicalData.query
            .filter_by(patient_id=patient.id)
            .order_by(ClinicalData.created_at.desc())
            .all()
        )
    )


@patients_bp.route("/<int:patient_id>/edit", methods=["GET", "POST"])
@staff_required
def edit_patient(patient_id):

    patient = db.get_or_404(Patient, patient_id)
    user = current_user()

    # Doctor can edit only their own patients.
    if user.role_name == "doctor" and (
        not user.doctor or patient.doctor_id != user.doctor.id
    ):
        abort(403)

    # Admin can see all doctors.
    # Doctor sees only themselves.
    doctors = (
        Doctor.query.all()
        if user.role_name == "admin"
        else [user.doctor]
    )

    if request.method == "POST":

        data, errors = validate_patient_form(request.form)

        if errors:
            for e in errors:
                flash(e, "danger")

            return render_template(
                "patients/form.html",
                patient=patient,
                form=data,
                doctors=doctors,
                mode="Edit"
            )

        for key, value in data.items():
            setattr(patient, key, value)

        # A doctor cannot transfer their patient to another doctor.
        if user.role_name == "doctor":
            patient.doctor_id = user.doctor.id

        # Admin can reassign patients.
        else:
            doctor_id = request.form.get("doctor_id", type=int)

            if doctor_id:
                patient.doctor_id = doctor_id

        db.session.commit()

        log_activity(
            "Patient Updated",
            f"{patient.code} - {patient.full_name}"
        )

        flash(
            "Patient details updated.",
            "success"
        )

        return redirect(
            url_for(
                "patients.view_patient",
                patient_id=patient.id
            )
        )

    form = {
        c.name: getattr(patient, c.name)
        for c in Patient.__table__.columns
    }

    return render_template(
        "patients/form.html",
        patient=patient,
        form=form,
        doctors=doctors,
        mode="Edit"
    )


@patients_bp.route("/<int:patient_id>/delete", methods=["POST"])
@staff_required
def delete_patient(patient_id):

    patient = db.get_or_404(Patient, patient_id)
    user = current_user()

    # Doctor can delete only their own patients.
    if user.role_name == "doctor" and (
        not user.doctor or patient.doctor_id != user.doctor.id
    ):
        abort(403)

    for image in patient.mri_images:
        delete_upload(image.filename)

    label = f"{patient.code} - {patient.full_name}"

    db.session.delete(patient)
    db.session.commit()

    log_activity(
        "Patient Deleted",
        label
    )

    flash(
        f"Patient {label} deleted along with related records.",
        "success"
    )

    return redirect(
        url_for("patients.list_patients")
    )