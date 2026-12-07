"""Feedback module: submission by users, moderation and replies by admin."""

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort

from models import db, Feedback
from utils.decorators import login_required, admin_required
from utils.helpers import current_user, log_activity, paginate
from utils.validators import clean, to_int


feedback_bp = Blueprint("feedback", __name__, url_prefix="/feedback")

@feedback_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    user = current_user()

    # Doctors are not allowed to access Feedback
    if user.role_name == "doctor":
        abort(403)

    # Only patients can submit feedback
    if request.method == "POST":

        if user.role_name != "patient":
            flash("Only patients can submit feedback.", "warning")
            return redirect(url_for("feedback.index"))

        subject = clean(request.form.get("subject"), 160)
        message = clean(request.form.get("message"), 2000)
        rating = to_int(request.form.get("rating"), 5, 1, 5)

        if len(subject) < 5 or len(message) < 10:
            flash(
                "Subject needs 5+ characters and message 10+ characters.",
                "danger"
            )
        else:
            feedback = Feedback(
                user_id=user.id,
                subject=subject,
                message=message,
                rating=rating,
                status="new"
            )

            db.session.add(feedback)
            db.session.commit()

            log_activity("Feedback Submitted", subject)

            flash("Thank you for your feedback!", "success")

            return redirect(url_for("feedback.index"))

    # Admin sees all feedback
    if user.role_name == "admin":
        query = Feedback.query

    # Patients see only their own feedback
    elif user.role_name == "patient":
        query = Feedback.query.filter_by(user_id=user.id)

    # Any other role is denied
    else:
        abort(403)

    status = clean(request.args.get("status"), 20)

    if status in ("new", "reviewed", "closed"):
        query = query.filter_by(status=status)

    average = (
        db.session.query(db.func.avg(Feedback.rating)).scalar()
        or 0
    )

    return render_template(
        "feedback/index.html",
        page=paginate(
            query.order_by(Feedback.created_at.desc())
        ),
        status=status,
        average=round(average, 1)
    )

@feedback_bp.route("/<int:feedback_id>/status", methods=["POST"])
@admin_required
def update_status(feedback_id):

    item = db.get_or_404(Feedback, feedback_id)

    status = clean(
        request.form.get("status"),
        20
    )

    admin_reply = clean(
        request.form.get("admin_reply"),
        2000
    )

    # Validate status
    if status not in ("new", "reviewed", "closed"):
        flash("Invalid feedback status.", "danger")
        return redirect(url_for("feedback.index"))

    # Save status
    item.status = status

    # Save admin reply if provided
    if admin_reply:
        item.admin_reply = admin_reply

        # Sending a reply automatically marks feedback as reviewed
        item.status = "reviewed"

        db.session.commit()

        log_activity(
            "Feedback Reply Sent",
            f"Feedback #{item.id}"
        )

        flash(
            "Reply sent successfully.",
            "success"
        )

    else:
        db.session.commit()

        log_activity(
            "Feedback Status Updated",
            f"#{item.id} -> {status}"
        )

        flash(
            "Feedback status updated.",
            "success"
        )

    return redirect(url_for("feedback.index"))


@feedback_bp.route("/<int:feedback_id>/delete", methods=["POST"])
@admin_required
def delete(feedback_id):

    item = db.get_or_404(
        Feedback,
        feedback_id
    )

    db.session.delete(item)
    db.session.commit()

    log_activity(
        "Feedback Deleted",
        f"#{feedback_id}"
    )

    flash(
        "Feedback deleted.",
        "success"
    )

    return redirect(url_for("feedback.index"))