"""Input validation for student profiles and for AI-generated output.
AI output is never trusted: every field is checked, trimmed and coerced here."""
import re

OPTIONS = {
    "degree": ["B.Tech / B.E.", "BCA", "B.Sc", "BBA", "B.Com", "BA", "B.Des", "Other"],
    "year": ["1st year", "2nd year", "3rd year", "4th year", "Final year / Graduated"],
    "academic_interests": ["Mathematics", "Programming", "Electronics", "Statistics", "Management",
                           "Economics", "Psychology", "Design", "Physics", "Communication"],
    "areas_of_interest": ["Web & Apps", "Data & Analytics", "Artificial Intelligence", "Design & Creativity",
                          "Security", "Business & Marketing", "Cloud & DevOps", "Research"],
    "technical_skills": ["Python", "Java", "C/C++", "JavaScript", "HTML/CSS", "SQL", "React", "Git",
                         "Machine Learning", "Statistics", "Data Visualization", "Excel", "Linux",
                         "Networking", "Figma", "Cloud basics"],
    "non_technical_skills": ["Communication", "Teamwork", "Leadership", "Problem Solving", "Creativity",
                             "Time Management", "Writing", "Public Speaking", "Critical Thinking"],
    "work_environment": ["Startup", "Large company", "Remote", "Research / Lab", "Freelance", "Flexible / Hybrid"],
    "learning_style": ["Visual (videos & diagrams)", "Reading (docs & books)",
                       "Hands-on (practice & projects)", "Social (group study)"],
}
LIST_FIELDS = ["academic_interests", "areas_of_interest", "technical_skills", "non_technical_skills"]
DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]

SAMPLES = {
    "aarav": {"name": "Aarav (CSE, 3rd year)", "degree": "B.Tech / B.E.", "branch": "Computer Science",
              "year": "3rd year", "academic_interests": ["Programming", "Mathematics"],
              "areas_of_interest": ["Artificial Intelligence", "Data & Analytics"],
              "technical_skills": ["Python", "SQL", "Git"], "non_technical_skills": ["Problem Solving", "Teamwork"],
              "work_environment": "Startup", "learning_style": "Hands-on (practice & projects)",
              "career_goals": "I want to build smart apps that use data and AI."},
    "meera": {"name": "Meera (BBA, 2nd year)", "degree": "BBA", "branch": "Marketing",
              "year": "2nd year", "academic_interests": ["Management", "Communication", "Psychology"],
              "areas_of_interest": ["Business & Marketing", "Design & Creativity"],
              "technical_skills": ["Excel"], "non_technical_skills": ["Communication", "Creativity", "Writing"],
              "work_environment": "Flexible / Hybrid", "learning_style": "Visual (videos & diagrams)",
              "career_goals": "I enjoy creating campaigns and want a career that mixes creativity with analytics."},
    "rohan": {"name": "Rohan (ECE, 4th year)", "degree": "B.Tech / B.E.", "branch": "Electronics and Communication",
              "year": "4th year", "academic_interests": ["Electronics", "Physics"],
              "areas_of_interest": ["Security", "Cloud & DevOps"],
              "technical_skills": ["Linux", "Networking", "C/C++"], "non_technical_skills": ["Critical Thinking"],
              "work_environment": "Large company", "learning_style": "Reading (docs & books)",
              "career_goals": "I like understanding how systems work and how they get attacked and protected."},
}


def _text(value, limit):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def validate_profile(data):
    """Return (clean_profile, errors). Errors is a dict of field -> message."""
    if not isinstance(data, dict):
        return None, {"form": "Invalid form data."}
    clean, errors = {}, {}
    clean["name"] = _text(data.get("name"), 60)
    clean["branch"] = _text(data.get("branch"), 80)
    clean["career_goals"] = _text(data.get("career_goals"), 400)
    for field in ("degree", "year", "work_environment", "learning_style"):
        value = _text(data.get(field), 60)
        clean[field] = value if value in OPTIONS[field] else ""
    for field in LIST_FIELDS:
        raw = data.get(field) if isinstance(data.get(field), list) else []
        clean[field] = [v for v in OPTIONS[field] if v in raw]
    required = {"name": "Enter your name.", "degree": "Choose your degree.", "branch": "Enter your branch.",
                "year": "Choose your current year.", "work_environment": "Choose a working environment.",
                "learning_style": "Choose a learning style."}
    for field, msg in required.items():
        if not clean[field]:
            errors[field] = msg
    if len(clean["career_goals"]) < 5:
        errors["career_goals"] = "Describe your career goals in a sentence."
    if not clean["academic_interests"]:
        errors["academic_interests"] = "Pick at least one academic interest."
    if not clean["areas_of_interest"]:
        errors["areas_of_interest"] = "Pick at least one area of interest."
    if not clean["technical_skills"] and not clean["non_technical_skills"]:
        errors["technical_skills"] = "Pick at least one skill (technical or non-technical)."
    return clean, errors


def _str_list(value, max_items, limit=160):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    out = [_text(v, limit) for v in value if isinstance(v, (str, int, float))]
    return [v for v in out if v][:max_items]


def _no_urls(text):
    return re.sub(r"https?://\S+|www\.\S+", "", text).strip()


def clean_recommendations(data):
    """Validate Gemini's career output. Raises ValueError if unusable."""
    items = data.get("recommendations") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("recommendations missing")
    result = []
    for item in items:
        if not isinstance(item, dict):
            continue
        rec = {
            "title": _text(item.get("title"), 80),
            "description": _text(item.get("description"), 500),
            "why_match": _text(item.get("why_match"), 600),
            "technical_skills": _str_list(item.get("technical_skills"), 8, 50),
            "soft_skills": _str_list(item.get("soft_skills"), 6, 50),
            "beginner_projects": _str_list(item.get("beginner_projects"), 4),
            "difficulty": item.get("difficulty") if item.get("difficulty") in DIFFICULTIES else "Intermediate",
            "future_opportunities": _str_list(item.get("future_opportunities"), 5),
        }
        if rec["title"] and rec["description"] and rec["technical_skills"] and rec["beginner_projects"]:
            result.append(rec)
    if len(result) < 3:
        raise ValueError("fewer than 3 valid recommendations")
    return result[:3]


def clean_roadmap(data):
    """Validate Gemini's 12-week roadmap. Raises ValueError if unusable."""
    weeks = data.get("weeks") if isinstance(data, dict) else None
    if not isinstance(weeks, list) or len(weeks) != 12:
        raise ValueError("roadmap must have 12 weeks")
    result = []
    for i, w in enumerate(weeks, start=1):
        if not isinstance(w, dict):
            raise ValueError("bad week")
        week = {
            "week": i,
            "title": _text(w.get("title"), 90),
            "topics": _str_list(w.get("topics"), 5),
            "skills": _str_list(w.get("skills"), 5, 60),
            "exercises": _str_list(w.get("exercises"), 4),
            "mini_project": _text(w.get("mini_project"), 200),
            "resources": [r for r in (_no_urls(x) for x in _str_list(w.get("resources"), 4, 200)) if r],
            "milestone": _text(w.get("milestone"), 200),
        }
        if not (week["title"] and week["topics"] and week["exercises"] and week["mini_project"] and week["milestone"]):
            raise ValueError("incomplete week")
        result.append(week)
    return result
