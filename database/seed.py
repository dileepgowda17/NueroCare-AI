"""Seeds roles, demo accounts, patients, predictions, articles and settings."""
import json
import random
from datetime import datetime, timedelta

from models import (db, Role, User, Doctor, Patient, ClinicalData, Prediction,
                    MRIImage, Feedback, EducationArticle, ActivityLog,
                    Notification, Setting)
from services.prediction_service import predict_from_clinical, CLASS_LABELS

ROLES = [("admin", "Full system access"),
         ("doctor", "Clinical staff access"),
         ("patient", "Personal health access")]

ARTICLES = [
    ("Recognising the Early Symptoms", "Symptoms", "fa-notes-medical",
     "Memory loss that disrupts daily life is the most common early sign.",
     "Early Alzheimer's symptoms include repeated forgetfulness of recent conversations, "
     "difficulty planning or solving problems, confusion with time and place, trouble "
     "finding the right words, misplacing objects, reduced judgement, withdrawal from "
     "work or social activities, and changes in mood or personality. Any persistent "
     "symptom lasting more than a few weeks deserves a clinical assessment."),
    ("What Causes Alzheimer's Disease", "Causes", "fa-dna",
     "Amyloid plaques and tau tangles progressively damage neurons.",
     "Alzheimer's disease develops when abnormal beta-amyloid protein forms plaques "
     "between neurons and tau protein twists into tangles inside them. This disrupts "
     "synaptic signalling, triggers chronic inflammation and eventually causes brain "
     "atrophy, most visibly in the hippocampus. Genetics (APOE-e4), ageing, vascular "
     "disease and lifestyle all contribute."),
    ("The Seven Stages of Progression", "Stages", "fa-stairs",
     "From no impairment to very severe decline.",
     "1. No impairment. 2. Very mild decline. 3. Mild decline noticed by family. "
     "4. Moderate decline with clear clinical findings. 5. Moderately severe decline "
     "requiring daily help. 6. Severe decline with personality changes. 7. Very severe "
     "decline with loss of speech and motor control. Staging guides care planning."),
    ("Key Risk Factors", "Risk Factors", "fa-triangle-exclamation",
     "Age, genetics, cardiovascular health, diabetes and head injury.",
     "Non-modifiable risks: age above 65, family history, APOE-e4 genotype and Down "
     "syndrome. Modifiable risks: hypertension, diabetes, obesity, smoking, physical "
     "inactivity, hearing loss, depression, social isolation, excessive alcohol and "
     "traumatic brain injury. Controlling modifiable factors can delay onset."),
    ("Lifestyle Tips for Brain Health", "Lifestyle Tips", "fa-heart-pulse",
     "Sleep, social connection and lifelong learning protect cognition.",
     "Aim for 7-8 hours of sleep, keep blood pressure below 130/80, stay socially "
     "engaged, learn new skills, manage stress with mindfulness, treat hearing loss "
     "early, avoid smoking and limit alcohol. Consistency matters more than intensity."),
    ("MIND Diet Essentials", "Diet Tips", "fa-bowl-food",
     "Leafy greens, berries, nuts, olive oil, fish and whole grains.",
     "The MIND diet combines Mediterranean and DASH principles: six or more servings of "
     "leafy greens per week, berries twice weekly, nuts daily, beans four times weekly, "
     "fish once weekly, poultry twice weekly, olive oil as the main fat, and limited red "
     "meat, butter, cheese, pastries and fried food."),
    ("Exercise Prescription", "Exercise", "fa-person-running",
     "150 minutes of moderate aerobic activity per week.",
     "Combine aerobic activity (brisk walking, cycling, swimming) with twice-weekly "
     "resistance training and daily balance work such as tai chi. Aerobic exercise "
     "increases hippocampal volume and BDNF, both linked to better memory performance."),
    ("Frequently Asked Questions", "FAQs", "fa-circle-question",
     "Common questions about diagnosis, treatment and screening.",
     "Is Alzheimer's curable? No, but symptoms can be managed and progression slowed. "
     "Is it hereditary? Family history raises risk but does not guarantee disease. "
     "Can an MRI diagnose it? MRI supports diagnosis by showing atrophy patterns; "
     "diagnosis is clinical and multi-modal. Is memory loss always dementia? No - "
     "thyroid disease, B12 deficiency, depression and medication can mimic it."),
    ("Medical Disclaimer", "Medical Disclaimer", "fa-shield-heart",
     "This system is a decision-support demonstration, not a diagnosis.",
     "NeuroCare AI is an academic decision-support prototype. Prediction output is "
     "produced by a placeholder service and must never be used for real diagnosis, "
     "treatment or clinical decision making. Always consult a qualified neurologist. "
     "No content on this platform replaces professional medical advice."),
]

SETTINGS = [
    ("site_name", "NeuroCare AI", "Application name"),
    ("hospital_name", "NeuroCare Institute of Neurosciences", "Hospital name"),
    ("support_email", "support@neurocare.health", "Support email"),
    ("prediction_model", "placeholder-v1", "Active prediction engine"),
    ("allow_registration", "yes", "Allow patient self-registration"),
    ("items_per_page", "8", "Rows per page in tables"),
    ("theme", "light", "Default interface theme"),
]

FIRST = ["Arun", "Meera", "Rajesh", "Kavya", "Suresh", "Latha", "Vikram", "Anita",
         "Mohan", "Priya", "Ganesh", "Radha", "Naveen", "Divya", "Ramesh", "Shalini"]
LAST = ["Kumar", "Nair", "Sharma", "Iyer", "Reddy", "Menon", "Patel", "Rao"]


def bootstrap_database():
    """Idempotent: only seeds when the database is empty."""
    for name, desc in ROLES:
        if not Role.query.filter_by(name=name).first():
            db.session.add(Role(name=name, description=desc))
    db.session.commit()

    for key, value, label in SETTINGS:
        if not Setting.query.filter_by(key=key).first():
            db.session.add(Setting(key=key, value=value, label=label))
    db.session.commit()

    if User.query.count():
        return  # already seeded

    admin_role = Role.query.filter_by(name="admin").first()
    doctor_role = Role.query.filter_by(name="doctor").first()
    patient_role = Role.query.filter_by(name="patient").first()

    admin = User(full_name="Dr. Ananya Verma", email="admin@neurocare.com",
                 phone="9876500001", role=admin_role)
    admin.set_password("admin123")
    db.session.add(admin)

    doctors = []
    doc_seed = [("Dr. Rohit Menon", "rohit@neurocare.com", "Neurology", "MD, DM Neurology", 12),
                ("Dr. Sneha Kapoor", "sneha@neurocare.com", "Geriatric Medicine", "MD", 8),
                ("Dr. Imran Sheikh", "imran@neurocare.com", "Radiology", "MD Radiodiagnosis", 15)]
    for i, (name, email, spec, qual, exp) in enumerate(doc_seed, start=1):
        u = User(full_name=name, email=email, phone=f"98765111{i:02d}", role=doctor_role)
        u.set_password("doctor123")
        db.session.add(u)
        db.session.flush()
        d = Doctor(user_id=u.id, specialization=spec, qualification=qual,
                   experience_years=exp, registration_no=f"MCI-{2010 + i}-{1000 + i}",
                   hospital="NeuroCare Institute of Neurosciences")
        db.session.add(d)
        doctors.append(d)
    db.session.flush()

    patient_user = User(full_name="Ravi Shankar", email="patient@neurocare.com",
                        phone="9876522201", role=patient_role)
    patient_user.set_password("patient123")
    db.session.add(patient_user)
    db.session.flush()

    patients = []
    for i in range(1, 17):
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        p = Patient(code=f"PT-{1000 + i}", full_name=name,
                    age=random.randint(52, 88),
                    gender=random.choice(["Male", "Female", "Female", "Male", "Other"]),
                    email=f"patient{i}@example.com", phone=f"90000000{i:02d}",
                    address="12 Anna Salai, Chennai",
                    education_years=random.randint(6, 20), ses=random.randint(1, 5),
                    medical_history=random.choice(
                        ["Hypertension, Type-2 Diabetes", "Hypothyroidism",
                         "No significant history", "Dyslipidaemia, mild stroke (2019)"]),
                    doctor_id=random.choice(doctors).id,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 150)))
        db.session.add(p)
        patients.append(p)
    db.session.flush()

    # link the demo patient login to the first patient record
    patients[0].user_id = patient_user.id
    patients[0].full_name = "Ravi Shankar"
    patients[0].email = patient_user.email

    for p in patients:
        for _ in range(random.randint(1, 3)):
            created = datetime.utcnow() - timedelta(days=random.randint(0, 160))
            cd = ClinicalData(patient_id=p.id, age=p.age, gender=p.gender,
                              education_years=p.education_years, ses=p.ses,
                              mmse=round(random.uniform(12, 30), 1),
                              etiv=round(random.uniform(1200, 1900), 1),
                              nwbv=round(random.uniform(0.64, 0.84), 3),
                              asf=round(random.uniform(0.88, 1.6), 3),
                              symptoms=random.choice(
                                  ["Forgetfulness, word-finding difficulty",
                                   "Disorientation in familiar places",
                                   "Mood swings, social withdrawal",
                                   "None reported"]),
                              notes="Routine screening visit.", created_at=created)
            db.session.add(cd)
            db.session.flush()
            res = predict_from_clinical({"mmse": cd.mmse, "nwbv": cd.nwbv})
            db.session.add(Prediction(
                patient_id=p.id, doctor_id=p.doctor_id, clinical_data_id=cd.id,
                source="clinical", result_label=res.label, confidence=res.confidence,
                risk_level=res.risk_level, probabilities=json.dumps(res.probabilities),
                recommendation=res.recommendation, model_version=res.model_version,
                created_at=created))

    for title, cat, icon, summary, content in ARTICLES:
        db.session.add(EducationArticle(title=title, category=cat, icon=icon,
                                        summary=summary, content=content,
                                        author_id=admin.id))

    db.session.add(Feedback(user_id=patient_user.id, rating=5,
                            subject="Very easy to understand my report",
                            message="The prediction report and the diet article were clear and helpful."))

    for action, detail in [("Login", "Administrator signed in"),
                           ("Patient Created", "PT-1004 added by Dr. Rohit Menon"),
                           ("MRI Uploaded", "Axial T1 scan stored for PT-1002"),
                           ("Prediction Generated", "Clinical prediction for PT-1007"),
                           ("Report Exported", "Monthly report exported to PDF")]:
        db.session.add(ActivityLog(user_id=admin.id, action=action, detail=detail,
                                   ip_address="127.0.0.1",
                                   created_at=datetime.utcnow() - timedelta(hours=random.randint(1, 60))))

    for uid in (admin.id, patient_user.id):
        db.session.add(Notification(user_id=uid, title="Welcome to NeuroCare AI",
                                    message="Explore the dashboard to get started.",
                                    icon="fa-hand-sparkles"))
        db.session.add(Notification(user_id=uid, title="Placeholder engine active",
                                    message="Predictions use a dummy service until the AI model is plugged in.",
                                    icon="fa-robot"))

    db.session.commit()
