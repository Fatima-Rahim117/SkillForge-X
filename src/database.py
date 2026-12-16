import re
import sqlite3
from pathlib import Path

from src.config import DB_PATH


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    """Create database folder if it does not exist."""

    Path(DB_PATH).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    return sqlite3.connect(str(DB_PATH))


# ==========================================
# JOBS TABLE
# ==========================================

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
            collected_at TEXT,
            description_source TEXT DEFAULT 'unknown',
            description_status TEXT DEFAULT 'unknown',
            work_model TEXT DEFAULT 'Unknown',
            seniority_level TEXT DEFAULT 'Unknown',
            experience_required TEXT DEFAULT 'Unknown'
        )
    """)

    # SAFE DATABASE MIGRATION

    cursor.execute("PRAGMA table_info(jobs)")

    existing_columns = [
        column[1]
        for column in cursor.fetchall()
    ]

    migrations = {
        "description_source": "TEXT DEFAULT 'unknown'",
        "description_status": "TEXT DEFAULT 'unknown'",
        "work_model": "TEXT DEFAULT 'Unknown'",
        "seniority_level": "TEXT DEFAULT 'Unknown'",
        "experience_required": "TEXT DEFAULT 'Unknown'"
    }

    for column_name, column_type in migrations.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"""
                ALTER TABLE jobs
                ADD COLUMN {column_name} {column_type}
                """
            )

    # UPDATE OLD DESCRIPTION METADATA

    cursor.execute("""
        UPDATE jobs
        SET description_source = CASE
            WHEN source = 'Demo' THEN 'demo'
            WHEN source LIKE '%RSS%' THEN 'rss'
            ELSE 'unknown'
        END
        WHERE description_source IS NULL
           OR description_source = 'unknown'
    """)

    cursor.execute("""
        UPDATE jobs
        SET description_status = CASE
            WHEN description IS NULL
              OR TRIM(description) = ''
            THEN 'unavailable'
            ELSE 'available'
        END
        WHERE description_status IS NULL
           OR description_status = 'unknown'
    """)

    connection.commit()
    connection.close()


# ==========================================
# CAREER PREFERENCES TABLE
# ==========================================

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


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def initialize_database():

    create_jobs_table()
    create_career_preferences_table()


# ==========================================
# DESCRIPTION METADATA HELPERS
# ==========================================

def get_description_metadata(
    description,
    source,
    description_source=None,
    description_status=None
):

    if description_source is None:

        if source == "Demo":
            description_source = "demo"

        elif source and "RSS" in str(source).upper():
            description_source = "rss"

        else:
            description_source = "unknown"

    if description_status is None:

        if description and str(description).strip():
            description_status = "available"

        else:
            description_status = "unavailable"

    return description_source, description_status


# ==========================================
# JOB METADATA HELPER
# ==========================================

def get_job_metadata(value):

    if value is None:
        return "Unknown"

    value = str(value).strip()

    if not value:
        return "Unknown"

    return value


# ==========================================
# JOB VALUE NORMALIZATION
# ==========================================

def _normalize_job_value(value):
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(value or "").lower()
    ).strip()


# ==========================================
# INSERT JOB - DUPLICATE PREVENTION
# ==========================================

def insert_job(
    title,
    company=None,
    location=None,
    job_type=None,
    description=None,
    url=None,
    source=None,
    posted_date=None,
    collected_at=None,
    description_source=None,
    description_status=None,
    work_model=None,
    seniority_level=None,
    experience_required=None
):

    (
        description_source,
        description_status
    ) = get_description_metadata(
        description,
        source,
        description_source,
        description_status
    )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        normalized_title = _normalize_job_value(title)
        normalized_company = _normalize_job_value(company)

        if not normalized_title:
            return 0

        # Lock database while checking duplicates
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT title, company, url
            FROM jobs
        """)

        existing_jobs = cursor.fetchall()

        for existing_title, existing_company, existing_url in existing_jobs:

            # Check exact URL
            if (
                url
                and existing_url
                and str(url).strip() == str(existing_url).strip()
            ):
                connection.rollback()
                return 0

            # Check normalized title + company
            existing_normalized_title = _normalize_job_value(
                existing_title
            )

            existing_normalized_company = _normalize_job_value(
                existing_company
            )

            if (
                normalized_company
                and normalized_company != "unknown"
                and normalized_title == existing_normalized_title
                and normalized_company == existing_normalized_company
            ):
                connection.rollback()
                return 0

        cursor.execute("""
            INSERT OR IGNORE INTO jobs (
                title,
                company,
                location,
                job_type,
                description,
                url,
                source,
                posted_date,
                collected_at,
                description_source,
                description_status,
                work_model,
                seniority_level,
                experience_required
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title,
            company,
            location,
            job_type,
            description,
            url,
            source,
            posted_date,
            collected_at,
            description_source,
            description_status,
            get_job_metadata(work_model),
            get_job_metadata(seniority_level),
            get_job_metadata(experience_required)
        ))

        inserted = cursor.rowcount

        connection.commit()

        return inserted

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# GET ALL JOBS
# ==========================================

def get_all_jobs():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM jobs")

    jobs = cursor.fetchall()

    connection.close()

    return jobs


# ==========================================
# REPLACE ALL JOBS
# ==========================================

def replace_all_jobs(jobs):

    """
    Replace crawler job records.

    Supports old 9, 10 and 11-column tuples,
    as well as new 14-column records.
    """

    connection = get_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("DELETE FROM jobs")

        for job in jobs:

            if isinstance(job, dict):

                description = job.get("description")
                source = job.get("source")

                (
                    description_source,
                    description_status
                ) = get_description_metadata(
                    description,
                    source,
                    job.get("description_source"),
                    job.get("description_status")
                )

                values = (
                    job.get("title"),
                    job.get("company"),
                    job.get("location"),
                    job.get("job_type"),
                    description,
                    job.get("url"),
                    source,
                    job.get("posted_date"),
                    job.get("collected_at"),
                    description_source,
                    description_status,
                    get_job_metadata(job.get("work_model")),
                    get_job_metadata(job.get("seniority_level")),
                    get_job_metadata(job.get("experience_required"))
                )

            else:

                values = list(job)

                if len(values) < 10:
                    values.extend([None] * (10 - len(values)))

                if len(values) == 10:
                    values.append("unknown")

                if len(values) < 14:
                    values.extend(
                        ["Unknown"] * (14 - len(values))
                    )

                if len(values) > 14:
                    values = values[:14]

                values[11] = get_job_metadata(values[11])
                values[12] = get_job_metadata(values[12])
                values[13] = get_job_metadata(values[13])

            cursor.execute("""
                INSERT OR IGNORE INTO jobs (
                    title,
                    company,
                    location,
                    job_type,
                    description,
                    url,
                    source,
                    posted_date,
                    collected_at,
                    description_source,
                    description_status,
                    work_model,
                    seniority_level,
                    experience_required
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(values))

        connection.commit()

    finally:
        connection.close()


# ==========================================
# SEARCH JOBS
# ==========================================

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


# ==========================================
# FILTER JOBS BY TYPE
# ==========================================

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


# ==========================================
# SAVE CAREER PREFERENCES
# ==========================================

def save_career_preferences(preferences):

    connection = get_connection()
    cursor = connection.cursor()

    remote_preference = int(
        bool(
            preferences.get(
                "remote_preference",
                False
            )
        )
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


# ==========================================
# GET SAVED CAREER PREFERENCES
# ==========================================

def get_saved_career_preferences():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            target_role,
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
