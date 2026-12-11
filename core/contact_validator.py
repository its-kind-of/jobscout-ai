import re
from urllib.parse import urlparse


ROLE_PATTERNS = {
    "technical": r"\b(cto|founding engineer|head of engineering|technical director)\b",
    "leadership": r"\b(ceo|founder|co-founder|managing director)\b",
    "recruitment": r"\b(recruiter|recruiting|talent|hr|human resources)\b",
}

ROLE_PRIORITY = {
    "technical": 3,
    "leadership": 2,
    "recruitment": 1,
}


def normalize(text):
    return re.sub(r"[\W_]+", " ", text.casefold()).strip()


def classify_role(title):
    for role, pattern in ROLE_PATTERNS.items():
        if re.search(pattern, title, re.IGNORECASE):
            return role

    return None


def validate_contacts(companies, max_contacts=3):
    results = []

    for company in companies:
        name = company["company"]
        contacts = []
        seen = set()

        for search in company.get("searches", []):
            if search["type"] == "company_identity":
                continue

            for candidate in search.get("candidates", []):
                title = candidate["title"]
                url = candidate["url"]

                parsed = urlparse(url)
                host = parsed.hostname or ""

                # Accept only LinkedIn personal profiles.
                if parsed.scheme != "https":
                    continue

                if not (host == "linkedin.com" or host.endswith(".linkedin.com")):
                    continue

                match = re.match(r"^/in/([^/]+)", parsed.path)

                if not match:
                    continue

                profile_id = match.group(1).casefold()

                # Require explicit company name in title.
                if not re.search(
                    rf"\b{re.escape(normalize(name))}\b",
                    normalize(title),
                ):
                    continue

                role = classify_role(title)

                if role is None:
                    continue

                # Reject known ambiguous company matches.
                if name.casefold() == "phantom":
                    if re.search(
                        r"phantom (space|fog|ai|staffing)",
                        normalize(title),
                    ):
                        continue

                if profile_id in seen:
                    continue

                seen.add(profile_id)

                contacts.append(
                    {
                        "title": title,
                        "role_category": role,
                        "profile_url": (
                            "https://www.linkedin.com/in/" + match.group(1)
                        ),
                        "source_url": url,
                        "verification_status": "unverified",
                    }
                )

        contacts.sort(
            key=lambda contact: ROLE_PRIORITY[contact["role_category"]],
            reverse=True,
        )

        results.append(
            {
                "company": name,
                "job_url": company["job_url"],
                "contacts": contacts[:max_contacts],
            }
        )

    return results
