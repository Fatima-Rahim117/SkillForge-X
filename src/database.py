
import sqlite3
from src.config import DB_PATH


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    return connection



def filter_jobs_by_type(job_type):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM jobs
        WHERE job_type LIKE ?
        ORDER BY posted_date DESC
    """, (f"%{job_type}%",))

    jobs = cursor.fetchall()
    connection.close()

    return jobs


def save_career_preferences(preferences):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO career_preferences
        (id, target_role, preferred_location, remote_preference,
         job_type, experience_level)
        VALUES (1, ?, ?, ?, ?, ?)
    """, (
        preferences.get("target_role"),
        preferences.get("preferred_location"),
        int(preferences.get("remote_preference", False)),
        preferences.get("job_type"),
        preferences.get("experience_level")
    ))

    connection.commit()
    connection.close()


def get_saved_career_preferences():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT target_role, preferred_location, remote_preference,
               job_type, experience_level
        FROM career_preferences
        WHERE id = 1
    """)

    preferences = cursor.fetchone()
    connection.close()

    if preferences is None:
        return None

    return {
        "target_role": preferences[0],
        "preferred_location": preferences[1],
        "remote_preference": bool(preferences[2]),
        "job_type": preferences[3],
        "experience_level": preferences[4]
    }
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
    create_jobs_table()
    create_career_preferences_table()
    print("Database initialized successfully!")


def insert_job(title, company, location, job_type, description, url, source, posted_date, collected_at):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO jobs
        (title, company, location, job_type, description, url, source, posted_date, collected_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (title, company, location, job_type, description, url, source, posted_date, collected_at))

    connection.commit()
    inserted = cursor.rowcount
    connection.close()

    return inserted


def get_all_jobs():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM jobs ORDER BY posted_date DESC")
    jobs = cursor.fetchall()

    connection.close()
    return jobs


def replace_all_jobs(jobs):
    if not jobs:
        raise ValueError("New jobs list is empty. Old jobs were not deleted.")

    for job in jobs:
        if not job.get("title") or not job.get("url"):
            raise ValueError("Invalid job data. Old jobs were not deleted.")

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM jobs")

        for job in jobs:
            cursor.execute("""
                INSERT OR IGNORE INTO jobs
                (title, company, location, job_type, description,
                 url, source, posted_date, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.get("title"),
                job.get("company"),
                job.get("location"),
                job.get("job_type"),
                job.get("description"),
                job.get("url"),
                job.get("source"),
                job.get("posted_date"),
                job.get("collected_at")
            ))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def search_jobs(keyword):
    connection = get_connection()
    cursor = connection.cursor()

    search_term = f"%{keyword}%"

    cursor.execute("""
        SELECT * FROM jobs
        WHERE title LIKE ?
        OR company LIKE ?
        OR location LIKE ?
        OR description LIKE ?
        ORDER BY posted_date DESC
    """, (search_term, search_term, search_term, search_term))

    jobs = cursor.fetchall()
    connection.close()

    return jobs

