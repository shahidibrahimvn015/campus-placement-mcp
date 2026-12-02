"""Seed both databases if missing, then launch both dashboards in parallel (Ctrl+C to stop)."""
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent


def main() -> None:
    if not (BASE / "institute.db").exists() or not (BASE / "job_portal.db").exists():
        subprocess.run([sys.executable, str(BASE / "seed_databases.py")], check=True, cwd=BASE)
    procs = [subprocess.Popen([sys.executable, str(BASE / script)], cwd=BASE)
             for script in ("institute_web.py", "job_portal_web.py")]
    print("Institute Portal: http://localhost:8001\nJob Portal:       http://localhost:8002\nCtrl+C to stop.")
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(1)
        print("A dashboard exited unexpectedly; shutting down.")
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
