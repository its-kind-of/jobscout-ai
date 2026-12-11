import json
from pathlib import Path

from agents.job_evaluator import JobEvaluator
from core.filters import validate_job
from core.ranking import rank_job

BASE = Path(__file__).resolve().parent

TEST_COMPANIES = ["BJAK", "Qorelo", "Phantom"]


def main():

    profile = json.loads((BASE / "config/profile.json").read_text(encoding="utf-8-sig"))

    jobs = json.loads(
        (BASE / "data/job_descriptions.json").read_text(encoding="utf-8-sig")
    )

    evaluator = JobEvaluator()

    results = []
    total_tokens = 0

    for company in TEST_COMPANIES:
        job = next((j for j in jobs if company.lower() in j["title"].lower()), None)

        if job is None:
            print(f"Job not found: {company}")
            continue

        valid, reason = validate_job(job)

        if not valid:
            print(f"Skipped: {reason}")
            continue

        print("\n" + "=" * 60)
        print(f"Evaluating: {job['title']}")
        print("=" * 60)

        try:
            requirements = evaluator.evaluate(job)

            result = rank_job(requirements, profile)

            results.append(result)

            total_tokens += result["token_usage"].get("total_tokens", 0)

            print(json.dumps(result, indent=2, ensure_ascii=False))

        except Exception as error:
            print(f"Evaluation failed: {error}")
            continue

    output = BASE / "data/evaluated_jobs.json"

    output.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print(f"Evaluated jobs: {len(results)}")
    print(f"Total reported tokens: {total_tokens}")
    print(f"Saved to: {output}")


if __name__ == "__main__":
    main()
