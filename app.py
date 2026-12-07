"""
NeuroCare AI - Alzheimer's Disease Prediction System
Application factory (Flask + SQLAlchemy + SQLite).

Run:  python app.py
"""
import os

from flask import Flask, render_template, request
from flask_wtf.csrf import CSRFProtect, CSRFError

from config import config_map
from models import db
from utils.helpers import register_template_helpers

csrf = CSRFProtect()


def warmup_ml_model():
    """Load and warm up the ML model before the first user prediction."""
    try:
        from ml import predict as ml_predict
        import numpy as np

        model, labels, img_size = ml_predict.load()

        # Warm up TensorFlow with a dummy image.
        dummy = np.zeros((1, img_size, img_size, 3), dtype=np.float32)
        model.predict(dummy, verbose=0)

        print("✓ ML model loaded and warmed up successfully.")

    except Exception as e:
        print(f"⚠ ML model warm-up skipped: {e}")


def create_app(config_name: str | None = None) -> Flask:
    config_name = config_name or os.environ.get("FLASK_ENV", "default")
    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "database"), exist_ok=True)

    # Extensions
    db.init_app(app)
    csrf.init_app(app)

    # Blueprints
    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.patients import patients_bp
    from routes.doctors import doctors_bp
    from routes.mri import mri_bp
    from routes.prediction import prediction_bp
    from routes.reports import reports_bp
    from routes.education import education_bp
    from routes.feedback import feedback_bp
    from routes.admin import admin_bp
    from routes.ai_assistant import ai_assistant_bp

    for bp in (main_bp, auth_bp, dashboard_bp, patients_bp, doctors_bp, mri_bp,
           prediction_bp, reports_bp, education_bp, feedback_bp, admin_bp,
           ai_assistant_bp):
        app.register_blueprint(bp)

    register_template_helpers(app)

    # ------------------------------------------------------------------ errors
    @app.errorhandler(404)
    def not_found(_e):
        return render_template("404.html"), 404

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403,
                               message="You don't have access to view this page."), 403

    @app.errorhandler(413)
    def too_large(_e):
        return render_template("error.html", code=413,
                               message="The uploaded file is too large (max 8 MB)."), 413

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        return render_template("error.html", code=500,
                               message="An internal server error occurred."), 500

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        return render_template("error.html", code=400,
                               message=f"CSRF validation failed: {e.description}"), 400

    # --------------------------------------------------------------- db bootstrap
    with app.app_context():
        from database.seed import bootstrap_database
        db.create_all()
        bootstrap_database()

    @app.context_processor
    def inject_globals():
        from utils.helpers import sidebar_items, current_user, unread_notifications
        return {
            "APP_NAME": app.config["APP_NAME"],
            "APP_TAGLINE": app.config["APP_TAGLINE"],
            "sidebar_items": sidebar_items,
            "current_user": current_user(),
            "unread_notifications": unread_notifications(),
            "active_path": request.path,
        }

    return app


app = create_app()

if __name__ == "__main__":
    warmup_ml_model()
    app.run(debug=True, host="0.0.0.0", port=5000)
