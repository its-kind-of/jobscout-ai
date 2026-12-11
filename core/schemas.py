from pydantic import BaseModel, Field
from typing import Literal


class JobRequirements(BaseModel):
    company: str
    role: str
    location: str

    seniority: Literal["junior", "mid_level", "senior", "leadership", "unknown"]

    minimum_experience_years: float | None = None

    remote_from_india: Literal["yes", "no", "unknown"]

    visa_support: Literal["yes", "no", "unknown"]

    existing_work_authorization_required: Literal["yes", "no", "unknown"] = "unknown"

    german_requirement: Literal[
        "none", "A1", "A2", "B1", "B2", "C1", "C2", "fluent", "unknown"
    ]

    english_sufficient: Literal["yes", "no", "unknown"]

    salary: str | None = None

    required_skills: list[str]

    preferred_skills: list[str]

    ai_agents_focus: bool

    rag_focus: bool

    evidence: list[str] = Field(max_length=5)
