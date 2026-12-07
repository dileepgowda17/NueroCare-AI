"""Doctor module: CRUD + search + pagination (admin manages, doctors can view)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash

from models import db, Doctor, User, Role, Patient, Prediction
from utils.decorators import staff_required, admin_required
from utils.helpers import log_activity, paginate
from utils.validators import clean, validate_email, validate_phone, validate_password, to_int

doctors_bp = Blueprint("doctors", __name__, url_prefix="/doctors")


@doctors_bp.route("/")
@staff_required
def list_doctors():
    q = clean(request.args.get("q"), 80)
    query = Doctor.query.join(Doctor.user)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(User.full_name.ilike(like), User.email.ilike(like),
                                    Doctor.specialization.ilike(like),
                                    Doctor.registration_no.ilike(like)))
    page = paginate(query.order_by(Doctor.id.desc()))
    return render_template("doctors/list.html", page=page, q=q)


@doctors_bp.route("/<int:doctor_id>")
@staff_required
def view_doctor(doctor_id):
    doctor = db.get_or_404(Doctor, doctor_id)
    return render_template(
        "doctors/profile.html", doctor=doctor,
        patients=Patient.query.filter_by(doctor_id=doctor.id).all(),
        predictions=Prediction.query.filter_by(doctor_id=doctor.id)
        .order_by(Prediction.created_at.desc()).limit(10).all())


@doctors_bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_doctor():
    if request.method == "POST":
        form = request.form
        data = {
            "full_name": clean(form.get("full_name"), 120),
            "email": clean(form.get("email"), 150).lower(),
            "phone": clean(form.get("phone"), 20),
            "specialization": clean(form.get("specialization"), 120),
            "qualification": clean(form.get("qualification"), 120),
            "experience_years": to_int(form.get("experience_years"), 0, 0, 60),
            "registration_no": clean(form.get("registration_no"), 60),
            "hospital": clean(form.get("hospital"), 150),
        }
        password = form.get("password") or ""
        errors = []
        if len(data["full_name"]) < 3:
            errors.append("Doctor name must be at least 3 characters.")
        if not validate_email(data["email"]):
            errors.append("Email address is not valid.")
        if not validate_phone(data["phone"]):
            errors.append("Phone number is not valid.")
        pw = validate_password(password)
        if pw:
            errors.append(pw)
        if User.query.filter_by(email=data["email"]).first():
            errors.append("A user with this email already exists.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("doctors/form.html", doctor=None, form=data, mode="Add")
        role = Role.query.filter_by(name="doctor").first()
        user = User(full_name=data["full_name"], email=data["email"],
                    phone=data["phone"], role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        db.session.add(Doctor(user_id=user.id, specialization=data["specialization"],
                              qualification=data["qualification"],
                              experience_years=data["experience_years"],
                              registration_no=data["registration_no"] or None,
                              hospital=data["hospital"]))
        db.session.commit()
        log_activity("Doctor Created", data["email"])
        flash("Doctor account created.", "success")
        return redirect(url_for("doctors.list_doctors"))
    return render_template("doctors/form.html", doctor=None, form={}, mode="Add")


@doctors_bp.route("/<int:doctor_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_doctor(doctor_id):
    doctor = db.get_or_404(Doctor, doctor_id)
    if request.method == "POST":
        form = request.form
        doctor.user.full_name = clean(form.get("full_name"), 120)
        doctor.user.phone = clean(form.get("phone"), 20)
        doctor.specialization = clean(form.get("specialization"), 120)
        doctor.qualification = clean(form.get("qualification"), 120)
        doctor.experience_years = to_int(form.get("experience_years"), 0, 0, 60)
        doctor.registration_no = clean(form.get("registration_no"), 60) or None
        doctor.hospital = clean(form.get("hospital"), 150)
        db.session.commit()
        log_activity("Doctor Updated", doctor.user.email)
        flash("Doctor profile updated.", "success")
        return redirect(url_for("doctors.view_doctor", doctor_id=doctor.id))
    form = {"full_name": doctor.user.full_name, "email": doctor.user.email,
            "phone": doctor.user.phone, "specialization": doctor.specialization,
            "qualification": doctor.qualification,
            "experience_years": doctor.experience_years,
            "registration_no": doctor.registration_no, "hospital": doctor.hospital}
    return render_template("doctors/form.html", doctor=doctor, form=form, mode="Edit")


@doctors_bp.route("/<int:doctor_id>/delete", methods=["POST"])
@admin_required
def delete_doctor(doctor_id):
    doctor = db.get_or_404(Doctor, doctor_id)
    email = doctor.user.email
    Patient.query.filter_by(doctor_id=doctor.id).update({"doctor_id": None})
    db.session.delete(doctor.user)   # cascades to the doctor row
    db.session.commit()
    log_activity("Doctor Deleted", email)
    flash("Doctor account removed.", "success")
    return redirect(url_for("doctors.list_doctors"))
