import os
import json

from pathlib import Path
from dotenv import load_dotenv

from database.storage import JobCache
from core.schemas import JobRequirements
from agents.job_evaluator import SYSTEM_PROMPT


load_dotenv()

BASE = Path(__file__).resolve().parent

model_id = os.getenv("GROQ_MODEL_ID", "openai/gpt-oss-20b")

jobs = json.loads((BASE / "data/job_descriptions.json").read_text(encoding="utf-8-sig"))

evaluated = json.loads(
    (BASE / "data/evaluated_jobs.json").read_text(encoding="utf-8-sig")
)

jobs_by_url = {job["url"]: job for job in jobs}

cache = JobCache()

imported = 0

for result in evaluated:
    original_job = jobs_by_url.get(result["url"])

    if original_job is None:
        continue

    try:
        requirements = JobRequirements.model_validate(result)

        cache_key = cache.generate_key(
            job=original_job,
            model_id=model_id,
            prompt=SYSTEM_PROMPT,
            schema=JobRequirements.model_json_schema(),
        )

        cache.save(
            cache_key=cache_key,
            job_url=original_job["url"],
            model_id=model_id,
            extraction=requirements.model_dump(),
        )

        imported += 1

        print("Imported:", result["company"])

    except Exception as error:
        print("Import failed:", error)

print("\nImported evaluations:", imported)
print("Database entries:", cache.count())
print("Groq API calls: 0")
