import json
import unittest

from pathlib import Path
from core.selector import select_opportunities


BASE = Path(__file__).resolve().parent.parent


class TestOpportunitySelector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):

        cls.profile = json.loads(
            (BASE / "tests/fixtures/profile.json").read_text(encoding="utf-8-sig")
        )

        cls.jobs = json.loads(
            (BASE / "tests/fixtures/jobs.json").read_text(encoding="utf-8-sig")
        )

        cls.results = select_opportunities(cls.jobs, cls.profile)

    def test_remote_jobs_accept_india(self):

        for job in self.results["remote_jobs"]:
            self.assertEqual(job["remote_from_india"], "yes")

            self.assertEqual(job["eligibility"], "eligible")

    def test_germany_jobs_are_not_ineligible(self):

        for job in self.results["germany_jobs"]:
            self.assertEqual(job["category"], "germany")

            self.assertIn(job["eligibility"], ["eligible", "conditional"])

    def test_daily_limits(self):

        limits = self.profile["daily_limits"]

        for category, limit in [
            ("remote_jobs", limits["remote_jobs"]),
            ("germany_jobs", limits["relocation_jobs"]),
            ("networking_companies", limits["networking_companies"]),
        ]:
            self.assertLessEqual(len(self.results[category]), limit)

    def test_networking_has_unique_companies(self):

        companies = [
            job["company"].strip().casefold()
            for job in self.results["networking_companies"]
        ]

        self.assertEqual(len(companies), len(set(companies)))

    def test_bjak_is_selected(self):

        companies = [job["company"] for job in self.results["remote_jobs"]]

        self.assertIn("BJAK", companies)

    def test_qorelo_is_selected(self):

        companies = [job["company"] for job in self.results["germany_jobs"]]

        self.assertIn("Qorelo", companies)

    def test_phantom_not_selected_as_remote(self):

        companies = [job["company"] for job in self.results["remote_jobs"]]

        self.assertNotIn("Phantom", companies)

    def test_empty_input(self):

        results = select_opportunities([], self.profile)

        self.assertEqual(
            results, {"remote_jobs": [], "germany_jobs": [], "networking_companies": []}
        )

    def test_deterministic_results(self):

        second_result = select_opportunities(self.jobs, self.profile)

        self.assertEqual(self.results, second_result)


if __name__ == "__main__":
    unittest.main()
