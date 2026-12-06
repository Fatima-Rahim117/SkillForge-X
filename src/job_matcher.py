
import re
import html

from src.database import get_all_jobs

def normalize_skill(skill):
    """
    Convert a skill into a standard format.
    Remove beginner/advanced labels in brackets.
    """
    if not isinstance(skill, str):
        return ""

    skill = re.sub(r"\s*\([^)]*\)", "", skill)
    return " ".join(skill.strip().lower().split())

def normalize_skill_list(skills):
    """Normalize skills and remove duplicates."""

    normalized_skills = []

    for skill in skills:
        normalized = normalize_skill(skill)

        if normalized and normalized not in normalized_skills:
            normalized_skills.append(normalized)

    return normalized_skills


def compare_skills(resume_skills, job_requirements):
    """Compare resume skills with job requirements."""

    normalized_resume = normalize_skill_list(resume_skills)
    normalized_job = normalize_skill_list(job_requirements)

    matched_skills = [
        skill for skill in normalized_job
        if skill in normalized_resume
    ]

    missing_skills = [
        skill for skill in normalized_job
        if skill not in normalized_resume
    ]

    return {
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }


def calculate_skill_match_percentage(resume_skills, job_requirements):
    """Calculate percentage of matched job skills."""

    normalized_resume = normalize_skill_list(resume_skills)
    normalized_job = normalize_skill_list(job_requirements)

    if not normalized_job:
        return 0

    matched_skills = [
        skill for skill in normalized_job
        if skill in normalized_resume
    ]

    percentage = (
        len(matched_skills) / len(normalized_job)
    ) * 100

    return round(percentage, 2)


def match_role_keywords(target_role, job_title):
    """Check target role keywords against job title."""

    target_keywords = normalize_skill_list(target_role.split())
    job_keywords = normalize_skill_list(job_title.split())

    if not target_keywords or not job_keywords:
        return False

    return any(
        keyword in job_keywords
        for keyword in target_keywords
    )


def match_seniority(user_level, job_title):
    """Check job seniority against user experience level."""

    user_level = normalize_skill(user_level)
    job_title = normalize_skill(job_title)

    seniority_keywords = {
        "entry-level": ["junior", "entry-level", "intern", "trainee"],
        "beginner": ["junior", "entry-level", "intern", "trainee"],
        "experienced": ["senior", "lead", "principal", "experienced"]
    }

    if user_level not in seniority_keywords:
        return False

    return any(
        keyword in job_title
        for keyword in seniority_keywords[user_level]
    )


def match_job_preferences(preferences, job):
    """Compare user career preferences with job details."""

    preferred_location = normalize_skill(
        preferences.get("preferred_location", "")
    )

    job_location = normalize_skill(
        job.get("location", "")
    )

    preferred_job_type = normalize_skill(
        preferences.get("job_type", "")
    )

    job_type = normalize_skill(
        job.get("job_type", "")
    )

    remote_preference = preferences.get(
        "remote_preference", False
    )

    is_remote = (
        job_location == "remote"
        or job_type == "remote"
    )

    if is_remote:
        location_match = bool(remote_preference)
    elif preferred_location:
        location_match = preferred_location in job_location
    else:
        location_match = True

    remote_match = remote_preference or not is_remote

    job_type_match = (
        preferred_job_type in job_type
        if preferred_job_type and job_type != "remote"
        else True
    )

    return {
        "location_match": location_match,
        "remote_match": remote_match,
        "job_type_match": job_type_match
    }


def match_job(resume_profile, preferences, job):
    """Perform complete resume-to-job matching."""

    resume_skills = resume_profile.get("skills", [])
    job_requirements = job.get("required_skills", [])

    skill_comparison = compare_skills(
        resume_skills,
        job_requirements
    )

    skill_percentage = calculate_skill_match_percentage(
        resume_skills,
        job_requirements
    )

    role_match = match_role_keywords(
        preferences.get("target_role", ""),
        job.get("title", "")
    )

    seniority_match = match_seniority(
        preferences.get("experience_level", ""),
        job.get("title", "")
    )

    preference_match = match_job_preferences(
        preferences,
        job
    )

    return {
        "matched_skills": skill_comparison["matched_skills"],
        "missing_skills": skill_comparison["missing_skills"],
        "skill_match_percentage": skill_percentage,
        "role_match": role_match,
        "seniority_match": seniority_match,
        "preference_match": preference_match
    }


def extract_job_skills(description):
    """
    Extract recognized technical and professional skills
    from job descriptions.
    """

    if not isinstance(description, str):
        return []

    text = html.unescape(description)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.lower()

    skill_keywords = [
        # Programming and Technical Skills
        "python", "sql", "java", "javascript", "typescript",
        "c++", "go", "machine learning", "deep learning",
        "data analysis", "excel", "power bi", "tableau",
        "aws", "azure", "docker", "kubernetes", "git",
        "github", "rest api", "graphql", "pandas", "numpy",
        "scikit-learn",

        # Office and Computer Skills
        "microsoft word", "microsoft excel", "powerpoint",
        "microsoft office",

        # Professional and Soft Skills
        "communication", "teamwork", "problem solving",
        "leadership", "time management", "patience",
        "empathy", "active listening",

        # Teaching and Psychology
        "teaching", "lesson planning", "classroom management",
        "psychological assessment", "case history taking",
        "counseling", "child behavior management",
        "autism spectrum disorder", "asd support",
        "mathematics"
    ]

    extracted_skills = []

    for skill in skill_keywords:

        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

        if re.search(pattern, text):
            extracted_skills.append(skill)

    return extracted_skills


def match_all_database_jobs(resume_profile, preferences):
    """Match all database jobs against resume and preferences."""

    database_jobs = get_all_jobs()
    matching_results = []

    for job in database_jobs:

        job_data = {
            "id": job[0],
            "title": job[1],
            "company": job[2],
            "location": job[3],
            "job_type": job[4],
            "description": job[5],
            "required_skills": extract_job_skills(job[5])
        }

        result = match_job(
            resume_profile,
            preferences,
            job_data
        )

        matching_results.append({
            "job": job_data,
            "matching_result": result
        })

    return matching_results


def display_matching_results(matching_results):
    """Display job matching results in readable format."""

    for item in matching_results:

        job = item["job"]
        result = item["matching_result"]

        print("\n" + "=" * 50)
        print("Job Title:", job["title"])
        print("Company:", job["company"])
        print("Location:", job["location"])

        print("\nMatched Skills:", result["matched_skills"])
        print("Missing Skills:", result["missing_skills"])

        print(
            "Skill Match Percentage:",
            str(result["skill_match_percentage"]) + "%"
        )

        print("Role Match:", result["role_match"])
        print("Seniority Match:", result["seniority_match"])

        print("Preference Match:", result["preference_match"])
