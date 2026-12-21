
# ==========================================
# PATCH 15: RESUME IMPROVEMENT
# ==========================================

import os
import json
import time

import streamlit as st

from pathlib import Path
from dotenv import load_dotenv
from google import genai


# ==========================================
# GEMINI CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

MODEL_NAME = "gemini-3.5-flash-lite"


# ==========================================
# API KEY
# ==========================================

def get_gemini_api_key():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:

        try:
            api_key = st.secrets["GEMINI_API_KEY"]

        except (KeyError, FileNotFoundError):
            api_key = None

    return api_key


# ==========================================
# INPUT VALIDATION
# ==========================================

def validate_resume_improvement(data):

    required_fields = [
        "wording_improvements",
        "project_evidence",
        "skill_presentation"
    ]

    if not isinstance(data, dict):

        raise ValueError(
            "Invalid improvement response."
        )

    result = {}

    for field in required_fields:

        value = data.get(field, [])

        if not isinstance(value, list):

            raise ValueError(
                f"Invalid format for {field}."
            )

        cleaned_items = []

        for item in value:

            if not isinstance(item, dict):
                continue

            if field == "wording_improvements":

                required_keys = [
                    "section",
                    "original_text",
                    "suggested_text",
                    "reason"
                ]

            elif field == "project_evidence":

                required_keys = [
                    "project",
                    "existing_evidence",
                    "suggestion",
                    "reason"
                ]

            else:

                required_keys = [
                    "skill",
                    "suggestion",
                    "reason"
                ]

            cleaned_item = {}

            valid_item = True

            for key in required_keys:

                item_value = item.get(key, "")

                if not isinstance(item_value, str):

                    valid_item = False
                    break

                cleaned_item[key] = item_value.strip()

            if not valid_item:
                continue

            if not all(cleaned_item.values()):
                continue

            cleaned_items.append(cleaned_item)

        result[field] = cleaned_items

    return result


# ==========================================
# GENERATE RESUME IMPROVEMENTS
# ==========================================

def generate_resume_improvements(
    resume_profile,
    job
):

    if not isinstance(resume_profile, dict):

        return {
            "status": "error",
            "improvements": None,
            "error": "Invalid resume profile."
        }

    if not isinstance(job, dict):

        return {
            "status": "error",
            "improvements": None,
            "error": "Invalid job information."
        }

    resume_json = json.dumps(
        resume_profile,
        ensure_ascii=False
    )

    job_title = str(
        job.get("title", "Unknown")
    )

    job_description = str(
        job.get("description", "")
    )

    if not job_description.strip():

        return {
            "status": "unavailable",
            "improvements": None,
            "error": "Job description is unavailable."
        }

    api_key = get_gemini_api_key()

    if not api_key:

        return {
            "status": "error",
            "improvements": None,
            "error": "Gemini API key not found."
        }

    # ==========================================
    # GEMINI PROMPT
    # ==========================================

    prompt = f"""
You are a careful professional resume improvement assistant.

Suggest role-specific improvements for the existing resume.

TARGET JOB:
{job_title}

JOB DESCRIPTION:
{job_description}

EXISTING RESUME PROFILE:
{resume_json}

Return ONLY valid JSON in this exact format:

{{
    "wording_improvements": [
        {{
            "section": "",
            "original_text": "",
            "suggested_text": "",
            "reason": ""
        }}
    ],
    "project_evidence": [
        {{
            "project": "",
            "existing_evidence": "",
            "suggestion": "",
            "reason": ""
        }}
    ],
    "skill_presentation": [
        {{
            "skill": "",
            "suggestion": "",
            "reason": ""
        }}
    ]
}}

STRICT RULES:

1. Use only information in the existing resume.
2. Never invent experience, projects or certifications.
3. Never invent achievements, numbers or performance metrics.
4. Never claim the user has a skill missing from the resume.
5. Preserve the original meaning in wording improvements.
6. Project suggestions must use existing project evidence.
7. If more evidence is needed, ask the user to provide it.
8. Prioritize existing skills relevant to the target job.
9. Do not present missing skills as acquired skills.
10. Do not create fictional project details.
11. Return empty lists when no reliable suggestion is possible.
12. Every suggestion must have all required fields filled.
13. Return valid JSON only. Do not include Markdown.
"""

    # ==========================================
    # GEMINI API
    # ==========================================

    try:

        client = genai.Client(
            api_key=api_key
        )

        response = None

        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json"
                    }
                )

                break

            except Exception as api_error:

                error_message = str(
                    api_error
                ).lower()

                temporary_error = any(
                    keyword in error_message
                    for keyword in [
                        "503",
                        "unavailable",
                        "429",
                        "500",
                        "504",
                        "resource exhausted"
                    ]
                )

                if temporary_error and attempt < 2:

                    time.sleep(
                        2 ** (attempt + 1)
                    )

                    continue

                raise

        if response is None or not response.text:

            raise ValueError(
                "Gemini returned an empty response."
            )

        data = json.loads(
            response.text
        )

        improvements = validate_resume_improvement(
            data
        )

        return {
            "status": "success",
            "improvements": improvements,
            "error": None
        }

    except json.JSONDecodeError:

        return {
            "status": "error",
            "improvements": None,
            "error": "Gemini returned invalid JSON."
        }

    except Exception as e:

        return {
            "status": "error",
            "improvements": None,
            "error": str(e)
        }
