# Multi-Server MCP Demo: Institute Portal + Job Portal

Two fully synthetic platforms, each with its own SQLite DB, web dashboard and MCP server.
The servers never touch each other's database; **the AI client orchestrates across both**.

| Platform | DB | Web UI | MCP server |
|---|---|---|---|
| Dummy Institute Portal | `institute.db` | http://localhost:8001 | `institute_mcp.py` (`DummyInstitutePortal`) |
| Dummy Job Portal | `job_portal.db` | http://localhost:8002 | `job_portal_mcp.py` (`DummyJobPortal`) |

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python seed_databases.py          # add --reset to wipe and re-seed
.venv\Scripts\python run_all.py                 # starts both dashboards (Ctrl+C to stop)
```

`requirements.txt` pins `mcp[cli]<2` because mcp 2.x renamed `FastMCP` to `MCPServer`.

## Transport: the MCP servers run over HTTP

Both MCP servers end with `mcp.run(transport="streamable-http")`, so they run as standalone
HTTP servers. They are **not** launched by the client; start them yourself and keep them running:

| Server | Command | Endpoint |
|---|---|---|
| Institute | `.venv\Scripts\python institute_mcp.py` | `http://localhost:9001/mcp` |
| Job portal | `.venv\Scripts\python job_portal_mcp.py` | `http://localhost:9002/mcp` |

(The web dashboards use ports 8001/8002; the MCP servers use 9001/9002, so they don't clash.)

The servers disable the library's DNS-rebinding Host-header check
(`TransportSecuritySettings(enable_dns_rebinding_protection=False)`) so requests arriving through a
tunnel are accepted. Without this, a tunnel returns `421 Invalid Host header`.

> **stdio mode:** [mcp_config.json](mcp_config.json) and `.mcp.json` launch the servers over stdio
> (the client spawns them). That only works if the last line of each MCP file is plain `mcp.run()`.
> With the HTTP setting above, stdio clients (desktop apps that launch servers by command) and
> `mcp dev` will not work. Switch the last line back to `mcp.run()` to use them.

## Use from cloud AI chat apps via a tunnel

Websites can't reach `localhost`, so expose each server with a public HTTPS tunnel. You need four
terminals running: two servers and two tunnels.

```powershell
# 1. servers (one terminal each)
.venv\Scripts\python institute_mcp.py
.venv\Scripts\python job_portal_mcp.py

# 2. tunnels (one terminal each; install once with: winget install Cloudflare.cloudflared)
cloudflared tunnel --url http://localhost:9001
cloudflared tunnel --url http://localhost:9002
```

Each tunnel prints a URL like `https://random-words.trycloudflare.com`. Your MCP endpoint is that URL
**plus `/mcp`**. Then add each one as a custom connector:

- **Custom connectors (paid plans):** Settings -> Connectors -> Add custom connector. Name `institute` /
  `job-portal`, paste the `/mcp` URL.
- **ChatGPT:** Settings -> Connectors -> Advanced -> Developer mode, then add each URL (supported plans only).
- **Gemini:** the website has no custom MCP connector. Use the Gemini CLI or API instead.

Open a new chat, enable both connectors, and use the example prompts below.

Caveats:

- Free quick-tunnel URLs **change every time cloudflared restarts**; update the connector URLs afterwards.
- The laptop, both servers and both tunnels must stay running.
- **No authentication.** Anyone with a tunnel URL can call every tool, including the ones that write
  data (`update_placement_status`, `submit_candidate_application`). Keep the URLs private and close
  the tunnels (Ctrl+C) when finished.
- If a tunnel fails with `lookup api.trycloudflare.com: no such host`, it's a transient DNS issue;
  retry, or set the adapter's DNS to `1.1.1.1` / `8.8.8.8`.

## Connect to a local MCP client (stdio mode)

Requires the stdio switch described above (`mcp.run()` as the last line of each MCP file).
Copy the contents of [mcp_config.json](mcp_config.json) into your client's config
(e.g. a desktop client's MCP config file). Replace `<PROJECT_DIR>` with the absolute path to this project.
Restart the client afterwards.

## Test with the MCP Inspector

Stdio mode only (see above):

```powershell
.venv\Scripts\mcp dev institute_mcp.py
.venv\Scripts\mcp dev job_portal_mcp.py
```

Open the printed Inspector URL, then try the tools and resources (`institute://summary`, `portal://stats`).

## Tools

**Institute:** `get_student_profile`, `search_students`, `update_placement_status`, resource `institute://summary`
**Job portal:** `list_open_jobs`, `get_job_details`, `submit_candidate_application`, resource `portal://stats`

## Example cross-server prompts

1. "List all open jobs on the job portal. For each, find the best-matching students at the institute (respect the CGPA cutoff and required skills), and show a ranking."
2. "Find the top robotics candidate for JOB-002. Fetch her profile, write a tailored pitch, submit the application to the job portal, then set her institute placement status to `Applied`."
3. "Look at the applicants already on JOB-003 and JOB-004, then find other eligible students who haven't applied and apply the top match for each job."
4. "Read `institute://summary` and `portal://stats`, then tell me which skills are in demand but scarce in the cohort."

After each, refresh http://localhost:8002 to see applications appear live, and http://localhost:8001 for status changes.

## Notes

- All data is synthetic. `python seed_databases.py --reset` restores the original state at any time.
- Duplicate `(job_id, roll_no)` applications are rejected by the MCP tool and by a DB `UNIQUE` constraint.
