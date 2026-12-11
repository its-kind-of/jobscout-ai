import re


INVALID_PATTERNS = re.compile(
    r"404 error|"
    r"this URL does not exist|"
    r"job posting you're looking for might have closed|"
    r"job is no longer available|"
    r"position has been filled|"
    r"page not found",
    re.IGNORECASE,
)


def validate_job(job: dict) -> tuple[bool, str]:

    description = job.get("description", "").strip()
    title = job.get("page_title", "")

    if INVALID_PATTERNS.search(title + " " + description):
        return False, "Vacancy unavailable"

    if len(description) < 500:
        return False, "Insufficient description"

    if not job.get("url"):
        return False, "Missing job URL"

    return True, "Valid description"
