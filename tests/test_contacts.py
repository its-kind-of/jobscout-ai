import json
import unittest
from pathlib import Path

from core.contact_validator import validate_contacts


BASE = Path(__file__).resolve().parent.parent


class TestContactValidator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidates = json.loads(
            (BASE / "tests/fixtures/contact_candidates.json").read_text(
                encoding="utf-8-sig"
            )
        )

        cls.results = validate_contacts(cls.candidates)

    def test_company_count(self):
        self.assertEqual(len(self.results), 3)

    def test_contact_limit(self):
        for company in self.results:
            self.assertLessEqual(len(company["contacts"]), 3)

    def test_no_duplicate_profiles(self):
        for company in self.results:
            urls = [c["profile_url"] for c in company["contacts"]]

            self.assertEqual(len(urls), len(set(urls)))

    def test_unrelated_phantom_companies_excluded(self):
        for company in self.results:
            if company["company"] == "Phantom":
                for contact in company["contacts"]:
                    title = contact["title"].lower()

                    self.assertNotIn("phantom space", title)
                    self.assertNotIn("phantom fog", title)

    def test_relevant_contacts_retained(self):
        titles = [
            contact["title"].lower()
            for company in self.results
            for contact in company["contacts"]
        ]

        for name in [
            "francesco agosti",
            "punam kulkarni",
            "sahan vimukthi nishshanka",
        ]:
            self.assertTrue(any(name in title for title in titles))

    def test_no_false_verification(self):
        for company in self.results:
            for contact in company["contacts"]:
                self.assertEqual(
                    contact["verification_status"],
                    "unverified",
                )

    def test_empty_input(self):
        self.assertEqual(validate_contacts([]), [])


if __name__ == "__main__":
    unittest.main()
