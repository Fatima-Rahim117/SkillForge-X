
"""
SkillForge-X
Patch 10: Job Scoring and Ranking

Fixed weighted scoring system.
Original weights remain unchanged:
Skills 50%, Role 20%, Seniority 15%, Preferences 15%.

Unknown categories are not redistributed.
Every final score is calculated out of 100 points.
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

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
        ):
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
# PREFERENCE MATCH CALCULATION
# ==========================================

def calculate_preference_match_percentage(
    preference_match
):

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

        value = preference_match[preference]

        if value is not None and not isinstance(value, bool):
            raise ValueError(
                f"Invalid preference result: {preference}"
            )

    known_preferences = [
        preference_match[preference]
        for preference in required_preferences
        if preference_match[preference] is not None
    ]

    if not known_preferences:
        return None

    matched_count = sum(known_preferences)

    percentage = (
        matched_count / len(known_preferences)
    ) * 100

    return round(percentage, 2)


# ==========================================
# WEIGHTED SCORE CALCULATION
# ==========================================

def calculate_weighted_score(
    matching_result,
    weights=None
):

    if weights is None:
        weights = SCORING_WEIGHTS.copy()

    validate_scoring_weights(weights)

    # --------------------------------------
    # SKILL SCORE
    # --------------------------------------

    skill_score = matching_result.get(
        "skill_match_percentage",
        None
    )

    if skill_score is not None:

        if (
            isinstance(skill_score, bool)
            or not isinstance(skill_score, (int, float))
            or not 0 <= skill_score <= 100
        ):
            raise ValueError(
                "Invalid skill match percentage."
            )

        skill_score = round(skill_score, 2)

    # --------------------------------------
    # ROLE SCORE
    # --------------------------------------

    role_match = matching_result.get(
        "role_match",
        None
    )

    if (
        role_match is not None
        and not isinstance(role_match, bool)
    ):
        raise ValueError(
            "Invalid role match result."
        )

    if role_match is None:
        role_score = None
    else:
        role_score = 100 if role_match else 0

    # --------------------------------------
    # SENIORITY SCORE
    # --------------------------------------

    seniority_match = matching_result.get(
        "seniority_match",
        None
    )

    if (
        seniority_match is not None
        and not isinstance(seniority_match, bool)
    ):
        raise ValueError(
            "Invalid seniority match result."
        )

    if seniority_match is None:
        seniority_score = None
    else:
        seniority_score = (
            100 if seniority_match else 0
        )

    # --------------------------------------
    # PREFERENCE SCORE
    # --------------------------------------

    preference_score = calculate_preference_match_percentage(
        matching_result.get(
            "preference_match",
            {
                "location_match": None,
                "remote_match": None,
                "job_type_match": None
            }
        )
    )

    # --------------------------------------
    # COMPONENT SCORES
    # --------------------------------------

    component_scores = {
        "skill_match": skill_score,
        "role_match": role_score,
        "seniority_match": seniority_score,
        "preference_match": preference_score
    }

    # --------------------------------------
    # FIXED WEIGHTED POINTS
    # --------------------------------------

    # IMPORTANT:
    # Original weights are NEVER adjusted.
    # Unknown categories do not receive points.
    # Every score remains out of 100.

    applied_weights = weights.copy()

    weighted_points = {}

    for name, score in component_scores.items():

        if score is None:

            weighted_points[name] = 0.0

        else:

            weighted_points[name] = round(
                score * weights[name],
                2
            )

    # --------------------------------------
    # FINAL SCORE
    # --------------------------------------

    final_score = round(
        sum(weighted_points.values()),
        2
    )

    # --------------------------------------
    # UNKNOWN COMPONENTS
    # --------------------------------------

    unknown_components = [
        name
        for name, score in component_scores.items()
        if score is None
    ]

    score_is_complete = (
        len(unknown_components) == 0
    )

    # --------------------------------------
    # SCORE BREAKDOWN
    # --------------------------------------

    skill_weighted = weighted_points[
        "skill_match"
    ]

    role_weighted = weighted_points[
        "role_match"
    ]

    seniority_weighted = weighted_points[
        "seniority_match"
    ]

    preference_weighted = weighted_points[
        "preference_match"
    ]

    return {
        "skill_score": skill_score,

        "role_score": role_score,

        "seniority_score": seniority_score,

        "preference_score": preference_score,

        "skill_weighted": skill_weighted,

        "role_weighted": role_weighted,

        "seniority_weighted": seniority_weighted,

        "preference_weighted": preference_weighted,

        "applied_weights": applied_weights,

        "available_weight_total": round(
            sum(
                weights[name]
                for name, score in component_scores.items()
                if score is not None
            ),
            4
        ),

        "unknown_components": unknown_components,

        "score_is_complete": score_is_complete,

        "total_possible_points": 100,

        "final_score": final_score
    }


# ==========================================
# JOB RANKING
# ==========================================

def rank_jobs(matching_results, weights=None):

    ranked_jobs = []

    for item in matching_results:

        job = item.get("job", {})

        matching_result = item.get(
            "matching_result",
            {}
        )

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

    for rank, item in enumerate(
        ranked_jobs,
        start=1
    ):

        item["rank"] = rank

    return ranked_jobs
