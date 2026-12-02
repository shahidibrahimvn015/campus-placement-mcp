"""Dummy Job Portal web dashboard (FastAPI + Tailwind, LinkedIn-style) on http://localhost:8002."""
import sqlite3
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import Environment

DB_PATH = Path(__file__).resolve().parent / "job_portal.db"
app = FastAPI(title="Dummy Job Portal")
env = Environment(autoescape=True)

PAGE = env.from_string("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dummy Job Portal</title>
<script src="https://cdn.tailwindcss.com"></script>
<meta http-equiv="refresh" content="15"></head>
<body class="bg-[#f3f2ef] text-slate-800">
<header class="bg-white border-b sticky top-0 z-10"><div class="max-w-6xl mx-auto px-4 py-3 flex items-center gap-3">
  <div class="bg-[#0a66c2] text-white font-bold rounded px-2 py-1">in</div>
  <h1 class="font-semibold text-[#0a66c2]">Dummy Job Portal</h1>
  <span class="text-xs text-slate-500 ml-auto">Synthetic data &middot; auto-refreshes every 15s</span>
</div></header>
<main class="max-w-6xl mx-auto px-4 py-6 grid lg:grid-cols-5 gap-6">
  <section class="lg:col-span-3 space-y-4">
    <details class="bg-white rounded-lg shadow-sm border p-4"><summary class="cursor-pointer font-semibold text-[#0a66c2]">➕ Post a dummy job</summary>
      <form method="post" action="/jobs" class="grid md:grid-cols-2 gap-3 mt-4 text-sm">
        <label>Job ID<input name="job_id" required placeholder="JOB-009" class="mt-1 w-full border rounded px-2 py-1"></label>
        <label>Company<input name="company_name" required class="mt-1 w-full border rounded px-2 py-1"></label>
        <label>Role title<input name="role_title" required class="mt-1 w-full border rounded px-2 py-1"></label>
        <label>Location<input name="location" required class="mt-1 w-full border rounded px-2 py-1"></label>
        <label>Type<select name="job_type" class="mt-1 w-full border rounded px-2 py-1"><option>Internship</option><option>Full-Time</option></select></label>
        <label>Min CGPA<input name="min_cgpa_req" type="number" step="0.1" min="0" max="10" required class="mt-1 w-full border rounded px-2 py-1"></label>
        <label class="md:col-span-2">Required skills (comma-separated)<input name="required_skills" required class="mt-1 w-full border rounded px-2 py-1"></label>
        <label class="md:col-span-2">Description<textarea name="job_description" rows="3" required class="mt-1 w-full border rounded px-2 py-1"></textarea></label>
        <div class="md:col-span-2"><button class="bg-[#0a66c2] text-white rounded-full px-5 py-2">Post job</button></div>
      </form>{% if error %}<p class="text-red-600 mt-3 text-sm">{{ error }}</p>{% endif %}
    </details>
    <h2 class="font-semibold">Open jobs ({{ jobs|length }})</h2>
    {% for j in jobs %}
    <article class="bg-white rounded-lg shadow-sm border p-5">
      <div class="flex justify-between gap-3"><div>
        <h3 class="text-[#0a66c2] font-semibold text-lg">{{ j.role_title }}</h3>
        <p class="text-sm">{{ j.company_name }} &middot; {{ j.location }}</p></div>
        <div class="text-right text-xs text-slate-500">{{ j.job_id }}<br>{{ counts.get(j.job_id, 0) }} applicant(s)</div></div>
      <div class="flex gap-2 mt-2 text-xs"><span class="bg-slate-100 px-2 py-0.5 rounded-full">{{ j.job_type }}</span>
        <span class="bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">Min CGPA {{ j.min_cgpa_req }}</span></div>
      <p class="text-sm text-slate-600 mt-3">{{ j.job_description }}</p>
      <div class="flex flex-wrap gap-1.5 mt-3">{% for k in j.required_skills.split(',') %}<span class="bg-blue-50 text-[#0a66c2] text-xs px-2 py-0.5 rounded">{{ k.strip() }}</span>{% endfor %}</div>
    </article>
    {% else %}<p class="text-slate-500">No open jobs.</p>{% endfor %}
  </section>

  <aside class="lg:col-span-2 space-y-4">
    <h2 class="font-semibold">Incoming Recruiter Applications ({{ apps|length }})</h2>
    {% for a in apps %}
    <article class="bg-white rounded-lg shadow-sm border p-4">
      <div class="flex justify-between items-start"><div>
        <h3 class="font-semibold">{{ a.candidate_name }}</h3>
        <p class="text-xs text-slate-500">{{ a.candidate_roll_no }} &rarr; {{ a.job_id }} &middot; {{ a.role_title or 'Unknown job' }}</p></div>
        <span class="text-sm font-bold px-2.5 py-1 rounded-full {{ 'bg-emerald-100 text-emerald-800' if a.match_score >= 85 else 'bg-amber-100 text-amber-800' if a.match_score >= 70 else 'bg-rose-100 text-rose-800' }}">{{ a.match_score }}% match</span></div>
      <p class="text-sm mt-3 italic text-slate-600">&ldquo;{{ a.ai_tailored_pitch }}&rdquo;</p>
      <p class="text-xs text-slate-400 mt-2">Applied {{ a.applied_at }}</p>
    </article>
    {% else %}<p class="text-slate-500 text-sm">No applications yet. Submit one via the MCP server.</p>{% endfor %}
  </aside>
</main></body></html>""")


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def _render(error: str = "", code: int = 200) -> HTMLResponse:
    with _conn() as con:
        jobs = con.execute("SELECT * FROM job_postings WHERE status='OPEN' ORDER BY job_id").fetchall()
        apps = con.execute(
            "SELECT a.*, j.role_title FROM applications a LEFT JOIN job_postings j ON j.job_id = a.job_id "
            "ORDER BY a.applied_at DESC, a.app_id DESC").fetchall()
        counts = {r[0]: r[1] for r in con.execute("SELECT job_id, COUNT(*) FROM applications GROUP BY job_id")}
    return HTMLResponse(PAGE.render(jobs=jobs, apps=apps, counts=counts, error=error), status_code=code)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return _render()


@app.post("/jobs")
def create_job(job_id: str = Form(...), company_name: str = Form(...), role_title: str = Form(...),
               location: str = Form(...), job_type: str = Form(...), min_cgpa_req: float = Form(...),
               required_skills: str = Form(...), job_description: str = Form(...)):
    try:
        with _conn() as con:
            con.execute("INSERT INTO job_postings VALUES (?,?,?,?,?,?,?,?,'OPEN')",
                        (job_id.strip(), company_name.strip(), role_title.strip(), location.strip(),
                         job_type, min_cgpa_req, required_skills.strip(), job_description.strip()))
    except sqlite3.IntegrityError:
        return _render(error=f"Job ID {job_id} already exists.", code=409)
    return RedirectResponse("/", status_code=303)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002)
