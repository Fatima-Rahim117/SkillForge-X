
"""
SkillForge-X
Patch 10: Job Scoring and Ranking

Configurable weighted scoring system.
"""

# ==========================================
# SCORING WEIGHTS CONFIGURATION
# ==========================================

SCORING_WEIGHTS = {
    "skill_match": 0.50,
    "role_match": 0.20,
    "seniority_match": 0.15,
    "preference_match": 0.15
}


# ==========================================
# SCORING WEIGHTS VALIDATION
# ==========================================

def validate_scoring_weights(weights):

    required_weights = [
        "skill_match",
        "role_match",
        "seniority_match",
        "preference_match"
    ]

    for weight in required_weights:
        if weight not in weights:
            raise ValueError(
                f"Missing scoring weight: {weight}"
            )

    for name, value in weights.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(
                f"Invalid weight value for {name}"
            )

        if value < 0:
            raise ValueError(
                f"Weight cannot be negative: {name}"
            )

    total = sum(weights.values())

    if abs(total - 1.0) > 0.000001:
        raise ValueError(
            "Total scoring weights must equal 1.0 (100%)."
        )

    return True


# ==========================================
# PREFERENCE MATCH PERCENTAGE
# ==========================================

def calculate_preference_match_percentage(preference_match):

    required_preferences = [
        "location_match",
        "remote_match",
        "job_type_match"
    ]

    for preference in required_preferences:
        if preference not in preference_match:
            raise ValueError(
                f"Missing preference result: {preference}"
            )

        if not isinstance(preference_match[preference], bool):
            raise ValueError(
                f"Invalid preference result: {preference}"
            )

    matched_count = sum(
        preference_match[preference]
        for preference in required_preferences
    )

    percentage = (
        matched_count / len(required_preferences)
    ) * 100

    return round(percentage, 2)


# ==========================================
# WEIGHTED JOB SCORE CALCULATION
# ==========================================

def calculate_weighted_score(matching_result, weights=None):

    if weights is None:
        weights = SCORING_WEIGHTS

    validate_scoring_weights(weights)

    skill_score = matching_result.get(
        "skill_match_percentage", 0
    )

    if (
        isinstance(skill_score, bool)
        or not isinstance(skill_score, (int, float))
        or not 0 <= skill_score <= 100
    ):
        raise ValueError("Invalid skill match percentage.")

    role_match = matching_result.get("role_match", False)
    seniority_match = matching_result.get(
        "seniority_match", False
    )

    if not isinstance(role_match, bool):
        raise ValueError("Invalid role match result.")

    if not isinstance(seniority_match, bool):
        raise ValueError("Invalid seniority match result.")

    preference_score = calculate_preference_match_percentage(
        matching_result.get("preference_match", {})
    )

    role_score = 100 if role_match else 0
    seniority_score = 100 if seniority_match else 0

    skill_weighted = skill_score * weights["skill_match"]
    role_weighted = role_score * weights["role_match"]

    seniority_weighted = (
        seniority_score * weights["seniority_match"]
    )

    preference_weighted = (
        preference_score * weights["preference_match"]
    )

    final_score = (
        skill_weighted
        + role_weighted
        + seniority_weighted
        + preference_weighted
    )

    return {
        "skill_score": round(skill_score, 2),
        "role_score": role_score,
        "seniority_score": seniority_score,
        "preference_score": preference_score,
        "skill_weighted": round(skill_weighted, 2),
        "role_weighted": round(role_weighted, 2),
        "seniority_weighted": round(seniority_weighted, 2),
        "preference_weighted": round(preference_weighted, 2),
        "final_score": round(final_score, 2)
    }


# ==========================================
# JOB RANKING
# ==========================================

def rank_jobs(matching_results, weights=None):

    ranked_jobs = []

    for item in matching_results:

        job = item.get("job", {})
        matching_result = item.get("matching_result", {})

        score_details = calculate_weighted_score(
            matching_result,
            weights
        )

        ranked_jobs.append({
            "job": job,
            "matching_result": matching_result,
            "score_details": score_details
        })

    ranked_jobs.sort(
        key=lambda item: item["score_details"]["final_score"],
        reverse=True
    )

    for rank, item in enumerate(ranked_jobs, start=1):
        item["rank"] = rank

    return ranked_jobs
