"""Application configuration objects."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class BaseConfig:
    """Common configuration shared by every environment."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "neurocare-dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://root:DilliSarkar123@localhost:3306/neurocare"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Secure file upload settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB per MRI image

    # Session hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    ITEMS_PER_PAGE = 8
    APP_NAME = "NeuroCare AI"
    APP_TAGLINE = "Alzheimer's Disease Prediction System"


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
