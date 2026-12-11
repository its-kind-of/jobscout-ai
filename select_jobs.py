import json

from pathlib import Path
from core.selector import select_opportunities


BASE = Path(__file__).resolve().parent


def main():

    profile = json.loads((BASE / "config/profile.json").read_text(encoding="utf-8-sig"))

    jobs = json.loads(
        (BASE / "data/all_evaluated_jobs.json").read_text(encoding="utf-8-sig")
    )

    results = select_opportunities(jobs, profile)

    for category, opportunities in results.items():
        print("\n" + "=" * 60)
        print(category.upper().replace("_", " "))
        print("=" * 60)

        if not opportunities:
            print("No suitable opportunities found.")

        for index, job in enumerate(opportunities, start=1):
            print(f"\n{index}. {job['company']}")
            print(f"Role: {job['role']}")
            print(f"Score: {job['technical_match']}")
            print(f"Eligibility: {job['eligibility']}")
            print(f"Decision: {job['decision']}")
            print(f"URL: {job['url']}")

            if job.get("blockers"):
                print("Blockers:", job["blockers"])

            if job.get("uncertainties"):
                print("Uncertainties:", job["uncertainties"])

    output_path = BASE / "data/selected_jobs.json"

    output_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("\nResults saved:", output_path)
    print("Groq API calls: 0")
    print("Browser executions: 0")


if __name__ == "__main__":
    main()
