import argparse
import json
import subprocess
import sys
import time

from pathlib import Path
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from core.browser_runner import run_browser_script


BASE = Path(__file__).resolve().parent
DATA = BASE / "data"


class JobScoutState(TypedDict):
    live: bool
    max_api_calls: int
    delay: float
    completed_steps: list[str]
    errors: list[str]
    warnings: list[str]


def read_json(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8-sig"))


def run_python(script, *args):
    subprocess.run(
        [sys.executable, script, *map(str, args)],
        cwd=BASE,
        check=True,
    )


def run_step(state, name, action, outputs=()):
    print("\n" + "=" * 60)
    print("RUNNING:", name)
    print("=" * 60, flush=True)

    started = time.perf_counter()

    try:
        for filename in outputs:
            (DATA / filename).unlink(missing_ok=True)

        action()

        for filename in outputs:
            read_json(filename)

        elapsed = time.perf_counter() - started

        print(f"Completed: {name} ({elapsed:.2f}s)")

        return {
            "completed_steps": [
                *state["completed_steps"],
                name,
            ]
        }

    except Exception as error:
        print("FAILED:", error)

        return {
            "errors": [
                *state["errors"],
                f"{name}: {error}",
            ]
        }


def discover(state):
    return run_step(
        state,
        "Job discovery",
        lambda: run_browser_script("discover.mjs"),
        ("search_results.json",),
    )


def extract(state):
    return run_step(
        state,
        "Job extraction",
        lambda: run_browser_script("extract.mjs"),
        ("job_descriptions.json",),
    )


def evaluate(state):
    result = run_step(
        state,
        "Cached evaluation and ranking",
        lambda: run_python(
            "evaluate_jobs.py",
            "--max-api-calls",
            state["max_api_calls"],
            "--delay",
            state["delay"],
        ),
        (
            "all_evaluated_jobs.json",
            "evaluation_summary.json",
            "evaluation_failures.json",
        ),
    )

    if result.get("errors"):
        return result

    summary = read_json("evaluation_summary.json")

    discovered = summary["discovered_jobs"]
    evaluated = summary["evaluated_jobs"]
    invalid = summary["invalid_jobs"]
    duplicates = summary["duplicate_jobs"]
    deferred = summary["deferred_jobs"]
    failed = summary["failed_jobs"]

    unprocessed = max(
        0,
        discovered - evaluated - invalid - duplicates - deferred - failed,
    )

    warnings = list(state["warnings"])

    if deferred or failed or unprocessed:
        warnings.append(
            "Partial evaluation: "
            f"{evaluated}/{discovered} evaluated, "
            f"{deferred} deferred, "
            f"{failed} failed, "
            f"{unprocessed} unprocessed."
        )

    if discovered == 0:
        warnings.append("No job descriptions were extracted.")

    result["warnings"] = warnings

    return result


def select(state):
    return run_step(
        state,
        "Opportunity selection",
        lambda: run_python("select_jobs.py"),
        ("selected_jobs.json",),
    )


def research_contacts(state):
    return run_step(
        state,
        "Contact research",
        lambda: run_browser_script("contacts.mjs"),
        ("contact_candidates.json",),
    )


def filter_contacts(state):
    def action():
        selected = read_json("selected_jobs.json")
        candidates = read_json("contact_candidates.json")

        expected = {
            job["company"].strip().casefold()
            for job in selected["networking_companies"]
        }

        actual = {company["company"].strip().casefold() for company in candidates}

        if expected != actual:
            raise ValueError(
                "Contact candidates do not match "
                "the current networking shortlist. "
                "Run live contact research first."
            )

        run_python("validate_contacts.py")

    return run_step(
        state,
        "Contact filtering",
        action,
        ("contacts.json",),
    )


def start_route(state):
    return "discover" if state["live"] else "evaluate"


def check_status(state):
    return "stop" if state["errors"] else "continue"


def after_selection(state):
    if state["errors"]:
        return "stop"

    return "research" if state["live"] else "filter"


def build_graph():
    graph = StateGraph(JobScoutState)

    graph.add_node("discover", discover)
    graph.add_node("extract", extract)
    graph.add_node("evaluate", evaluate)
    graph.add_node("select", select)
    graph.add_node("research", research_contacts)
    graph.add_node("filter", filter_contacts)

    graph.add_conditional_edges(
        START,
        start_route,
        {
            "discover": "discover",
            "evaluate": "evaluate",
        },
    )

    graph.add_conditional_edges(
        "discover",
        check_status,
        {
            "continue": "extract",
            "stop": END,
        },
    )

    graph.add_conditional_edges(
        "extract",
        check_status,
        {
            "continue": "evaluate",
            "stop": END,
        },
    )

    graph.add_conditional_edges(
        "evaluate",
        check_status,
        {
            "continue": "select",
            "stop": END,
        },
    )

    graph.add_conditional_edges(
        "select",
        after_selection,
        {
            "research": "research",
            "filter": "filter",
            "stop": END,
        },
    )

    graph.add_conditional_edges(
        "research",
        check_status,
        {
            "continue": "filter",
            "stop": END,
        },
    )

    graph.add_edge("filter", END)

    return graph.compile()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
    )

    parser.add_argument(
        "--max-api-calls",
        type=int,
        default=0,
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=15,
    )

    args = parser.parse_args()

    if args.max_api_calls < 0 or args.delay < 0:
        parser.error("Limits cannot be negative")

    started = time.perf_counter()

    print(
        "Execution mode:",
        "LIVE" if args.live else "OFFLINE",
    )

    workflow = build_graph()

    result = workflow.invoke(
        {
            "live": args.live,
            "max_api_calls": args.max_api_calls,
            "delay": args.delay,
            "completed_steps": [],
            "errors": [],
            "warnings": [],
        }
    )

    if result["errors"]:
        status = "failed"
    elif result["warnings"]:
        status = "partial"
    else:
        status = "completed"

    summary = {
        **result,
        "status": status,
        "execution_seconds": round(time.perf_counter() - started, 2),
    }

    (DATA / "workflow_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("JOBSCOUT AI - WORKFLOW SUMMARY")
    print("=" * 60)

    for step in result["completed_steps"]:
        print("[OK]", step)

    for warning in result["warnings"]:
        print("[WARNING]", warning)

    for error in result["errors"]:
        print("[FAILED]", error)

    print("\nStatus:", status.upper())
    print(
        "Execution time:",
        summary["execution_seconds"],
        "seconds",
    )

    if status == "failed":
        sys.exit(1)

    if status == "partial":
        sys.exit(2)


if __name__ == "__main__":
    main()
