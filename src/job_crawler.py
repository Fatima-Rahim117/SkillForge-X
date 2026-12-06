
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
    duplicate_jobs = 0

    for job in jobs:

        title = job.get("title", "").strip()
        url = job.get("url", "").strip()

        parsed_url = urlparse(url)

        if not title or title == "No Title":
            continue

        if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
            continue

        if url in seen_urls:
            duplicate_jobs += 1
            continue

        seen_urls.add(url)

        company = job.get("company") or "Unknown"
        location = job.get("location") or "Remote"

        valid_jobs.append({
            "title": title,
            "company": company,
            "location": location,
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
        print("No valid jobs found. Old jobs are محفوظ.")
        return

    replace_all_jobs(valid_jobs)

    print("Jobs Saved:", len(valid_jobs))
    print("Duplicate Jobs Skipped:", duplicate_jobs)


if __name__ == "__main__":

    feed_url = "https://remotefirstjobs.com/rss/jobs/python.rss"

    jobs = fetch_jobs_from_rss(feed_url)

    fresh_jobs = [
        job for job in jobs
        if is_job_fresh(job["posted_date"])
    ]

    relevant_jobs = [
        job for job in fresh_jobs
        if is_relevant_job(job["title"])
    ]

    print("Total Jobs:", len(jobs))
    print("Fresh Jobs (Last 30 Days):", len(fresh_jobs))
    print("Relevant IT Jobs:", len(relevant_jobs))

    relevant_jobs.sort(
        key=lambda job: job.get("posted_date") or "",
        reverse=True
    )

    save_jobs_to_database(relevant_jobs)
