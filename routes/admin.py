"""Admin panel: users, clinical data, activity logs, notifications, settings."""
from flask import Blueprint, render_template, request, redirect, url_for, flash

from models import (db, User, Role, Patient, Doctor, Prediction, MRIImage,
                    ClinicalData, ActivityLog, Notification, Setting, Feedback,
                    EducationArticle)
from utils.decorators import login_required, admin_required
from utils.helpers import current_user, log_activity, paginate
from utils.validators import clean, validate_email, validate_password

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def index():
    counts = {
        "users": User.query.count(), "doctors": Doctor.query.count(),
        "patients": Patient.query.count(), "predictions": Prediction.query.count(),
        "mri": MRIImage.query.count(), "clinical": ClinicalData.query.count(),
        "feedback": Feedback.query.count(), "articles": EducationArticle.query.count(),
        "logs": ActivityLog.query.count(),
    }
    return render_template("admin/index.html", counts=counts,
                           logs=ActivityLog.query.order_by(
                               ActivityLog.created_at.desc()).limit(8).all())


@admin_bp.route("/users")
@admin_required
def users():
    q = clean(request.args.get("q"), 80)
    role = clean(request.args.get("role"), 20)
    query = User.query.join(User.role)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(User.full_name.ilike(like), User.email.ilike(like)))
    if role in ("admin", "doctor", "patient"):
        query = query.filter(Role.name == role)
    return render_template("admin/users.html",
                           page=paginate(query.order_by(User.id.desc())), q=q, role=role)


@admin_bp.route("/users/new", methods=["GET", "POST"])
@admin_required
def create_user():
    roles = Role.query.all()

    # Existing records for account linking
    patients = Patient.query.order_by(Patient.full_name.asc()).all()
    doctors = Doctor.query.all()

    if request.method == "POST":
        data = {
            "full_name": clean(request.form.get("full_name"), 120),
            "email": clean(request.form.get("email"), 150).lower(),
            "phone": clean(request.form.get("phone"), 20)
        }

        password = request.form.get("password") or ""
        role_id = request.form.get("role_id", type=int)

        patient_id = request.form.get("patient_id", type=int)
        doctor_id = request.form.get("doctor_id", type=int)

        errors = []

        if len(data["full_name"]) < 3:
            errors.append("Name must be at least 3 characters.")

        if not validate_email(data["email"]):
            errors.append("Email is not valid.")

        pw = validate_password(password)
        if pw:
            errors.append(pw)

        if User.query.filter_by(email=data["email"]).first():
            errors.append("Email already registered.")

        if not role_id:
            errors.append("Please select a role.")

        selected_role = db.session.get(Role, role_id)

        # -------------------------------------------------
        # PATIENT ACCOUNT
        # -------------------------------------------------
        if selected_role and selected_role.name == "patient":

            if not patient_id:
                errors.append("Please select an existing patient.")

            else:
                patient = db.session.get(Patient, patient_id)

                if not patient:
                    errors.append("Selected patient was not found.")

                elif patient.user_id:
                    errors.append(
                        f"{patient.full_name} already has a login account."
                    )

        # -------------------------------------------------
        # DOCTOR ACCOUNT
        # -------------------------------------------------
        elif selected_role and selected_role.name == "doctor":

            if not doctor_id:
                errors.append("Please select an existing doctor.")

            else:
                doctor = db.session.get(Doctor, doctor_id)

                if not doctor:
                    errors.append("Selected doctor was not found.")

                elif doctor.user_id:
                    errors.append(
                        f"{doctor.name} already has a login account."
                    )

        if errors:
            for e in errors:
                flash(e, "danger")

            return render_template(
                "admin/user_form.html",
                form=data,
                roles=roles,
                patients=patients,
                doctors=doctors,
                selected_patient_id=patient_id,
                selected_doctor_id=doctor_id
            )

        # Create User
        user = User(
            role_id=role_id,
            **data
        )

        user.set_password(password)

        db.session.add(user)
        db.session.flush()

        # -------------------------------------------------
        # LINK PATIENT ACCOUNT
        # -------------------------------------------------
        if selected_role and selected_role.name == "patient":
            patient = db.session.get(Patient, patient_id)
            patient.user_id = user.id

        # -------------------------------------------------
        # LINK DOCTOR ACCOUNT
        # -------------------------------------------------
        elif selected_role and selected_role.name == "doctor":
            doctor = db.session.get(Doctor, doctor_id)
            doctor.user_id = user.id

        db.session.commit()

        log_activity(
            "User Created",
            data["email"]
        )

        flash(
            "User account created.",
            "success"
        )

        return redirect(
            url_for("admin.users")
        )

    return render_template(
        "admin/user_form.html",
        form={},
        roles=roles,
        patients=patients,
        doctors=doctors,
        selected_patient_id=None,
        selected_doctor_id=None
    )

@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user().id:
        flash("You cannot deactivate your own account.", "warning")
    else:
        user.is_active = not user.is_active
        db.session.commit()
        log_activity("User Status Changed",
                     f"{user.email} -> {'active' if user.is_active else 'inactive'}")
        flash(f"{user.full_name} is now {'active' if user.is_active else 'inactive'}.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user().id:
        flash("You cannot delete your own account.", "warning")
        return redirect(url_for("admin.users"))
    email = user.email
    Patient.query.filter_by(user_id=user.id).update({"user_id": None})
    db.session.delete(user)
    db.session.commit()
    log_activity("User Deleted", email)
    flash("User deleted.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/clinical-data")
@admin_required
def clinical_data():
    q = clean(request.args.get("q"), 80)
    query = ClinicalData.query.join(ClinicalData.patient)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Patient.full_name.ilike(like), Patient.code.ilike(like)))
    return render_template("admin/clinical_data.html",
                           page=paginate(query.order_by(ClinicalData.created_at.desc())), q=q)


@admin_bp.route("/logs")
@admin_required
def logs():
    q = clean(request.args.get("q"), 80)
    query = ActivityLog.query
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(ActivityLog.action.ilike(like),
                                    ActivityLog.detail.ilike(like)))
    return render_template("admin/logs.html",
                           page=paginate(query.order_by(ActivityLog.created_at.desc()), 15), q=q)


@admin_bp.route("/notifications")
@login_required
def notifications():
    user = current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return render_template("admin/notifications.html",
                           page=paginate(Notification.query.filter_by(user_id=user.id)
                                         .order_by(Notification.created_at.desc()), 15))


@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    user = current_user()
    rows = Setting.query.order_by(Setting.id).all()
    if request.method == "POST":
        if user.role_name != "admin":
            flash("Only administrators can change system settings.", "warning")
            return redirect(url_for("admin.settings"))
        for row in rows:
            if row.key in request.form:
                row.value = clean(request.form.get(row.key), 255)
        db.session.commit()
        log_activity("Settings Updated", ", ".join(r.key for r in rows))
        flash("System settings saved.", "success")
        return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", rows=rows, editable=user.role_name == "admin")
