<div align="center">

# 🧠 NeuroCare AI
### An AI-Assisted Alzheimer's Disease Prediction & Patient Management System

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-3.0-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/TensorFlow-2.21-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white" alt="TensorFlow">
  <img src="https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Project-MCA%20Final%20Year-6C63FF?style=for-the-badge" alt="MCA Final Year Project">
</p>

<p>
  <strong>A web-based academic project exploring machine learning for Alzheimer's-related MRI image classification, supported by patient and clinical workflow features.</strong>
</p>

<p>
  <a href="#-overview">Overview</a> •
  <a href="#-features">Features</a> •
  <a href="#-technology-stack">Tech Stack</a> •
  <a href="#-getting-started">Getting Started</a> •
  <a href="#-project-structure">Structure</a> •
  <a href="#-disclaimer">Disclaimer</a>
</p>

</div>

---

## ✨ Overview

**NeuroCare AI** is an MCA final-year project developed to demonstrate how a web application can bring together an Alzheimer's-related MRI classification workflow and supporting patient-management functionality.

The project combines a Flask application, a relational database, web-based dashboards and a machine-learning experimentation pipeline. The model-development work explores MRI image classification across four categories:

- **Non-Demented**
- **Very Mild Demented**
- **Mild Demented**
- **Moderate Demented**

> The class labels above describe the dataset categories used in the academic model workflow. They are not a medical diagnosis.

## 🎯 Project Goals

- Explore deep-learning techniques for classifying brain MRI images.
- Build a structured web application for patient and clinical workflow management.
- Organize prediction records, reports and supporting information.
- Demonstrate integration concepts across Python, Flask, databases and machine learning.

## 🚀 Features

### Application modules

| Module | Description |
|---|---|
| Authentication | User sign-in and access-controlled application areas |
| Role-based access | Separate application roles for administrative, doctor and patient workflows |
| Dashboard | Centralized view of application information |
| Patient management | Maintain patient-related records |
| Doctor management | Organize doctor information |
| MRI management | Upload and manage MRI image records |
| Prediction records | Store and review prediction-related information |
| Reports | View report records and use the browser print workflow for PDF saving |
| Education | Present Alzheimer's-related educational content |
| Feedback | Capture user feedback |
| Administration | Manage application-level information and activity |

### Machine-learning exploration

- CNN-based image-classification experimentation.
- EfficientNetB0-based model development.
- Four MRI dataset categories.
- Image preprocessing and model evaluation workflows.

**Model experiment note:** The development work includes an EfficientNetB0 experiment using 224 × 224 image inputs. A previously recorded held-out accuracy was approximately **56.76%**. This is an experimental result, not a clinically validated performance claim. Check the model evaluation output from your current local version before quoting a newer result.

**Application integration note:** The repository's existing project documentation describes the web prediction service as a placeholder/demo workflow. Do not assume the trained CNN is serving live predictions through the web interface unless that integration has been verified in the current code.

## 🧰 Technology Stack

| Area | Technologies |
|---|---|
| Language | Python |
| Backend | Flask 3, Flask-SQLAlchemy |
| Database | SQLite, SQLAlchemy |
| Frontend | HTML, CSS, JavaScript, Bootstrap-based interface |
| Deep learning | TensorFlow / Keras, EfficientNetB0 experimentation |
| Image processing | Pillow |
| Machine learning utilities | scikit-learn, NumPy |
| Visualization | Matplotlib, Seaborn |
| Data acquisition | Hugging Face Datasets; optional Kaggle fallback |

## 🖥️ Application Screenshots

Add screenshots from your running application to make this repository easier to understand.

Create this folder:

```text
docs/
└── screenshots/
    ├── dashboard.png
    ├── mri-upload.png
    ├── prediction.png
    └── reports.png
```

Then replace this section with:

```markdown
| Dashboard | MRI Upload |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![MRI Upload](docs/screenshots/mri-upload.png) |

| Prediction Workflow | Reports |
|---|---|
| ![Prediction](docs/screenshots/prediction.png) | ![Reports](docs/screenshots/reports.png) |
```

Only add screenshots that exist in the repository.

## ⚙️ Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/dileepgowda17/NueroCare-AI.git
cd NueroCare-AI
```

### 2. Create a virtual environment

**Windows (Command Prompt):**

```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> TensorFlow installation compatibility depends on your Python version and operating system. If installation fails, use a Python version supported by the TensorFlow release pinned in `requirements.txt`.

### 4. Configure environment variables

Create a local `.env` file if your configuration requires environment variables. Keep secret keys and credentials out of Git.

Example:

```env
SECRET_KEY=replace-with-a-long-random-secret
```

Use the variable names expected by your local `config.py`. Never commit real credentials.

### 5. Run the application

```bash
python app.py
```

Open your browser at:

```text
http://127.0.0.1:5000
```

If the application requires database initialization or model files, follow the setup steps defined in the current source code and ensure the required files are present locally.

## 📁 Project Structure

The repository is organized into application, data, machine-learning and presentation layers. The main folders include:

```text
NueroCare-AI/
│
├── app.py                  # Flask application entry point
├── config.py               # Application configuration
├── requirements.txt        # Python dependencies
│
├── database/               # Database setup and seed utilities
├── data/                   # Dataset and application data
├── ml/                     # Machine-learning pipeline and experiments
├── models/                 # Application/model support files
├── models_ml/              # Trained ML model artifacts
│
├── routes/                 # Flask route modules / blueprints
├── services/               # Application services
├── utils/                  # Shared utilities and helpers
│
├── templates/              # Jinja2 HTML templates
├── static/                 # CSS, JavaScript and image assets
├── uploads/                # Uploaded files
│
├── evaluate_model.py       # Model evaluation utility
└── README.md               # Project documentation
```

*This is a high-level guide; consult the repository for the exact files and modules in your current checkout.*

## 🔬 Model Evaluation

For reproducible model reporting, document the following alongside any accuracy figure:

- Dataset source and version.
- Train, validation and test split strategy.
- Image preprocessing and input dimensions.
- Model architecture and checkpoint used.
- Per-class precision, recall and F1-score.
- Confusion matrix and held-out test accuracy.

Accuracy alone may hide poor performance on individual classes, especially when the dataset is imbalanced. Do not describe an experimental score as clinical accuracy.

## 🔐 Security Notes

- Do not commit `.env` files, API keys, passwords or private tokens.
- Do not commit your `.venv/` directory or Python cache files.
- Use unique secrets for deployed environments.
- Change or disable any demo credentials before making the application publicly accessible.
- Do not use real patient-identifiable information in a public repository.

## 🛣️ Future Improvements

- Complete and verify end-to-end CNN inference integration in the Flask prediction workflow.
- Add explainability visualizations such as Grad-CAM, where appropriate.
- Improve evaluation with class-wise metrics and independent test data.
- Add automated tests for authentication, uploads and prediction workflows.
- Improve deployment configuration, logging and security hardening.

## ⚠️ Disclaimer

**NeuroCare AI is an academic demonstration project and is not a medical device.** It is not intended to diagnose Alzheimer's disease, recommend treatment, or replace a qualified healthcare professional. MRI classification outputs and model metrics are experimental and may be inaccurate. Any real clinical use would require rigorous independent validation, regulatory review and qualified medical oversight.

## 👨‍💻 Author

**Dileep Gowda**

MCA Student | Python | Flask | Machine Learning | Deep Learning

- GitHub: [@dileepgowda17](https://github.com/dileepgowda17)
- Project: [NeuroCare AI](https://github.com/dileepgowda17/NueroCare-AI)

---

<div align="center">

**Built as an MCA final-year academic project.**

If you find this project interesting, consider giving the repository a ⭐.

</div>
