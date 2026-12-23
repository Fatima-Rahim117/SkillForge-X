
from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)

from docx import Document
from docx.shared import Inches, Pt, RGBColor


def safe_text(value):

    if value is None:
        return "Unknown"

    if isinstance(value, (list, tuple)):

        if not value:
            return "Unknown"

        return ", ".join(safe_text(item) for item in value)

    if isinstance(value, dict):

        return ", ".join(
            f"{key}: {safe_text(val)}"
            for key, val in value.items()
        )

    return str(value)


def get_skill_name(item):

    if isinstance(item, dict):
        return safe_text(item.get("skill", "Unknown"))

    return safe_text(item)


def build_report_sections(
    profile,
    matching_results=None,
    resume_improvements=None,
    roadmaps=None
):

    if not isinstance(profile, dict):
        profile = {}

    if not isinstance(matching_results, list):
        matching_results = []

    if not isinstance(resume_improvements, dict):
        resume_improvements = {}

    if not isinstance(roadmaps, list):
        roadmaps = []

    sections = []

    # PROFILE SUMMARY

    sections.append(("1. Profile Summary", []))

    for label in [
        "education",
        "skills",
        "projects",
        "experience",
        "certifications"
    ]:

        sections[-1][1].append(
            (label.title(), safe_text(profile.get(label)))
        )

    # JOB MATCHES AND SKILL GAPS

    sections.append(("2. Job Matches and Skills Gap", []))

    if not matching_results:

        sections[-1][1].append(
            ("Information", "No job matching results available.")
        )

    for item in matching_results:

        if not isinstance(item, dict):
            continue

        job = item.get("job", {})
        score = item.get("score_details", {})
        match = item.get("matching_result", {})

        if not isinstance(job, dict):
            job = {}

        if not isinstance(score, dict):
            score = {}

        if not isinstance(match, dict):
            match = {}

        sections[-1][1].append(
            (
                f"Rank #{safe_text(item.get('rank'))}",
                safe_text(job.get("title"))
            )
        )

        sections[-1][1].append(
            ("Company", safe_text(job.get("company")))
        )

        sections[-1][1].append(
            (
                "Overall Match",
                f"{safe_text(score.get('final_score'))}%"
            )
        )

        gap = match.get("skills_gap_analysis", {})

        if not isinstance(gap, dict):
            gap = {}

        for field, heading in [
            ("high_priority", "High Priority — Required Skills"),
            ("medium_priority", "Medium Priority — Preferred Skills"),
            ("low_priority", "Low Priority — Other Skills"),
            ("weak_skills", "Weak Skills")
        ]:

            skills = gap.get(field, [])

            if isinstance(skills, list) and skills:

                sections[-1][1].append(
                    (
                        heading,
                        ", ".join(get_skill_name(s) for s in skills)
                    )
                )

            else:

                sections[-1][1].append(
                    (heading, "None identified.")
                )

    # RESUME RECOMMENDATIONS

    sections.append(("3. Resume Recommendations", []))

    for field, heading in [
        ("wording_improvements", "Wording Improvements"),
        ("project_evidence", "Project Evidence"),
        ("skill_presentation", "Skill Presentation")
    ]:

        sections[-1][1].append((heading, ""))

        items = resume_improvements.get(field, [])

        if not isinstance(items, list) or not items:

            sections[-1][1].append(
                ("Information", "No generated suggestions available.")
            )

            continue

        for suggestion in items:

            if not isinstance(suggestion, dict):
                continue

            for key, value in suggestion.items():

                sections[-1][1].append(
                    (
                        key.replace("_", " ").title(),
                        safe_text(value)
                    )
                )

    # CAREER NEXT STEPS

    sections.append(("4. Career Next Steps", []))

    roadmap_found = False

    for roadmap in roadmaps:

        if not isinstance(roadmap, dict):
            continue

        steps = roadmap.get("steps", [])

        if not isinstance(steps, list):
            continue

        for step in steps:

            if not isinstance(step, dict):
                continue

            roadmap_found = True

            sections[-1][1].append(
                ("Stage", safe_text(step.get("stage")))
            )

            sections[-1][1].append(
                ("Skill", safe_text(step.get("skill")))
            )

            sections[-1][1].append(
                ("Priority", safe_text(step.get("priority")))
            )

            sections[-1][1].append(
                ("Practical Task", safe_text(step.get("practical_task")))
            )

            resources = step.get("learning_resources", [])

            if isinstance(resources, list) and resources:

                for resource in resources:

                    if isinstance(resource, dict):

                        sections[-1][1].append(
                            (
                                "Learning Resource",
                                safe_text(resource.get("title"))
                            )
                        )

                        sections[-1][1].append(
                            (
                                "Resource URL",
                                safe_text(resource.get("url"))
                            )
                        )

    if not roadmap_found:

        sections[-1][1].append(
            (
                "Next Steps",
                "Practice identified missing skills through "
                "practical exercises and mini-projects."
            )
        )

    return sections


def generate_career_readiness_report(
    profile,
    matching_results=None,
    resume_improvements=None,
    roadmaps=None
):
    """Generate Career Readiness PDF."""

    sections = build_report_sections(
        profile,
        matching_results,
        resume_improvements,
        roadmaps
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="CareerReportTitle",
            parent=styles["Title"],
            fontSize=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17365D"),
            spaceAfter=12
        )
    )

    story = []

    story.append(
        Paragraph(
            "CAREER READINESS REPORT",
            styles["CareerReportTitle"]
        )
    )

    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%d %B %Y')}",
            styles["BodyText"]
        )
    )

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1))
    story.append(Spacer(1, 12))

    for heading, items in sections:

        story.append(
            Paragraph(escape(heading), styles["Heading1"])
        )

        for label, value in items:

            content = (
                f"<b>{escape(str(label))}:</b> "
                f"{escape(str(value))}"
            )

            story.append(
                Paragraph(content, styles["BodyText"])
            )

            story.append(Spacer(1, 5))

        story.append(Spacer(1, 10))

    story.append(
        Paragraph(
            "This report is based on the resume profile and "
            "job matching information available in SkillForge-X.",
            styles["Italic"]
        )
    )

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()


def generate_career_readiness_docx(
    profile,
    matching_results=None,
    resume_improvements=None,
    roadmaps=None
):
    """Generate Career Readiness Word document."""

    sections = build_report_sections(
        profile,
        matching_results,
        resume_improvements,
        roadmaps
    )

    document = Document()

    document.add_heading(
        "CAREER READINESS REPORT",
        level=0
    )

    document.add_paragraph(
        f"Generated: {datetime.now().strftime('%d %B %Y')}"
    )

    for heading, items in sections:

        document.add_heading(heading, level=1)

        for label, value in items:

            paragraph = document.add_paragraph()

            run = paragraph.add_run(f"{label}: ")
            run.bold = True

            paragraph.add_run(str(value))

    document.add_paragraph(
        "This report is based on the resume profile and "
        "job matching information available in SkillForge-X."
    )

    buffer = BytesIO()

    document.save(buffer)

    buffer.seek(0)

    return buffer.getvalue()


def generate_career_readiness_txt(
    profile,
    matching_results=None,
    resume_improvements=None,
    roadmaps=None
):
    """Generate Career Readiness plain text report."""

    sections = build_report_sections(
        profile,
        matching_results,
        resume_improvements,
        roadmaps
    )

    lines = [
        "CAREER READINESS REPORT",
        "=" * 60,
        f"Generated: {datetime.now().strftime('%d %B %Y')}",
        ""
    ]

    for heading, items in sections:

        lines.append("")
        lines.append(heading)
        lines.append("-" * 60)

        for label, value in items:

            lines.append(f"{label}: {value}")

    lines.extend([
        "",
        "This report is based on the resume profile and "
        "job matching information available in SkillForge-X."
    ])

    return "\n".join(lines).encode("utf-8")
