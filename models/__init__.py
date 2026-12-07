"""SQLAlchemy models package. Import `db` and every model from here."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from models.models import (  # noqa: E402,F401
    Role, User, Doctor, Patient, MRIImage, ClinicalData, Prediction,
    Report, Feedback, EducationArticle, ActivityLog, Notification, Setting,
)
