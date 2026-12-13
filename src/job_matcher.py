
import re
import html

from src.database import get_all_jobs


# ==========================================
# SKILL NORMALIZATION
# ==========================================

def normalize_skill(skill):

    if not isinstance(skill, str):
        return ""

    skill = re.sub(r"\s*\([^)]*\)", "", skill)
    skill = " ".join(skill.strip().lower().split())

    python_aliases = [
        "python programming",
        "python beginner",
        "python basics",
        "python basic",
        "python fundamentals",
        "python development",
        "python developer",
        "python language",
        "python coding"
    ]

    if skill == "python" or skill in python_aliases:
        return "python"

    return skill


def normalize_skill_list(skills):

    normalized_skills = []

    for skill in skills:

        normalized = normalize_skill(skill)

        if normalized and normalized not in normalized_skills:
            normalized_skills.append(normalized)

    return normalized_skills


# ==========================================
# JOB DESCRIPTION CLEANING
# ==========================================

def clean_text(text):

    if not isinstance(text, str):
        return ""

    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==========================================
# SKILL COMPARISON
# ==========================================

def compare_skills(resume_skills, job_requirements):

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


# ==========================================
# ROLE MATCHING
# ==========================================

def match_role_keywords(target_role, job_title):

    target_keywords = normalize_skill_list(target_role.split())
    job_keywords = normalize_skill_list(job_title.split())

    if not target_keywords or not job_keywords:
        return False

    return any(
        keyword in job_keywords
        for keyword in target_keywords
    )


# ==========================================
# SENIORITY MATCHING
# ==========================================

def match_seniority(user_level, job_title):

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


# ==========================================
# CAREER PREFERENCE MATCHING
# ==========================================

def match_job_preferences(preferences, job):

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


# ==========================================
# PATCH 11: IMPROVED RELEVANT EVIDENCE
# ==========================================

def generate_relevant_evidence(
    resume_profile,
    job,
    matched_skills,
    missing_skills
):

    resume_skills = resume_profile.get("skills", [])

    description = clean_text(
        job.get("description", "")
    )

    required_skills = job.get("required_skills", [])

    # Matched Skill Evidence

    matched_skill_evidence = []

    for skill in matched_skills:

        original_resume_skill = next(
            (
                item for item in resume_skills
                if normalize_skill(item) == skill
            ),
            skill
        )

        matched_skill_evidence.append({
            "skill": skill,
            "resume_evidence": original_resume_skill
        })

    # Missing Skill Reasons

    missing_skill_reasons = []

    for skill in missing_skills:

        missing_skill_reasons.append({
            "skill": skill,
            "reason": (
                "This job requires this skill, "
                "but it was not found in the resume skills."
            )
        })

    # Skill Status and Explanation

    if not description:

        skill_status = "description_unavailable"

        skill_status_reason = (
            "Job description was not provided by the job source. "
            "Required skills could not be identified."
        )

    elif not required_skills:

        skill_status = "no_supported_skills"

        skill_status_reason = (
            "No supported skill keywords were identified "
            "in the available job description."
        )

    elif not missing_skills:

        skill_status = "all_matched"

        skill_status_reason = (
            "All identified job skills are present "
            "in the resume."
        )

    else:

        skill_status = "missing_skills_found"

        skill_status_reason = (
            "Some required job skills were not found "
            "in the resume."
        )

    # Job Description Evidence
    # Search both matched and missing required skills.

    description_evidence = []

    if description:

        sentences = re.split(
            r"(?<=[.!?])\s+",
            description
        )

        for skill in required_skills:

            pattern = (
                r"(?<!\w)"
                + re.escape(skill)
                + r"(?!\w)"
            )

            for sentence in sentences:

                if re.search(
                    pattern,
                    sentence,
                    re.IGNORECASE
                ):

                    description_evidence.append({
                        "skill": skill,
                        "evidence": sentence.strip()
                    })

                    break

    return {
        "matched_skill_evidence": matched_skill_evidence,
        "missing_skill_reasons": missing_skill_reasons,
        "job_description_evidence": description_evidence,
        "skill_status": skill_status,
        "skill_status_reason": skill_status_reason
    }


# ==========================================
# COMPLETE JOB MATCHING
# ==========================================

def match_job(resume_profile, preferences, job):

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

    # Generate Improved Evidence

    evidence = generate_relevant_evidence(
        resume_profile,
        job,
        skill_comparison["matched_skills"],
        skill_comparison["missing_skills"]
    )

    return {
        "matched_skills": skill_comparison["matched_skills"],
        "missing_skills": skill_comparison["missing_skills"],
        "skill_match_percentage": skill_percentage,
        "role_match": role_match,
        "seniority_match": seniority_match,
        "preference_match": preference_match,
        "relevant_evidence": evidence
    }


# ==========================================
# JOB SKILL EXTRACTION
# ==========================================

def extract_job_skills(description):

    if not isinstance(description, str):
        return []

    text = clean_text(description).lower()

    skill_keywords = [
        "python", "sql", "java", "javascript", "typescript",
        "c++", "go", "machine learning", "deep learning",
        "data analysis", "excel", "power bi", "tableau",
        "aws", "azure", "docker", "kubernetes", "git",
        "github", "rest api", "graphql", "pandas", "numpy",
        "scikit-learn",
        "microsoft word", "microsoft excel", "powerpoint",
        "microsoft office",
        "communication", "teamwork", "problem solving",
        "leadership", "time management", "patience",
        "empathy", "active listening",
        "teaching", "lesson planning", "classroom management",
        "psychological assessment", "case history taking",
        "counseling", "child behavior management",
        "autism spectrum disorder", "asd support",
        "mathematics"
    ]

    extracted_skills = []

    for skill in skill_keywords:

        pattern = (
            r"(?<!\w)"
            + re.escape(skill)
            + r"(?!\w)"
        )

        if re.search(pattern, text):

            extracted_skills.append(skill)

    return extracted_skills


# ==========================================
# MATCH ALL DATABASE JOBS
# ==========================================

def match_all_database_jobs(resume_profile, preferences):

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


# ==========================================
# DISPLAY MATCHING RESULTS
# ==========================================

def display_matching_results(matching_results):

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

        print(
            "Relevant Evidence:",
            result["relevant_evidence"]
        )
