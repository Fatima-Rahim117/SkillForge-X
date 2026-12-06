import os
import json
import streamlit as st
from pathlib import Path
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# Load API key from project root .env file
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


MODEL_NAME = "gemini-3.5-flash-lite"


def validate_resume_profile(data):

    required_fields = [
        "education",
        "skills",
        "projects",
        "experience",
        "certifications"
    ]

    if not isinstance(data, dict):
        raise ValueError("Invalid resume profile format")

    profile = {}

    missing_phrases = [
        "unknown",
        "none",
        "null",
        "n/a",
        "not mentioned",
        "no experience mentioned",
        "no projects mentioned",
        "no certifications mentioned",
        "no education mentioned",
        "no skills mentioned",
        "not available",
        "not provided"
    ]

    for field in required_fields:

        value = data.get(field, [])

        if value is None:
            value = []

        if isinstance(value, str):
            value = [value]

        if not isinstance(value, list):
            raise ValueError(f"Invalid format for {field}")

        cleaned_values = []

        for item in value:

            if item is None:
                continue

            item = str(item).strip()

            if not item:
                continue

            if item.lower() in missing_phrases:
                continue

            cleaned_values.append(item)

        profile[field] = cleaned_values or ["Unknown"]

    feedback = data.get(
        "feedback",
        "No feedback available."
    )

    if not isinstance(feedback, str):
        raise ValueError("Invalid feedback format")

    return profile, feedback


def analyze_resume(resume_text):

    if not resume_text or not resume_text.strip():
        return {
            "status": "error",
            "profile": None,
            "feedback": None,
            "error": "Resume text is empty."
        }

    api_key = os.getenv("GEMINI_API_KEY")
    # Read API key from Streamlit Cloud Secrets
    if not api_key:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
        except (KeyError, FileNotFoundError):
            api_key = None
    if not api_key:
        return {
            "status": "error",
            "profile": None,
            "feedback": None,
            "error": "Gemini API key not found."
        }

    prompt = f"""
You are a professional resume intelligence assistant.

Analyze the resume text provided below.

Return ONLY valid JSON with these exact fields:

{{
    "education": [],
    "skills": [],
    "projects": [],
    "experience": [],
    "certifications": [],
    "feedback": ""
}}

Rules:
1. Extract only information present in the resume.
2. Never invent or assume information.
3. If a section is missing, return ["Unknown"].
4. Do not return phrases like "None",
   "No experience mentioned", or "Not available".
5. Keep extracted information concise and accurate.
6. Give brief, helpful resume improvement feedback.
7. Return valid JSON only.

RESUME TEXT:
{resume_text}
"""

    try:

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config={
                "response_mime_type": "application/json"
            }
        )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty response."
            )

        data = json.loads(response.text)

        profile, feedback = validate_resume_profile(data)

        return {
            "status": "success",
            "profile": profile,
            "feedback": feedback,
            "error": None
        }

    except json.JSONDecodeError:
        return {
            "status": "error",
            "profile": None,
            "feedback": None,
            "error": "Gemini returned invalid JSON."
        }

    except Exception as e:
        return {
            "status": "error",
            "profile": None,
            "feedback": None,
            "error": str(e)
        }
