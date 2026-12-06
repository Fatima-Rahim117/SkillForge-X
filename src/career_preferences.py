def get_career_preferences():

    print("\n--- Career Preferences ---")

    target_role = input(
        "What job role are you looking for? "
    ).strip()

    preferred_location = input(
        "Preferred city (e.g. Rawalpindi, Lahore, Karachi): "
    ).strip()

    remote_preference = input(
        "Are you also interested in Remote jobs? (yes/no): "
    ).strip().lower()

    job_type = input(
        "Preferred job type (Internship, Full-time, Part-time, Trainee): "
    ).strip()

    experience_level = input(
        "Experience level (Entry-level, Beginner, Experienced): "
    ).strip()

    preferences = {
        "target_role": target_role or "Not specified",
        "preferred_location": preferred_location or "Not specified",
        "remote_preference": remote_preference in ["yes", "y"],
        "job_type": job_type or "Not specified",
        "experience_level": experience_level or "Not specified"
    }

    return preferences