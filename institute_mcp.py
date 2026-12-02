"""MCP Server #1: Dummy Institute Portal (reads/writes ONLY institute.db)."""
import sqlite3
from collections import Counter
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

DB_PATH = Path(__file__).resolve().parent / "institute.db"
# Host-header check disabled so requests arriving via a tunnel (trycloudflare/ngrok) are accepted.
mcp = FastMCP(
    "DummyInstitutePortal",
    port=9001,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


@mcp.tool()
def get_student_profile(roll_no: str) -> dict:
    """Fetch the complete profile of a single dummy student.

    Args:
        roll_no: Student roll number, e.g. "INST-2026-001".

    Returns:
        A dict with all student fields, or {"error": ...} if not found.
    """
    with _conn() as con:
        row = con.execute("SELECT * FROM students WHERE roll_no = ?", (roll_no.strip(),)).fetchone()
    return dict(row) if row else {"error": f"Student '{roll_no}' not found."}


@mcp.tool()
def search_students(min_cgpa: float = 0.0, department: str = "", skill_keyword: str = "") -> list[dict]:
    """Search and filter dummy students.

    Args:
        min_cgpa: Minimum CGPA (inclusive). Default 0.0.
        department: Case-insensitive substring of the department name. Empty = any.
        skill_keyword: Case-insensitive substring to match within the skills list. Empty = any.

    Returns:
        A list of matching student dicts ordered by CGPA descending.
    """
    sql = "SELECT * FROM students WHERE cgpa >= ? AND department LIKE ? AND skills LIKE ? ORDER BY cgpa DESC"
    with _conn() as con:
        rows = con.execute(sql, (min_cgpa, f"%{department}%", f"%{skill_keyword}%")).fetchall()
    return [dict(r) for r in rows]


@mcp.tool()
def update_placement_status(roll_no: str, status: str) -> dict:
    """Update a student's placement status (e.g. Seeking, Shortlisted, Applied, Placed).

    Args:
        roll_no: Student roll number.
        status: New placement status text.

    Returns:
        A dict with the updated roll_no and status, or {"error": ...} if not found.
    """
    status = status.strip()
    if not status:
        return {"error": "Status must not be empty."}
    with _conn() as con:
        cur = con.execute("UPDATE students SET placement_status = ? WHERE roll_no = ?", (status, roll_no.strip()))
        con.commit()
    if cur.rowcount == 0:
        return {"error": f"Student '{roll_no}' not found."}
    return {"roll_no": roll_no.strip(), "placement_status": status}


@mcp.resource("institute://summary")
def institute_summary() -> dict:
    """Student counts per department and the most common skills across the cohort."""
    with _conn() as con:
        depts = {r["department"]: r["n"] for r in con.execute(
            "SELECT department, COUNT(*) AS n FROM students GROUP BY department ORDER BY n DESC")}
        skills = Counter()
        for r in con.execute("SELECT skills FROM students"):
            skills.update(s.strip() for s in r["skills"].split(",") if s.strip())
        total = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    return {"total_students": total, "students_per_department": depts,
            "top_skills": [{"skill": s, "count": c} for s, c in skills.most_common(10)]}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
