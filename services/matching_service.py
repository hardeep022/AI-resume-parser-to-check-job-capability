import re
from typing import Dict, Any, List, Tuple

def normalize_skill(skill: str) -> str:
    """Normalize skill string for case-insensitive and symbol-agnostic comparison."""
    if not skill:
        return ""
    # Lowercase and clean special punctuation but preserve alphanumeric and common signs like C++, C#, .NET
    s = skill.lower().strip()
    s = re.sub(r'[\(\)\[\]\,]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def skill_matches(skill_needle: str, candidate_skills: List[str], full_text: str = "") -> bool:
    """
    Check if a skill requirement is present in candidate skills or resume text.
    Handles exact matches, variations like 'react' vs 'react.js', and acronyms.
    """
    needle = normalize_skill(skill_needle)
    if not needle:
        return False

    for c_skill in candidate_skills:
        c_norm = normalize_skill(c_skill)
        if not c_norm:
            continue
        # Exact match
        if needle == c_norm:
            return True
        # Substring / variant match (e.g., 'react' in 'react.js' or 'react native')
        if (len(needle) >= 3 and needle in c_norm) or (len(c_norm) >= 3 and c_norm in needle):
            return True

    # Fallback to whole word search in full resume text if available
    if full_text:
        pattern = r'\b' + re.escape(needle) + r'\b'
        if re.search(pattern, full_text, re.IGNORECASE):
            return True

    return False

def extract_years_from_text(text: str) -> float:
    """Extract maximum numerical years of experience mentioned in a string."""
    if not text:
        return 0.0
    matches = re.findall(r'(\d+(?:\.\d+)?)\s*(?:\+|-)?\s*(?:years?|yrs?)', text, re.IGNORECASE)
    if matches:
        try:
            return max([float(m) for m in matches])
        except ValueError:
            return 0.0
    return 0.0

def evaluate_experience(candidate_experience: List[Any], min_exp_str: str) -> Tuple[float, str]:
    """
    Evaluate experience match (out of 25 points).
    Returns (score, suitability_label).
    """
    required_years = extract_years_from_text(min_exp_str)
    
    # Calculate candidate years or number of distinct roles
    exp_text = " ".join([str(item) for item in candidate_experience])
    cand_years = extract_years_from_text(exp_text)
    num_roles = len(candidate_experience)

    # If candidate text mentions years directly, use it; otherwise approximate 1.5-2 years per role
    estimated_years = max(cand_years, num_roles * 1.5)

    if required_years > 0:
        if estimated_years >= required_years:
            return (25.0, "Suitable")
        elif estimated_years >= (required_years - 1.5):
            return (18.0, "Partially Suitable")
        elif estimated_years > 0:
            return (10.0, "Needs More Experience")
        else:
            return (5.0, "No Prior Experience Listed")
    else:
        # Job has no explicit minimum years
        if num_roles > 0 or estimated_years > 0:
            return (25.0, "Suitable")
        else:
            return (20.0, "Suitable (Entry Level)")

def evaluate_education(candidate_education: List[Any], job_education: str) -> Tuple[float, str]:
    """
    Evaluate education match (out of 15 points).
    Returns (score, suitability_label).
    """
    if not job_education or not job_education.strip():
        # Job didn't specify education requirements
        if candidate_education:
            return (15.0, "Suitable")
        return (12.0, "Not Specified")

    cand_edu_text = " ".join([str(item) for item in candidate_education]).lower()
    job_edu_norm = job_education.lower()

    # Education levels ranking
    degree_keywords = [
        ("phd", 4),
        ("doctorate", 4),
        ("master", 3),
        ("m.s", 3),
        ("m.tech", 3),
        ("mba", 3),
        ("bachelor", 2),
        ("b.s", 2),
        ("b.tech", 2),
        ("b.e", 2),
        ("bca", 2),
        ("diploma", 1),
        ("degree", 2)
    ]

    job_level = 0
    for kw, lvl in degree_keywords:
        if kw in job_edu_norm:
            job_level = max(job_level, lvl)

    cand_level = 0
    for kw, lvl in degree_keywords:
        if kw in cand_edu_text:
            cand_level = max(cand_level, lvl)

    if not candidate_education:
        return (5.0, "Missing Education Details")

    if job_level == 0:
        # Generic check
        return (15.0, "Suitable")

    if cand_level >= job_level:
        return (15.0, "Suitable")
    elif cand_level > 0:
        return (10.0, "Partially Suitable")
    else:
        return (8.0, "Partially Suitable")

def evaluate_projects(candidate_projects: List[Any], matched_skills_count: int) -> float:
    """
    Evaluate projects / practical relevance (out of 10 points).
    """
    num_projects = len(candidate_projects) if isinstance(candidate_projects, list) else 0
    if num_projects >= 2:
        return 10.0
    elif num_projects == 1:
        return 7.0
    elif matched_skills_count >= 3:
        # Candidate has strong relevant skills demonstrating practical ability
        return 6.0
    else:
        return 3.0

def calculate_candidate_match(parsed_resume: Dict[str, Any], parsed_job: Dict[str, Any], resume_raw_text: str = "") -> Dict[str, Any]:
    """
    Calculate the candidate match score from 0 to 100 based on:
    - Skills match: 50%
    - Experience match: 25%
    - Education match: 15%
    - Projects/relevance: 10%

    Args:
        parsed_resume (dict): Structured resume data (skills, experience, education, projects, etc.)
        parsed_job (dict): Structured job requirements (required_skills, preferred_skills, experience, education)
        resume_raw_text (str): Optional full extracted text for deep skill verification

    Returns:
        dict: Complete matching report including score, matched/missing skills, and suitability.
    """
    candidate_skills = parsed_resume.get("skills", [])
    if not isinstance(candidate_skills, list):
        candidate_skills = []

    required_skills = parsed_job.get("required_skills", [])
    if not isinstance(required_skills, list):
        required_skills = []

    preferred_skills = parsed_job.get("preferred_skills", [])
    if not isinstance(preferred_skills, list):
        preferred_skills = []

    # 1. Skills Matching (Max 50 points)
    matched_skills = []
    missing_skills = []

    # Match required skills
    for req in required_skills:
        if skill_matches(req, candidate_skills, resume_raw_text):
            matched_skills.append(req)
        else:
            missing_skills.append(req)

    # Match preferred skills
    matched_preferred = []
    for pref in preferred_skills:
        if skill_matches(pref, candidate_skills, resume_raw_text):
            matched_preferred.append(pref)
            if pref not in matched_skills:
                matched_skills.append(pref)

    # Calculate skills score
    if required_skills and preferred_skills:
        req_ratio = len([s for s in required_skills if s in matched_skills]) / len(required_skills)
        pref_ratio = len(matched_preferred) / len(preferred_skills)
        skills_score = (req_ratio * 40.0) + (pref_ratio * 10.0)
    elif required_skills:
        req_ratio = len([s for s in required_skills if s in matched_skills]) / len(required_skills)
        skills_score = req_ratio * 50.0
    elif candidate_skills:
        # If job didn't specify distinct skills list
        skills_score = 40.0
    else:
        skills_score = 15.0

    skills_score = round(min(50.0, max(0.0, skills_score)), 1)

    # 2. Experience Matching (Max 25 points)
    exp_score, exp_suitability = evaluate_experience(
        parsed_resume.get("experience", []),
        parsed_job.get("minimum_experience", "")
    )
    exp_score = round(min(25.0, max(0.0, exp_score)), 1)

    # 3. Education Matching (Max 15 points)
    edu_score, edu_suitability = evaluate_education(
        parsed_resume.get("education", []),
        parsed_job.get("education", "")
    )
    edu_score = round(min(15.0, max(0.0, edu_score)), 1)

    # 4. Projects / Practical Relevance (Max 10 points)
    projects_score = evaluate_projects(
        parsed_resume.get("projects", []),
        len(matched_skills)
    )
    projects_score = round(min(10.0, max(0.0, projects_score)), 1)

    # 5. Overall Match Score (0 - 100)
    overall_score = int(round(skills_score + exp_score + edu_score + projects_score))
    overall_score = max(0, min(100, overall_score))

    # Generate default/template recommendation
    default_rec = generate_rule_based_recommendation(
        overall_score,
        matched_skills,
        missing_skills,
        exp_suitability,
        edu_suitability
    )

    return {
        "overall_score": overall_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "experience_suitability": exp_suitability,
        "education_suitability": edu_suitability,
        "breakdown": {
            "skills_score": skills_score,
            "skills_max": 50,
            "experience_score": exp_score,
            "experience_max": 25,
            "education_score": edu_score,
            "education_max": 15,
            "projects_score": projects_score,
            "projects_max": 10
        },
        "recommendation": default_rec
    }

def generate_rule_based_recommendation(
    overall_score: int,
    matched_skills: List[str],
    missing_skills: List[str],
    exp_suitability: str,
    edu_suitability: str
) -> str:
    """Provide a transparent, reliable fallback recommendation."""
    matched_count = len(matched_skills)
    missing_count = len(missing_skills)

    if overall_score >= 80:
        base = "Strong candidate for this position."
        reason = f" The candidate matches {matched_count} key skill(s) and has {exp_suitability.lower()} experience."
        if missing_skills:
            note = f" May need brief onboarding for missing skill(s): {', '.join(missing_skills[:2])}."
        else:
            note = " Meets all primary technical requirements."
        return base + reason + note
    elif overall_score >= 60:
        base = "Promising candidate with relevant fundamentals."
        reason = f" Possesses key strengths in {', '.join(matched_skills[:3]) if matched_skills else 'core areas'}, but lacks required skill(s): {', '.join(missing_skills[:3]) if missing_skills else 'some requirements'}."
        return base + reason
    else:
        base = "Moderate match for this specific role."
        reason = f" The candidate is missing critical skill(s) ({', '.join(missing_skills[:3]) if missing_skills else 'several requirements'}) and experience is {exp_suitability.lower()}."
        return base + reason
