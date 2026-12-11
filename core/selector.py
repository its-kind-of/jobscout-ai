def select_opportunities(jobs: list[dict], profile: dict) -> dict:
    limits = profile.get("daily_limits", {})

    remote_limit = limits.get("remote_jobs", 3)
    germany_limit = limits.get("relocation_jobs", 3)
    networking_limit = limits.get("networking_companies", 3)

    minimum_score = profile.get("minimum_review_score", 60)

    remote_jobs = []
    germany_jobs = []
    networking_jobs = []

    for job in jobs:
        score = job.get("technical_match", 0)
        eligibility = job.get("eligibility")
        category = job.get("category")
        decision = job.get("decision")

        # Remote opportunities
        if (
            category == "remote"
            and job.get("remote_from_india") == "yes"
            and eligibility == "eligible"
            and score >= minimum_score
        ):
            remote_jobs.append(job)

        # Germany relocation opportunities
        elif (
            category == "germany"
            and eligibility in ["eligible", "conditional"]
            and score >= minimum_score
        ):
            germany_jobs.append(job)

        # Networking opportunities
        if (
            decision in ["NETWORK", "REJECT"]
            and job.get("networking_potential", False)
            and score >= 50
        ):
            networking_jobs.append(job)

    remote_jobs.sort(
        key=lambda job: job["technical_match"],
        reverse=True,
    )

    germany_jobs.sort(
        key=lambda job: (
            job["eligibility"] == "eligible",
            job["technical_match"],
        ),
        reverse=True,
    )

    networking_jobs.sort(
        key=lambda job: (
            int(job.get("ai_agents_focus", False)) + int(job.get("rag_focus", False)),
            job["technical_match"],
        ),
        reverse=True,
    )

    unique_networking = []
    seen_companies = set()

    for job in networking_jobs:
        company = job["company"].strip().casefold()

        if company in seen_companies:
            continue

        seen_companies.add(company)
        unique_networking.append(job)

    return {
        "remote_jobs": remote_jobs[:remote_limit],
        "germany_jobs": germany_jobs[:germany_limit],
        "networking_companies": unique_networking[:networking_limit],
    }
