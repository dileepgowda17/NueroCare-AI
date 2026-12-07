# NeuroCare AI — Alzheimer's Disease Prediction System
Flask + SQLAlchemy + SQLite + Bootstrap 5 + Chart.js · MCA Final Year Project

## How to run

```bash
# 1. Unzip and enter the folder
cd alzheimer_prediction_system

# 2. Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the app (database + demo data are created automatically)
python app.py

# 5. Open the browser
http://127.0.0.1:5000
```

## Demo logins
| Role    | Email                  | Password   |
|---------|------------------------|------------|
| Admin   | admin@neurocare.com    | admin123   |
| Doctor  | rohit@neurocare.com    | doctor123  |
| Patient | patient@neurocare.com  | patient123 |

To reset everything, delete `database/neurocare.db` and restart.

## Project structure
```
app.py                  Application factory, blueprints, error handlers
config.py               Config classes (secret key, uploads, pagination)
database/seed.py        Idempotent demo data seeding
models/models.py        13 tables: users, roles, patients, doctors, mri_images,
                        clinical_data, predictions, reports, feedback,
                        education_articles, activity_logs, notifications, settings
routes/                 main, auth, dashboard, patients, doctors, mri,
                        prediction, reports, education, feedback, admin
services/               prediction_service.py (placeholder), report_service.py
utils/                  decorators (RBAC), validators, helpers
templates/              Jinja2 pages + partials (sidebar, topbar, pagination)
static/css|js|images    Design system + interactions
uploads/                MRI images (served through an authenticated route)
```

## Future AI integration
All inference lives in `services/prediction_service.py`, which exposes:
`predict_from_clinical(features)`, `predict_from_mri(image_path)` and
`predict_hybrid(features, image_path)`. Replace their bodies with a CNN
(MRI) and Random Forest (clinical) model returning the same keys
(`label`, `confidence`, `risk_level`, `probabilities`, `recommendation`,
`model_version`) — the UI, routes and database stay unchanged.

## Notes
- PDF export uses the browser print engine on `/reports/<id>/print` (Save as PDF).
- Predictions are dummy output for academic demonstration only, never diagnosis.
