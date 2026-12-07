"""Shared helpers: current user, logging, pagination, sidebar, template filters."""
import os
import uuid
from datetime import datetime

from flask import session, request, current_app
from werkzeug.utils import secure_filename

from models import db, User, ActivityLog, Notification


# --------------------------------------------------------------------- session
def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None


def log_activity(action: str, detail: str = ""):
    """Persist an audit-trail entry for the current session user."""
    db.session.add(ActivityLog(
        user_id=session.get("user_id"),
        action=action,
        detail=detail[:255],
        ip_address=request.remote_addr,
    ))
    db.session.commit()


def notify(user_id: int, title: str, message: str = "", icon: str = "fa-bell"):
    db.session.add(Notification(user_id=user_id, title=title,
                                message=message, icon=icon))
    db.session.commit()


def unread_notifications():
    uid = session.get("user_id")
    if not uid:
        return []
    return (Notification.query.filter_by(user_id=uid)
            .order_by(Notification.created_at.desc()).limit(6).all())


# ----------------------------------------------------------------- file upload
def save_mri_file(file_storage) -> tuple[str | None, str | None]:
    """Securely store an MRI image. Returns (stored_filename, error)."""
    if not file_storage or not file_storage.filename:
        return None, "Please choose an MRI image to upload."
    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        return None, "Only PNG, JPG and JPEG images are allowed."
    stored = f"mri_{uuid.uuid4().hex[:16]}.{ext}"
    file_storage.save(os.path.join(current_app.config["UPLOAD_FOLDER"], stored))
    return stored, None


def delete_upload(filename: str):
    if not filename:
        return
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    if os.path.exists(path):
        os.remove(path)


# ------------------------------------------------------------------- sidebar
SIDEBAR = [
    ("Dashboard", "fa-gauge-high", "dashboard.index",
     ("admin", "doctor", "patient")),

    ("Patients", "fa-hospital-user", "patients.list_patients",
     ("admin", "doctor")),

    ("Doctors", "fa-user-doctor", "doctors.list_doctors",
     ("admin", "doctor")),

    ("MRI Upload", "fa-brain", "mri.upload",
     ("admin", "doctor")),

    ("Clinical Prediction", "fa-wave-square", "prediction.clinical",
     ("admin", "doctor")),

    ("Prediction History", "fa-clock-rotate-left", "prediction.history",
     ("admin", "doctor", "patient")),

    # Analytics is available only to administrators.
    ("Analytics", "fa-chart-pie", "reports.analytics",
     ("admin",)),

    ("Reports", "fa-file-medical", "reports.list_reports",
     ("admin", "doctor", "patient")),

    ("Educational Articles", "fa-book-medical", "education.list_articles",
     ("admin", "doctor", "patient")),

    # Feedback is available to admins and patients, not doctors.
    ("Feedback", "fa-comment-dots", "feedback.index",
     ("admin", "patient")),

    ("Admin Panel", "fa-shield-halved", "admin.index",
     ("admin",)),

    # Settings is available only to administrators.
    ("Settings", "fa-gear", "admin.settings",
     ("admin",)),

    ("Profile", "fa-id-card", "auth.profile",
     ("admin", "doctor", "patient")),
]


def sidebar_items():
    role = session.get("role")
    return [{"label": l, "icon": i, "endpoint": e}
            for l, i, e, roles in SIDEBAR if role in roles]


# ---------------------------------------------------------------- pagination
def paginate(query, per_page=None):
    page = max(1, int(request.args.get("page", 1) or 1))
    per_page = per_page or current_app.config["ITEMS_PER_PAGE"]
    return query.paginate(page=page, per_page=per_page, error_out=False)


# ------------------------------------------------------------ template helpers
def register_template_helpers(app):
    @app.template_filter("dt")
    def _dt(value, fmt="%d %b %Y, %I:%M %p"):
        return value.strftime(fmt) if isinstance(value, datetime) else "—"

    @app.template_filter("d")
    def _d(value, fmt="%d %b %Y"):
        return value.strftime(fmt) if value else "—"

    @app.template_filter("risk_class")
    def _risk_class(level):
        return {"Low": "success", "Moderate": "warning", "High": "danger"}.get(level, "secondary")
