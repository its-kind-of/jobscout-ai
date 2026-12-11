# JobScout AI

An AI-powered job discovery and evaluation application that automates vacancy research, technical compatibility scoring, and professional networking for international remote and German relocation opportunities.

Built as a personal job-search assistant, JobScout combines browser automation, structured LLM extraction, deterministic ranking, and a React dashboard. It prioritizes relevant opportunities without automatically submitting applications or contacting recruiters.

## Features

- Automated vacancy discovery across Ashby, Lever, Greenhouse, and Personio using Ego Lite browser automation.
- Structured job requirement extraction using Groq and Pydantic.
- Profile-based technical matching, skill-gap analysis, and geographic eligibility filtering.
- Shortlists of up to three remote opportunities, three German relocation opportunities, and three networking companies.
- SQLite-backed evaluation caching to avoid repeated inference on unchanged job descriptions.
- Public professional contact discovery and filtering, with unverified contacts explicitly labeled.
- React dashboard with saved vacancies, application status tracking, execution logs, and run history.
- Configurable inference budgets, partial execution reporting, and regression tests.

## Architecture

```mermaid
flowchart TD
    UI[React dashboard] --> API[FastAPI backend]
    API --> G[LangGraph orchestration]
    G --> D[Browser discovery]
    D --> E[Job description extraction]
    E --> C{Cached evaluation?}
    C -->|Hit| R[Deterministic ranking]
    C -->|Miss| L[Groq structured extraction]
    L --> DB[(SQLite cache)]
    L --> R
    R --> S[Opportunity selection]
    S --> N[Contact research and filtering]
    N --> O[Dashboard results]
    O --> UI
    DB --> C
```

The LLM extracts job requirements rather than deciding whether a candidate should apply. Python implements the scoring and eligibility rules, making decisions more transparent and reproducible. Immigration assistance is distinguished from an explicit requirement for existing work authorization; actual visa eligibility must be verified separately.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, Uvicorn |
| Orchestration | LangGraph |
| LLM inference | Groq, GPT-OSS-20B, LangChain |
| Validation | Pydantic |
| Browser automation | Ego Lite, JavaScript |
| Persistence | SQLite, JSON |
| Testing and tooling | unittest, Ruff, uv |

## Measured development results

| Metric | Observed result |
|---|---:|
| Regression tests | 16/16 passed |
| Candidates discovered after query refinement | 44 (previously 29) |
| Job descriptions extracted in latest live run | 19 |
| Cache hits in an earlier repeated run | 18/18 |
| Additional LLM calls in that cached run | 0 |
| Earlier successful end-to-end execution | 154.29 seconds |

These are observations from local development runs, not controlled benchmarks or guarantees. The latest live run evaluated 7 of 19 extracted vacancies before a provider rate limit interrupted processing. The workflow correctly reported a partial result. Discovery quality, ranking accuracy, and immigration eligibility have not been independently validated.

## Getting started

### Prerequisites

- Python 3.13 and uv
- Node.js and npm
- Ego Lite browser automation installed on Windows
- Groq API key
- WSL (Ubuntu), for the current Windows/WSL integration

The browser runner currently invokes the Windows Ego Lite CLI from WSL. Other operating systems may require changes to the browser runner.

### Installation

Clone the repository and enter its root directory. Then run:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/jobscout-ai"
uv sync --python 3.13
```

Create a local `.env` file:

```dotenv
GROQ_API_KEY=your_api_key
GROQ_MODEL_ID=openai/gpt-oss-20b
```

Customize `config/profile.json` with your own skills, experience, target locations, language proficiency, and daily shortlist limits.

### Start the backend

```bash
uv run uvicorn api.main:app --host 127.0.0.1 --port 8000
```

### Start the frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Open `http://localhost:5173` in your browser.

### Run from the command line

```bash
uv run python main.py --live --max-api-calls 10 --delay 35
```

To resume evaluation of previously extracted vacancies without repeating discovery:

```bash
uv run python evaluate_jobs.py --max-api-calls 12 --delay 35
uv run python select_jobs.py
```

The delay and API-call budget are configurable. They reduce resource usage but do not guarantee avoidance of provider rate limits.

## Project structure

```text
jobscout-ai/
├── agents/          # LLM extraction and cached evaluation
├── api/             # FastAPI endpoints
├── browser/         # Discovery, extraction and contact research
├── config/          # Candidate profile and search constraints
├── core/            # Schemas, ranking, selection and validation
├── database/        # SQLite persistence
├── data/            # Generated workflow data
├── frontend/        # React dashboard
├── tests/           # Regression tests
├── main.py          # LangGraph workflow entry point
├── evaluate_jobs.py
├── select_jobs.py
└── validate_contacts.py
```

## Testing

```bash
uv run python -m unittest discover -s tests -v
```

Existing regression tests cover opportunity selection, shortlist limits, geographic filtering of evaluated results, deterministic selection, and contact validation. They do not establish end-to-end extraction accuracy.

## Limitations and future improvements

- Search results depend on external search engines and supported job boards.
- LLM extraction may produce inaccurate or malformed output.
- Provider rate limits can interrupt evaluation; automatic recovery is not yet implemented.
- Technical scores are heuristic compatibility estimates, not hiring probabilities.
- Vacancies, salary, immigration eligibility, and professional contacts require manual verification.
- The current application is designed for local single-user operation, not a public multi-tenant service.

## Author

**Nikhil Shendge** — Applied AI / Generative AI Engineer

This project explores practical AI engineering patterns: structured extraction, deterministic decision-making, browser-based agents, inference caching, workflow orchestration, and failure-aware execution.
