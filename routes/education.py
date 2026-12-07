"""Educational articles module: public reading + admin CRUD."""
from flask import Blueprint, render_template, request, redirect, url_for, flash

from models import db, EducationArticle
from utils.decorators import login_required, admin_required
from utils.helpers import current_user, log_activity, paginate
from utils.validators import clean

education_bp = Blueprint("education", __name__, url_prefix="/education")

CATEGORIES = ["Symptoms", "Causes", "Stages", "Risk Factors", "Lifestyle Tips",
              "Diet Tips", "Exercise", "FAQs", "Medical Disclaimer"]


@education_bp.route("/")
@login_required
def list_articles():
    q = clean(request.args.get("q"), 80)
    category = clean(request.args.get("category"), 40)
    query = EducationArticle.query
    if current_user().role_name != "admin":
        query = query.filter_by(is_published=True)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(EducationArticle.title.ilike(like),
                                    EducationArticle.summary.ilike(like),
                                    EducationArticle.content.ilike(like)))
    if category in CATEGORIES:
        query = query.filter_by(category=category)
    return render_template("education/list.html",
                           page=paginate(query.order_by(EducationArticle.id.desc())),
                           q=q, category=category, categories=CATEGORIES)


@education_bp.route("/<int:article_id>")
@login_required
def view_article(article_id):
    article = db.get_or_404(EducationArticle, article_id)
    related = (EducationArticle.query.filter(EducationArticle.category == article.category,
                                             EducationArticle.id != article.id)
               .limit(4).all())
    return render_template("education/view.html", article=article, related=related)


@education_bp.route("/new", methods=["GET", "POST"])
@admin_required
def create_article():
    if request.method == "POST":
        return _save(None)
    return render_template("education/form.html", article=None, form={},
                           categories=CATEGORIES, mode="Add")


@education_bp.route("/<int:article_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_article(article_id):
    article = db.get_or_404(EducationArticle, article_id)
    if request.method == "POST":
        return _save(article)
    form = {c.name: getattr(article, c.name) for c in EducationArticle.__table__.columns}
    return render_template("education/form.html", article=article, form=form,
                           categories=CATEGORIES, mode="Edit")


def _save(article):
    data = {
        "title": clean(request.form.get("title"), 180),
        "category": clean(request.form.get("category"), 60),
        "summary": clean(request.form.get("summary"), 300),
        "content": clean(request.form.get("content"), 20000),
        "icon": clean(request.form.get("icon"), 60) or "fa-book-medical",
        "is_published": request.form.get("is_published") == "on",
    }
    errors = []
    if len(data["title"]) < 5:
        errors.append("Title must be at least 5 characters.")
    if data["category"] not in CATEGORIES:
        errors.append("Please select a valid category.")
    if len(data["content"]) < 30:
        errors.append("Content must be at least 30 characters.")
    if errors:
        for e in errors:
            flash(e, "danger")
        return render_template("education/form.html", article=article, form=data,
                               categories=CATEGORIES,
                               mode="Edit" if article else "Add")
    if article:
        for key, value in data.items():
            setattr(article, key, value)
        log_activity("Article Updated", data["title"])
        flash("Article updated.", "success")
    else:
        article = EducationArticle(author_id=current_user().id, **data)
        db.session.add(article)
        log_activity("Article Created", data["title"])
        flash("Article published.", "success")
    db.session.commit()
    return redirect(url_for("education.view_article", article_id=article.id))


@education_bp.route("/<int:article_id>/delete", methods=["POST"])
@admin_required
def delete_article(article_id):
    article = db.get_or_404(EducationArticle, article_id)
    title = article.title
    db.session.delete(article)
    db.session.commit()
    log_activity("Article Deleted", title)
    flash("Article deleted.", "success")
    return redirect(url_for("education.list_articles"))
