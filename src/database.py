
import sqlite3
from pathlib import Path

from src.config import DB_PATH


def get_connection():
    """Create database folder if it does not exist, then connect."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DB_PATH))
    return connection


def create_jobs_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT,
            location TEXT,
            job_type TEXT,
            description TEXT,
            url TEXT UNIQUE,
            source TEXT,
            posted_date TEXT,
            collected_at TEXT
        )
    """)

    connection.commit()
    connection.close()


def create_career_preferences_table():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS career_preferences (
            id INTEGER PRIMARY KEY,
            target_role TEXT,
            preferred_location TEXT,
            remote_preference INTEGER,
            job_type TEXT,
            experience_level TEXT
        )
    """)

    connection.commit()
    connection.close()


def initialize_database():
    """Initialize all database tables."""
    create_jobs_table()
    create_career_preferences_table()


def insert_job(
    title,
    company=None,
    location=None,
    job_type=None,
    description=None,
    url=None,
    source=None,
    posted_date=None,
    collected_at=None
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO jobs (
            title, company, location, job_type,
            description, url, source, posted_date, collected_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title, company, location, job_type,
        description, url, source, posted_date, collected_at
    ))

    connection.commit()
    connection.close()


def get_all_jobs():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM jobs")
    jobs = cursor.fetchall()

    connection.close()
    return jobs


def replace_all_jobs(jobs):
    """Replace existing jobs with the supplied job records."""
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM jobs")

    for job in jobs:
        if isinstance(job, dict):
            values = (
                job.get("title"),
                job.get("company"),
                job.get("location"),
                job.get("job_type"),
                job.get("description"),
                job.get("url"),
                job.get("source"),
                job.get("posted_date"),
                job.get("collected_at")
            )
        else:
            values = tuple(job)

        cursor.execute("""
            INSERT OR IGNORE INTO jobs (
                title, company, location, job_type,
                description, url, source, posted_date, collected_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, values)

    connection.commit()
    connection.close()


def search_jobs(search_term):
    connection = get_connection()
    cursor = connection.cursor()

    search_value = f"%{search_term}%"

    cursor.execute("""
        SELECT * FROM jobs
        WHERE title LIKE ?
        OR company LIKE ?
        OR location LIKE ?
        OR description LIKE ?
    """, (
        search_value,
        search_value,
        search_value,
        search_value
    ))

    jobs = cursor.fetchall()
    connection.close()

    return jobs


def filter_jobs_by_type(job_type):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM jobs
        WHERE job_type LIKE ?
    """, (f"%{job_type}%",))

    jobs = cursor.fetchall()
    connection.close()

    return jobs


def save_career_preferences(preferences):
    connection = get_connection()
    cursor = connection.cursor()

    remote_preference = int(
        bool(preferences.get("remote_preference", False))
    )

    cursor.execute("""
        INSERT OR REPLACE INTO career_preferences (
            id,
            target_role,
            preferred_location,
            remote_preference,
            job_type,
            experience_level
        )
        VALUES (1, ?, ?, ?, ?, ?)
    """, (
        preferences.get("target_role"),
        preferences.get("preferred_location"),
        remote_preference,
        preferences.get("job_type"),
        preferences.get("experience_level")
    ))

    connection.commit()
    connection.close()


def get_saved_career_preferences():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT target_role,
               preferred_location,
               remote_preference,
               job_type,
               experience_level
        FROM career_preferences
        WHERE id = 1
    """)

    result = cursor.fetchone()
    connection.close()

    if result is None:
        return None

    return {
        "target_role": result[0],
        "preferred_location": result[1],
        "remote_preference": bool(result[2]),
        "job_type": result[3],
        "experience_level": result[4]
    }
