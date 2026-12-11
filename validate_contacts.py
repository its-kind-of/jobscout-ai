import json
from pathlib import Path

from core.contact_validator import validate_contacts


BASE = Path(__file__).resolve().parent


def main():
    candidates = json.loads(
        (BASE / "data/contact_candidates.json").read_text(encoding="utf-8-sig")
    )

    profile = json.loads((BASE / "config/profile.json").read_text(encoding="utf-8-sig"))

    limit = profile["daily_limits"].get("max_contacts_per_company", 3)

    results = validate_contacts(candidates, limit)

    for company in results:
        print("\n" + "=" * 50)
        print(company["company"])
        print("=" * 50)

        if not company["contacts"]:
            print("No suitable contact candidates found.")

        for contact in company["contacts"]:
            print("\nTitle:", contact["title"])
            print("Category:", contact["role_category"])
            print("Profile:", contact["profile_url"])
            print("Status:", contact["verification_status"])

    output = BASE / "data/contacts.json"

    output.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nResults saved:", output)
    print("Groq API calls: 0")
    print("Browser executions: 0")


if __name__ == "__main__":
    main()
