"""
Normalized relational schema for the Alzheimer's Disease Prediction System.

Tables: roles, users, doctors, patients, mri_images, clinical_data,
predictions, reports, feedback, education_articles, activity_logs,
notifications, settings.
"""
from datetime import datetime, date

from werkzeug.security import generate_password_hash, check_password_hash

from models import db


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)   # admin/doctor/patient
    description = db.Column(db.String(150))
    users = db.relationship("User", back_populates="role")

    def __repr__(self):
        return f"<Role {self.name}>"


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    avatar = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    role = db.relationship("Role", back_populates="users")
    doctor = db.relationship("Doctor", back_populates="user", uselist=False,
                            cascade="all, delete-orphan")
    patient = db.relationship("Patient", back_populates="user", uselist=False)
    logs = db.relationship("ActivityLog", back_populates="user",
                           cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user",
                                    cascade="all, delete-orphan")

    # --- password helpers (hashing only, never store plain text) ---
    def set_password(self, raw: str):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)

    @property
    def role_name(self) -> str:
        return self.role.name if self.role else "guest"

    @property
    def initials(self) -> str:
        parts = [p for p in (self.full_name or "").split() if p]
        return "".join(p[0].upper() for p in parts[:2]) or "U"


class Doctor(db.Model):
    __tablename__ = "doctors"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    specialization = db.Column(db.String(120), default="Neurology")
    qualification = db.Column(db.String(120), default="MD")
    experience_years = db.Column(db.Integer, default=0)
    registration_no = db.Column(db.String(60), unique=True)
    hospital = db.Column(db.String(150))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="doctor")
    patients = db.relationship("Patient", back_populates="doctor")
    predictions = db.relationship("Prediction", back_populates="doctor")

    @property
    def name(self):
        return self.user.full_name if self.user else "—"


class Patient(db.Model):
    __tablename__ = "patients"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, index=True)
    full_name = db.Column(db.String(120), nullable=False, index=True)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    education_years = db.Column(db.Integer)
    ses = db.Column(db.Integer)                 # socio-economic status 1-5
    medical_history = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="patient")
    doctor = db.relationship("Doctor", back_populates="patients")
    mri_images = db.relationship("MRIImage", back_populates="patient",
                                 cascade="all, delete-orphan")
    clinical_records = db.relationship("ClinicalData", back_populates="patient",
                                       cascade="all, delete-orphan")
    predictions = db.relationship("Prediction", back_populates="patient",
                                  cascade="all, delete-orphan")


class MRIImage(db.Model):
    __tablename__ = "mri_images"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255))
    scan_type = db.Column(db.String(60), default="T1 Axial")
    notes = db.Column(db.Text)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    patient = db.relationship("Patient", back_populates="mri_images")
    predictions = db.relationship("Prediction", back_populates="mri_image")


class ClinicalData(db.Model):
    __tablename__ = "clinical_data"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    education_years = db.Column(db.Integer)
    ses = db.Column(db.Integer)
    mmse = db.Column(db.Float)      # Mini Mental State Examination 0-30
    etiv = db.Column(db.Float)      # estimated total intracranial volume
    nwbv = db.Column(db.Float)      # normalized whole brain volume
    asf = db.Column(db.Float)       # atlas scaling factor
    symptoms = db.Column(db.Text)
    notes = db.Column(db.Text)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    patient = db.relationship("Patient", back_populates="clinical_records")
    predictions = db.relationship("Prediction", back_populates="clinical_data")


class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"))
    clinical_data_id = db.Column(db.Integer, db.ForeignKey("clinical_data.id"))
    mri_image_id = db.Column(db.Integer, db.ForeignKey("mri_images.id"))

    source = db.Column(db.String(20), default="clinical")   # clinical | mri | hybrid
    result_label = db.Column(db.String(60), nullable=False)  # Normal / Very Mild ...
    confidence = db.Column(db.Float, nullable=False)         # 0-100
    risk_level = db.Column(db.String(20))                    # Low / Moderate / High
    probabilities = db.Column(db.Text)                       # JSON string per class
    recommendation = db.Column(db.Text)
    model_version = db.Column(db.String(40), default="placeholder-v1")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    patient = db.relationship("Patient", back_populates="predictions")
    doctor = db.relationship("Doctor", back_populates="predictions")
    clinical_data = db.relationship("ClinicalData", back_populates="predictions")
    mri_image = db.relationship("MRIImage", back_populates="predictions")
    reports = db.relationship("Report", back_populates="prediction",
                              cascade="all, delete-orphan")

    @property
    def probability_map(self) -> dict:
        import json
        try:
            return json.loads(self.probabilities or "{}")
        except ValueError:
            return {}


class Report(db.Model):
    __tablename__ = "reports"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True)
    title = db.Column(db.String(160), nullable=False)
    report_type = db.Column(db.String(40))   # prediction/patient/mri/doctor/daily/monthly
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"))
    prediction_id = db.Column(db.Integer, db.ForeignKey("predictions.id"))
    generated_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    summary = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    prediction = db.relationship("Prediction", back_populates="reports")
    patient = db.relationship("Patient")


class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5)
    status = db.Column(db.String(20), default="new")

    # Admin response to the user's feedback
    admin_reply = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")


class EducationArticle(db.Model):
    __tablename__ = "education_articles"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(60))   # Symptoms/Causes/Stages/...
    summary = db.Column(db.String(300))
    content = db.Column(db.Text, nullable=False)
    icon = db.Column(db.String(60), default="fa-book-medical")
    is_published = db.Column(db.Boolean, default=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    action = db.Column(db.String(120), nullable=False)
    detail = db.Column(db.String(255))
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    user = db.relationship("User", back_populates="logs")


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.String(300))
    icon = db.Column(db.String(60), default="fa-bell")
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="notifications")


class Setting(db.Model):
    __tablename__ = "settings"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(60), unique=True, nullable=False)
    value = db.Column(db.String(255))
    label = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @staticmethod
    def get(key, default=None):
        row = Setting.query.filter_by(key=key).first()
        return row.value if row else default
