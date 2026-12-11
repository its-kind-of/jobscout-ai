import json

from pathlib import Path

from agents.cached_evaluator import CachedJobEvaluator
from core.ranking import rank_job


BASE = Path(__file__).resolve().parent

profile = json.loads((BASE / "config/profile.json").read_text(encoding="utf-8-sig"))

jobs = json.loads((BASE / "data/job_descriptions.json").read_text(encoding="utf-8-sig"))

TEST_COMPANIES = ["BJAK", "Qorelo", "Phantom"]

evaluator = CachedJobEvaluator()

for company in TEST_COMPANIES:
    job = next((j for j in jobs if company.lower() in j["title"].lower()), None)

    if job is None:
        continue

    requirements = evaluator.evaluate(job)

    result = rank_job(requirements, profile)

    print("Company:", result["company"])
    print("Score:", result["technical_match"])
    print("Decision:", result["decision"])
    print("Cache hit:", result["cache_hit"])
    print("-" * 50)

print("\nCACHE STATISTICS")

print(json.dumps(evaluator.stats(), indent=2))
