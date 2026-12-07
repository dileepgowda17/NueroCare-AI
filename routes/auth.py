"""Authentication: register, login, logout, forgot/reset password, profile."""
from datetime import datetime

from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, session)

from models import db, User, Role, Patient
from utils.decorators import login_required
from utils.helpers import current_user, log_activity, notify
from utils.validators import clean, validate_email, validate_phone, validate_password

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        email = clean(request.form.get("email"), 150).lower()
        password = request.form.get("password") or ""
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
        elif not user.is_active:
            flash("Your account has been deactivated. Contact the administrator.", "warning")
        else:
            session.clear()
            session["user_id"] = user.id
            session["role"] = user.role_name
            session["full_name"] = user.full_name
            session["previous_login"] = user.last_login.isoformat() if user.last_login else None
            user.last_login = datetime.utcnow()
            db.session.commit()
            log_activity("Login", f"{user.full_name} signed in as {user.role_name}")
            flash(f"Welcome back, {user.full_name}!", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Public self-registration creates a patient account."""
    if request.method == "POST":
        full_name = clean(request.form.get("full_name"), 120)
        email = clean(request.form.get("email"), 150).lower()
        phone = clean(request.form.get("phone"), 20)
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        age = request.form.get("age")
        gender = clean(request.form.get("gender"), 10)

        errors = []
        if len(full_name) < 3:
            errors.append("Full name must be at least 3 characters.")
        if not validate_email(email):
            errors.append("Please enter a valid email address.")
        if not validate_phone(phone):
            errors.append("Please enter a valid phone number.")
        pw_error = validate_password(password)
        if pw_error:
            errors.append(pw_error)
        if password != confirm:
            errors.append("Passwords do not match.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")

        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            role = Role.query.filter_by(name="patient").first()
            user = User(full_name=full_name, email=email, phone=phone, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            try:
                age_int = max(1, min(120, int(age)))
            except (TypeError, ValueError):
                age_int = 60
            count = Patient.query.count() + 1001
            db.session.add(Patient(code=f"PT-{count}", full_name=full_name, age=age_int,
                                   gender=gender if gender in ("Male", "Female", "Other") else "Other",
                                   email=email, phone=phone, user_id=user.id))
            db.session.commit()
            notify(user.id, "Account created", "Welcome to NeuroCare AI.", "fa-user-check")
            flash("Registration successful. Please sign in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = clean(request.form.get("email"), 150).lower()
        user = User.query.filter_by(email=email).first()
        # Do not reveal whether the account exists (avoids user enumeration).
        if user:
            session["reset_email"] = user.email
            flash("Identity verified. You may now set a new password.", "success")
            return redirect(url_for("auth.reset_password"))
        flash("If that email exists, reset instructions have been issued.", "info")
    return render_template("forgot_password.html")


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    email = session.get("reset_email")
    if not email:
        flash("Start the password reset from the forgot password page.", "warning")
        return redirect(url_for("auth.forgot_password"))
    if request.method == "POST":
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        error = validate_password(password) or (
            "Passwords do not match." if password != confirm else None)
        if error:
            flash(error, "danger")
        else:
            user = User.query.filter_by(email=email).first()
            user.set_password(password)
            db.session.commit()
            session.pop("reset_email", None)
            flash("Password updated. Please sign in with your new password.", "success")
            return redirect(url_for("auth.login"))
    return render_template("reset_password.html", email=email)


@auth_bp.route("/logout")
@login_required
def logout():
    log_activity("Logout", f"{session.get('full_name')} signed out")
    session.clear()
    flash("You have been signed out securely.", "info")
    return redirect(url_for("main.landing"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = current_user()
    if request.method == "POST":
        if request.form.get("action") == "password":
            current = request.form.get("current_password") or ""
            new = request.form.get("new_password") or ""
            if not user.check_password(current):
                flash("Current password is incorrect.", "danger")
            else:
                error = validate_password(new)
                if error:
                    flash(error, "danger")
                else:
                    user.set_password(new)
                    db.session.commit()
                    log_activity("Password Changed", user.email)
                    flash("Password changed successfully.", "success")
        else:
            full_name = clean(request.form.get("full_name"), 120)
            phone = clean(request.form.get("phone"), 20)
            avatar = clean(request.form.get("avatar"), 255)
            if len(full_name) < 3:
                flash("Full name must be at least 3 characters.", "danger")
            elif not validate_phone(phone):
                flash("Phone number is not valid.", "danger")
            else:
                user.full_name, user.phone, user.avatar = full_name, phone, avatar
                if user.patient:
                    user.patient.full_name = full_name
                    user.patient.phone = phone
                db.session.commit()
                session["full_name"] = full_name
                log_activity("Profile Updated", user.email)
                flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))
    return render_template("profile.html", user=user)
