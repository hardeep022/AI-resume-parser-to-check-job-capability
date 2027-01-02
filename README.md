# AI Resume Parser & Candidate Matching System

A lightweight, intelligent web application that analyzes PDF resumes against job descriptions, extracts structured candidate profiles, calculates an explainable match score (0–100%), and provides AI-driven hiring recommendations with SQLite persistence.

**🚀 Live Demo:** [ai-resume-parser-demo.onrender.com](https://ai-resume-parser-demo.onrender.com/) — try it with a sample resume (free hosting, first load may take ~1 minute).

---

## Features

1. **Clean Homepage UI**:
   - PDF drag-and-drop & file picker with real-time format validation.
   - Job description input area with character count.
   - Animated loading indicators and instant user feedback.

2. **Resume PDF Upload & Text Extraction**:
   - Secure server-side PDF storage inside `uploads/`.
   - High-performance text extraction using **PyMuPDF (`fitz`)**.
   - Validates that the PDF is non-empty and contains readable text.

3. **Structured Resume Parsing**:
   - Extracts structured candidate information into predictable JSON:
     - Name, Email, Phone
     - Education (degrees, universities)
     - Skills (technical, domain, soft)
     - Work Experience
     - Projects & Certifications
   - Built-in guardrails against hallucinating or inventing missing information.

4. **Job Description Analysis**:
   - Parses target job requirements into structured JSON:
     - Job Title
     - Required Skills
     - Preferred Skills
     - Minimum Experience
     - Education Requirements

5. **Candidate Matching System & Scoring (0–100%)**:
   - **Skills Match (50%)**: Direct comparison of candidate skills against required & preferred job skills.
   - **Experience Match (25%)**: Alignment of candidate background with minimum required years.
   - **Education Match (15%)**: Degree and field of study suitability.
   - **Projects / Relevance (10%)**: Project portfolio and practical keyword overlap.
   - Identifies exact **Matched Skills** (`✓`) and **Missing Required Skills** (`✗`).
   - Determines **Experience Suitability** and **Education Suitability** (`✓ Suitable`).

6. **AI Hiring Recommendations**:
   - Uses OpenAI (`gpt-4o-mini`) to generate concise, objective 2–3 sentence recommendations based strictly on the extracted facts and calculated match metrics.

7. **Interactive Results Dashboard**:
   - Displays a large circular match score badge (color-coded by fit).
   - Shows candidate profile and job requirements side-by-side.
   - "Analyze Another Resume" navigation button to quickly reset and evaluate more profiles.

8. **SQLite Database Persistence & History**:
   - Automatically stores every analysis record in `resume_parser.db`.
   - **Analysis History Page** with a responsive table showing candidate name, email, job title, match score, date, and actions.
   - **View** button to inspect complete saved analyses in an interactive modal.
   - **Delete** button to remove records from the database.

---

## Technologies Used

- **Backend**: Python 3.12, Flask 3.x, SQLite 3
- **PDF Extraction**: PyMuPDF (`fitz`)
- **AI / LLM Integration**: OpenAI API (`gpt-4o-mini`), `python-dotenv`
- **Frontend**: Vanilla HTML5, CSS3 (Custom Design System with Google Fonts Inter), Vanilla JavaScript (ES6)

---

## Basic Project Structure

```text
AI-resume-parser-to-check-job-capability/
├── app.py                     # Main Flask application & routes
├── requirements.txt           # Project dependencies
├── resume_parser.db           # SQLite database
├── .env.example               # Environment variables template
├── README.md                  # Project documentation
├── services/
│   ├── __init__.py
│   ├── ai_service.py          # OpenAI resume & job parsing and recommendation
│   ├── matching_service.py    # 0-100 match scoring logic and skill comparison
│   └── db_service.py          # SQLite database connection, queries, and deletion
├── static/
│   ├── css/
│   │   └── style.css          # Design system, components, responsive styles
│   └── js/
│       ├── main.js            # Homepage controller (upload, analyze, view toggle)
│       └── history.js         # History page controller (table view, modal, delete)
├── templates/
│   ├── index.html             # Homepage and candidate results dashboard
│   └── history.html           # Candidate analysis history page
└── uploads/                   # Uploaded resume PDF storage directory
```

---

## Installation Steps

### 1. Clone the Repository
```bash
git clone https://github.com/hardeep022/AI-resume-parser-to-check-job-capability.git
cd AI-resume-parser-to-check-job-capability
```

### 2. Install Required Dependencies
Ensure Python is installed, then run:
```powershell
pip install -r requirements.txt
```

---

## How to Configure `OPENAI_API_KEY`

The OpenAI API key is read securely through the `OPENAI_API_KEY` environment variable and is never exposed to frontend code or stored in the database.

### Option A: Using a `.env` File (Recommended)
1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` and add your API key:
   ```env
   OPENAI_API_KEY=sk-your-openai-api-key-here
   ```

### Option B: Setting in PowerShell Session
```powershell
$env:OPENAI_API_KEY="sk-your-openai-api-key-here"
```

> **Note**: The application includes built-in fallback heuristics, allowing core text extraction, matching calculations, and history functionality to operate smoothly even before an API key is configured.

---

## How to Run the Application

### Method 1: One-Click Launch (Recommended for Windows)
Simply **double-click** [`run.bat`](run.bat) in the project folder.

It automatically:
1. Verifies that Python is installed.
2. Automatically creates the required `uploads/` directory if missing.
3. Automatically installs and checks required dependencies from `requirements.txt`.
4. Launches the local Flask server.
5. Automatically opens [http://127.0.0.1:5000/](http://127.0.0.1:5000/) in your default web browser.

### Method 2: Manual Terminal Launch
Start the Flask development server from PowerShell or Command Prompt:
```powershell
python app.py
```

Then open your web browser and navigate to:
- **Homepage (New Analysis)**: [http://127.0.0.1:5000/](http://127.0.0.1:5000/)
- **Analysis History**: [http://127.0.0.1:5000/history](http://127.0.0.1:5000/history)

---

## Author

Developed & Built by **Hardeep**
