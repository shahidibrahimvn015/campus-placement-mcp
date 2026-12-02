"""MCP Server #2: Dummy Job Portal (reads/writes ONLY job_portal.db)."""
import sqlite3
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

DB_PATH = Path(__file__).resolve().parent / "job_portal.db"
# Host-header check disabled so requests arriving via a tunnel (trycloudflare/ngrok) are accepted.
mcp = FastMCP(
    "DummyJobPortal",
    port=9002,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


@mcp.tool()
def list_open_jobs(keyword: str = "", job_type: str = "") -> list[dict]:
    """Search open dummy job postings.

    Args:
        keyword: Case-insensitive text matched against company, role, skills and description. Empty = any.
        job_type: "Internship" or "Full-Time". Empty = any.

    Returns:
        A list of open job dicts.
    """
    kw = f"%{keyword}%"
    sql = ("SELECT * FROM job_postings WHERE status = 'OPEN' AND job_type LIKE ? AND "
           "(company_name LIKE ? OR role_title LIKE ? OR required_skills LIKE ? OR job_description LIKE ?) "
           "ORDER BY job_id")
    with _conn() as con:
        rows = con.execute(sql, (f"%{job_type}%", kw, kw, kw, kw)).fetchall()
    return [dict(r) for r in rows]


@mcp.tool()
def get_job_details(job_id: str) -> dict:
    """Get the full job description, eligibility cutoff and current applicants for a job.

    Args:
        job_id: Job identifier, e.g. "JOB-001".

    Returns:
        A dict with job fields plus an "applicants" list, or {"error": ...} if not found.
    """
    with _conn() as con:
        job = con.execute("SELECT * FROM job_postings WHERE job_id = ?", (job_id.strip(),)).fetchone()
        if not job:
            return {"error": f"Job '{job_id}' not found."}
        apps = con.execute("SELECT * FROM applications WHERE job_id = ? ORDER BY match_score DESC",
                           (job_id.strip(),)).fetchall()
    return {**dict(job), "applicants": [dict(a) for a in apps]}


@mcp.tool()
def submit_candidate_application(job_id: str, roll_no: str, candidate_name: str,
                                 match_score: int, ai_tailored_pitch: str) -> dict:
    """Record a candidate's application for a job.

    Validates that the job exists and is open, that match_score is 0-100, and that this
    (job_id, roll_no) pair has not already applied.

    Args:
        job_id: Target job identifier.
        roll_no: Candidate's institute roll number.
        candidate_name: Candidate's full name.
        match_score: AI-computed fit score from 0 to 100.
        ai_tailored_pitch: Short pitch tailored to this job.

    Returns:
        {"success": True, "app_id": ...} or {"success": False, "error": ...}.
    """
    job_id, roll_no = job_id.strip(), roll_no.strip()
    if not 0 <= match_score <= 100:
        return {"success": False, "error": "match_score must be between 0 and 100."}
    if not (candidate_name.strip() and roll_no and ai_tailored_pitch.strip()):
        return {"success": False, "error": "roll_no, candidate_name and ai_tailored_pitch are required."}
    with _conn() as con:
        job = con.execute("SELECT status FROM job_postings WHERE job_id = ?", (job_id,)).fetchone()
        if not job:
            return {"success": False, "error": f"Job '{job_id}' does not exist."}
        if job["status"] != "OPEN":
            return {"success": False, "error": f"Job '{job_id}' is not open (status: {job['status']})."}
        if con.execute("SELECT 1 FROM applications WHERE job_id = ? AND candidate_roll_no = ?",
                       (job_id, roll_no)).fetchone():
            return {"success": False, "error": f"{roll_no} has already applied to {job_id}."}
        cur = con.execute(
            "INSERT INTO applications (job_id, candidate_roll_no, candidate_name, match_score, ai_tailored_pitch, applied_at) "
            "VALUES (?,?,?,?,?,?)",
            (job_id, roll_no, candidate_name.strip(), match_score, ai_tailored_pitch.strip(),
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    return {"success": True, "app_id": cur.lastrowid, "job_id": job_id, "roll_no": roll_no}


@mcp.resource("portal://stats")
def portal_stats() -> dict:
    """Active job counts and application statistics."""
    with _conn() as con:
        by_status = {r["status"]: r["n"] for r in con.execute(
            "SELECT status, COUNT(*) AS n FROM job_postings GROUP BY status")}
        by_type = {r["job_type"]: r["n"] for r in con.execute(
            "SELECT job_type, COUNT(*) AS n FROM job_postings WHERE status='OPEN' GROUP BY job_type")}
        total_apps, avg = con.execute("SELECT COUNT(*), AVG(match_score) FROM applications").fetchone()
        per_job = {r["job_id"]: r["n"] for r in con.execute(
            "SELECT job_id, COUNT(*) AS n FROM applications GROUP BY job_id ORDER BY n DESC")}
    return {"jobs_by_status": by_status, "open_jobs_by_type": by_type, "total_applications": total_apps,
            "average_match_score": round(avg, 1) if avg is not None else None,
            "applications_per_job": per_job}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
