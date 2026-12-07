"""Server-side input validation helpers (never trust the client)."""
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s]{7,15}$")


def clean(value, max_len=255):
    return (value or "").strip()[:max_len]


def validate_email(value: str) -> bool:
    return bool(EMAIL_RE.match((value or "").strip()))


def validate_phone(value: str) -> bool:
    return not value or bool(PHONE_RE.match(value.strip()))


def validate_password(value: str) -> str | None:
    if not value or len(value) < 6:
        return "Password must be at least 6 characters long."
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        return "Password must contain both letters and numbers."
    return None


def to_int(value, default=None, minimum=None, maximum=None):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    if minimum is not None and n < minimum:
        return default
    if maximum is not None and n > maximum:
        return default
    return n


def to_float(value, default=None, minimum=None, maximum=None):
    try:
        n = float(str(value).strip())
    except (TypeError, ValueError):
        return default
    if minimum is not None and n < minimum:
        return default
    if maximum is not None and n > maximum:
        return default
    return n


def validate_patient_form(form) -> tuple[dict, list[str]]:
    """Validate the add/edit patient form. Returns (data, errors)."""
    errors: list[str] = []
    data = {
        "full_name": clean(form.get("full_name"), 120),
        "age": to_int(form.get("age"), None, 1, 120),
        "gender": clean(form.get("gender"), 10),
        "email": clean(form.get("email"), 150),
        "phone": clean(form.get("phone"), 20),
        "address": clean(form.get("address")),
        "education_years": to_int(form.get("education_years"), None, 0, 30),
        "ses": to_int(form.get("ses"), None, 1, 5),
        "medical_history": clean(form.get("medical_history"), 2000),
    }
    if len(data["full_name"]) < 3:
        errors.append("Patient name must be at least 3 characters.")
    if data["age"] is None:
        errors.append("Age is required and must be between 1 and 120.")
    if data["gender"] not in ("Male", "Female", "Other"):
        errors.append("Please select a valid gender.")
    if data["email"] and not validate_email(data["email"]):
        errors.append("Email address is not valid.")
    if not validate_phone(data["phone"]):
        errors.append("Phone number is not valid.")
    return data, errors


def validate_clinical_form(form) -> tuple[dict, list[str]]:
    errors: list[str] = []
    data = {
        "age": to_int(form.get("age"), None, 1, 120),
        "gender": clean(form.get("gender"), 10),
        "education_years": to_int(form.get("education_years"), 0, 0, 30),
        "ses": to_int(form.get("ses"), None, 1, 5),
        "mmse": to_float(form.get("mmse"), None, 0, 30),
        "etiv": to_float(form.get("etiv"), None, 500, 3000),
        "nwbv": to_float(form.get("nwbv"), None, 0.4, 1.0),
        "asf": to_float(form.get("asf"), None, 0.5, 2.5),
        "symptoms": clean(form.get("symptoms"), 1000),
        "notes": clean(form.get("notes"), 2000),
    }
    if data["age"] is None:
        errors.append("Age must be between 1 and 120.")
    if data["gender"] not in ("Male", "Female", "Other"):
        errors.append("Gender is required.")
    if data["mmse"] is None:
        errors.append("MMSE score is required (0 - 30).")
    if data["etiv"] is None:
        errors.append("eTIV must be between 500 and 3000.")
    if data["nwbv"] is None:
        errors.append("nWBV must be between 0.40 and 1.00.")
    if data["asf"] is None:
        errors.append("ASF must be between 0.50 and 2.50.")
    return data, errors
