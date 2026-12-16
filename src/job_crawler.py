
import feedparser
import logging
import re
import html

from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from html.parser import HTMLParser
from datetime import datetime, timedelta

from src.database import replace_all_jobs, insert_job, get_all_jobs


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

FEED_URL = "https://remotefirstjobs.com/rss/jobs/python.rss"

REQUEST_TIMEOUT = 12
MAX_PAGE_SIZE = 2 * 1024 * 1024
MAX_JOBS_TO_SAVE = 10


# ==========================================
# HTML DESCRIPTION EXTRACTOR
# ==========================================

class JobPageParser(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)

        self.article_parts = []
        self.body_parts = []

        self.article_depth = 0
        self.body_depth = 0
        self.skip_depth = 0

        self.skip_tags = {
            "script", "style", "noscript",
            "svg", "nav", "footer", "header",
            "form", "button", "iframe"
        }

        self.article_tags = {"article", "main"}

    def handle_starttag(self, tag, attrs):

        if tag in self.skip_tags:
            self.skip_depth += 1
            return

        if self.skip_depth:
            return

        if tag == "body":
            self.body_depth += 1

        if tag in self.article_tags:
            self.article_depth += 1

        if tag in {"p", "div", "li", "br", "h1", "h2", "h3"}:

            if self.article_depth:
                self.article_parts.append("\n")

            elif self.body_depth:
                self.body_parts.append("\n")

    def handle_endtag(self, tag):

        if tag in self.skip_tags and self.skip_depth:
            self.skip_depth -= 1
            return

        if self.skip_depth:
            return

        if tag == "body" and self.body_depth:
            self.body_depth -= 1

        if tag in self.article_tags and self.article_depth:
            self.article_depth -= 1

    def handle_data(self, data):

        if self.skip_depth:
            return

        text = data.strip()

        if not text:
            return

        if self.article_depth:
            self.article_parts.append(text)

        elif self.body_depth:
            self.body_parts.append(text)

    def get_description(self):

        parts = (
            self.article_parts
            if self.article_parts
            else self.body_parts
        )

        text = " ".join(parts)
        text = re.sub(r"\s+", " ", text)

        return html.unescape(text).strip()


# ==========================================
# CLEAN DESCRIPTION
# ==========================================

def clean_description(description):

    if not isinstance(description, str):
        return ""

    description = html.unescape(description)

    description = re.sub(
        r"<[^>]+>",
        " ",
        description
    )

    description = re.sub(
        r"\s+",
        " ",
        description
    )

    return description.strip()


# ==========================================
# FETCH ORIGINAL JOB DESCRIPTION
# ==========================================

def _fetch_full_job_description_result(url):

    if not url:
        return "", "no_original_url"

    try:

        parsed_url = urlparse(url)

        if (
            parsed_url.scheme not in ("http", "https")
            or not parsed_url.netloc
        ):
            return "", "invalid_original_url"

        request = Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(compatible; SkillForge-X/1.0)"
                ),
                "Accept": "text/html"
            }
        )

        with urlopen(
            request,
            timeout=REQUEST_TIMEOUT
        ) as response:

            content_type = response.headers.get(
                "Content-Type",
                ""
            ).lower()

            if "text/html" not in content_type:

                logger.info(
                    "Original page is not HTML: %s",
                    url
                )

                return "", "original_page_not_html"

            page_data = response.read(
                MAX_PAGE_SIZE + 1
            )

            if len(page_data) > MAX_PAGE_SIZE:

                logger.warning(
                    "Job page exceeded size limit: %s",
                    url
                )

                return "", "original_page_too_large"

            charset = (
                response.headers.get_content_charset()
                or "utf-8"
            )

            page_html = page_data.decode(
                charset,
                errors="replace"
            )

        parser = JobPageParser()
        parser.feed(page_html)

        description = parser.get_description()

        if len(description) < 100:

            logger.info(
                "No substantial description found: %s",
                url
            )

            return "", "original_page_no_description"

        return description, "original_page_fetched"

    except HTTPError as error:

        if error.code == 403:

            logger.warning(
                "Original job page blocked access (403): %s",
                url
            )

            return "", "original_page_blocked_403"

        logger.warning(
            "Original job page HTTP error %s: %s",
            error.code,
            url
        )

        return "", "original_page_http_error"

    except Exception as error:

        logger.warning(
            "Original description unavailable (%s): %s",
            type(error).__name__,
            url
        )

        return "", "original_page_unavailable"


def fetch_full_job_description(url):

    description, status = (
        _fetch_full_job_description_result(url)
    )

    return description


# ==========================================
# GET BEST AVAILABLE DESCRIPTION
# ==========================================

def get_best_job_description(summary, url):

    rss_description = clean_description(summary)

    full_description, fetch_status = (
        _fetch_full_job_description_result(url)
    )

    if (
        full_description
        and len(full_description) > len(rss_description)
    ):

        logger.info(
            "Using expanded description from original page."
        )

        return {
            "description": full_description,
            "description_source": "original_page",
            "description_status": "original_page_fetched"
        }

    logger.info(
        "Using available RSS description."
    )

    if rss_description:

        if fetch_status == "original_page_blocked_403":
            status = "rss_only_blocked_403"

        elif fetch_status == "original_page_http_error":
            status = "rss_only_http_error"

        elif fetch_status == "original_page_unavailable":
            status = "rss_only_unavailable"

        elif fetch_status == "no_original_url":
            status = "rss_only_no_original_url"

        elif fetch_status == "original_page_no_description":
            status = "rss_only_no_page_description"

        elif fetch_status == "original_page_too_large":
            status = "rss_only_page_too_large"

        elif fetch_status == "original_page_not_html":
            status = "rss_only_non_html_page"

        else:
            status = "rss_only"

        return {
            "description": rss_description,
            "description_source": "rss",
            "description_status": status
        }

    return {
        "description": "",
        "description_source": "unknown",
        "description_status": "unavailable"
    }


# ==========================================
# EXTRACT COMPANY AND TITLE
# ==========================================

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

        company = (
            author
            if author
            else match.group(2).strip()
        )

        return clean_title, company

    company = author if author else "Unknown"

    return title, company


# ==========================================
# RSS METADATA HELPERS
# ==========================================

def get_rss_metadata_text(entry):

    values = []

    for key, value in entry.items():

        if key in {
            "summary",
            "description",
            "content",
            "title"
        }:
            continue

        if isinstance(value, str):
            values.append(value)

        elif isinstance(value, list):

            for item in value:

                if isinstance(item, dict):

                    for item_value in item.values():

                        if isinstance(item_value, str):
                            values.append(item_value)

                elif isinstance(item, str):
                    values.append(item)

        elif isinstance(value, dict):

            for item_value in value.values():

                if isinstance(item_value, str):
                    values.append(item_value)

    return clean_description(" ".join(values))


def get_labeled_value(text, labels):

    if not text:
        return None

    label_pattern = "|".join(
        re.escape(label)
        for label in labels
    )

    pattern = (
        r"(?:^|[\s|;,])(?:"
        + label_pattern
        + r")\s*:\s*"
        r"([^|;\n]+)"
    )

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE
    )

    if match:
        value = match.group(1).strip()

        if value:
            return value

    return None


# ==========================================
# EXTRACT LOCATION
# ==========================================

def extract_job_location(entry, metadata_text):

    location = (
        entry.get("location")
        or entry.get("job_location")
        or entry.get("jobLocation")
    )

    if isinstance(location, dict):
        location = location.get("value") or location.get("name")

    if location and str(location).strip():
        return str(location).strip()

    labeled_location = get_labeled_value(
        metadata_text,
        ["Location", "Job Location", "Based In"]
    )

    if labeled_location:
        return labeled_location

    return "Unknown"


# ==========================================
# EXTRACT EMPLOYMENT TYPE
# ==========================================

def normalize_employment_type(value):

    if not value:
        return "Unknown"

    value = str(value).strip().lower()

    if "intern" in value:
        return "Internship"

    if re.search(r"\bfull[- ]?time\b", value):
        return "Full-time"

    if re.search(r"\bpart[- ]?time\b", value):
        return "Part-time"

    if "contract" in value:
        return "Contract"

    if "freelance" in value:
        return "Freelance"

    if "temporary" in value:
        return "Temporary"

    if "trainee" in value:
        return "Trainee"

    return "Unknown"


def extract_employment_type(entry, metadata_text, description=""):

    value = (
        entry.get("job_type")
        or entry.get("employment_type")
        or entry.get("employmentType")
    )

    if not value:

        value = get_labeled_value(
            metadata_text,
            [
                "Job Type",
                "Employment Type",
                "Job Schedule",
                "Type of Employment",
                "Position Type"
            ]
        )

    if not value:

        value = get_labeled_value(
            description,
            [
                "Job Type",
                "Employment Type",
                "Job Schedule",
                "Type of Employment",
                "Position Type"
            ]
        )

    return normalize_employment_type(value)


# ==========================================
# EXTRACT WORK MODEL
# ==========================================

def normalize_work_model(value):

    if not value:
        return "Unknown"

    value = str(value).strip().lower()

    if re.search(r"\bhybrid\b", value):
        return "Hybrid"

    if re.search(
        r"\b(on[- ]?site|onsite|in[- ]office)\b",
        value
    ):
        return "On-site"

    if re.search(
        r"\b(remote|work from home|fully distributed)\b",
        value
    ):
        return "Remote"

    return "Unknown"


def extract_work_model(metadata_text, description):

    combined_text = (
        metadata_text + " " + description
    )

    # First check clearly labeled work model fields.

    labeled_value = get_labeled_value(
        combined_text,
        [
            "Work Model",
            "Work Arrangement",
            "Workplace Type",
            "Work Location Type"
        ]
    )

    if labeled_value:

        result = normalize_work_model(labeled_value)

        if result != "Unknown":
            return result

    # Position Type may contain both employment type
    # and work model, for example:
    # Position Type: Full-Time, Remote

    position_type = get_labeled_value(
        combined_text,
        ["Position Type"]
    )

    if position_type:

        result = normalize_work_model(position_type)

        if result != "Unknown":
            return result

    # Check explicit work-arrangement phrases.

    lower_text = combined_text.lower()

    if re.search(
        r"\b(hybrid work|hybrid working|hybrid role)\b",
        lower_text
    ):
        return "Hybrid"

    if re.search(
        r"\b(on[- ]?site role|on[- ]?site work|"
        r"work from office|office based)\b",
        lower_text
    ):
        return "On-site"

    if re.search(
        r"\b(fully remote|100% remote|"
        r"remote role|remote position|"
        r"remote working|work from home|"
        r"work remotely)\b",
        lower_text
    ):
        return "Remote"

    return "Unknown"


# ==========================================
# EXTRACT SENIORITY
# ==========================================

def normalize_seniority(value):

    if not value:
        return "Unknown"

    value = str(value).strip().lower()

    if re.search(
        r"\b(entry[- ]level|junior|intern|internship|"
        r"graduate|trainee|fresher)\b",
        value
    ):
        return "Entry-level"

    if re.search(
        r"\b(senior|sr\.?|lead|principal|director|"
        r"head of)\b",
        value
    ):
        return "Senior-level"

    if re.search(
        r"\b(mid[- ]level|midlevel|intermediate)\b",
        value
    ):
        return "Mid-level"

    return "Unknown"


def extract_seniority(title, metadata_text):

    labeled_value = get_labeled_value(
        metadata_text,
        [
            "Seniority",
            "Seniority Level",
            "Experience Level",
            "Career Level"
        ]
    )

    if labeled_value:

        result = normalize_seniority(labeled_value)

        if result != "Unknown":
            return result

    result = normalize_seniority(title)

    if result != "Unknown":
        return result

    return "Unknown"


# ==========================================
# EXTRACT REQUIRED EXPERIENCE
# ==========================================

def extract_required_experience(metadata_text, description):

    combined_text = (
        metadata_text + " " + description
    )

    labeled_value = get_labeled_value(
        combined_text,
        [
            "Experience",
            "Required Experience",
            "Work Experience",
            "Experience Required"
        ]
    )

    if labeled_value:

        experience_match = re.search(
            r"\d+\s*(?:-|–|to)\s*\d+\s*(?:years?|yrs?)"
            r"|\d+\+?\s*(?:years?|yrs?)",
            labeled_value,
            flags=re.IGNORECASE
        )

        if experience_match:
            return experience_match.group(0).strip()

    patterns = [
        r"\b\d+\s*(?:-|–|to)\s*\d+\s*(?:years?|yrs?)"
        r"(?:\s+of\s+experience)?",

        r"\b\d+\+?\s*(?:years?|yrs?)"
        r"(?:\s+of\s+experience)?",

        r"\b(?:minimum|min\.?)\s+\d+\s*(?:years?|yrs?)"
        r"(?:\s+of\s+experience)?"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            combined_text,
            flags=re.IGNORECASE
        )

        if match:
            return match.group(0).strip()

    return "Unknown"


# ==========================================
# EXTRACT ALL JOB METADATA
# ==========================================

def extract_job_metadata(job):

    title = job.get("title", "")

    description = clean_description(
        job.get("description", "")
    )

    metadata_text = clean_description(
        job.get("_rss_metadata_text", "")
    )

    entry = job.get("_rss_entry", {})

    location = extract_job_location(
        entry,
        metadata_text
    )

    job_type = extract_employment_type(
        entry,
        metadata_text,
        description
    )

    work_model = extract_work_model(
        metadata_text,
        description
    )

    seniority_level = extract_seniority(
        title,
        metadata_text
    )

    experience_required = extract_required_experience(
        metadata_text,
        description
    )

    return {
        "location": location,
        "job_type": job_type,
        "work_model": work_model,
        "seniority_level": seniority_level,
        "experience_required": experience_required
    }


# ==========================================
# FETCH JOBS FROM RSS
# ==========================================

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

        logger.error(
            "RSS Fetch Failed: %s",
            error
        )

        return []

    jobs = []

    for entry in feed.entries:

        raw_title = entry.get("title") or "No Title"

        title, company = extract_company_and_title(
            raw_title,
            entry.get("author")
        )

        raw_summary = str(
            entry.get("summary") or ""
        ).strip()

        metadata_text = get_rss_metadata_text(entry)

        job = {
            "title": title,
            "company": company,
            "location": extract_job_location(
                entry,
                metadata_text
            ),
            "job_type": extract_employment_type(
                entry,
                metadata_text,
                clean_description(raw_summary)
            ),
            "description": raw_summary,
            "description_source": "rss",
            "description_status": (
                "rss_only"
                if clean_description(raw_summary)
                else "unavailable"
            ),
            "url": str(
                entry.get("link") or ""
            ).strip(),
            "posted_date": parse_job_date(entry),
            "_rss_metadata_text": metadata_text,
            "_rss_entry": dict(entry)
        }

        jobs.append(job)

    return jobs


# ==========================================
# PARSE JOB DATE
# ==========================================

def parse_job_date(entry):

    if entry.get("published_parsed"):

        return datetime(
            *entry.published_parsed[:6]
        ).isoformat()

    return None


# ==========================================
# CHECK JOB FRESHNESS
# ==========================================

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


# ==========================================
# CHECK JOB RELEVANCE
# ==========================================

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

# ==========================================
# SAVE JOBS TO DATABASE
# ==========================================

LAST_SAVE_STATS = {
    "saved_jobs": 0,
    "duplicate_jobs_skipped": 0,
    "database_total_jobs": 0
}


def save_jobs_to_database(jobs):

    global LAST_SAVE_STATS

    collected_at = datetime.now().isoformat()

    valid_jobs = []
    seen_urls = set()
    seen_jobs = set()

    duplicate_jobs = 0

    for job in jobs:

        title = str(
            job.get("title") or ""
        ).strip()

        url = str(
            job.get("url") or ""
        ).strip()

        company = str(
            job.get("company") or "Unknown"
        ).strip()

        parsed_url = urlparse(url)

        if not title or title == "No Title":
            continue

        if (
            parsed_url.scheme not in ("http", "https")
            or not parsed_url.netloc
        ):
            continue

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

        job_key = (
            normalized_title,
            normalized_company
        )

        if url in seen_urls or job_key in seen_jobs:
            duplicate_jobs += 1
            continue

        seen_urls.add(url)
        seen_jobs.add(job_key)

        description_result = extract_job_metadata(job)

        valid_jobs.append({
            "title": title,
            "company": company,
            "location": description_result["location"],
            "job_type": description_result["job_type"],
            "work_model": description_result["work_model"],
            "seniority_level": description_result["seniority_level"],
            "experience_required": description_result["experience_required"],
            "description": job.get("description", ""),
            "description_source": job.get(
                "description_source", "rss"
            ),
            "description_status": job.get(
                "description_status", "rss_only"
            ),
            "url": url,
            "source": "RemoteFirstJobs RSS",
            "posted_date": job.get("posted_date"),
            "collected_at": collected_at
        })

        if len(valid_jobs) == MAX_JOBS_TO_SAVE:
            break

    saved_count = 0

    for job in valid_jobs:
        inserted = insert_job(**job)
        saved_count += inserted

    total_duplicates = (
        duplicate_jobs
        + (len(valid_jobs) - saved_count)
    )

    database_total = len(get_all_jobs())

    LAST_SAVE_STATS = {
        "saved_jobs": saved_count,
        "duplicate_jobs_skipped": total_duplicates,
        "database_total_jobs": database_total
    }

    logger.info("New Jobs Saved: %s", saved_count)

    logger.info(
        "Duplicate Jobs Skipped: %s",
        total_duplicates
    )

    logger.info(
        "Total Jobs in Database: %s",
        database_total
    )

    if not valid_jobs:
        logger.warning(
            "No valid new jobs found. Existing jobs were kept."
        )

    return saved_count


# ==========================================
# RUN JOB CRAWLER
# ==========================================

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

    selected_jobs = relevant_jobs[:MAX_JOBS_TO_SAVE]

    for job in selected_jobs:

        description_result = get_best_job_description(
            job.get("description", ""),
            job.get("url", "")
        )

        job.update(description_result)

    saved_count = save_jobs_to_database(
        selected_jobs
    )

    return {
        "total_jobs": len(jobs),
        "fresh_jobs": len(fresh_jobs),
        "relevant_jobs": len(relevant_jobs),
        "saved_jobs": saved_count,
        "duplicate_jobs_skipped": LAST_SAVE_STATS[
            "duplicate_jobs_skipped"
        ],
        "database_total_jobs": LAST_SAVE_STATS[
            "database_total_jobs"
        ]
    }

if __name__ == "__main__":

    result = run_job_crawler()

    print("\n========== CRAWLER REPORT ==========")

    print("RSS Jobs Fetched:", result["total_jobs"])
    print("Fresh Jobs:", result["fresh_jobs"])
    print("Relevant IT Jobs:", result["relevant_jobs"])

    print("New Jobs Saved:", result["saved_jobs"])

    print(
        "Duplicate Jobs Skipped:",
        result["duplicate_jobs_skipped"]
    )

    print(
        "Total Jobs in Database:",
        result["database_total_jobs"]
    )

    print("====================================")
