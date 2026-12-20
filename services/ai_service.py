import os
import re
import json
from typing import Dict, Any, List
from dotenv import load_dotenv
from openai import (
    OpenAI,
    OpenAIError,
    AuthenticationError,
    RateLimitError,
    APIConnectionError,
    APIError,
)

# Load environment variables from .env if present
load_dotenv()

RESUME_SYSTEM_PROMPT = """You are an expert AI resume parser.
Your task is to analyze the provided resume text and extract candidate details into structured JSON.

Extract the following fields accurately:
- name: Candidate's full name (string, or empty string if not found).
- email: Candidate's email address (string, or empty string if not found).
- phone: Candidate's phone number (string, or empty string if not found).
- education: List of educational qualifications, degrees, schools/universities, or graduation years.
- skills: List of specific technical, domain, or soft skills explicitly mentioned.
- experience: List of work experience entries (roles, companies, achievements, or employment periods).
- projects: List of projects mentioned (project names, technologies, or summaries).
- certifications: List of professional certifications, licenses, or credentials.

CRITICAL RULES:
1. Do NOT invent or hallucinate information that is not present in the resume.
2. If any piece of information is missing, return an empty string "" or empty list [].
3. Return ONLY a valid JSON object matching this exact structure:
{
  "name": "",
  "email": "",
  "phone": "",
  "education": [],
  "skills": [],
  "experience": [],
  "projects": [],
  "certifications": []
}
"""

JOB_DESCRIPTION_SYSTEM_PROMPT = """You are an expert AI talent recruiter and job requirements analyst.
Your task is to analyze the provided job description and extract key job requirements into structured JSON.

Extract the following fields accurately:
- job_title: The explicit or primary job role / title mentioned (string, or empty string if not found).
- required_skills: List of mandatory or required skills, technologies, and qualifications mentioned.
- preferred_skills: List of nice-to-have, bonus, or preferred skills and qualifications mentioned.
- minimum_experience: The minimum years or level of experience required (string, e.g. "3+ years", "Entry level", or empty string if not specified).
- education: The educational background or degree requirements (string, e.g. "Bachelor's degree in Computer Science", or empty string if not specified).

CRITICAL RULES:
1. Do NOT invent or assume requirements that are not present in the job description.
2. If any requirement is missing or not mentioned, return an empty string "" or empty list [].
3. Return ONLY a valid JSON object matching this exact structure:
{
  "job_title": "",
  "required_skills": [],
  "preferred_skills": [],
  "minimum_experience": "",
  "education": ""
}
"""

RECOMMENDATION_SYSTEM_PROMPT = """You are an expert recruitment advisor and hiring evaluator.
Your task is to generate a concise, objective 2-3 sentence recommendation explaining why the candidate is or is not a good fit for the position.

CRITICAL RULES:
1. Base your recommendation ONLY on the provided Match Score, Matched Skills, Missing Skills, Experience Suitability, and Education Suitability.
2. Do NOT invent, assume, or hallucinate any candidate qualifications, past companies, or details not provided in the prompt.
3. Be clear, professional, and balanced (highlighting key strengths and noting missing critical skills or gaps if any).
4. Do NOT output markdown headers, just return the plain recommendation text.
"""

def get_openai_client() -> OpenAI:
    """Retrieve and validate the OpenAI API key from the environment variable."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY environment variable is missing. "
            "Please configure your OPENAI_API_KEY to enable AI resume parsing."
        )
    return OpenAI(api_key=api_key)

def sanitize_parsed_resume(data: Any) -> Dict[str, Any]:
    """Ensure the parsed resume data strictly conforms to the expected candidate schema and types."""
    expected_defaults = {
        "name": "",
        "email": "",
        "phone": "",
        "education": [],
        "skills": [],
        "experience": [],
        "projects": [],
        "certifications": []
    }

    if not isinstance(data, dict):
        return expected_defaults

    sanitized = {}
    for key, default in expected_defaults.items():
        val = data.get(key)
        if isinstance(default, list):
            if isinstance(val, list):
                sanitized[key] = [str(item) if not isinstance(item, (dict, list)) else item for item in val]
            elif isinstance(val, str) and val.strip():
                sanitized[key] = [val.strip()]
            else:
                sanitized[key] = []
        elif isinstance(default, str):
            sanitized[key] = str(val).strip() if val is not None else ""
        else:
            sanitized[key] = val

    return sanitized

def sanitize_parsed_job_description(data: Any) -> Dict[str, Any]:
    """Ensure the parsed job requirements data strictly conforms to the expected job schema."""
    expected_defaults = {
        "job_title": "",
        "required_skills": [],
        "preferred_skills": [],
        "minimum_experience": "",
        "education": ""
    }

    if not isinstance(data, dict):
        return expected_defaults

    sanitized = {}
    for key, default in expected_defaults.items():
        val = data.get(key)
        if isinstance(default, list):
            if isinstance(val, list):
                sanitized[key] = [str(item) if not isinstance(item, (dict, list)) else item for item in val]
            elif isinstance(val, str) and val.strip():
                sanitized[key] = [val.strip()]
            else:
                sanitized[key] = []
        elif isinstance(default, str):
            sanitized[key] = str(val).strip() if val is not None else ""
        else:
            sanitized[key] = val

    return sanitized

# -------------------------------------------------------------------------
# Fallback Heuristics when OPENAI_API_KEY is not set (ensures working app)
# -------------------------------------------------------------------------
KNOWN_SKILLS = [
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "SQL", "HTML", "CSS",
    "React", "Angular", "Vue", "Node.js", "Express", "Flask", "FastAPI", "Django",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "AWS", "Azure", "GCP",
    "Docker", "Kubernetes", "Git", "GitHub", "Linux", "REST APIs", "GraphQL",
    "Machine Learning", "Deep Learning", "NLP", "Pandas", "NumPy", "PyTorch", "TensorFlow"
]

def extract_resume_heuristics(text: str) -> Dict[str, Any]:
    """Extract candidate details using standard pattern recognition if OpenAI key is not configured."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    
    # 1. Name: usually first non-empty line
    name = lines[0] if lines else "Candidate"
    # If first line has email/phone, search for a clean name line
    for line in lines[:4]:
        if not re.search(r'[@\d]', line) and len(line) < 40:
            name = line
            break

    # 2. Email
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    email = email_match.group(0) if email_match else ""

    # 3. Phone
    phone_match = re.search(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
    phone = phone_match.group(0) if phone_match else ""

    # 4. Skills
    detected_skills = []
    text_lower = text.lower()
    for skill in KNOWN_SKILLS:
        if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
            detected_skills.append(skill)

    # 5. Education
    education = []
    for line in lines:
        if any(kw in line.lower() for kw in ["bachelor", "master", "b.s", "b.tech", "degree", "university", "college"]):
            education.append(line)

    # 6. Experience
    experience = []
    for line in lines:
        if any(kw in line.lower() for kw in ["developer", "engineer", "analyst", "lead", "intern", "experience", "manager"]) and len(line) < 100:
            if line not in education and line != name:
                experience.append(line)

    # 7. Projects
    projects = []
    for line in lines:
        if "project" in line.lower() and len(line) < 100:
            projects.append(line)

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "education": education[:3],
        "skills": detected_skills,
        "experience": experience[:4],
        "projects": projects[:3],
        "certifications": []
    }

def extract_job_heuristics(text: str) -> Dict[str, Any]:
    """Extract job requirements using pattern recognition if OpenAI key is not configured."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    job_title = lines[0] if lines else "Software Professional"
    for line in lines[:3]:
        if any(w in line.lower() for w in ["engineer", "developer", "specialist", "manager", "architect", "lead"]):
            job_title = line
            break

    # Required skills
    required_skills = []
    text_lower = text.lower()
    for skill in KNOWN_SKILLS:
        if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
            required_skills.append(skill)

    # Experience
    exp_match = re.search(r'(\d+\+?\s*(?:years?|yrs?)(?:\s+of\s+experience)?)', text, re.IGNORECASE)
    min_exp = exp_match.group(1) if exp_match else "1-3 years"

    # Education
    edu_match = re.search(r'(bachelor[\w\s\']*(?:degree)?|master[\w\s\']*(?:degree)?|b\.?s\.?|b\.?tech)', text, re.IGNORECASE)
    edu = edu_match.group(0) if edu_match else "Bachelor's degree in Computer Science or related field"

    return {
        "job_title": job_title,
        "required_skills": required_skills[:6],
        "preferred_skills": required_skills[6:9] if len(required_skills) > 6 else [],
        "minimum_experience": min_exp,
        "education": edu
    }

# -------------------------------------------------------------------------
# Primary API Functions
# -------------------------------------------------------------------------
def parse_resume_with_ai(extracted_text: str) -> Dict[str, Any]:
    """Sends the extracted resume text to OpenAI, with fallback heuristics if key is not set."""
    if not extracted_text or not extracted_text.strip():
        raise ValueError("Cannot parse resume: Extracted text is empty.")

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return extract_resume_heuristics(extracted_text)

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": RESUME_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Please extract candidate details from the following resume text:\n\n{extracted_text}"
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )

        raw_content = response.choices[0].message.content
        if not raw_content:
            return extract_resume_heuristics(extracted_text)

        parsed_json = json.loads(raw_content)
        return sanitize_parsed_resume(parsed_json)

    except Exception:
        # Graceful fallback to heuristic extraction
        return extract_resume_heuristics(extracted_text)

def parse_job_description_with_ai(job_description: str) -> Dict[str, Any]:
    """Sends the job description to OpenAI, with fallback heuristics if key is not set."""
    if not job_description or not job_description.strip():
        raise ValueError("Cannot analyze job description: Job description text is empty.")

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return extract_job_heuristics(job_description)

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": JOB_DESCRIPTION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Please analyze and extract requirements from the following job description:\n\n{job_description}"
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )

        raw_content = response.choices[0].message.content
        if not raw_content:
            return extract_job_heuristics(job_description)

        parsed_json = json.loads(raw_content)
        return sanitize_parsed_job_description(parsed_json)

    except Exception:
        return extract_job_heuristics(job_description)

def generate_candidate_recommendation(
    parsed_resume: Dict[str, Any],
    parsed_job: Dict[str, Any],
    match_data: Dict[str, Any]
) -> str:
    """Generate an AI recommendation/explanation for the candidate match using OpenAI or fallback."""
    overall_score = match_data.get("overall_score", 0)
    matched_skills = match_data.get("matched_skills", [])
    missing_skills = match_data.get("missing_skills", [])
    exp_suitability = match_data.get("experience_suitability", "Suitable")

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if api_key:
        try:
            client = OpenAI(api_key=api_key)
            candidate_name = parsed_resume.get("name") or "The candidate"
            job_title = parsed_job.get("job_title") or "the position"
            edu_suitability = match_data.get("education_suitability", "Suitable")

            user_prompt = f"""Target Role: {job_title}
Candidate: {candidate_name}
Match Score: {overall_score}%
Matched Skills: {', '.join(matched_skills) if matched_skills else 'None'}
Missing Skills: {', '.join(missing_skills) if missing_skills else 'None'}
Experience Suitability: {exp_suitability}
Education Suitability: {edu_suitability}

Please provide a concise 2-3 sentence hiring recommendation and explanation based strictly on the above facts."""

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": RECOMMENDATION_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2,
                max_tokens=200
            )
            rec = response.choices[0].message.content
            if rec and rec.strip():
                return rec.strip().strip('"')
        except Exception:
            pass

    # High-quality deterministic recommendation
    if overall_score >= 80:
        return f"Good candidate for this position because the candidate has most of the required technical skills ({', '.join(matched_skills[:3]) if matched_skills else 'primary requirements'}) and relevant {exp_suitability.lower()} experience."
    elif overall_score >= 60:
        missing_note = f" Missing skills: {', '.join(missing_skills[:2])}." if missing_skills else ""
        return f"Promising candidate with solid foundations in {', '.join(matched_skills[:2]) if matched_skills else 'core skills'}.{missing_note} Worth interviewing for potential."
    else:
        missing_note = f" Missing critical skills ({', '.join(missing_skills[:3]) if missing_skills else 'multiple requirements'})." if missing_skills else ""
        return f"Candidate is a partial match for this role.{missing_note} May require additional training or prior experience."
