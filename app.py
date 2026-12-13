
import streamlit as st
import re
from html.parser import HTMLParser

from src.job_scorer import rank_jobs
from src.resume_upload import upload_resume
from src.resume_parser import extract_resume_text
from src.resume_agent import analyze_resume
from src.job_matcher import match_all_database_jobs
from src.job_crawler import run_job_crawler

from src.database import (
    initialize_database,
    insert_job,
    get_all_jobs,
    save_career_preferences,
    get_saved_career_preferences
)


# ==========================================
# JOB DESCRIPTION CLEANER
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
        return "Job description was not provided by the job source."

    parser = JobDescriptionCleaner()
    parser.feed(str(description))
    parser.close()

    clean_text = "".join(parser.parts)

    clean_text = re.sub(r"[ \t]+", " ", clean_text)
    clean_text = re.sub(r"\n\s*\n+", "\n\n", clean_text)

    clean_text = clean_text.strip()

    if not clean_text:
        return "Job description was not provided by the job source."

    return clean_text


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

    st.success(
        f"Job Crawler Completed! "
        f"{crawler_result['saved_jobs']} jobs saved."
    )


# ==========================================
# DEMO JOB
# ==========================================

insert_job(
    "Python Developer Intern",
    "ABC Software House",
    "Rawalpindi",
    "Internship",
    "Looking for a beginner Python developer.",
    "https://example.com/python-intern",
    "Demo",
    "2026-11-14",
    "2026-11-14"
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

        if result["status"] == "success":

            st.success("Resume AI Analysis Completed!")

            profile = st.session_state["resume_result"]["profile"]


            # ==========================================
            # REVIEW AND EDIT RESUME PROFILE
            # ==========================================

            st.subheader("✏️ Review & Edit Your Resume Profile")

            edited_education = st.text_area(
                "Education",
                value="\n".join(profile["education"])
            )

            edited_skills = st.text_area(
                "Skills",
                value="\n".join(profile["skills"])
            )

            edited_projects = st.text_area(
                "Projects",
                value="\n".join(profile["projects"])
            )

            edited_experience = st.text_area(
                "Experience",
                value="\n".join(profile["experience"])
            )

            edited_certifications = st.text_area(
                "Certifications",
                value="\n".join(profile["certifications"])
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

                profile = st.session_state["resume_result"]["profile"]

                st.success("Resume Profile Updated Successfully!")


            # ==========================================
            # DISPLAY RESUME PROFILE
            # ==========================================

            profile = st.session_state["resume_result"]["profile"]

            st.subheader("🎓 Education")

            for item in profile["education"]:
                st.markdown(f"- {item}")

            st.subheader("💻 Skills")

            for item in profile["skills"]:
                st.markdown(f"- {item}")

            st.subheader("📁 Projects")

            for item in profile["projects"]:
                st.markdown(f"- {item}")

            st.subheader("💼 Experience")

            for item in profile["experience"]:
                st.markdown(f"- {item}")

            st.subheader("📜 Certifications")

            for item in profile["certifications"]:
                st.markdown(f"- {item}")

            st.subheader("🤖 AI Resume Feedback")

            st.info(result["feedback"])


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
                # DISPLAY MATCHING RESULTS
                # ==========================================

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
                            f"({score['final_score']}% Overall Match)"
                        ):

                            st.write("**Company:**", job["company"])
                            st.write("**Location:**", job["location"])
                            st.write("**Job Type:**", job["job_type"])


                            # ==========================================
                            # PATCH 9: SKILL MATCH
                            # ==========================================

                            st.metric(
                                "Skill Match Percentage",
                                f"{match['skill_match_percentage']}%"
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
                                    max(score["final_score"] / 100, 0.0),
                                    1.0
                                )
                            )

                            st.subheader("Score Breakdown")

                            col1, col2 = st.columns(2)

                            with col1:

                                st.metric(
                                    "Skill Score",
                                    f"{score['skill_score']}%"
                                )

                                st.metric(
                                    "Role Score",
                                    f"{score['role_score']}%"
                                )

                            with col2:

                                st.metric(
                                    "Seniority Score",
                                    f"{score['seniority_score']}%"
                                )

                                st.metric(
                                    "Preference Score",
                                    f"{score['preference_score']}%"
                                )

                            st.caption(
                                f"Weighted Points: "
                                f"Skills {score['skill_weighted']} | "
                                f"Role {score['role_weighted']} | "
                                f"Seniority {score['seniority_weighted']} | "
                                f"Preferences {score['preference_weighted']}"
                            )


                            # ==========================================
                            # PATCH 11: WHY THIS SCORE?
                            # ==========================================

                            st.subheader("💡 Why This Score?")

                            st.write(
                                f"**Skills:** {score['skill_score']}% "
                                f"match contributes "
                                f"{score['skill_weighted']} out of 50 points."
                            )

                            st.write(
                                f"**Role:** "
                                f"{'Your target role matches this job title.' if match['role_match'] else 'Your target role does not match this job title.'} "
                                f"Contribution: {score['role_weighted']} out of 20 points."
                            )

                            st.write(
                                f"**Seniority:** "
                                f"{'The job seniority matches your experience level.' if match['seniority_match'] else 'The job seniority does not match your experience level.'} "
                                f"Contribution: {score['seniority_weighted']} out of 15 points."
                            )

                            preferences_match = match["preference_match"]

                            preference_reasons = []

                            if preferences_match["location_match"]:
                                preference_reasons.append("Location matches")
                            else:
                                preference_reasons.append("Location does not match")

                            if preferences_match["remote_match"]:
                                preference_reasons.append("Remote preference matches")
                            else:
                                preference_reasons.append("Remote preference does not match")

                            if preferences_match["job_type_match"]:
                                preference_reasons.append("Job type matches")
                            else:
                                preference_reasons.append("Job type does not match")

                            st.write(
                                "**Preferences:** "
                                + "; ".join(preference_reasons)
                            )

                            st.write(
                                f"Preference contribution: "
                                f"{score['preference_weighted']} out of 15 points."
                            )

                            st.info(
                                f"Final calculation: "
                                f"{score['skill_weighted']} + "
                                f"{score['role_weighted']} + "
                                f"{score['seniority_weighted']} + "
                                f"{score['preference_weighted']} "
                                f"= {score['final_score']}%"
                            )

                            st.divider()


                            # ==========================================
                            # PATCH 9: MATCHED SKILLS
                            # ==========================================

                            st.write("**Matched Skills:**")

                            if match["matched_skills"]:

                                st.success(
                                    ", ".join(match["matched_skills"])
                                )

                            else:
                                st.write("No matching skills found.")


                            # ==========================================
                            # PATCH 9: MISSING SKILLS
                            # ==========================================

                            st.write("**Missing Skills:**")

                            if match["missing_skills"]:

                                st.warning(
                                    ", ".join(match["missing_skills"])
                                )

                            else:
                                st.success("No missing skills detected.")


                            # ==========================================
                            # PATCH 11: IMPROVED RELEVANT EVIDENCE
                            # ==========================================

                            st.divider()

                            st.subheader("🔍 Relevant Evidence")

                            evidence = match.get(
                                "relevant_evidence", {}
                            )

                            skill_status = evidence.get(
                                "skill_status",
                                ""
                            )

                            skill_status_reason = evidence.get(
                                "skill_status_reason",
                                ""
                            )


                            # ==========================================
                            # MATCHED SKILL EVIDENCE
                            # ==========================================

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


                            # ==========================================
                            # MISSING SKILL REASONS
                            # ==========================================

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


                            # ==========================================
                            # JOB DESCRIPTION EVIDENCE
                            # ==========================================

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


                            # ==========================================
                            # SKILL ANALYSIS STATUS
                            # ==========================================

                            st.write("**Skill Analysis Status:**")

                            if skill_status == "all_matched":

                                st.success(skill_status_reason)

                            elif skill_status == "missing_skills_found":

                                st.warning(skill_status_reason)

                            else:

                                st.info(skill_status_reason)


                            # ==========================================
                            # PATCH 9: ROLE MATCHING
                            # ==========================================

                            st.write(
                                "**Role Match:**",
                                "Yes" if match["role_match"] else "No"
                            )

                            st.write(
                                "**Seniority Match:**",
                                "Yes" if match["seniority_match"] else "No"
                            )


                            # ==========================================
                            # PATCH 9: PREFERENCE MATCHING
                            # ==========================================

                            st.write("**Preference Matching:**")

                            preferences_match = match["preference_match"]

                            st.write(
                                "Location Match:",
                                "Yes" if preferences_match["location_match"] else "No"
                            )

                            st.write(
                                "Remote Match:",
                                "Yes" if preferences_match["remote_match"] else "No"
                            )

                            st.write(
                                "Job Type Match:",
                                "Yes" if preferences_match["job_type_match"] else "No"
                            )


                            # ==========================================
                            # CLEAN JOB DESCRIPTION
                            # ==========================================

                            clean_description = clean_job_description(
                                job.get("description", "")
                            )

                            st.write("**Job Description:**")

                            if clean_description.startswith(
                                "Job description was not provided"
                            ):

                                st.info(clean_description)

                            elif len(clean_description) > 600:

                                st.markdown(
                                    clean_description[:600] + "..."
                                )

                                with st.expander("Show Full Job Description"):

                                    st.markdown(clean_description)

                            else:

                                st.markdown(clean_description)

                            if job.get("url"):

                                st.markdown(
                                    f"[View Original Job Posting]({job['url']})"
                                )


                else:

                    st.info("No matching jobs found.")

            except Exception as e:

                st.error(
                    f"Job matching failed: {e}"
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

    st.write("Job Title:", job[1])
    st.write("Company:", job[2])
    st.write("Location:", job[3])
    st.write("Job Type:", job[4])
    st.write("---")


# ==========================================
# APPLICATION STATUS
# ==========================================

st.success("SkillForge-X is running successfully!")
