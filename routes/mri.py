"""MRI module: secure upload, preview, listing, serving and deletion."""
from flask import (Blueprint, render_template, request, redirect, url_for, flash,
                   send_from_directory, current_app, abort)

from models import db, MRIImage, Patient
from utils.decorators import login_required, staff_required
from utils.helpers import (current_user, log_activity, paginate, save_mri_file,
                           delete_upload)
from utils.validators import clean

mri_bp = Blueprint("mri", __name__, url_prefix="/mri")


@mri_bp.route("/", methods=["GET", "POST"])
@staff_required
def upload():
    user = current_user()
    patients = (Patient.query.filter_by(doctor_id=user.doctor.id).all()
                if user.role_name == "doctor" and user.doctor else Patient.query.all())
    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        if not patient_id or not db.session.get(Patient, patient_id):
            flash("Please select a valid patient.", "danger")
            return redirect(url_for("mri.upload"))
        stored, error = save_mri_file(request.files.get("mri_image"))
        if error:
            flash(error, "danger")
            return redirect(url_for("mri.upload"))
        image = MRIImage(patient_id=patient_id, filename=stored,
                         original_name=request.files["mri_image"].filename,
                         scan_type=clean(request.form.get("scan_type"), 60) or "T1 Axial",
                         notes=clean(request.form.get("notes"), 1000),
                         uploaded_by=user.id)
        db.session.add(image)
        db.session.commit()
        log_activity("MRI Uploaded", f"{image.original_name} for patient #{patient_id}")
        flash("MRI image uploaded securely.", "success")
        return redirect(url_for("mri.view_image", image_id=image.id))

    query = MRIImage.query
    if user.role_name == "doctor" and user.doctor:
        query = query.join(MRIImage.patient).filter(Patient.doctor_id == user.doctor.id)
    return render_template("mri/upload.html", patients=patients,
                           page=paginate(query.order_by(MRIImage.uploaded_at.desc())))


@mri_bp.route("/<int:image_id>")
@login_required
def view_image(image_id):
    image = db.get_or_404(MRIImage, image_id)
    user = current_user()
    if user.role_name == "patient" and (not user.patient or user.patient.id != image.patient_id):
        abort(403)
    return render_template("mri/view.html", image=image)


@mri_bp.route("/file/<path:filename>")
@login_required
def serve_file(filename):
    """Uploads are served through an authenticated route, never statically."""
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@mri_bp.route("/<int:image_id>/delete", methods=["POST"])
@staff_required
def delete_image(image_id):
    image = db.get_or_404(MRIImage, image_id)
    delete_upload(image.filename)
    name = image.original_name
    db.session.delete(image)
    db.session.commit()
    log_activity("MRI Deleted", name or str(image_id))
    flash("MRI image deleted.", "success")
    return redirect(url_for("mri.upload"))
