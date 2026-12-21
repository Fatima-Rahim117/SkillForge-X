
# ==========================================
# PATCH 14: CAREER ROADMAP GENERATOR
# ==========================================

from src.course_recommender import get_learning_resources


# ==========================================
# ROADMAP STAGE CONFIGURATION
# ==========================================

ROADMAP_STAGES = {
    "High": "Stage 1 - Core Skills",
    "Medium": "Stage 2 - Skill Development",
    "Low": "Stage 3 - Additional Skills"
}


# ==========================================
# PRACTICAL TASK GENERATOR
# ==========================================

def generate_practical_task(skill):

    return (
        f"Complete a practical exercise using {skill}. "
        f"Build a small example or mini-project and "
        f"document what you learned."
    )


# ==========================================
# CAREER ROADMAP GENERATOR
# ==========================================

def generate_career_roadmap(skills_gap_analysis):

    if not isinstance(skills_gap_analysis, dict):
        return {
            "status": "unavailable",
            "steps": []
        }

    priority_groups = [
        ("High", "high_priority"),
        ("Medium", "medium_priority"),
        ("Low", "low_priority")
    ]

    roadmap_steps = []
    seen_skills = set()

    for priority, group_name in priority_groups:

        skill_items = skills_gap_analysis.get(
            group_name,
            []
        )

        if not isinstance(skill_items, list):
            continue

        for item in skill_items:

            if isinstance(item, dict):
                skill = item.get("skill", "")
                reason = item.get("reason", "")
            else:
                skill = str(item)
                reason = ""

            skill = skill.strip()

            if not skill:
                continue

            normalized_skill = skill.lower()

            if normalized_skill in seen_skills:
                continue

            seen_skills.add(normalized_skill)

            resources = get_learning_resources([skill])

            roadmap_steps.append({
                "stage": ROADMAP_STAGES[priority],
                "skill": skill,
                "priority": priority,
                "reason": reason,
                "learning_resources": resources,
                "practical_task": generate_practical_task(skill)
            })

    if not roadmap_steps:
        return {
            "status": "no_missing_skills",
            "steps": []
        }

    return {
        "status": "available",
        "total_steps": len(roadmap_steps),
        "steps": roadmap_steps
    }
