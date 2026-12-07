
import streamlit as st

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


# Initialize Database
initialize_database()
# Run Job Crawler Once Per Session
if "jobs_crawled" not in st.session_state:

    with st.spinner("Fetching latest jobs..."):

        crawler_result = run_job_crawler()

        st.session_state["jobs_crawled"] = True

    st.success(
        f"Job Crawler Completed! "
        f"{crawler_result['saved_jobs']} jobs saved."
    )

# Demo Job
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


# Career Preferences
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


# Resume Upload
st.header("📄 Resume Upload")

uploaded_resume = upload_resume()


# AI Resume Analysis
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
                st.error(f"Resume processing failed: {e}")

    result = st.session_state.get("resume_result")

    if result:

        if result["status"] == "success":

            st.success("Resume AI Analysis Completed!")

            # Always read the latest saved profile
            profile = st.session_state["resume_result"]["profile"]

            # Review and Edit Resume Profile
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

                # Save updated profile in session state
                st.session_state["resume_result"]["profile"] = updated_profile

                # Read saved profile again
                profile = st.session_state["resume_result"]["profile"]

                st.success("Resume Profile Updated Successfully!")

            # Always refresh profile from session state
            profile = st.session_state["resume_result"]["profile"]

            # Display Resume Profile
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


            # Job Matching Dashboard
            st.header("🎯 Recommended Job Matches")

            try:

                # Get the latest profile directly from session state
                latest_profile = st.session_state["resume_result"]["profile"]

                # Show skills being used for matching
                st.caption(
                    "Skills used for matching: "
                    + ", ".join(latest_profile.get("skills", []))
                )

                matching_results = match_all_database_jobs(
                    latest_profile,
                    saved_preferences
                )

                if matching_results:

                    st.write(
                        f"Total jobs analyzed: {len(matching_results)}"
                    )

                    for item in matching_results:

                        job = item["job"]
                        match = item["matching_result"]

                        with st.expander(
                            f"{job['title']} — {job['company']} "
                            f"({match['skill_match_percentage']}% Skill Match)"
                        ):

                            st.write("**Company:**", job["company"])
                            st.write("**Location:**", job["location"])
                            st.write("**Job Type:**", job["job_type"])

                            st.metric(
                                "Skill Match Percentage",
                                f"{match['skill_match_percentage']}%"
                            )

                            st.write("**Matched Skills:**")

                            if match["matched_skills"]:
                                st.success(
                                    ", ".join(match["matched_skills"])
                                )
                            else:
                                st.write("No matching skills found.")

                            st.write("**Missing Skills:**")

                            if match["missing_skills"]:
                                st.warning(
                                    ", ".join(match["missing_skills"])
                                )
                            else:
                                st.success("No missing skills detected.")

                            st.write(
                                "**Role Match:**",
                                "Yes" if match["role_match"] else "No"
                            )

                            st.write(
                                "**Seniority Match:**",
                                "Yes" if match["seniority_match"] else "No"
                            )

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

                else:
                    st.info("No jobs are currently available for matching.")

            except Exception as e:
                st.error(f"Job matching failed: {e}")

        else:
            st.error(result["error"])


# Available Jobs
st.header("💼 Available Jobs")

jobs = get_all_jobs()

for job in jobs:

    st.write("Job Title:", job[1])
    st.write("Company:", job[2])
    st.write("Location:", job[3])
    st.write("Job Type:", job[4])
    st.write("---")


st.success("SkillForge-X is running successfully!")
