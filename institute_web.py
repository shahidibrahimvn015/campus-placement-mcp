"""Dummy Institute Portal web dashboard (FastAPI + Tailwind) on http://localhost:8001."""
import sqlite3
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import Environment

DB_PATH = Path(__file__).resolve().parent / "institute.db"
app = FastAPI(title="Dummy Institute Portal")
env = Environment(autoescape=True)

PAGE = env.from_string("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dummy Institute Placement Cell</title>
<script src="https://cdn.tailwindcss.com"></script></head>
<body class="bg-slate-100 text-slate-800">
<header class="bg-indigo-800 text-white"><div class="max-w-6xl mx-auto px-4 py-5">
  <h1 class="text-2xl font-bold">🎓 Dummy Institute &mdash; Placement Cell</h1>
  <p class="text-indigo-200 text-sm">Synthetic student data only &middot; {{ students|length }} shown of {{ total }}</p>
</div></header>
<main class="max-w-6xl mx-auto px-4 py-6 space-y-6">
  <form method="get" class="bg-white rounded-xl shadow p-4 grid md:grid-cols-5 gap-3 items-end">
    <label class="text-sm">Min CGPA<input name="min_cgpa" type="number" step="0.1" value="{{ f.min_cgpa }}" class="mt-1 w-full border rounded px-2 py-1"></label>
    <label class="text-sm">Department
      <select name="department" class="mt-1 w-full border rounded px-2 py-1"><option value="">All</option>
      {% for d in departments %}<option value="{{ d }}" {{ 'selected' if d == f.department }}>{{ d }}</option>{% endfor %}</select></label>
    <label class="text-sm">Skill<input name="skill" value="{{ f.skill }}" class="mt-1 w-full border rounded px-2 py-1"></label>
    <label class="text-sm">Status
      <select name="status" class="mt-1 w-full border rounded px-2 py-1"><option value="">All</option>
      {% for s in statuses %}<option value="{{ s }}" {{ 'selected' if s == f.status }}>{{ s }}</option>{% endfor %}</select></label>
    <div class="flex gap-2"><button class="bg-indigo-700 text-white rounded px-4 py-1.5">Filter</button>
      <a href="/" class="border rounded px-4 py-1.5">Reset</a></div>
  </form>

  <details class="bg-white rounded-xl shadow p-4"><summary class="cursor-pointer font-semibold text-indigo-800">➕ Add dummy student</summary>
    <form method="post" action="/students" class="grid md:grid-cols-3 gap-3 mt-4 text-sm">
      <label>Roll No<input name="roll_no" required placeholder="INST-2026-016" class="mt-1 w-full border rounded px-2 py-1"></label>
      <label>Name<input name="name" required class="mt-1 w-full border rounded px-2 py-1"></label>
      <label>Department<input name="department" required list="depts" class="mt-1 w-full border rounded px-2 py-1">
        <datalist id="depts">{% for d in departments %}<option value="{{ d }}">{% endfor %}</datalist></label>
      <label>CGPA<input name="cgpa" type="number" step="0.01" min="0" max="10" required class="mt-1 w-full border rounded px-2 py-1"></label>
      <label>Graduation Year<input name="graduation_year" type="number" value="2026" required class="mt-1 w-full border rounded px-2 py-1"></label>
      <label>Placement Status<input name="placement_status" value="Seeking" class="mt-1 w-full border rounded px-2 py-1"></label>
      <label class="md:col-span-3">Skills (comma-separated)<input name="skills" required class="mt-1 w-full border rounded px-2 py-1"></label>
      <label class="md:col-span-3">Projects summary<textarea name="projects_summary" rows="3" required class="mt-1 w-full border rounded px-2 py-1"></textarea></label>
      <div class="md:col-span-3"><button class="bg-indigo-700 text-white rounded px-5 py-2">Add student</button></div>
    </form>
    {% if error %}<p class="text-red-600 mt-3 text-sm">{{ error }}</p>{% endif %}
  </details>

  <section class="grid md:grid-cols-2 gap-4">
  {% for s in students %}
    <article class="bg-white rounded-xl shadow p-5">
      <div class="flex justify-between items-start">
        <div><h2 class="font-semibold text-lg">{{ s.name }}</h2>
          <p class="text-xs text-slate-500">{{ s.roll_no }} &middot; {{ s.department }} &middot; Class of {{ s.graduation_year }}</p></div>
        <span class="px-2.5 py-1 rounded-full text-sm font-bold {{ 'bg-emerald-100 text-emerald-800' if s.cgpa >= 9 else 'bg-amber-100 text-amber-800' if s.cgpa >= 8 else 'bg-slate-200 text-slate-700' }}">CGPA {{ '%.2f'|format(s.cgpa) }}</span>
      </div>
      <div class="flex flex-wrap gap-1.5 mt-3">{% for k in s.skills.split(',') %}<span class="bg-indigo-50 text-indigo-700 text-xs px-2 py-0.5 rounded">{{ k.strip() }}</span>{% endfor %}</div>
      <p class="text-sm mt-3 text-slate-600">{{ s.projects_summary }}</p>
      <p class="text-xs mt-3"><span class="font-semibold">Status:</span> <span class="px-2 py-0.5 rounded bg-slate-100">{{ s.placement_status }}</span></p>
    </article>
  {% else %}<p class="text-slate-500">No students match.</p>{% endfor %}
  </section>
</main></body></html>""")


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def _render(request: Request, min_cgpa: str = "", department: str = "", skill: str = "",
            status: str = "", error: str = "", code: int = 200) -> HTMLResponse:
    sql, params = "SELECT * FROM students WHERE 1=1", []
    if min_cgpa:
        try:
            params.append(float(min_cgpa)); sql += " AND cgpa >= ?"
        except ValueError:
            pass
    if department:
        sql += " AND department = ?"; params.append(department)
    if skill:
        sql += " AND skills LIKE ?"; params.append(f"%{skill}%")
    if status:
        sql += " AND placement_status = ?"; params.append(status)
    with _conn() as con:
        students = con.execute(sql + " ORDER BY cgpa DESC", params).fetchall()
        total = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        departments = [r[0] for r in con.execute("SELECT DISTINCT department FROM students ORDER BY 1")]
        statuses = [r[0] for r in con.execute("SELECT DISTINCT placement_status FROM students ORDER BY 1")]
    html = PAGE.render(students=students, total=total, departments=departments, statuses=statuses, error=error,
                       f=dict(min_cgpa=min_cgpa, department=department, skill=skill, status=status))
    return HTMLResponse(html, status_code=code)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, min_cgpa: str = Query(""), department: str = Query(""),
          skill: str = Query(""), status: str = Query("")):
    return _render(request, min_cgpa, department, skill, status)


@app.post("/students")
def add_student(request: Request, roll_no: str = Form(...), name: str = Form(...), department: str = Form(...),
                cgpa: float = Form(...), graduation_year: int = Form(...), skills: str = Form(...),
                projects_summary: str = Form(...), placement_status: str = Form("Seeking")):
    try:
        with _conn() as con:
            con.execute("INSERT INTO students VALUES (?,?,?,?,?,?,?,?)",
                        (roll_no.strip(), name.strip(), department.strip(), cgpa, graduation_year,
                         skills.strip(), projects_summary.strip(), placement_status.strip() or "Seeking"))
    except sqlite3.IntegrityError:
        return _render(request, error=f"Roll number {roll_no} already exists.", code=409)
    return RedirectResponse("/", status_code=303)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
