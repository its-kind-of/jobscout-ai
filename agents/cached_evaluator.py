import os

from agents.job_evaluator import JobEvaluator, SYSTEM_PROMPT

from core.schemas import JobRequirements
from database.storage import JobCache


class CachedJobEvaluator:
    def __init__(self):

        self.evaluator = JobEvaluator()

        self.cache = JobCache()

        self.model_id = os.getenv("GROQ_MODEL_ID", "openai/gpt-oss-20b")

        self.cache_hits = 0
        self.cache_misses = 0
        self.api_calls = 0
        self.total_tokens = 0

    def evaluate(self, job: dict) -> dict:

        cache_key = self.cache.generate_key(
            job=job,
            model_id=self.model_id,
            prompt=SYSTEM_PROMPT,
            schema=JobRequirements.model_json_schema(),
        )

        cached = self.cache.get(cache_key)

        if cached is not None:
            try:
                validated = JobRequirements.model_validate(cached)

            except Exception:
                self.cache.delete(cache_key)

            else:
                self.cache_hits += 1

                print("CACHE HIT:", job["title"])

                return {
                    **validated.model_dump(),
                    "url": job["url"],
                    "category": job["category"],
                    "cache_hit": True,
                    "token_usage": {
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "total_tokens": 0,
                    },
                }

        self.cache_misses += 1

        self.api_calls += 1

        print("CACHE MISS:", job["title"])

        result = self.evaluator.evaluate(job)

        validated = JobRequirements.model_validate(result)

        self.cache.save(
            cache_key=cache_key,
            job_url=job["url"],
            model_id=self.model_id,
            extraction=validated.model_dump(),
        )

        self.total_tokens += result.get("token_usage", {}).get("total_tokens", 0)

        result["cache_hit"] = False

        return result

    def stats(self) -> dict:

        total = self.cache_hits + self.cache_misses

        hit_rate = self.cache_hits / total * 100 if total else 0

        return {
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "cache_hit_rate": round(hit_rate, 2),
            "api_calls": self.api_calls,
            "total_reported_tokens": self.total_tokens,
            "database_entries": self.cache.count(),
        }
