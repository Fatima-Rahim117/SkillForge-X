
import pymupdf
from docx import Document


def extract_text_from_pdf(uploaded_file):

    pdf_document = pymupdf.open(
        stream=uploaded_file.read(),
        filetype="pdf"
    )

    extracted_text = ""

    for page in pdf_document:
        extracted_text += page.get_text()

    pdf_document.close()

    return extracted_text


def extract_text_from_docx(uploaded_file):

    document = Document(uploaded_file)

    extracted_text = ""

    for paragraph in document.paragraphs:
        extracted_text += paragraph.text + "\n"

    return extracted_text


def extract_text_from_txt(uploaded_file):

    file_content = uploaded_file.read()

    extracted_text = file_content.decode(
        "utf-8",
        errors="replace"
    )

    return extracted_text


def extract_resume_text(uploaded_file):

    file_extension = uploaded_file.name.split(".")[-1].lower()

    if file_extension == "pdf":
        return extract_text_from_pdf(uploaded_file)

    elif file_extension == "docx":
        return extract_text_from_docx(uploaded_file)

    elif file_extension == "txt":
        return extract_text_from_txt(uploaded_file)

    else:
        return None


def extract_education(text):

    lines = text.splitlines()
    education = []
    inside_education = False

    for line in lines:

        line = line.strip()

        if "EDUCATION" in line.upper():
            inside_education = True
            continue

        if inside_education and any(
            section in line.upper()
            for section in [
                "WORK EXPERIENCE",
                "EXPERIENCE",
                "SKILLS",
                "PROJECTS",
                "CERTIFICATIONS"
            ]
        ):
            break

        if inside_education and line:
            education.append(line)

    if education:
        return education

    return "Unknown"


def extract_skills(text):

    lines = text.splitlines()

    skills = []
    inside_skills = False
    skill_lines = []

    for line in lines:

        line = line.strip()

        if line.upper() == "SKILLS":
            inside_skills = True
            continue

        if inside_skills and line.upper() in [
            "WORK EXPERIENCE",
            "EXPERIENCE",
            "PROJECTS",
            "CERTIFICATIONS",
            "EDUCATION"
        ]:
            break

        if inside_skills and line:
            skill_lines.append(line)

    if not skill_lines:
        return "Unknown"

    if any("/" in line for line in skill_lines):

        combined_text = " ".join(skill_lines)

        skills = [
            skill.strip()
            for skill in combined_text.split("/")
            if skill.strip()
        ]

    else:
        skills = skill_lines

    skills = [
        "PowerPoint" if skill.lower() == "power point" else skill
        for skill in skills
    ]

    return skills

def extract_projects(text):

    lines = text.splitlines()
    projects = []
    inside_projects = False

    for line in lines:

        line = line.strip()

        if line.upper() == "PROJECTS":
            inside_projects = True
            continue

        if inside_projects and any(
            section in line.upper()
            for section in [
                "WORK EXPERIENCE",
                "EXPERIENCE",
                "SKILLS",
                "CERTIFICATIONS",
                "EDUCATION"
            ]
        ):
            break

        if inside_projects and line:
            projects.append(line)

    if projects:
        return projects

    return "Unknown"


def extract_experience(text):

    lines = text.splitlines()
    experience = []
    inside_experience = False

    for line in lines:

        line = line.strip()

        if line.upper() in ["WORK EXPERIENCE", "EXPERIENCE"]:
            inside_experience = True
            continue

        if inside_experience and any(
            section in line.upper()
            for section in [
                "SKILLS",
                "PROJECTS",
                "CERTIFICATIONS",
                "EDUCATION"
            ]
        ):
            break

        if inside_experience and line:
            experience.append(line)

    if experience:
        return experience

    return "Unknown"


def extract_certifications(text):

    lines = text.splitlines()
    certifications = []
    inside_certifications = False

    for line in lines:

        line = line.strip()

        if line.upper() in ["CERTIFICATIONS", "CERTIFICATES"]:
            inside_certifications = True
            continue

        if inside_certifications and any(
            section in line.upper()
            for section in [
                "WORK EXPERIENCE",
                "EXPERIENCE",
                "SKILLS",
                "PROJECTS",
                "EDUCATION",
                "PERSONAL DETAILS",
                "LANGUAGES",
                "REFERENCES"
            ]
        ):
            break

        if inside_certifications and any(
            detail in line.upper()
            for detail in [
                "DATE OF BIRTH:",
                "PHONE NUMBER:",
                "EMAIL ADDRESS:",
                "HOME:"
            ]
        ):
            continue

        if inside_certifications and line:
            certifications.append(line)

    if certifications:
        return certifications

    return "Unknown"
def parse_resume_sections(text):

    return {
        "education": extract_education(text),
        "skills": extract_skills(text),
        "projects": extract_projects(text),
        "experience": extract_experience(text),
        "certifications": extract_certifications(text)
    }