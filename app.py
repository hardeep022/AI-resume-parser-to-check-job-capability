import os
import time
import uuid
import threading
from collections import defaultdict

import fitz  # PyMuPDF
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ---------------------------------------------------------------------------
# Demo mode (public deployment safety)
# When DEMO_MODE=1 the app NEVER uses a server-side OpenAI key: any key in
# the environment is dropped at startup, so parsing falls back to the local
# heuristic extractor in services/ai_service.py. Uploads are deleted right
# after text extraction, nothing is saved to the database, history is empty,
# uploads are capped at 5 MB and /analyze is rate limited per IP.
# Local/full mode (DEMO_MODE unset) behaves exactly as before.
# ---------------------------------------------------------------------------
DEMO_MODE = os.environ.get("DEMO_MODE", "").strip().lower() in {"1", "true", "yes", "on"}
if DEMO_MODE:
    os.environ.pop("OPENAI_API_KEY", None)

from services.ai_service import (
    parse_resume_with_ai,
    parse_job_description_with_ai,
    generate_candidate_recommendation,
)
from services.matching_service import calculate_candidate_match
from services.db_service import (
    init_db,
    save_candidate_analysis,
    get_all_candidates,
    get_candidate_by_id,
    delete_candidate,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or uuid.uuid4().hex
# Initialize SQLite database and candidates table
init_db()
app.config['MAX_CONTENT_LENGTH'] = (5 if DEMO_MODE else 16) * 1024 * 1024
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {'pdf'}

# Simple in-memory rate limit for demo mode: 10 analyses per IP per hour.
_RATE_LIMIT = 10
_RATE_WINDOW_SECONDS = 3600
_rate_lock = threading.Lock()
_rate_hits = defaultdict(list)


def _client_ip() -> str:
    forwarded = request.headers.get('X-Forwarded-For', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.remote_addr or 'unknown'


def _rate_limited(ip: str) -> bool:
    now = time.time()
    with _rate_lock:
        hits = [t for t in _rate_hits[ip] if now - t < _RATE_WINDOW_SECONDS]
        if len(hits) >= _RATE_LIMIT:
            _rate_hits[ip] = hits
            return True
        hits.append(now)
        _rate_hits[ip] = hits
        return False


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract all readable text from a PDF file using PyMuPDF (fitz).
    Validates that the file exists, can be read, and contains readable text.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF file not found at: {file_path}")

    try:
        doc = fitz.open(file_path)
    except Exception as e:
        raise ValueError(f"Could not open PDF file. The file may be corrupt or invalid: {str(e)}")

    try:
        if doc.is_encrypted:
            raise ValueError("The uploaded PDF is password-protected. Please upload an unprotected file.")

        pages_text = []
        for page_idx in range(len(doc)):
            page = doc[page_idx]
            page_content = page.get_text()
            if page_content and page_content.strip():
                pages_text.append(page_content.strip())

        extracted_text = "\n\n".join(pages_text).strip()

        if not extracted_text:
            raise ValueError(
                "The PDF does not contain readable text. "
                "Please make sure it is not a scanned image, blank, or empty document."
            )

        return extracted_text
    finally:
        doc.close()

@app.errorhandler(413)
def too_large(_error):
    limit_mb = 5 if DEMO_MODE else 16
    return jsonify({
        'status': 'error',
        'message': f'File too large. Maximum upload size is {limit_mb} MB.'
    }), 413

@app.route('/healthz')
def healthz():
    return jsonify({'status': 'ok', 'demo_mode': DEMO_MODE}), 200

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    if DEMO_MODE and _rate_limited(_client_ip()):
        return jsonify({
            'status': 'error',
            'message': 'Demo rate limit reached (10 analyses per hour). Please try again later.'
        }), 429

    # 1. Validate that a file was uploaded
    if 'resume' not in request.files:
        return jsonify({
            'status': 'error',
            'message': 'No resume file uploaded. Please select a PDF file.'
        }), 400

    file = request.files['resume']
    job_description = request.form.get('job_description', '').strip()

    if file.filename == '':
        return jsonify({
            'status': 'error',
            'message': 'No resume file selected. Please choose a PDF file to analyze.'
        }), 400

    # 2. Validate that the file is a PDF
    if not allowed_file(file.filename):
        return jsonify({
            'status': 'error',
            'message': 'Invalid file format. Only PDF files are allowed.'
        }), 400

    # 3. Validate that job description is provided
    if not job_description:
        return jsonify({
            'status': 'error',
            'message': 'Job description cannot be empty. Please enter the job requirements.'
        }), 400

    if DEMO_MODE and len(job_description) > 10000:
        return jsonify({
            'status': 'error',
            'message': 'Job description is too long for the demo (max 10,000 characters).'
        }), 400

    # 3. Save uploaded file inside uploads/ folder
    safe_basename = secure_filename(file.filename) or "resume.pdf"
    unique_name = f"{uuid.uuid4().hex[:8]}_{safe_basename}"
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)

    try:
        file.save(save_path)
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f"Failed to save file to uploads folder: {str(e)}"
        }), 500

    # 4. Extract readable text using PyMuPDF (fitz)
    try:
        extracted_text = extract_text_from_pdf(save_path)
    except ValueError as ve:
        return jsonify({
            'status': 'error',
            'message': str(ve)
        }), 400
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f"Failed to process PDF: {str(e)}"
        }), 500
    finally:
        # Demo mode never keeps uploaded resumes on disk.
        if DEMO_MODE:
            try:
                os.remove(save_path)
            except OSError:
                pass

    word_count = len(extracted_text.split())
    char_count = len(extracted_text)

    # 5. Send resume to OpenAI for structured parsing
    #    (in demo mode there is no API key, so this uses local heuristics)
    try:
        parsed_data = parse_resume_with_ai(extracted_text)
    except ValueError as ai_ve:
        return jsonify({
            'status': 'error',
            'message': str(ai_ve),
            'extracted_text': extracted_text,
            'filename': file.filename
        }), 400
    except Exception as ai_err:
        return jsonify({
            'status': 'error',
            'message': f"AI processing error on resume: {str(ai_err)}",
            'extracted_text': extracted_text,
            'filename': file.filename
        }), 500

    # 6. Analyze Job Description with OpenAI if provided
    parsed_job = None
    if job_description:
        try:
            parsed_job = parse_job_description_with_ai(job_description)
        except ValueError as job_ve:
            return jsonify({
                'status': 'error',
                'message': str(job_ve),
                'extracted_text': extracted_text,
                'parsed_data': parsed_data,
                'filename': file.filename
            }), 400
        except Exception as job_err:
            return jsonify({
                'status': 'error',
                'message': f"AI processing error on job description: {str(job_err)}",
                'extracted_text': extracted_text,
                'parsed_data': parsed_data,
                'filename': file.filename
            }), 500

    # 7. Candidate Matching System (Compare Resume vs Job Description)
    match_result = None
    if parsed_data and parsed_job:
        try:
            match_result = calculate_candidate_match(
                parsed_data,
                parsed_job,
                resume_raw_text=extracted_text
            )
            # Use OpenAI to generate short explanation/recommendation
            ai_recommendation = generate_candidate_recommendation(
                parsed_data,
                parsed_job,
                match_result
            )
            match_result['recommendation'] = ai_recommendation
        except Exception as match_err:
            # Fallback if matching encounters unexpected edge case
            match_result = {
                "overall_score": 0,
                "matched_skills": [],
                "missing_skills": parsed_job.get("required_skills", []),
                "experience_suitability": "Error calculating",
                "education_suitability": "Error calculating",
                "breakdown": {"skills_score": 0, "experience_score": 0, "education_score": 0, "projects_score": 0},
                "recommendation": f"Match evaluation notice: {str(match_err)}"
            }

    # 8. Save candidate analysis to SQLite database (skipped in demo mode:
    #    public demo uploads are never stored)
    candidate_id = None
    if not DEMO_MODE:
        try:
            candidate_id = save_candidate_analysis(
                parsed_data=parsed_data,
                match_result=match_result,
                resume_filename=file.filename,
                job_description=job_description
            )
        except Exception as db_err:
            print(f"Warning: Could not save to database: {str(db_err)}")

    return jsonify({
        'status': 'success',
        'message': 'Resume and job description successfully analyzed and matched!',
        'demo_mode': DEMO_MODE,
        'analysis_engine': 'local-heuristics (demo)' if DEMO_MODE else (
            'openai' if os.environ.get('OPENAI_API_KEY', '').strip() else 'local-heuristics'
        ),
        'candidate_id': candidate_id,
        'filename': file.filename,
        'saved_filename': None if DEMO_MODE else unique_name,
        'extracted_text': extracted_text,
        'parsed_data': parsed_data,
        'parsed_job': parsed_job,
        'match_result': match_result,
        'word_count': word_count,
        'char_count': char_count,
        'job_description_provided': bool(job_description)
    }), 200

@app.route('/history')
def history():
    """Render the Analysis History page (always empty in demo mode)."""
    candidates = [] if DEMO_MODE else get_all_candidates()
    return render_template('history.html', candidates=candidates)

@app.route('/api/candidates', methods=['GET'])
def api_get_candidates():
    """API endpoint to fetch all saved candidate analysis records."""
    if DEMO_MODE:
        return jsonify([]), 200
    return jsonify(get_all_candidates()), 200

@app.route('/api/candidates/<int:candidate_id>', methods=['GET'])
def api_get_candidate(candidate_id):
    """API endpoint to fetch a single saved candidate analysis by ID."""
    if DEMO_MODE:
        return jsonify({'status': 'error', 'message': 'Candidate not found'}), 404
    candidate = get_candidate_by_id(candidate_id)
    if not candidate:
        return jsonify({'status': 'error', 'message': 'Candidate not found'}), 404
    return jsonify({'status': 'success', 'candidate': candidate}), 200

@app.route('/api/candidates/<int:candidate_id>', methods=['DELETE'])
def api_delete_candidate(candidate_id):
    """API endpoint to delete a candidate analysis from the database."""
    if DEMO_MODE:
        return jsonify({'status': 'error', 'message': 'Deleting is disabled in demo mode.'}), 403
    success = delete_candidate(candidate_id)
    if success:
        return jsonify({'status': 'success', 'message': 'Analysis record deleted successfully.'}), 200
    return jsonify({'status': 'error', 'message': 'Candidate not found or already deleted.'}), 404

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5000'))
    host = '0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'
    debug = (
        os.environ.get('FLASK_DEBUG', '').strip().lower() in {'1', 'true', 'yes', 'on'}
        and not DEMO_MODE
    )
    app.run(debug=debug, host=host, port=port)
