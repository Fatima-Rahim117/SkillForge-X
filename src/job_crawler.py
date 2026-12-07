
import feedparser
import logging
import re

from urllib.parse import urlparse
from datetime import datetime, timedelta
from src.database import replace_all_jobs


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

FEED_URL = "https://remotefirstjobs.com/rss/jobs/python.rss"


def extract_company_and_title(title, author=None):

    title = str(title or "No Title").strip()
    author = str(author or "").strip()

    match = re.match(
        r"^(.*?)\s+at\s+(.+)$",
        title,
        flags=re.IGNORECASE
    )

    if match:
        clean_title = match.group(1).strip()
        company = author if author else match.group(2).strip()
        return clean_title, company

    company = author if author else "Unknown"
    return title, company


def fetch_jobs_from_rss(feed_url):

    try:
        feed = feedparser.parse(feed_url)

        if feed.bozo:
            logger.warning(
                "RSS Feed Warning: %s",
                feed.bozo_exception
            )

        if not feed.entries:
            logger.warning(
                "No jobs found in RSS feed: %s",
                feed_url
            )
            return []

    except Exception as error:
        logger.error("RSS Fetch Failed: %s", error)
        return []

    jobs = []

    for entry in feed.entries:

        raw_title = entry.get("title") or "No Title"

        title, company = extract_company_and_title(
            raw_title,
            entry.get("author")
        )

        job = {
            "title": title,
            "company": company,
            "location": (
                entry.get("location")
                or entry.get("job_location")
                or "Remote"
            ),
            "description": str(
                entry.get("summary") or ""
            ).strip(),
            "url": str(
                entry.get("link") or ""
            ).strip(),
            "posted_date": parse_job_date(entry)
        }

        jobs.append(job)

    return jobs


def parse_job_date(entry):

    if entry.get("published_parsed"):
        return datetime(
            *entry.published_parsed[:6]
        ).isoformat()

    return None


def is_job_fresh(posted_date, days=30):

    if not posted_date:
        return False

    try:
        job_date = datetime.fromisoformat(posted_date)
        current_date = datetime.now()

        if job_date > current_date:
            return False

        cutoff_date = current_date - timedelta(days=days)

        return job_date >= cutoff_date

    except (ValueError, TypeError):
        return False


def is_relevant_job(title):

    keywords = [
        "python",
        "software engineer",
        "web developer",
        "data analyst",
        "IT intern",
        "developer",
        "programmer"
    ]

    title = title.lower()

    return any(
        keyword.lower() in title
        for keyword in keywords
    )


def save_jobs_to_database(jobs):

    collected_at = datetime.now().isoformat()

    valid_jobs = []
    seen_urls = set()
    seen_jobs = set()
    duplicate_jobs = 0

    for job in jobs:

        title = str(job.get("title") or "").strip()
        url = str(job.get("url") or "").strip()
        company = str(job.get("company") or "Unknown").strip()

        parsed_url = urlparse(url)

        if not title or title == "No Title":
            continue

        if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
            continue

        # Normalize title and company for duplicate checking
        normalized_title = re.sub(
            r"[^a-z0-9]+",
            " ",
            title.lower()
        ).strip()

        normalized_company = re.sub(
            r"[^a-z0-9]+",
            " ",
            company.lower()
        ).strip()

        job_key = (normalized_title, normalized_company)

        if url in seen_urls or job_key in seen_jobs:
            duplicate_jobs += 1
            continue

        seen_urls.add(url)
        seen_jobs.add(job_key)

        valid_jobs.append({
            "title": title,
            "company": company,
            "location": job.get("location") or "Remote",
            "job_type": "Remote",
            "description": job.get("description", ""),
            "url": url,
            "source": "RemoteFirstJobs RSS",
            "posted_date": job.get("posted_date"),
            "collected_at": collected_at
        })

        if len(valid_jobs) == 10:
            break

    if not valid_jobs:
        logger.warning("No valid jobs found. Existing jobs were kept.")
        return 0

    replace_all_jobs(valid_jobs)

    logger.info("Jobs Saved: %s", len(valid_jobs))
    logger.info("Duplicate Jobs Skipped: %s", duplicate_jobs)

    return len(valid_jobs)

def run_job_crawler():

    jobs = fetch_jobs_from_rss(FEED_URL)

    fresh_jobs = [
        job for job in jobs
        if is_job_fresh(job["posted_date"])
    ]

    relevant_jobs = [
        job for job in fresh_jobs
        if is_relevant_job(job["title"])
    ]

    relevant_jobs.sort(
        key=lambda job: job.get("posted_date") or "",
        reverse=True
    )

    saved_count = save_jobs_to_database(relevant_jobs)

    return {
        "total_jobs": len(jobs),
        "fresh_jobs": len(fresh_jobs),
        "relevant_jobs": len(relevant_jobs),
        "saved_jobs": saved_count
    }


if __name__ == "__main__":

    result = run_job_crawler()

    print("Total Jobs:", result["total_jobs"])
    print("Fresh Jobs:", result["fresh_jobs"])
    print("Relevant IT Jobs:", result["relevant_jobs"])
    print("Jobs Saved:", result["saved_jobs"])
