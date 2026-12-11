from pydantic import BaseModel, Field
from typing import Literal


class SkillRequirement(BaseModel):
    name: str

    importance: Literal["required", "preferred"]

    match_type: Literal["single", "any_of", "all_of"]

    skills: list[str] = Field(min_length=1)

    evidence: str


class SalaryRequirement(BaseModel):
    minimum: float | None = None
    maximum: float | None = None
    currency: str | None = None

    period: Literal["annual", "monthly", "hourly", "unknown"] = "unknown"

    evidence: str | None = None


class JobRequirementsV2(BaseModel):
    # Basic information
    company: str
    role: str
    location: str

    employment_type: Literal[
        "full_time", "part_time", "contract", "freelance", "unknown"
    ] = "unknown"

    work_mode: Literal["remote", "hybrid", "onsite", "unknown"] = "unknown"

    # Experience and seniority
    seniority: Literal["junior", "mid_level", "senior", "leadership", "unknown"] = (
        "unknown"
    )

    seniority_evidence: str | None = None

    minimum_experience_years: float | None = None
    experience_evidence: str | None = None

    # Geographic eligibility
    remote_from_india: Literal["yes", "no", "unknown"] = "unknown"

    remote_eligible_countries: list[str] = Field(default_factory=list)

    remote_eligibility_evidence: str | None = None

    # Relocation
    visa_support: Literal["yes", "no", "unknown"] = "unknown"

    relocation_assistance: Literal["yes", "no", "unknown"] = "unknown"

    visa_evidence: str | None = None
    relocation_evidence: str | None = None

    # Language requirements
    german_requirement: Literal[
        "none", "A1", "A2", "B1", "B2", "C1", "C2", "fluent", "unknown"
    ] = "unknown"

    english_sufficient: Literal["yes", "no", "unknown"] = "unknown"

    language_evidence: str | None = None

    # Education
    education_requirement: str | None = None

    equivalent_experience_accepted: Literal["yes", "no", "unknown"] = "unknown"

    # Compensation and freshness
    salary: SalaryRequirement = Field(default_factory=SalaryRequirement)

    posted_date: str | None = None
    application_deadline: str | None = None

    # Technical requirements
    requirement_groups: list[SkillRequirement] = Field(default_factory=list)

    responsibilities: list[str] = Field(default_factory=list)

    ai_agents_focus: bool
    rag_focus: bool
    llm_evaluation_focus: bool

    # Networking signals
    international_team: Literal["yes", "no", "unknown"] = "unknown"

    freelance_opportunity: Literal["yes", "no", "unknown"] = "unknown"

    networking_evidence: list[str] = Field(default_factory=list)
