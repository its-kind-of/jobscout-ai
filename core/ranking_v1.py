import re


ALIASES = {
    "retrieval augmented generation": "rag",
    "agentic ai": "ai agents",
    "autonomous agents": "ai agents",
    "multi agent systems": "ai agents",
    "agentic workflows": "ai agents",
    "large language models": "llm",
    "large language model": "llm",
    "llm apis": "llm",
    "llm integration": "llm",
    "generative ai": "genai",
    "llm evals": "llm evaluation",
    "evaluation": "llm evaluation",
    "model evaluation": "llm evaluation",
    "evaluation frameworks": "llm evaluation",
    "automated evals": "llm evaluation",
    "vector similarity search": "vector search",
    "semantic search": "vector search",
    "postgresql with pgvector": "pgvector",
    "postgres": "postgresql",
    "fine tuning models": "fine tuning",
    "model fine tuning": "fine tuning",
    "open source llms": "open weight models",
    "function calling": "tool calling",
    "structured tool calling": "tool calling",
    "backend development": "backend systems",
    "backend engineering": "backend systems",
    "llm observability": "observability",
    "application monitoring": "monitoring",
    "response caching": "caching",
    "cross encoder reranking": "reranking",
    "api integrations": "rest apis",
}


def normalize(skill: str) -> str:

    skill = skill.lower().strip()

    skill = re.sub(r"[-_]", " ", skill)

    skill = re.sub(r"\s+", " ", skill)

    return ALIASES.get(skill, skill)


def calculate_match(job: dict, profile: dict) -> dict:

    candidate_skills = {
        normalize(skill)
        for skill in (profile["primary_skills"] + profile["secondary_skills"])
    }

    required_skills = {normalize(skill) for skill in job["required_skills"]}

    preferred_skills = {normalize(skill) for skill in job["preferred_skills"]}

    matched = required_skills & candidate_skills

    missing = required_skills - candidate_skills

    preferred_matched = preferred_skills & candidate_skills

    required_ratio = len(matched) / len(required_skills) if required_skills else 0.0

    preferred_ratio = (
        len(preferred_matched) / len(preferred_skills)
        if preferred_skills
        else required_ratio
    )

    focus_ratio = (int(job["ai_agents_focus"]) + int(job["rag_focus"])) / 2

    required_points = required_ratio * 70

    preferred_points = preferred_ratio * 10

    focus_points = focus_ratio * 20

    score = round(required_points + preferred_points + focus_points)

    if not 0 <= score <= 100:
        raise ValueError(f"Invalid technical score: {score}")

    return {
        "technical_match": score,
        "matched_skills": sorted(matched),
        "skill_gaps": sorted(missing),
        "score_breakdown": {
            "required_skills": round(required_points, 2),
            "preferred_skills": round(preferred_points, 2),
            "domain_relevance": round(focus_points, 2),
        },
    }


def rank_job(job: dict, profile: dict) -> dict:

    match = calculate_match(job, profile)

    score = match["technical_match"]

    blockers = []

    uncertainties = []

    category = job["category"]

    # -----------------------------------
    # Remote eligibility
    # -----------------------------------

    if category == "remote":
        if job["remote_from_india"] == "no":
            blockers.append("Remote employment excludes India")

        elif job["remote_from_india"] == "unknown":
            uncertainties.append("India remote eligibility unconfirmed")

    # -----------------------------------
    # Germany relocation eligibility
    # -----------------------------------

    if category == "germany":
        if job["visa_support"] == "no":
            blockers.append("Visa support unavailable")

        elif job["visa_support"] == "unknown":
            uncertainties.append("Visa support unconfirmed")

        if job["german_requirement"] in ["A2", "B1", "B2", "C1", "C2", "fluent"]:
            blockers.append("German requirement exceeds current level")

        elif (
            job["german_requirement"] == "unknown"
            and job["english_sufficient"] != "yes"
        ):
            uncertainties.append("Language requirements unconfirmed")

    # -----------------------------------
    # Seniority requirements
    # -----------------------------------

    if job["seniority"] in ["senior", "leadership"]:
        blockers.append("Seniority outside target")

    # -----------------------------------
    # Experience requirements
    # -----------------------------------

    experience = job["minimum_experience_years"]

    if experience is not None and experience > profile["experience_years"]:
        blockers.append(f"Requires {experience} years of experience")

    # -----------------------------------
    # Networking potential
    # -----------------------------------

    networking_potential = job["ai_agents_focus"] or job["rag_focus"]

    # -----------------------------------
    # Configurable scoring thresholds
    # -----------------------------------

    strong_threshold = profile.get("minimum_match_score", 75)

    review_threshold = profile.get("minimum_review_score", 60)

    if not 0 <= review_threshold <= strong_threshold <= 100:
        raise ValueError("Invalid ranking thresholds")

    # -----------------------------------
    # Technical compatibility band
    # -----------------------------------

    if score >= strong_threshold:
        compatibility = "strong"

    elif score >= review_threshold:
        compatibility = "moderate"

    else:
        compatibility = "weak"

    # -----------------------------------
    # Final decision engine
    # -----------------------------------

    if blockers:
        eligibility = "ineligible"

        decision = (
            "NETWORK"
            if networking_potential and score >= review_threshold
            else "REJECT"
        )

    elif uncertainties:
        eligibility = "conditional"

        decision = "INVESTIGATE" if score >= review_threshold else "REJECT"

    else:
        eligibility = "eligible"

        if score >= strong_threshold:
            decision = "APPLY"

        elif score >= review_threshold:
            decision = "INVESTIGATE"

        else:
            decision = "REJECT"

    # -----------------------------------
    # Final structured result
    # -----------------------------------

    return {
        **job,
        **match,
        "compatibility": compatibility,
        "eligibility": eligibility,
        "decision": decision,
        "blockers": blockers,
        "uncertainties": uncertainties,
        "networking_potential": networking_potential,
    }
