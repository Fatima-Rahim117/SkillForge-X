import streamlit as st
import re
from html.parser import HTMLParser

from src.job_scorer import rank_jobs
from src.resume_upload import upload_resume
from src.resume_parser import extract_resume_text
from src.resume_agent import analyze_resume
from src.job_matcher import match_all_database_jobs
from src.job_crawler import run_job_crawler
from src.course_recommender import get_learning_resources
from src.career_roadmap import generate_career_roadmap
from src.resume_improver import generate_resume_improvements
from src.career_readiness_report import (
    generate_career_readiness_report,
    generate_career_readiness_docx,
    generate_career_readiness_txt
)

from src.database import (
    initialize_database,
    insert_job,
    get_all_jobs,
    save_career_preferences,
    get_saved_career_preferences
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

class JobDescriptionCleaner(HTMLParser):

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.parts.append("\n• ")
        elif tag in ["p", "div", "h1", "h2", "h3", "br"]:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ["p", "div", "h1", "h2", "h3", "li"]:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def clean_job_description(description):

    if not description:
        return ""

    parser = JobDescriptionCleaner()
    parser.feed(str(description))
    parser.close()

    clean_text = "".join(parser.parts)
    clean_text = re.sub(r"[ \t]+", " ", clean_text)
    clean_text = re.sub(r"\n\s*\n+", "\n\n", clean_text)

    return clean_text.strip()


def display_value(value):

    if value is None:
        return "Unknown"

    value = str(value).strip()

    if not value or value.lower() in ["none", "null", "unknown"]:
        return "Unknown"

    return value


def match_label(value):

    if value is True:
        return "Yes"

    if value is False:
        return "No"

    return "Unknown"


def display_list(items):

    if isinstance(items, list):
        return "\n".join(str(item) for item in items)

    if isinstance(items, str):
        return items

    return ""


def get_percentage(value):

    if value is None:
        return "Unknown"

    try:
        return f"{float(value):.2f}%"
    except (TypeError, ValueError):
        return "Unknown"


def get_effective_maximum(score, component):

    applied_weights = score.get("applied_weights", {})
    weight = applied_weights.get(component)

    if weight is None:
        return 0

    return round(float(weight) * 100, 2)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="SkillForge-X",
    page_icon="🚀"
)

st.title("🚀 Welcome to SkillForge-X")
st.subheader("AI-Powered Career Intelligence System")

st.write(
    "Find internships, trainee programs, "
    "and entry-level job opportunities."
)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

initialize_database()


# ==========================================
# JOB CRAWLER
# ==========================================

if "jobs_crawled" not in st.session_state:

    with st.spinner("Fetching latest jobs..."):

        crawler_result = run_job_crawler()
        st.session_state["jobs_crawled"] = True

    if isinstance(crawler_result, dict):
        saved_count = crawler_result.get("saved_jobs", 0)
    else:
        saved_count = 0

    st.success(
        f"Job Crawler Completed! {saved_count} new jobs saved."
    )


# ==========================================
# MANUAL JOB CRAWLER BUTTON
# ==========================================

st.subheader("🔎 Job Crawler")

st.write(
    "Click the button below whenever you want "
    "to fetch the latest jobs."
)

if st.button(
    "🔄 Run Job Crawler",
    type="primary",
    use_container_width=True
):

    try:

        with st.spinner(
            "Crawling job websites and saving new jobs..."
        ):

            manual_crawler_result = run_job_crawler()

        if isinstance(manual_crawler_result, dict):

            st.session_state[
                "last_manual_crawler_result"
            ] = manual_crawler_result

            saved_count = manual_crawler_result.get(
                "saved_jobs", 0
            )

            duplicate_count = manual_crawler_result.get(
                "duplicate_jobs_skipped", 0
            )

            database_total = manual_crawler_result.get(
                "database_total_jobs", 0
            )

            st.success(
                "Crawler completed successfully!"
            )

            st.subheader("📊 Crawler Summary")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "New Jobs Saved",
                    saved_count
                )

            with col2:
                st.metric(
                    "Duplicate Jobs Skipped",
                    duplicate_count
                )

            with col3:
                st.metric(
                    "Total Jobs in Database",
                    database_total
                )

            st.write(
                "RSS Jobs Fetched:",
                manual_crawler_result.get("total_jobs", 0)
            )

            st.write(
                "Fresh Jobs:",
                manual_crawler_result.get("fresh_jobs", 0)
            )

            st.write(
                "Relevant IT Jobs:",
                manual_crawler_result.get("relevant_jobs", 0)
            )

        else:

            st.session_state[
                "last_manual_crawler_result"
            ] = manual_crawler_result

            st.success("Crawler completed.")

            st.write(manual_crawler_result)

    except Exception as crawler_error:

        st.error(
            f"Job Crawler failed: {crawler_error}"
        )


# ==========================================
# DEMO JOB
# ==========================================

insert_job(
    "Python Developer Intern",
    "ABC Software House",
    "Rawalpindi",
    "Internship",
    (
        "Demo job for testing SkillForge-X. "
        "This sample listing is for a beginner-level "
        "Python Developer Intern role at ABC Software House "
        "in Rawalpindi. It is intended to demonstrate job "
        "matching and scoring; it is not a verified live vacancy. "
        "Required skills, responsibilities, qualifications, "
        "and experience requirements are not specified "
        "in this demo listing."
    ),
    "",
    "Demo",
    "2026-11-14",
    "2026-11-14",
    description_source="demo",
    description_status="demo",
    work_model="Unknown",
    seniority_level="Entry-level",
    experience_required="Unknown"
)


# ==========================================
# CAREER PREFERENCES
# ==========================================

st.header("🎯 Career Preferences")

saved_preferences = get_saved_career_preferences()

if saved_preferences is None:

    saved_preferences = {
        "target_role": "",
        "preferred_location": "Rawalpindi",
        "remote_preference": True,
        "job_type": "Internship",
        "experience_level": "Entry-level"
    }


# Fill missing preference keys safely.

saved_preferences.setdefault("target_role", "")
saved_preferences.setdefault("preferred_location", "Rawalpindi")
saved_preferences.setdefault("remote_preference", True)
saved_preferences.setdefault("job_type", "Internship")
saved_preferences.setdefault("experience_level", "Entry-level")


with st.form("career_preferences_form"):

    target_role = st.text_input(
        "Target Job Role",
        value=saved_preferences["target_role"]
    )

    cities = [
        "Rawalpindi",
        "Islamabad",
        "Lahore",
        "Karachi",
        "Peshawar",
        "Other"
    ]

    saved_city = saved_preferences["preferred_location"]

    city_index = (
        cities.index(saved_city)
        if saved_city in cities
        else 0
    )

    preferred_location = st.selectbox(
        "Preferred City",
        cities,
        index=city_index
    )

    remote_preference = st.checkbox(
        "I am also interested in Remote Jobs",
        value=saved_preferences["remote_preference"]
    )

    job_types = [
        "Internship",
        "Full-time",
        "Part-time",
        "Trainee"
    ]

    saved_job_type = saved_preferences["job_type"]

    job_index = (
        job_types.index(saved_job_type)
        if saved_job_type in job_types
        else 0
    )

    job_type = st.selectbox(
        "Preferred Job Type",
        job_types,
        index=job_index
    )

    experience_levels = [
        "Entry-level",
        "Beginner",
        "Experienced"
    ]

    saved_experience = saved_preferences["experience_level"]

    experience_index = (
        experience_levels.index(saved_experience)
        if saved_experience in experience_levels
        else 0
    )

    experience_level = st.selectbox(
        "Experience Level",
        experience_levels,
        index=experience_index
    )

    submitted = st.form_submit_button(
        "Save Career Preferences"
    )

    if submitted:

        saved_preferences = {
            "target_role": target_role.strip() or "Not specified",
            "preferred_location": preferred_location,
            "remote_preference": remote_preference,
            "job_type": job_type,
            "experience_level": experience_level
        }

        save_career_preferences(saved_preferences)

        st.success("Career Preferences Saved Successfully!")


# ==========================================
# RESUME UPLOAD
# ==========================================

st.header("📄 Resume Upload")

uploaded_resume = upload_resume()


# ==========================================
# AI RESUME ANALYSIS
# ==========================================

if uploaded_resume is not None:

    file_id = f"{uploaded_resume.name}_{uploaded_resume.size}"

    if st.session_state.get("analyzed_file") != file_id:

        with st.spinner("AI is analyzing your resume..."):

            try:

                uploaded_resume.seek(0)

                resume_text = extract_resume_text(
                    uploaded_resume
                )

                result = analyze_resume(resume_text)

                st.session_state["resume_result"] = result
                st.session_state["analyzed_file"] = file_id

            except Exception as e:

                st.session_state["resume_result"] = None

                st.error(
                    f"Resume processing failed: {e}"
                )

    result = st.session_state.get("resume_result")

    if result:

        if result.get("status") == "success":

            st.success("Resume AI Analysis Completed!")

            profile = st.session_state["resume_result"]["profile"]

            # ==========================================
            # REVIEW AND EDIT RESUME PROFILE
            # ==========================================

            st.subheader("\u270f\ufe0f Review & Edit Your Resume Profile")

            edited_education = st.text_area(
                "Education",
                value=display_list(profile.get("education", []))
            )

            edited_skills = st.text_area(
                "Skills",
                value=display_list(profile.get("skills", []))
            )

            edited_projects = st.text_area(
                "Projects",
                value=display_list(profile.get("projects", []))
            )

            edited_experience = st.text_area(
                "Experience",
                value=display_list(profile.get("experience", []))
            )

            edited_certifications = st.text_area(
                "Certifications",
                value=display_list(profile.get("certifications", []))
            )

            # ==========================================
            # SAVE UPDATED RESUME PROFILE
            # ==========================================
            if st.button("Save Updated Resume Profile"):

                updated_profile = {
                    "education": edited_education,
                    "skills": edited_skills,
                    "projects": edited_projects,
                    "experience": edited_experience,
                    "certifications": edited_certifications
                }

                for section in updated_profile:

                    updated_profile[section] = [
                        item.strip()
                        for item in updated_profile[section].split("\n")
                        if item.strip()
                    ]

                    if not updated_profile[section]:
                        updated_profile[section] = ["Unknown"]

                st.session_state["resume_result"]["profile"] = updated_profile

                st.success("Resume Profile Updated Successfully!")

                st.rerun()

            # ==========================================
            # DISPLAY RESUME PROFILE
            # ==========================================

            profile = st.session_state["resume_result"]["profile"]

            st.subheader("🎓 Education")

            for item in profile.get("education", []):
                st.markdown(f"- {item}")

            st.subheader("💻 Skills")

            for item in profile.get("skills", []):
                st.markdown(f"- {item}")

            st.subheader("\U0001F4C1 Projects")

            for item in profile.get("projects", []):
                st.markdown(f"- {item}")

            st.subheader("💼 Experience")

            for item in profile.get("experience", []):
                st.markdown(f"- {item}")

            st.subheader("📜 Certifications")

            for item in profile.get("certifications", []):
                st.markdown(f"- {item}")

            st.subheader("🤖 AI Resume Feedback")

            st.info(result.get("feedback", "No feedback available."))


            # ==========================================
            # PATCH 9 + PATCH 10 + PATCH 11
            # JOB MATCHING AND RANKING DASHBOARD
            # ==========================================

            st.header("🎯 Recommended Job Matches")

            try:

                latest_profile = st.session_state["resume_result"]["profile"]

                st.caption(
                    "Skills used for matching: "
                    + ", ".join(latest_profile.get("skills", []))
                )

                matching_results = match_all_database_jobs(
                    latest_profile,
                    saved_preferences
                )


                # ==========================================
                # PATCH 10: RANK JOBS
                # ==========================================

                matching_results = rank_jobs(matching_results)


                # ==========================================
                # DESCRIPTION SOURCE METADATA
                # FALLBACK FOR OLDER JOB RECORDS
                # ==========================================

                description_metadata_by_url = {
                    row[6]: {
                        "description_source": row[10],
                        "description_status": row[11],
                        "database_source": row[7]
                    }
                    for row in get_all_jobs()
                    if len(row) >= 12 and row[6]
                }


                # ==========================================
                # DISPLAY MATCHING RESULTS
                # ==========================================
                               # ==========================================
                # DISPLAY MATCHING RESULTS
                # ==========================================

                roadmaps = []

                if matching_results:

                    st.write(
                        f"Total jobs analyzed: {len(matching_results)}"
                    )

                    for item in matching_results:

                        job = item["job"]
                        match = item["matching_result"]
                        score = item["score_details"]
                        rank = item["rank"]

                        with st.expander(
                      f"Rank #{rank} | {job['title']} — {job['company']} "
                       f"({score['final_score']}% Overall Match)",
                       expanded=True
                           ):

                            # ==========================================
                            # JOB DETAILS AND NEW METADATA
                            # ==========================================

                            st.write("**Company:**", job.get("company", "Unknown"))

                            st.write(
                                "**Location:**",
                                display_value(job.get("location"))
                            )

                            st.write(
                                "**Employment Type:**",
                                display_value(job.get("job_type"))
                            )

                            st.write(
                                "**Work Model:**",
                                display_value(job.get("work_model"))
                            )

                            st.write(
                                "**Seniority Level:**",
                                display_value(job.get("seniority_level"))
                            )

                            st.write(
                                "**Required Experience:**",
                                display_value(job.get("experience_required"))
                            )


                            # ==========================================
                            # PATCH 9: SKILL MATCH
                            # ==========================================

                            st.metric(
                                "Skill Match Percentage",
                                get_percentage(match.get("skill_match_percentage"))
                            )


                            # ==========================================
                            # PATCH 10: WEIGHTED SCORE
                            # ==========================================

                            st.subheader("Overall Job Match Score")

                            st.metric(
                                "Final Weighted Score",
                                f"{score['final_score']}%"
                            )

                            st.progress(
                                min(
                                    max(float(score["final_score"]) / 100, 0.0),
                                    1.0
                                )
                            )

                            st.subheader("Score Breakdown")

                            col1, col2 = st.columns(2)

                            with col1:

                                st.metric(
                                    "Skill Score",
                                    get_percentage(score.get("skill_score"))
                                )

                                st.metric(
                                    "Role Score",
                                    get_percentage(score.get("role_score"))
                                )

                            with col2:

                                st.metric(
                                    "Seniority Score",
                                    get_percentage(score.get("seniority_score"))
                                )

                                st.metric(
                                    "Preference Score",
                                    get_percentage(score.get("preference_score"))
                                )


                            # ==========================================
                            # DYNAMIC APPLIED WEIGHTS
                            # ==========================================

                            applied_weights = score.get("applied_weights", {})

                            skill_max = get_effective_maximum(
                                score, "skill_match"
                            )

                            role_max = get_effective_maximum(
                                score, "role_match"
                            )

                            seniority_max = get_effective_maximum(
                                score, "seniority_match"
                            )

                            preference_max = get_effective_maximum(
                                score, "preference_match"
                            )

                            st.subheader("📊 Weighted Score Calculation")

                            score_rows = [
                                {
                                    "Category": "Skills",
                                    "Score": get_percentage(score.get("skill_score")),
                                    "Original Weight": "50%",
                                    "Applied Weight": f"{skill_max:.2f}%",
                                    "Weighted Points": score.get("skill_weighted", 0)
                                },
                                {
                                    "Category": "Role",
                                    "Score": get_percentage(score.get("role_score")),
                                    "Original Weight": "20%",
                                    "Applied Weight": f"{role_max:.2f}%",
                                    "Weighted Points": score.get("role_weighted", 0)
                                },
                                {
                                    "Category": "Seniority",
                                    "Score": get_percentage(score.get("seniority_score")),
                                    "Original Weight": "15%",
                                    "Applied Weight": f"{seniority_max:.2f}%",
                                    "Weighted Points": score.get("seniority_weighted", 0)
                                },
                                {
                                    "Category": "Preferences",
                                    "Score": get_percentage(score.get("preference_score")),
                                    "Original Weight": "15%",
                                    "Applied Weight": f"{preference_max:.2f}%",
                                    "Weighted Points": score.get("preference_weighted", 0)
                                }
                            ]

                            st.table(score_rows)

                            st.caption(
                                "Applied weights are adjusted proportionally when "
                                "a category cannot be evaluated because information is Unknown."
                            )

                            st.write(
                                "**Final Calculation:** "
                                f"{score.get('skill_weighted', 0)} + "
                                f"{score.get('role_weighted', 0)} + "
                                f"{score.get('seniority_weighted', 0)} + "
                                f"{score.get('preference_weighted', 0)} "
                                f"= **{score.get('final_score', 0)}%**"
                            )


                            # ==========================================
                            # PATCH 11: WHY THIS SCORE?
                            # ==========================================

                            st.subheader("💡 Why This Score?")

                            st.write(
                                f"**Skills:** {get_percentage(score.get('skill_score'))} "
                                f"match contributes {score['skill_weighted']} "
                                f"out of {skill_max} effective points."
                            )

                            role_match = match.get("role_match")

                            if role_match is True:
                                role_explanation = "Your target role matches this job title."
                            elif role_match is False:
                                role_explanation = "Your target role does not match this job title."
                            else:
                                role_explanation = "Role matching information is unavailable."

                            st.write(
                                f"**Role:** {role_explanation} "
                                f"Contribution: {score['role_weighted']} "
                                f"out of {role_max} effective points."
                            )


                            seniority_match = match.get("seniority_match")

                            if seniority_match is True:
                                seniority_explanation = (
                                    "The job seniority matches your experience level."
                                )
                            elif seniority_match is False:
                                seniority_explanation = (
                                    "The job seniority does not match your experience level."
                                )
                            else:
                                seniority_explanation = (
                                    "Seniority matching could not be determined "
                                    "because the required information is unavailable."
                                )

                            st.write(
                                f"**Seniority:** {seniority_explanation} "
                                f"Contribution: {score['seniority_weighted']} "
                                f"out of {seniority_max} effective points."
                            )


                            # ==========================================
                            # PREFERENCE EXPLANATION
                            # ==========================================

                            preferences_match = match.get(
                                "preference_match", {}
                            )

                            preference_reasons = []

                            location_match = preferences_match.get("location_match")
                            remote_match = preferences_match.get("remote_match")
                            job_type_match = preferences_match.get("job_type_match")

                            preference_reasons.append(
                                f"Location: {match_label(location_match)}"
                            )

                            preference_reasons.append(
                                f"Work model: {match_label(remote_match)}"
                            )

                            preference_reasons.append(
                                f"Employment type: {match_label(job_type_match)}"
                            )

                            st.write(
                                "**Preferences:** "
                                + "; ".join(preference_reasons)
                            )

                            st.write(
                                f"Preference contribution: "
                                f"{score['preference_weighted']} "
                                f"out of {preference_max} effective points."
                            )


                            # ==========================================
                            # FINAL SCORE CALCULATION
                            # ==========================================

                            st.info(
                                "Final calculation: "
                                f"{score['skill_weighted']} + "
                                f"{score['role_weighted']} + "
                                f"{score['seniority_weighted']} + "
                                f"{score['preference_weighted']} "
                                f"= {score['final_score']}%"
                            )


                            # ==========================================
                            # PATCH 9: MATCHED SKILLS
                            # ==========================================
                            st.divider()

                            st.write("**Matched Skills:**")

                            if match.get("matched_skills"):

                                st.success(
                                    ", ".join(match["matched_skills"])
                                )

                            else:
                                st.write("No matching skills found.")


                            # ==========================================
                            # PATCH 9: MISSING SKILLS
                            # ==========================================

                            st.write("**Missing Skills:**")

                            if match.get("missing_skills"):

                                st.warning(
                                    ", ".join(match["missing_skills"])
                                )

                            else:
                                st.success("No missing skills detected.")


                            # ==========================================
                            # PATCH 11: RELEVANT EVIDENCE
                            # ==========================================

                            st.divider()

                            st.subheader("\U0001F50D Relevant Evidence")

                            evidence = match.get(
                                "relevant_evidence", {}
                            )

                            skill_status = evidence.get(
                                "skill_status", ""
                            )

                            skill_status_reason = evidence.get(
                                "skill_status_reason", ""
                            )


                            # MATCHED SKILL EVIDENCE

                            st.write("**Matched Skill Evidence:**")

                            matched_evidence = evidence.get(
                                "matched_skill_evidence", []
                            )

                            if matched_evidence:

                                for evidence_item in matched_evidence:

                                    st.success(
                                        f"Skill: {evidence_item['skill']} | "
                                        f"Resume Evidence: {evidence_item['resume_evidence']}"
                                    )

                            elif skill_status == "description_unavailable":

                                st.info(
                                    "Matched skill evidence cannot be evaluated "
                                    "because the job description was not provided."
                                )

                            elif skill_status == "no_supported_skills":

                                st.info(
                                    "No supported skill keywords were identified "
                                    "in the job description."
                                )

                            else:

                                st.info(
                                    "No job-required skills were found in the resume."
                                )


                            # MISSING SKILL REASONS

                            st.write("**Missing Skill Reasons:**")

                            missing_reasons = evidence.get(
                                "missing_skill_reasons", []
                            )

                            if missing_reasons:

                                for evidence_item in missing_reasons:

                                    st.warning(
                                        f"{evidence_item['skill']}: "
                                        f"{evidence_item['reason']}"
                                    )

                            elif skill_status == "all_matched":

                                st.success(
                                    "All identified job skills are present "
                                    "in the resume. No missing skills detected."
                                )

                            elif skill_status == "no_supported_skills":

                                st.info(
                                    "Missing skills cannot be determined because "
                                    "no supported skill keywords were identified."
                                )

                            elif skill_status == "description_unavailable":

                                st.info(
                                    "Missing skills cannot be determined because "
                                    "the job source did not provide a description."
                                )

                            else:

                                st.success("No missing skills detected.")


                            # JOB DESCRIPTION EVIDENCE

                            st.write("**Job Description Evidence:**")

                            job_evidence = evidence.get(
                                "job_description_evidence", []
                            )

                            if job_evidence:

                                for evidence_item in job_evidence:

                                    st.info(
                                        f"{evidence_item['skill']}: "
                                        f"{evidence_item['evidence']}"
                                    )

                            elif skill_status == "description_unavailable":

                                st.info(
                                    "Job description evidence is unavailable "
                                    "because the job source did not provide a description."
                                )

                            elif skill_status == "no_supported_skills":

                                st.info(
                                    "No supported skill keywords were identified "
                                    "in the available job description."
                                )

                            else:

                                st.info(
                                    "No matching skill sentences were found "
                                    "in the job description."
                                )


                            # SKILL ANALYSIS STATUS

                            st.write("**Skill Analysis Status:**")

                            if skill_status == "all_matched":

                                st.success(skill_status_reason)

                            elif skill_status == "missing_skills_found":

                                st.warning(skill_status_reason)

                            else:

                                st.info(
                                    skill_status_reason or "Skill analysis status unavailable."
                                )

                              # ==========================================
                            # ROLE AND SENIORITY MATCH DISPLAY
                            # ==========================================

                            st.write("**Role Match:**", match_label(role_match))

                            st.write(
                                "**Seniority Match:**",
                                match_label(seniority_match)
                            )


                            # ==========================================
                            # PREFERENCE MATCHING DISPLAY
                            # ==========================================

                            st.write("**Preference Matching:**")

                            st.write(
                                "Location Match:",
                                match_label(location_match)
                            )

                            st.write(
                                "Work Model Match:",
                                match_label(remote_match)
                            )

                            st.write(
                                "Employment Type Match:",
                                match_label(job_type_match)
                            )


                            # ==========================================
                            # PATCH 12: SKILLS GAP ANALYSIS DISPLAY
                            # ==========================================

                            st.divider()

                            st.subheader("Skills Gap Analysis")

                            gap_analysis = match.get(
                                "skills_gap_analysis",
                                {}
                            )

                            high_priority = gap_analysis.get(
                                "high_priority",
                                []
                            )

                            medium_priority = gap_analysis.get(
                                "medium_priority",
                                []
                            )

                            low_priority = gap_analysis.get(
                                "low_priority",
                                []
                            )

                            weak_skills = gap_analysis.get(
                                "weak_skills",
                                []
                            )

                            # HIGH PRIORITY

                            st.write("**High Priority — Required Skills:**")

                            if high_priority:
                                for item in high_priority:

                                    if isinstance(item, dict):
                                        skill_name = item.get("skill", "Unknown")
                                        reason = item.get("reason", "")
                                    else:
                                        skill_name = str(item)
                                        reason = ""

                                    if reason:
                                        st.error(f"**{skill_name}** — {reason}")
                                    else:
                                        st.error(f"**{skill_name}**")

                            else:
                                st.info(
                                    "No missing required skills identified."
                                )

                            # MEDIUM PRIORITY

                            st.write("**Medium Priority — Preferred Skills:**")

                            if medium_priority:
                                for item in medium_priority:

                                    if isinstance(item, dict):
                                        skill_name = item.get("skill", "Unknown")
                                        reason = item.get("reason", "")
                                    else:
                                        skill_name = str(item)
                                        reason = ""

                                    if reason:
                                        st.warning(f"**{skill_name}** — {reason}")
                                    else:
                                        st.warning(f"**{skill_name}**")

                            else:
                                st.info(
                                    "No missing preferred skills identified."
                                )

                            # LOW PRIORITY

                            st.write("**Low Priority — Other Skills:**")

                            if low_priority:
                                for item in low_priority:

                                    if isinstance(item, dict):
                                        skill_name = item.get("skill", "Unknown")
                                        reason = item.get("reason", "")
                                    else:
                                        skill_name = str(item)
                                        reason = ""

                                    if reason:
                                        st.info(f"**{skill_name}** — {reason}")
                                    else:
                                        st.info(f"**{skill_name}**")

                            else:
                                st.info(
                                    "No other missing skills identified."
                                )

                            # WEAK SKILLS

                            st.write("**Weak Skills:**")

                            if weak_skills:
                                for item in weak_skills:

                                    if isinstance(item, dict):
                                        skill_name = item.get("skill", "Unknown")
                                    else:
                                        skill_name = str(item)

                                    st.warning(f"• {skill_name}")

                            else:
                                st.info(
                                    gap_analysis.get(
                                        "weak_skill_analysis",
                                        "Weak skills cannot be confirmed because "
                                        "verified proficiency information is unavailable."
                                    )
                                )

                            # CLASSIFICATION STATUS

                            st.write("**Classification Status:**")

                            st.caption(
                                gap_analysis.get(
                                    "classification_status",
                                    "Skills classification information unavailable."
                                )
                            )
                                                       # ==========================================
                            # PATCH 13: LEARNING RESOURCE RECOMMENDATIONS
                            # ==========================================

                            st.divider()

                            st.subheader("Learning Resource Recommendations")

                            missing_skills = []

                            for priority_list in [
                                high_priority,
                                medium_priority,
                                low_priority
                            ]:
                                for item in priority_list:

                                    if isinstance(item, dict):
                                        skill_name = item.get("skill", "")
                                    else:
                                        skill_name = str(item)

                                    if (
                                        skill_name
                                        and skill_name not in missing_skills
                                    ):
                                        missing_skills.append(skill_name)

                            # Check the actual skill analysis status
                            if skill_status in [
                                "description_unavailable",
                                "no_supported_skills"
                            ]:

                                st.warning(
                                    "Learning recommendations cannot be "
                                    "reliably generated because "
                                    "the job description is unavailable "
                                    "or no supported skill keywords "
                                    "were identified."
                                )

                                st.caption(skill_status_reason)

                            elif missing_skills:

                                learning_resources = get_learning_resources(
                                    missing_skills
                                )

                                if learning_resources:

                                    st.write(
                                        "Recommended learning resources "
                                        "for your missing skills:"
                                    )

                                    for resource in learning_resources:

                                        st.markdown(
                                            f"**{resource['title']}**"
                                        )

                                        st.write(
                                            f"Provider: {resource['provider']}"
                                        )

                                        st.write(
                                            f"Supported Skill: "
                                            f"{resource['supported_skill']}"
                                        )

                                        st.markdown(
                                            f"[Open Learning Resource]"
                                            f"({resource['url']})"
                                        )

                                        st.divider()

                                else:

                                    st.info(
                                        "Missing skills were identified, "
                                        "but learning resources are not yet "
                                        "available for these skills."
                                    )

                            elif skill_status == "all_matched":

                                st.success(
                                    "All identified job skills are present "
                                    "in the resume. No additional learning "
                                    "recommendations are required "
                                    "based on this analysis."
                                )

                            else:

                                st.info(
                                    "Learning recommendations could not "
                                    "be determined reliably from "
                                    "the available skill analysis."
                                )

                            # ==========================================
                            # PATCH 14: AUTOMATIC CAREER ROADMAP
                            # COMMON FIX FOR ALL JOB RANKS
                            # ==========================================

                            st.divider()

                            st.subheader("Career Roadmap Generator")

                            # Check actual missing skills first

                            roadmap_has_missing_skills = bool(
                                high_priority
                                or medium_priority
                                or low_priority
                            )

                            # CASE 1: Missing skills are available
                            # Generate roadmap regardless of skill status

                            if roadmap_has_missing_skills:


                                try:

                                    roadmap = generate_career_roadmap(
                                        gap_analysis
                                    )

                                    if roadmap.get("status") == "available":
                                        roadmaps.append(roadmap)

                                        st.success(
                                            f"Career roadmap generated "
                                            f"for Rank #{rank}!"
                                        )

                                        st.write(
                                            f"Total Roadmap Steps: "
                                            f"{roadmap['total_steps']}"
                                        )

                                        for index, step in enumerate(
                                            roadmap["steps"],
                                            start=1
                                        ):

                                            st.markdown(
                                                f"### Step {index}: "
                                                f"{step['stage']}"
                                            )

                                            st.write(
                                                f"**Skill:** "
                                                f"{step['skill']}"
                                            )

                                            st.write(
                                                f"**Priority:** "
                                                f"{step['priority']}"
                                            )

                                            st.write(
                                                "**Practical Task:**"
                                            )

                                            st.write(
                                                step["practical_task"]
                                            )

                                            resources = step.get(
                                                "learning_resources",
                                                []
                                            )

                                            if resources:

                                                st.write(
                                                    "**Learning Resources:**"
                                                )

                                                for resource in resources:

                                                    st.markdown(
                                                        f"- "
                                                        f"[{resource['title']}]"
                                                        f"({resource['url']})"
                                                    )

                                            else:

                                                st.info(
                                                    "No verified learning "
                                                    "resource is available "
                                                    "for this skill yet."
                                                )

                                    else:

                                        st.info(
                                            "No roadmap steps could be "
                                            "generated for this job."
                                        )

                                except Exception as error:

                                    st.error(
                                        f"Roadmap generation failed "
                                        f"for Rank #{rank}: {error}"
                                    )

                            # CASE 2: No missing skills and
                            # reliable skill information is unavailable

                            elif skill_status in [
                                "description_unavailable",
                                "no_supported_skills"
                            ]:

                                st.warning(
                                    "A career roadmap cannot be generated "
                                    "because reliable job skill information "
                                    "is unavailable."
                                )

                            # CASE 3: No missing skills were identified

                            else:

                                st.success(
                                    "All identified job skills are present "
                                    "in the resume. No additional roadmap "
                                    "steps are required."
                                )

                            # ==========================================
                            # IMPROVED JOB DESCRIPTION DISPLAY
                            # ==========================================
                            raw_description = job.get("description", "")

                            clean_description = clean_job_description(
                                raw_description
                            )

                            job_url = str(
                                job.get("url") or ""
                            ).strip()

                            metadata = description_metadata_by_url.get(
                                job_url,
                                {}
                            )

                            description_source = (
                                job.get("description_source")
                                or metadata.get("description_source")
                                or "unknown"
                            )

                            description_status = (
                                job.get("description_status")
                                or metadata.get("description_status")
                                or "unknown"
                            )

                            database_source = (
                                job.get("source")
                                or metadata.get("database_source")
                                or ""
                            )

                            is_demo_job = (
                                str(description_source).lower() == "demo"
                                or str(database_source).lower() == "demo"
                                or job.get("company") == "ABC Software House"
                            )

                            st.divider()

                            st.subheader("📄 Job Description")



                            # DESCRIPTION SOURCE

                            source_value = str(
                                description_source
                            ).strip().lower()

                            if is_demo_job:

                                st.info(
                                    "Description Source: SkillForge-X Demo Job"
                                )

                            elif source_value in (
                                "original_page",
                                "job_page"
                            ):

                                st.success(
                                    "Description Source: Original Job Posting"
                                )

                            elif source_value == "rss":

                                st.info(
                                    "Description Source: RSS Summary"
                                )

                            else:

                                st.info(
                                    "Description Source: Not verified"
                                )

                            # DESCRIPTION STATUS

                            if description_status == "rss_only_blocked_403":

                                st.warning(
                                    "The original job website blocked automated access "
                                    "(HTTP 403). Only the available RSS summary is shown. "
                                    "The complete original description could not be retrieved."
                                )

                            elif description_status == "rss_only_http_error":

                                st.warning(
                                    "The original job webpage returned an HTTP error. "
                                    "Only the available RSS summary is shown."
                                )

                            elif description_status == "rss_only_unavailable":

                                st.warning(
                                    "The original webpage could not be accessed. "
                                    "Only the available RSS summary is shown."
                                )

                            elif description_status == "original_page_fetched":

                                st.success(
                                    "Description successfully retrieved "
                                    "from the original job webpage."
                                )

                            elif description_status == "unavailable":

                                st.warning(
                                    "No job description is available from the source."
                                )

                            elif is_demo_job:

                                st.info(
                                    "This is a sample listing for application testing, "
                                    "not a verified live vacancy."
                                )


                            # ==========================================
                            # 600 CHARACTER PREVIEW
                            # ==========================================

                            description_available = bool(
                                raw_description and clean_description
                            )

                            preview_limit = 600

                            if description_available:

                                if len(clean_description) > preview_limit:

                                    preview = clean_description[:preview_limit]

                                    if " " in preview:
                                        preview = preview.rsplit(" ", 1)[0]

                                    remaining_description = (
                                        clean_description[len(preview):].strip()
                                    )

                                    st.markdown(preview + "...")

                                    with st.expander(
                                        "📖 Show Full Job Description"
                                    ):

                                        if remaining_description:

                                            st.markdown(
                                                remaining_description
                                            )

                                        else:

                                            st.info(
                                                "No additional description is available."
                                            )

                                else:

                                    st.markdown(clean_description)

                                    with st.expander(
                                        "📖 Show Full Job Description"
                                    ):

                                        st.info(
                                            "The available source provided only "
                                            "this description. No additional details "
                                            "are available."
                                        )

                            else:

                                st.info(
                                    "Job description was not provided by the job source."
                                )

                                with st.expander(
                                    "📖 Show Full Job Description"
                                ):

                                    st.warning(
                                        "Full job description is unavailable."
                                    )


                            # ==========================================
                            # ORIGINAL JOB POSTING LINK
                            # ==========================================

                            if is_demo_job:

                                st.info(
                                    "Original Job Posting Unavailable (Demo)."
                                )

                            elif job_url.lower().startswith(
                                ("https://", "http://")
                            ):

                                st.markdown(
                                    f"[🔗 View Original Job Posting]({job_url})"
                                )

                            else:

                                st.info(
                                    "Original job posting link is unavailable."
                                )

                   # ==========================================
                    # ==========================================
                    # PATCH 15: CENTRALIZED RESUME IMPROVEMENT RUNNER
                    # ==========================================

                    st.divider()
                    st.header("Resume Improvement")

                    if not isinstance(
                        st.session_state.get("resume_improvement_results"),
                        dict
                    ):
                        st.session_state["resume_improvement_results"] = {}

                    improvement_cache = st.session_state[
                        "resume_improvement_results"
                    ]

                    improvement_job_lookup = {}
                    improvement_job_options = []

                    for index, item in enumerate(matching_results):

                        if not isinstance(item, dict):
                            continue

                        candidate_job = item.get("job", {})

                        if not isinstance(candidate_job, dict):
                            continue

                        job_identifier = candidate_job.get("id")

                        if job_identifier is None or str(job_identifier).strip() == "":
                            job_identifier = (
                                f"{candidate_job.get('company', 'Unknown')}::"
                                f"{candidate_job.get('title', 'Unknown')}"
                            )

                        job_identifier = str(job_identifier)

                        if job_identifier in improvement_job_lookup:
                            job_identifier = f"{job_identifier}::{index}"

                        improvement_job_lookup[job_identifier] = candidate_job
                        improvement_job_options.append(job_identifier)


                    if improvement_job_options:

                        selected_improvement_job_id = st.selectbox(
                            "Select a job for resume improvement",
                            options=improvement_job_options,
                            format_func=lambda job_id: (
                                f"{improvement_job_lookup[job_id].get('title', 'Unknown')} "
                                f"? {improvement_job_lookup[job_id].get('company', 'Unknown')}"
                            ),
                            key="resume_improvement_job_selector"
                        )

                        if st.button(
                            "Run Resume Improvement",
                            key="run_resume_improvement"
                        ):

                            selected_job = improvement_job_lookup[
                                selected_improvement_job_id
                            ]

                            try:

                                with st.spinner(
                                    "Generating role-specific resume improvements..."
                                ):

                                    improvement_result = generate_resume_improvements(
                                        latest_profile,
                                        selected_job
                                    )

                                if not isinstance(improvement_result, dict):
                                    improvement_result = {
                                        "status": "error",
                                        "improvements": None,
                                        "error": "Invalid response received."
                                    }

                                improvement_cache[
                                    selected_improvement_job_id
                                ] = improvement_result

                            except Exception as e:

                                improvement_cache[
                                    selected_improvement_job_id
                                ] = {
                                    "status": "error",
                                    "improvements": None,
                                    "error": str(e)
                                }


                        saved_improvement = improvement_cache.get(
                            selected_improvement_job_id
                        )

                        if isinstance(saved_improvement, dict):

                            status = saved_improvement.get("status")

                            if status == "success":

                                improvements = saved_improvement.get(
                                    "improvements",
                                    {}
                                )

                                if not isinstance(improvements, dict):
                                    improvements = {}

                                st.success(
                                    "Resume improvement suggestions generated successfully!"
                                )

                                st.write("### Wording Improvements")

                                wording_items = improvements.get(
                                    "wording_improvements",
                                    []
                                )

                                if wording_items:

                                    for suggestion in wording_items:

                                        if not isinstance(suggestion, dict):
                                            continue

                                        st.write("**Section:**", suggestion.get("section", ""))
                                        st.write("**Original:**", suggestion.get("original_text", ""))
                                        st.write("**Suggested:**", suggestion.get("suggested_text", ""))
                                        st.caption("Reason: " + suggestion.get("reason", ""))

                                else:
                                    st.info("No reliable wording improvements identified.")


                                st.write("### Project Evidence Suggestions")

                                project_items = improvements.get(
                                    "project_evidence",
                                    []
                                )

                                if project_items:

                                    for suggestion in project_items:

                                        if not isinstance(suggestion, dict):
                                            continue

                                        st.write("**Project:**", suggestion.get("project", ""))
                                        st.write(
                                            "**Existing Evidence:**",
                                            suggestion.get("existing_evidence", "")
                                        )
                                        st.write("**Suggestion:**", suggestion.get("suggestion", ""))
                                        st.caption("Reason: " + suggestion.get("reason", ""))

                                else:
                                    st.info("No reliable project evidence suggestions identified.")


                                st.write("### Skill Presentation")

                                skill_items = improvements.get(
                                    "skill_presentation",
                                    []
                                )

                                if skill_items:

                                    for suggestion in skill_items:

                                        if not isinstance(suggestion, dict):
                                            continue

                                        st.write("**Skill:**", suggestion.get("skill", ""))
                                        st.write("**Suggestion:**", suggestion.get("suggestion", ""))
                                        st.caption("Reason: " + suggestion.get("reason", ""))

                                else:
                                    st.info("No reliable skill presentation suggestions identified.")

                                st.info(
                                    "These are suggestions only. "
                                    "Your saved resume profile has not been changed."
                                )

                            elif status == "unavailable":

                                st.warning(
                                    saved_improvement.get(
                                        "error",
                                        "Job description is unavailable."
                                    )
                                )

                            else:

                                st.error(
                                    saved_improvement.get(
                                        "error",
                                        "Resume improvement could not be generated."
                                    )
                                )

                    else:

                        st.info("No matching jobs are available for resume improvement.")

                    # PATCH 16: CAREER READINESS REPORT
                    # ==========================================

                    try:


                        resume_improvements = {}

                        improvement_cache = st.session_state.get(
                            "resume_improvement_results", {}
                        )

                        if isinstance(improvement_cache, dict):

                            for saved in improvement_cache.values():

                                if (
                                    isinstance(saved, dict)
                                    and saved.get("status") == "success"
                                ):

                                    data = saved.get("improvements", {})

                                    if isinstance(data, dict):

                                        for key, values in data.items():

                                            if isinstance(values, list):

                                                resume_improvements.setdefault(
                                                    key, []
                                                ).extend(values)
                        pdf_bytes = generate_career_readiness_report(
                            latest_profile,
                            matching_results,
                            resume_improvements,
                            roadmaps
                        )

                        docx_bytes = generate_career_readiness_docx(
                            latest_profile,
                            matching_results,
                            resume_improvements,
                            roadmaps
                        )

                        txt_bytes = generate_career_readiness_txt(
                            latest_profile,
                            matching_results,
                            resume_improvements,
                            roadmaps
                        )

                        st.divider()

                        st.subheader("📥 Download Career Readiness Report")

                        col1, col2, col3 = st.columns(3)

                        with col1:

                            st.download_button(
                                "📄 Download PDF",
                                data=pdf_bytes,
                                file_name="SkillForge_X_Career_Readiness_Report.pdf",
                                mime="application/pdf"
                            )

                        with col2:

                            st.download_button(
                                "📝 Download DOCX",
                                data=docx_bytes,
                                file_name="SkillForge_X_Career_Readiness_Report.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                            )

                        with col3:

                            st.download_button(
                                "📃 Download TXT",
                                data=txt_bytes,
                                file_name="SkillForge_X_Career_Readiness_Report.txt",
                                mime="text/plain"
                            )

                    except Exception as report_error:

                        st.error(
                            f"Career report generation failed: {report_error}"
                        )
                else:

                    st.info("No matching jobs found.")

            except Exception as e:

                st.error(
                    f"Job matching failed: {e}"
                )

                import traceback

                st.code(
                    traceback.format_exc()
                )


        else:

            st.error(
                result.get("message", "Resume analysis failed.")
            )





# ==========================================
# AVAILABLE JOBS
# ==========================================

st.header("💼 Available Jobs")

jobs = get_all_jobs()

for job in jobs:

    st.write("**Job Title:**", job[1])
    st.write("**Company:**", job[2])
    st.write("**Location:**", display_value(job[3]))
    st.write("**Employment Type:**", display_value(job[4]))

    # Correct metadata column positions

    st.write(
        "**Work Model:**",
        display_value(job[12] if len(job) > 12 else None)
    )

    st.write(
        "**Seniority Level:**",
        display_value(job[13] if len(job) > 13 else None)
    )

    st.write(
        "**Required Experience:**",
        display_value(job[14] if len(job) > 14 else None)
    )

    st.write("---")


# ==========================================
# APPLICATION STATUS
# ==========================================

st.success("SkillForge-X is running successfully!")
