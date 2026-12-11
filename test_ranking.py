import json
from pathlib import Path

from core.ranking import rank_job

BASE = Path(__file__).resolve().parent

profile = json.loads((BASE / "config/profile.json").read_text(encoding="utf-8-sig"))

jobs = json.loads((BASE / "data/evaluated_jobs.json").read_text(encoding="utf-8-sig"))

results = []

for job in jobs:
    updated = rank_job(job, profile)

    results.append(updated)

    print("\n" + "=" * 60)

    print("Company:", updated["company"])
    print("Previous score:", job["technical_match"])
    print("Updated score:", updated["technical_match"])
    print("Score breakdown:", updated["score_breakdown"])
    print("Eligibility:", updated["eligibility"])
    print("Decision:", updated["decision"])
    print("Matched skills:", updated["matched_skills"])
    print("Skill gaps:", updated["skill_gaps"])
    print("Blockers:", updated["blockers"])
    print("Uncertainties:", updated["uncertainties"])

output = BASE / "data/ranked_jobs.json"

output.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

print("\nGroq API calls: 0")
print("Additional LLM tokens: 0")
print("Browser executions: 0")
print("Saved:", output)
