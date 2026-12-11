import json
import time
import argparse

from pathlib import Path

from agents.cached_evaluator import CachedJobEvaluator
from core.filters import validate_job
from core.ranking import rank_job
from core.schemas import JobRequirements
from agents.job_evaluator import SYSTEM_PROMPT


BASE = Path(__file__).resolve().parent

OUTPUT_PATH = BASE / "data/all_evaluated_jobs.json"


def load_json(path):

    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_results(results):

    temporary_path = OUTPUT_PATH.with_suffix(".tmp")

    temporary_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    temporary_path.replace(OUTPUT_PATH)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--max-api-calls", type=int, default=3)

    parser.add_argument("--delay", type=float, default=10)

    args = parser.parse_args()

    if args.max_api_calls < 0 or args.delay < 0:
        parser.error("Limits cannot be negative")

    profile = load_json(BASE / "config/profile.json")

    jobs = load_json(BASE / "data/job_descriptions.json")

    evaluator = CachedJobEvaluator()

    results = []

    failures = []

    skipped_invalid = 0

    skipped_budget = 0

    skipped_duplicates = 0

    seen_urls = set()

    last_request_at = None

    print("\n" + "=" * 60)
    print("JOBSCOUT AI - BATCH EVALUATION")
    print("=" * 60)

    print("Discovered jobs:", len(jobs))
    print("Maximum new API calls:", args.max_api_calls)
    print("Existing cache entries:", evaluator.cache.count())

    for index, job in enumerate(jobs, start=1):
        title = job.get("title", "Unknown job")

        print("\n" + "=" * 60)
        print(f"[{index}/{len(jobs)}] {title}")

        if not validate_job(job):
            skipped_invalid += 1

            print("SKIPPED: Invalid job description")

            continue

        url = job["url"]

        if url in seen_urls:
            skipped_duplicates += 1

            print("SKIPPED: Duplicate job")

            continue

        seen_urls.add(url)

        cache_key = evaluator.cache.generate_key(
            job=job,
            model_id=evaluator.model_id,
            prompt=SYSTEM_PROMPT,
            schema=JobRequirements.model_json_schema(),
        )

        cached = evaluator.cache.get(cache_key)

        if cached is not None:
            try:
                JobRequirements.model_validate(cached)

            except Exception:
                evaluator.cache.delete(cache_key)

                cached = None

        if cached is None:
            if evaluator.api_calls >= args.max_api_calls:
                skipped_budget += 1

                print("DEFERRED: API budget reached")

                continue

            if last_request_at is not None:
                elapsed = time.monotonic() - last_request_at

                remaining = max(0, args.delay - elapsed)

                if remaining > 0:
                    print(f"Waiting {remaining:.1f} seconds...")

                    time.sleep(remaining)

            last_request_at = time.monotonic()

        try:
            requirements = evaluator.evaluate(job)

            result = rank_job(requirements, profile)

            results.append(result)

            save_results(results)

            print("Company:", result["company"])

            print("Role:", result["role"])

            print("Score:", result["technical_match"])

            print("Eligibility:", result["eligibility"])

            print("Decision:", result["decision"])

            print("Blockers:", result["blockers"])

            print("Uncertainties:", result["uncertainties"])

            print("Cache hit:", result["cache_hit"])

            print(
                "Reported tokens:", result.get("token_usage", {}).get("total_tokens", 0)
            )

        except Exception as error:
            failures.append({"title": title, "url": url, "error": str(error)})

            print("EVALUATION FAILED:", error)

            status_code = getattr(error, "status_code", None)

            if status_code == 429:
                print("Rate limit reached. Stopping batch safely.")

                break

            continue

    save_results(results)

    summary = {
        "discovered_jobs": len(jobs),
        "evaluated_jobs": len(results),
        "invalid_jobs": skipped_invalid,
        "duplicate_jobs": skipped_duplicates,
        "deferred_jobs": skipped_budget,
        "failed_jobs": len(failures),
        **evaluator.stats(),
    }

    print("\n" + "=" * 60)
    print("BATCH EVALUATION SUMMARY")
    print("=" * 60)

    print(json.dumps(summary, indent=2))

    (BASE / "data/evaluation_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    (BASE / "data/evaluation_failures.json").write_text(
        json.dumps(failures, indent=2), encoding="utf-8"
    )

    print("\nResults saved:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
