"""Create and populate the two isolated dummy SQLite databases.

Usage:
    python seed_databases.py            # create + seed only if a DB is missing/empty
    python seed_databases.py --reset    # wipe both DBs and re-seed

All data is entirely synthetic.
"""
import argparse
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
INSTITUTE_DB = BASE / "institute.db"
JOB_DB = BASE / "job_portal.db"

STUDENTS = [
    ("INST-2026-001", "Aarav Mehta", "Computer Science", 9.6, 2026,
     "Python, PyTorch, LLMs, RAG, FastAPI, Docker",
     "Built a retrieval-augmented chatbot for campus FAQs. Won 1st place at the NeuralForge AI hackathon. Interned at Lumina AI Labs fine-tuning small language models.",
     "Seeking"),
    ("INST-2026-002", "Diya Nair", "Robotics & Automation", 9.2, 2026,
     "Python, ROS 2, OpenCV, C++, Linux, SLAM",
     "Developed an autonomous warehouse rover using ROS 2 Nav2 and LiDAR SLAM. Finalist at RoboSprint 2025. Interned at Kinetix Robotics on perception pipelines.",
     "Seeking"),
    ("INST-2026-003", "Rohan Kulkarni", "Electrical Engineering", 8.4, 2026,
     "C, Embedded C, STM32, RTOS, PCB Design, I2C, SPI",
     "Designed a low-power BLE sensor node on STM32 with FreeRTOS. Shipped a custom 4-layer PCB for a drone flight controller. Summer internship at VoltEdge Systems in firmware.",
     "Seeking"),
    ("INST-2026-004", "Sana Iqbal", "Computer Science", 8.9, 2026,
     "React, TypeScript, Node.js, PostgreSQL, GraphQL, Tailwind",
     "Built a full-stack campus event platform used by 2,000 students. Hackathon winner at CodeCascade. Interned as a web engineer at Brightpath Labs.",
     "Seeking"),
    ("INST-2026-005", "Kabir Singh", "Engineering Design", 7.8, 2026,
     "SolidWorks, CATIA, ANSYS, GD&T, 3D Printing, CAD",
     "Designed a lightweight gimbal bracket optimized via topology optimization in ANSYS. Led the university Formula Student chassis team. Interned at Forge Dynamics in product design.",
     "Seeking"),
    ("INST-2026-006", "Meera Joshi", "Computer Science", 9.4, 2026,
     "Python, LLMs, LangChain, Prompt Engineering, Vector DBs, NLP",
     "Created a multi-agent research assistant using LangChain and vector search. Published a workshop paper on low-resource summarization. Interned at Synapse AI.",
     "Seeking"),
    ("INST-2026-007", "Vikram Rao", "Robotics & Automation", 8.1, 2026,
     "C++, ROS 2, Gazebo, PID Control, Python, MATLAB",
     "Implemented model-predictive control for a 6-DoF robotic arm in simulation. Participated in the National Drone Challenge. Interned at AutoMate Industrial on PLC-robot integration.",
     "Seeking"),
    ("INST-2026-008", "Ananya Desai", "Electrical Engineering", 9.0, 2027,
     "Verilog, FPGA, Embedded C, Python, Signal Processing, MATLAB",
     "Built an FPGA-based real-time audio filter on a Xilinx board. Runner-up at HardwareHack 2025. Research intern at the institute's DSP lab.",
     "Seeking"),
    ("INST-2026-009", "Arjun Pillai", "Computer Science", 7.2, 2026,
     "Java, Spring Boot, MySQL, REST APIs, Git",
     "Developed a library management system with Spring Boot. Took part in two college hackathons. Short internship at a local IT services firm.",
     "Seeking"),
    ("INST-2026-010", "Ishita Banerjee", "Computer Science", 8.6, 2026,
     "Python, Computer Vision, OpenCV, PyTorch, YOLO, Edge AI, Jetson",
     "Built a real-time defect detection system with YOLO on NVIDIA Jetson. Third place at VisionX Hack. Interned at OptiSight Technologies.",
     "Seeking"),
    ("INST-2026-011", "Dev Malhotra", "Engineering Design", 8.3, 2027,
     "Fusion 360, SolidWorks, Python, CAD, Generative Design, 3D Printing",
     "Designed a modular exoskeleton glove using generative design. Won the Innovate Mechanical design contest. Interned at Axiom Prototyping.",
     "Seeking"),
    ("INST-2026-012", "Tanvi Chopra", "Robotics & Automation", 9.5, 2026,
     "Python, ROS 2, Reinforcement Learning, PyTorch, Isaac Sim, C++, Linux",
     "Trained quadruped locomotion policies in Isaac Sim with PPO. Co-authored a sim-to-real transfer paper. Interned at Kinetix Robotics on RL research.",
     "Seeking"),
    ("INST-2026-013", "Harsh Vardhan", "Electrical Engineering", 7.0, 2026,
     "Embedded C, Arduino, Raspberry Pi, Python, IoT, MQTT",
     "Built a smart-agriculture IoT system with MQTT and Raspberry Pi. Participated in the Smart India Hackathon. Interned with a solar installation startup.",
     "Seeking"),
    ("INST-2026-014", "Priya Raman", "Computer Science", 9.1, 2026,
     "Python, Go, Kubernetes, AWS, Terraform, Docker, FastAPI",
     "Built a multi-tenant deployment platform on Kubernetes. Open-source contributor to a CNCF project. Interned as a cloud/DevOps engineer at Cumulus Systems.",
     "Seeking"),
    ("INST-2026-015", "Neil Fernandes", "Engineering Design", 8.8, 2026,
     "SolidWorks, CAD, FEA, Python, ROS 2, Robotics Mechanical Design",
     "Designed the mechanical structure for a multi-terrain rover with custom suspension. Hackathon winner at MechaThon. Interned at Kinetix Robotics in mechanical design.",
     "Seeking"),
]

JOBS = [
    ("JOB-001", "NovaMind AI", "LLM Engineer Intern", "Bengaluru, India", "Internship", 8.5,
     "Python, LLMs, PyTorch, RAG, Prompt Engineering",
     "Work with our applied research team to fine-tune and evaluate LLMs for enterprise assistants. You will build RAG pipelines and evaluation harnesses.", "OPEN"),
    ("JOB-002", "Kinetix Robotics", "Robotics Software Engineer", "Pune, India", "Full-Time", 8.5,
     "ROS 2, C++, Python, SLAM, Linux",
     "Own navigation and perception modules for our fleet of warehouse AMRs. Deploy ROS 2 Nav2 stacks to production robots.", "OPEN"),
    ("JOB-003", "VoltEdge Systems", "Firmware Engineer", "Hyderabad, India", "Full-Time", 7.5,
     "Embedded C, STM32, RTOS, I2C, SPI",
     "Develop real-time firmware for industrial power electronics. Bring-up boards, write drivers, and debug on hardware.", "OPEN"),
    ("JOB-004", "Brightpath Labs", "Full-Stack Developer", "Remote", "Full-Time", 8.0,
     "React, TypeScript, Node.js, PostgreSQL",
     "Build customer-facing dashboards and APIs for our SaaS product. Ship features end-to-end in a small, fast team.", "OPEN"),
    ("JOB-005", "Axiom Prototyping", "Mechanical Design Intern", "Chennai, India", "Internship", 7.5,
     "SolidWorks, CAD, 3D Printing, GD&T",
     "Support rapid prototyping of consumer hardware. Create CAD models, drawings and iterate with the 3D printing lab.", "OPEN"),
    ("JOB-006", "OptiSight Technologies", "Computer Vision Engineer", "Bengaluru, India", "Full-Time", 8.5,
     "Python, OpenCV, PyTorch, YOLO, Edge AI",
     "Deploy real-time vision models on edge devices for industrial inspection. Optimize inference for Jetson-class hardware.", "OPEN"),
    ("JOB-007", "Cumulus Systems", "Cloud Platform Intern", "Remote", "Internship", 8.0,
     "Python, Docker, Kubernetes, AWS, Terraform",
     "Help build internal developer platform tooling. Automate infrastructure with Terraform and operate Kubernetes clusters.", "OPEN"),
    ("JOB-008", "Helix Autonomy", "Reinforcement Learning Researcher", "Mumbai, India", "Full-Time", 9.0,
     "Python, PyTorch, Reinforcement Learning, ROS 2, Isaac Sim",
     "Research and ship RL-based control policies for legged and mobile robots, with a focus on sim-to-real transfer.", "OPEN"),
]

APPLICATIONS = [
    ("JOB-003", "INST-2026-003", "Rohan Kulkarni", 92,
     "Rohan's hands-on STM32 + FreeRTOS experience and a custom flight-controller PCB make him an immediate fit for VoltEdge's firmware work.",
     "2026-11-02 10:15:00"),
    ("JOB-004", "INST-2026-004", "Sana Iqbal", 88,
     "Sana has shipped a React/TypeScript/PostgreSQL platform serving 2,000 users and has prior web engineering internship experience.",
     "2026-11-03 14:40:00"),
]


def seed_institute(path: Path = INSTITUTE_DB) -> None:
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            roll_no TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            cgpa REAL NOT NULL,
            graduation_year INTEGER NOT NULL,
            skills TEXT NOT NULL,
            projects_summary TEXT NOT NULL,
            placement_status TEXT DEFAULT 'Seeking'
        );
        """
    )
    if con.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        con.executemany("INSERT INTO students VALUES (?,?,?,?,?,?,?,?)", STUDENTS)
    con.commit()
    con.close()


def seed_job_portal(path: Path = JOB_DB) -> None:
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS job_postings (
            job_id TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            role_title TEXT NOT NULL,
            location TEXT NOT NULL,
            job_type TEXT NOT NULL,
            min_cgpa_req REAL NOT NULL,
            required_skills TEXT NOT NULL,
            job_description TEXT NOT NULL,
            status TEXT DEFAULT 'OPEN'
        );
        CREATE TABLE IF NOT EXISTS applications (
            app_id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL,
            candidate_roll_no TEXT NOT NULL,
            candidate_name TEXT NOT NULL,
            match_score INTEGER NOT NULL,
            ai_tailored_pitch TEXT NOT NULL,
            applied_at TEXT NOT NULL,
            UNIQUE (job_id, candidate_roll_no)
        );
        """
    )
    if con.execute("SELECT COUNT(*) FROM job_postings").fetchone()[0] == 0:
        con.executemany("INSERT INTO job_postings VALUES (?,?,?,?,?,?,?,?,?)", JOBS)
        con.executemany(
            "INSERT INTO applications (job_id, candidate_roll_no, candidate_name, match_score, ai_tailored_pitch, applied_at) VALUES (?,?,?,?,?,?)",
            APPLICATIONS,
        )
    con.commit()
    con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed dummy institute and job portal databases.")
    parser.add_argument("--reset", action="store_true", help="Delete both databases and re-seed.")
    args = parser.parse_args()
    if args.reset:
        for p in (INSTITUTE_DB, JOB_DB):
            p.unlink(missing_ok=True)
        print("Removed existing databases.")
    seed_institute()
    seed_job_portal()
    print(f"Seeded {INSTITUTE_DB.name} ({len(STUDENTS)} students) and {JOB_DB.name} ({len(JOBS)} jobs).")


if __name__ == "__main__":
    main()
