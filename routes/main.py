"""Public marketing pages + global search."""
from flask import Blueprint, render_template, request, flash, redirect, url_for, session

from models import db, Patient, Doctor, Prediction, Report, EducationArticle, Feedback
from utils.decorators import login_required
from utils.validators import clean, validate_email

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    stats = {
        "patients": Patient.query.count(),
        "predictions": Prediction.query.count(),
        "doctors": Doctor.query.count(),
        "articles": EducationArticle.query.count(),
    }
    articles = EducationArticle.query.filter_by(is_published=True).limit(3).all()
    return render_template("landing.html", stats=stats, articles=articles)


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/features")
def features():
    return render_template("features.html")


@main_bp.route("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = clean(request.form.get("name"), 120)
        email = clean(request.form.get("email"), 150)
        message = clean(request.form.get("message"), 2000)
        if len(name) < 3 or not validate_email(email) or len(message) < 10:
            flash("Please provide a valid name, email and a message of 10+ characters.", "danger")
        else:
            db.session.add(Feedback(user_id=session.get("user_id"),
                                    subject=f"Contact enquiry from {name} ({email})",
                                    message=message, rating=5))
            db.session.commit()
            flash("Thank you! Our care team will reply within one working day.", "success")
            return redirect(url_for("main.contact"))
    return render_template("contact.html")


@main_bp.route("/search")
@login_required
def global_search():
    """Global search across patients, doctors, predictions, reports, articles."""
    q = clean(request.args.get("q"), 80)
    results = {"patients": [], "doctors": [], "predictions": [], "reports": [], "articles": []}
    if q:
        like = f"%{q}%"
        results["patients"] = Patient.query.filter(
            db.or_(Patient.full_name.ilike(like), Patient.code.ilike(like),
                   Patient.phone.ilike(like))).limit(10).all()
        results["doctors"] = (Doctor.query.join(Doctor.user)
                              .filter(db.or_(Doctor.specialization.ilike(like),
                                             Doctor.hospital.ilike(like))).limit(10).all())
        results["predictions"] = Prediction.query.filter(
            Prediction.result_label.ilike(like)).limit(10).all()
        results["reports"] = Report.query.filter(
            db.or_(Report.title.ilike(like), Report.code.ilike(like))).limit(10).all()
        results["articles"] = EducationArticle.query.filter(
            db.or_(EducationArticle.title.ilike(like),
                   EducationArticle.category.ilike(like))).limit(10).all()
    return render_template("search.html", q=q, results=results,
                           total=sum(len(v) for v in results.values()))
