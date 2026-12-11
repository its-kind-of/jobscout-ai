
import json
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
DB = BASE / "database" / "application.db"

app = FastAPI(title="JobScout AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

lock = threading.Lock()

run_state = {
    "running": False,
    "status": "idle",
    "logs": [],
    "started_at": None,
    "finished_at": None,
}


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(filename, default=None):
    path = DATA / filename

    if not path.exists():
        return default

    return json.loads(path.read_text(encoding="utf-8-sig"))


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    conn.execute("""
        CREATE TABLE IF NOT EXISTS saved_jobs (
            url TEXT PRIMARY KEY,
            job_json TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS run_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT,
            finished_at TEXT,
            status TEXT,
            summary TEXT
        )
    """)

    conn.commit()
    return conn


class RunRequest(BaseModel):
    live: bool = True
    max_api_calls: int = Field(default=6, ge=0, le=20)
    delay: float = Field(default=15, ge=0, le=120)


class SaveRequest(BaseModel):
    job: dict
    status: Literal[
        "saved", "applied", "interviewing",
        "rejected", "offered", "remove"
    ] = "saved"


@app.get("/api/dashboard")
def dashboard():
    with lock:
        if run_state["running"]:
            raise HTTPException(409, "Agent is running")

        workflow = read_json("workflow_summary.json", {})

        if workflow.get("status") == "failed":
            raise HTTPException(
                409, "Latest workflow failed. Results may be stale."
            )

        return {
            "jobs": read_json("selected_jobs.json", {
                "remote_jobs": [],
                "germany_jobs": [],
                "networking_companies": [],
            }),
            "contacts": read_json("contacts.json", []),
            "evaluation": read_json("evaluation_summary.json", {}),
            "workflow": workflow,
        }


@app.get("/api/status")
def status():
    with lock:
        return {
            **run_state,
            "logs": list(run_state["logs"]),
        }


def add_log(message):
    with lock:
        run_state["logs"].append(message)
        run_state["logs"] = run_state["logs"][-1000:]


def execute_agent(request):
    final_status = "failed"
    summary = {}

    try:
        command = [
            sys.executable,
            "-u",
            str(BASE / "main.py"),
            "--max-api-calls",
            str(request.max_api_calls),
            "--delay",
            str(request.delay),
        ]

        if request.live:
            command.append("--live")

        with subprocess.Popen(
            command,
            cwd=BASE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        ) as process:

            for line in process.stdout:
                add_log(line.rstrip())

            code = process.wait()

        if code in (0, 2):
            summary = read_json("workflow_summary.json", {})
            final_status = "completed" if code == 0 else "partial"

        else:
            add_log(f"Agent exited with code {code}")

    except Exception as error:
        add_log(str(error))

    finally:
        finished_at = now()

        try:
            with connect() as conn:
                conn.execute("""
                    INSERT INTO run_history
                    (started_at, finished_at, status, summary)
                    VALUES (?, ?, ?, ?)
                """, (
                    run_state["started_at"],
                    finished_at,
                    final_status,
                    json.dumps(summary),
                ))
        except Exception as error:
            add_log(f"History error: {error}")

        with lock:
            run_state["running"] = False
            run_state["status"] = final_status
            run_state["finished_at"] = finished_at


@app.post("/api/run")
def run_agent(request: RunRequest):
    with lock:
        if run_state["running"]:
            raise HTTPException(409, "Agent is already running")

        run_state.update({
            "running": True,
            "status": "running",
            "logs": [],
            "started_at": now(),
            "finished_at": None,
        })

    threading.Thread(
        target=execute_agent,
        args=(request,),
        daemon=True,
    ).start()

    return {"status": "started"}


@app.get("/api/saved")
def saved_jobs():
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM saved_jobs
            ORDER BY updated_at DESC
        """).fetchall()

    return [
        {
            "job": json.loads(row["job_json"]),
            "status": row["status"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]


@app.post("/api/saved")
def save_job(request: SaveRequest):
    url = request.job.get("url")

    if not url or not url.startswith("https://"):
        raise HTTPException(400, "Invalid job URL")

    with connect() as conn:
        if request.status == "remove":
            conn.execute(
                "DELETE FROM saved_jobs WHERE url = ?",
                (url,),
            )
        else:
            conn.execute("""
                INSERT INTO saved_jobs
                (url, job_json, status, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    job_json = excluded.job_json,
                    status = excluded.status,
                    updated_at = excluded.updated_at
            """, (
                url,
                json.dumps(request.job),
                request.status,
                now(),
            ))

    return {"success": True}


@app.get("/api/history")
def history():
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM run_history
            ORDER BY id DESC LIMIT 50
        """).fetchall()

    return [
        {
            **dict(row),
            "summary": json.loads(row["summary"]),
        }
        for row in rows
    ]


@app.get("/api/profile")
def profile():
    return json.loads(
        (BASE / "config" / "profile.json").read_text(
            encoding="utf-8-sig"
        )
    )
