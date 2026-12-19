
# ==========================================
# PATCH 13: COURSE / RESOURCE RECOMMENDATIONS
# ==========================================

import re


# ==========================================
# VERIFIED LEARNING RESOURCE DATABASE
# ==========================================

LEARNING_RESOURCES = {

    "python": [
        {
            "title": "The Python Tutorial",
            "provider": "Python",
            "url": "https://docs.python.org/3/tutorial/",
            "supported_skill": "python"
        }
    ],

    "sql": [
    {
        "title": "SQLite Documentation",
        "provider": "SQLite",
        "url": "https://www.sqlite.org/docs.html",
        "supported_skill": "sql"
    }
],

    "git": [
        {
            "title": "GitHub Skills",
            "provider": "GitHub",
            "url": "https://github.com/skills",
            "supported_skill": "git"
        }
    ],

    "github": [
        {
            "title": "GitHub Skills",
            "provider": "GitHub",
            "url": "https://github.com/skills",
            "supported_skill": "github"
        }
    ],

    "streamlit": [
        {
            "title": "Get Started with Streamlit",
            "provider": "Streamlit",
            "url": "https://docs.streamlit.io/get-started",
            "supported_skill": "streamlit"
        }
    ],

    "machine learning": [
        {
            "title": "Machine Learning Crash Course",
            "provider": "Google",
            "url": "https://developers.google.com/machine-learning/crash-course",
            "supported_skill": "machine learning"
        }
    ]
}


# ==========================================
# SKILL NORMALIZATION
# ==========================================

def normalize_resource_skill(skill):

    if not isinstance(skill, str):
        return ""

    skill = skill.strip().lower()
    skill = re.sub(r"\s+", " ", skill)

    aliases = {
        "python programming": "python",
        "python development": "python",
        "github": "github",
        "version control": "git",
        "machine learning basics": "machine learning"
    }

    return aliases.get(skill, skill)


# ==========================================
# GET LEARNING RESOURCES
# ==========================================

def get_learning_resources(missing_skills):

    recommendations = []
    seen_resources = set()

    if not isinstance(missing_skills, list):
        return recommendations

    for skill in missing_skills:

        normalized_skill = normalize_resource_skill(skill)

        resources = LEARNING_RESOURCES.get(
            normalized_skill,
            []
        )

        for resource in resources:

            resource_url = resource["url"]

            if resource_url in seen_resources:
                continue

            recommendations.append({
                "title": resource["title"],
                "provider": resource["provider"],
                "url": resource_url,
                "supported_skill": resource["supported_skill"]
            })

            seen_resources.add(resource_url)

    return recommendations
