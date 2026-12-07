"""Reports & analytics: generate, list, search, printable view, PDF export."""

from io import BytesIO

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    send_file,
)

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from models import db, Report, Patient, Prediction
from services.report_service import (
    create_report,
    report_payload,
    analytics_data,
    REPORT_TYPES,
)
from utils.decorators import login_required, staff_required
from utils.helpers import current_user, log_activity, paginate
from utils.validators import clean


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


# ============================================================
# REPORT LIST
# ============================================================

@reports_bp.route("/")
@login_required
def list_reports():
    q = clean(request.args.get("q"), 80)
    rtype = clean(request.args.get("type"), 20)

    user = current_user()
    query = Report.query

    # Patients can see only their own reports
    if user.role_name == "patient":
        query = query.filter(
            Report.patient_id == (
                user.patient.id if user.patient else -1
            )
        )

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Report.title.ilike(like),
                Report.code.ilike(like),
            )
        )

    if rtype in REPORT_TYPES:
        query = query.filter_by(report_type=rtype)

    return render_template(
        "reports/list.html",
        page=paginate(
            query.order_by(Report.created_at.desc())
        ),
        q=q,
        rtype=rtype,
        types=REPORT_TYPES,
        patients=Patient.query.limit(200).all(),
        predictions=Prediction.query.order_by(
            Prediction.created_at.desc()
        ).limit(50).all(),
    )


# ============================================================
# GENERATE REPORT
# ============================================================

@reports_bp.route("/generate", methods=["POST"])
@staff_required
def generate():
    rtype = clean(
        request.form.get("report_type"),
        20
    )

    if rtype not in REPORT_TYPES:
        flash(
            "Please choose a valid report type.",
            "danger"
        )
        return redirect(
            url_for("reports.list_reports")
        )

    patient_id = request.form.get(
        "patient_id",
        type=int
    )

    prediction_id = request.form.get(
        "prediction_id",
        type=int
    )

    titles = {
        "prediction": "Prediction Report",
        "patient": "Patient Medical Report",
        "mri": "MRI Upload Report",
        "doctor": "Doctor Performance Report",
        "daily": "Daily Activity Report",
        "monthly": "Monthly Statistics Report",
    }

    if rtype == "prediction" and not prediction_id:
        flash(
            "Select a prediction for a prediction report.",
            "danger"
        )
        return redirect(
            url_for("reports.list_reports")
        )

    if rtype == "patient" and not patient_id:
        flash(
            "Select a patient for a patient report.",
            "danger"
        )
        return redirect(
            url_for("reports.list_reports")
        )

    report = create_report(
        titles[rtype],
        rtype,
        current_user().id,
        patient_id=patient_id or None,
        prediction_id=prediction_id or None,
        summary=clean(
            request.form.get("summary"),
            500
        ),
    )

    log_activity(
        "Report Generated",
        f"{report.code} ({rtype})"
    )

    flash(
        f"Report {report.code} generated.",
        "success"
    )

    return redirect(
        url_for(
            "reports.view_report",
            report_id=report.id
        )
    )


# ============================================================
# VIEW REPORT
# ============================================================

@reports_bp.route("/<int:report_id>")
@login_required
def view_report(report_id):
    report = db.get_or_404(
        Report,
        report_id
    )

    user = current_user()

    # Patients can view only their own reports
    if user.role_name == "patient":
        patient_id = (
            user.patient.id
            if user.patient
            else -1
        )

        if report.patient_id != patient_id:
            abort(403)

    return render_template(
        "reports/view.html",
        **report_payload(report)
    )


# ============================================================
# PRINT REPORT
# ============================================================

@reports_bp.route("/<int:report_id>/print")
@login_required
def print_report(report_id):
    """Printable report using the browser print engine."""

    report = db.get_or_404(
        Report,
        report_id
    )

    user = current_user()

    # Patients can print only their own reports
    if user.role_name == "patient":
        patient_id = (
            user.patient.id
            if user.patient
            else -1
        )

        if report.patient_id != patient_id:
            abort(403)

    return render_template(
        "reports/print.html",
        **report_payload(report)
    )


# ============================================================
# DOWNLOAD PDF
# ============================================================

@reports_bp.route("/<int:report_id>/pdf")
@login_required
def download_pdf(report_id):
    """Generate and download a PDF report."""

    report = db.get_or_404(
        Report,
        report_id
    )

    user = current_user()

    # Patients can download only their own reports
    if user.role_name == "patient":
        patient_id = (
            user.patient.id
            if user.patient
            else -1
        )

        if report.patient_id != patient_id:
            abort(403)

    data = report_payload(report)

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
        title=report.title,
        author="NeuroCare AI",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        spaceAfter=12,
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=12,
        spaceAfter=8,
    )

    normal_style = styles["BodyText"]

    story = []

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "NeuroCare AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            report.title,
            styles["Heading1"]
        )
    )

    story.append(
        Spacer(1, 8)
    )

    story.append(
        Paragraph(
            f"<b>Report Code:</b> {report.code}<br/>"
            f"<b>Report Type:</b> {report.report_type}<br/>"
            f"<b>Generated:</b> "
            f"{report.created_at.strftime('%d-%m-%Y %H:%M')}",
            normal_style,
        )
    )

    story.append(
        Spacer(1, 15)
    )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    if report.summary:

        story.append(
            Paragraph(
                "Summary",
                heading_style
            )
        )

        story.append(
            Paragraph(
                report.summary,
                normal_style
            )
        )

        story.append(
            Spacer(1, 8)
        )

    # --------------------------------------------------------
    # PREDICTION REPORT
    # --------------------------------------------------------

    prediction = data.get("prediction")
    patient = data.get("patient")

    if prediction:

        story.append(
            Paragraph(
                "Prediction Details",
                heading_style
            )
        )

        prediction_data = [
            [
                "Patient",
                patient.full_name
                if patient
                else "—",
            ],
            [
                "Patient Code",
                patient.code
                if patient
                else "—",
            ],
            [
                "Prediction",
                prediction.result_label,
            ],
            [
                "Confidence",
                f"{prediction.confidence}%",
            ],
            [
                "Source",
                prediction.source or "—",
            ],
            [
                "Model Version",
                prediction.model_version or "—",
            ],
            [
                "Created",
                prediction.created_at.strftime(
                    "%d-%m-%Y %H:%M"
                )
                if prediction.created_at
                else "—",
            ],
        ]

        table = Table(
            prediction_data,
            colWidths=[140, 350],
        )

        table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#EAF4F4"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#183B56"),
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (0, -1),
                    "Helvetica-Bold",
                ),
                (
                    "FONTNAME",
                    (1, 0),
                    (1, -1),
                    "Helvetica",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#D5DDE5"),
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
            ])
        )

        story.append(table)

        # ----------------------------------------------------
        # CLASS PROBABILITIES
        # ----------------------------------------------------

        if prediction.probability_map:

            story.append(
                Paragraph(
                    "Class Probabilities",
                    heading_style
                )
            )

            probability_rows = [
                ["Class", "Probability"]
            ]

            for label, value in (
                prediction.probability_map.items()
            ):
                probability_rows.append([
                    label,
                    f"{value}%",
                ])

            probability_table = Table(
                probability_rows,
                colWidths=[300, 190],
            )

            probability_table.setStyle(
                TableStyle([
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#183B56"),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.HexColor("#D5DDE5"),
                    ),
                    (
                        "PADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                ])
            )

            story.append(
                probability_table
            )

    # --------------------------------------------------------
    # PATIENT REPORT
    # --------------------------------------------------------

    elif patient:

        story.append(
            Paragraph(
                "Patient Details",
                heading_style
            )
        )

        patient_data = [
            [
                "Name",
                patient.full_name,
            ],
            [
                "Patient Code",
                patient.code,
            ],
            [
                "Gender",
                patient.gender or "—",
            ],
            [
                "Age",
                str(patient.age)
                if patient.age is not None
                else "—",
            ],
        ]

        table = Table(
            patient_data,
            colWidths=[140, 350],
        )

        table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#EAF4F4"),
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (0, -1),
                    "Helvetica-Bold",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#D5DDE5"),
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
            ])
        )

        story.append(table)

    # --------------------------------------------------------
    # DISCLAIMER
    # --------------------------------------------------------

    story.append(
        Spacer(1, 25)
    )

    story.append(
        Paragraph(
            "<b>Disclaimer:</b> This report is for research and "
            "educational purposes only. It should not be used as a "
            "substitute for professional medical diagnosis.",
            normal_style,
        )
    )

    # --------------------------------------------------------
    # BUILD PDF
    # --------------------------------------------------------

    doc.build(story)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{report.code}.pdf",
        mimetype="application/pdf",
    )


# ============================================================
# DELETE REPORT
# ============================================================

@reports_bp.route(
    "/<int:report_id>/delete",
    methods=["POST"]
)
@staff_required
def delete_report(report_id):

    report = db.get_or_404(
        Report,
        report_id
    )

    code = report.code

    db.session.delete(report)
    db.session.commit()

    log_activity(
        "Report Deleted",
        code
    )

    flash(
        f"Report {code} deleted.",
        "success"
    )

    return redirect(
        url_for("reports.list_reports")
    )


# ============================================================
# ANALYTICS
# ============================================================

@reports_bp.route("/analytics")
@staff_required
def analytics():

    data = analytics_data()

    return render_template(
        "reports/analytics.html",
        charts=data,
        totals={
            "predictions": sum(
                data["distribution"]
            ),
            "mri": sum(
                data["monthly_mri"]
            ),
            "patients": sum(
                data["gender_values"]
            ),
        },
    )