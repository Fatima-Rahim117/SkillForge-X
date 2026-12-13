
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


def calculate_skill_match_percentage(
    resume_skills,
    job_requirements
):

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

    if not target_role or not job_title:
        return False

    target = clean_text(target_role).lower()
    title = clean_text(job_title).lower()

    target = re.sub(r"[^a-z0-9+#]+", " ", target)
    title = re.sub(r"[^a-z0-9+#]+", " ", title)

    target = " ".join(target.split())
    title = " ".join(title.split())

    if not target or not title:
        return False

    # Exact role phrase match.

    if target in title:
        return True

    # Generic words should not create a false role match.

    generic_words = {
        "developer",
        "engineer",
        "intern",
        "internship",
        "junior",
        "senior",
        "trainee",
        "entry",
        "level",
        "job",
        "position"
    }

    target_words = target.split()

    specific_words = [
        word for word in target_words
        if word not in generic_words
    ]

    title_words = set(title.split())

    # Example:
    # Python Developer requires Python in the job title.
    # "Developer" alone is not enough.

    if specific_words:

        return all(
            word in title_words
            for word in specific_words
        )

    # For targets containing only generic role words,
    # require a meaningful role phrase.

    generic_role_phrases = {
        "developer": ["developer"],
        "engineer": ["engineer"],
        "software engineer": [
            "software engineer",
            "software developer"
        ]
    }

    phrases = generic_role_phrases.get(target, [])

    return any(
        phrase in title
        for phrase in phrases
    )


# ==========================================
# SENIORITY NORMALIZATION
# ==========================================

def normalize_seniority(value):

    if not value:
        return "Unknown"

    value = str(value).strip().lower()

    if re.search(
        r"\b(entry[- ]level|junior|intern|internship|"
        r"graduate|trainee|fresher|beginner)\b",
        value
    ):
        return "Entry-level"

    if re.search(
        r"\b(mid[- ]level|midlevel|intermediate|experienced)\b",
        value
    ):
        return "Mid-level"

    if re.search(
        r"\b(senior|sr\.?|lead|principal|director)\b",
        value
    ):
        return "Senior-level"

    return "Unknown"


# ==========================================
# EXPERIENCE REQUIREMENT HELPERS
# ==========================================

def get_experience_year_range(experience_required):

    if not experience_required:
        return None

    text = str(experience_required).lower()

    range_match = re.search(
        r"(\d+)\s*(?:-|–|to)\s*(\d+)\s*(?:years?|yrs?)",
        text
    )

    if range_match:

        return (
            int(range_match.group(1)),
            int(range_match.group(2))
        )

    single_match = re.search(
        r"(\d+)\+?\s*(?:years?|yrs?)",
        text
    )

    if single_match:

        years = int(single_match.group(1))

        return (years, years)

    return None


# ==========================================
# SENIORITY MATCHING
# ==========================================

def match_seniority(
    user_level,
    job_title,
    seniority_level="Unknown",
    experience_required="Unknown"
):

    user_level = normalize_seniority(user_level)

    if user_level == "Unknown":
        return None

    # First use explicitly extracted database metadata.

    job_level = normalize_seniority(seniority_level)

    # If metadata is unavailable, inspect the title.

    if job_level == "Unknown":
        job_level = normalize_seniority(job_title)

    if job_level != "Unknown":

        return user_level == job_level

    # Use explicit experience requirements only when useful.

    experience_range = get_experience_year_range(
        experience_required
    )

    if experience_range:

        minimum_years, maximum_years = experience_range

        if user_level == "Entry-level":

            if minimum_years >= 3:
                return False

            if maximum_years <= 2:
                return True

    # Do not guess when there is not enough information.

    return None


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

    remote_preference = bool(
        preferences.get("remote_preference", False)
    )

    work_model = str(
        job.get("work_model") or "Unknown"
    ).strip().lower()

    # --------------------------------------
    # LOCATION MATCH
    # --------------------------------------

    if (
        not preferred_location
        or not job_location
        or job_location == "unknown"
    ):

        location_match = None

    elif work_model == "remote":

        # A remote job does not have to be in the
        # user's preferred city.

        location_match = None

    else:

        location_match = (
            preferred_location in job_location
        )

    # --------------------------------------
    # REMOTE PREFERENCE MATCH
    # --------------------------------------

    if work_model == "unknown":

        remote_match = None

    elif work_model == "remote":

        remote_match = remote_preference

    else:

        # Hybrid and on-site jobs are still valid
        # options when remote work is only a preference.

        remote_match = True

    # --------------------------------------
    # EMPLOYMENT TYPE MATCH
    # --------------------------------------

    if (
        not preferred_job_type
        or not job_type
        or job_type == "unknown"
    ):

        job_type_match = None

    else:

        job_type_match = (
            preferred_job_type == job_type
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

    missing_skill_reasons = []

    for skill in missing_skills:

        missing_skill_reasons.append({
            "skill": skill,
            "reason": (
                "This job requires this skill, "
                "but it was not found in the resume skills."
            )
        })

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
        job.get("title", ""),
        job.get("seniority_level", "Unknown"),
        job.get("experience_required", "Unknown")
    )

    preference_match = match_job_preferences(
        preferences,
        job
    )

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

        # Database columns:
        # 0 id
        # 1 title
        # 2 company
        # 3 location
        # 4 job_type
        # 5 description
        # 6 url
        # 7 source
        # 8 posted_date
        # 9 collected_at
        # 10 description_source
        # 11 description_status
        # 12 work_model
        # 13 seniority_level
        # 14 experience_required

        job_data = {
            "id": job[0],
            "title": job[1],
            "company": job[2],
            "location": job[3],
            "job_type": job[4],
            "description": job[5],
            "url": job[6] if len(job) > 6 else "",
            "source": job[7] if len(job) > 7 else "",
            "posted_date": job[8] if len(job) > 8 else "",
            "collected_at": job[9] if len(job) > 9 else "",
            "description_source": (
                job[10] if len(job) > 10 and job[10]
                else "unknown"
            ),
            "description_status": (
                job[11] if len(job) > 11 and job[11]
                else "unknown"
            ),
            "work_model": (
                job[12] if len(job) > 12 and job[12]
                else "Unknown"
            ),
            "seniority_level": (
                job[13] if len(job) > 13 and job[13]
                else "Unknown"
            ),
            "experience_required": (
                job[14] if len(job) > 14 and job[14]
                else "Unknown"
            )
        }

        job_data["required_skills"] = extract_job_skills(
            job_data["description"]
        )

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
        print("Employment Type:", job["job_type"])
        print("Work Model:", job["work_model"])
        print("Seniority:", job["seniority_level"])
        print("Required Experience:", job["experience_required"])

        print("Original URL:", job.get("url", ""))

        print(
            "Description Source:",
            job.get("description_source", "unknown")
        )

        print(
            "Description Status:",
            job.get("description_status", "unknown")
        )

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
