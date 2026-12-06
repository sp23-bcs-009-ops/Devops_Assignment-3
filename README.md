# Assignment Submission Portal — Jenkins CI Pipeline

**Student:** Muhammad Mudassir (`SP23-BCS-009`)  
**Course:** CSC418 — DevOps for Cloud Computing (Assignment 3)

A Flask-based Assignment Submission Portal integrated with a Dockerized **Jenkins Controller–Agent** CI pipeline. Every GitHub push triggers automated `pytest` execution on the Jenkins Agent, generates a structured JSON test report, archives build artifacts in Jenkins, and sends the report to a local Flask receiver running on the host machine.

---

## Project Files

| File | Purpose |
|------|---------|
| `app.py` | Flask web portal (`/`, `/submissions`) |
| `templates/` | HTML templates (`index.html`, `submissions.html`) |
| `test_app.py` | Automated `pytest` suite (10 test cases including the 3 required cases) |
| `build_report.py` | Generates `report.json` from `junit.xml` and Jenkins metadata |
| `receiver.py` | Local Flask report receiver listening on `0.0.0.0:5001/report` |
| `Jenkinsfile` | Declarative Jenkins pipeline executed on `sp23-bcs-009-linux` |
| `requirements.txt` | Python dependencies (`flask`, `pytest`) |

---

## 1. Local Setup & Run (Application + Tests)

Requires **Python 3.10+** and **Git**.

```powershell
git clone https://github.com/sp23-bcs-009-ops/Devops_Assignment-3.git
cd Devops_Assignment-3
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # Windows PowerShell
# source .venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

### Run the Portal
```powershell
python app.py
```
Open `http://127.0.0.1:5000` in your browser (`http://127.0.0.1:5000/submissions` lists saved entries).

### Run Automated Tests
```powershell
pytest -v
```

---

## 2. Start the Local Flask Report Receiver (Host Machine)

Run the receiver **outside Docker** before triggering Jenkins builds:

```powershell
.\.venv\Scripts\python.exe receiver.py
```

- Binds to `0.0.0.0:5001`
- Accepts `POST /report` from the Jenkins Agent via `http://host.docker.internal:5001/report`
- Saves the latest report to `test-report.json` and per-build history to `reports/<build_number>-<status>.json`

---

## 3. Jenkins Controller & Agent Architecture (Docker)

All Docker and Jenkins resources follow the `sp23-bcs-009` naming convention:

| Component | Name |
|-----------|------|
| Docker network | `sp23-bcs-009-jenkins-network` |
| Controller container | `sp23-bcs-009-jenkins-controller` |
| Controller volume | `sp23-bcs-009-jenkins-home` |
| Agent container | `sp23-bcs-009-jenkins-agent` |
| Agent workspace volume | `sp23-bcs-009-agent-workspace` |
| Agent node & label | `sp23-bcs-009-linux` |
| Jenkins Pipeline job | `sp23-bcs-009-assignment-pipeline` |

### Docker Setup Overview
1. Create network and persistent volumes:
   ```powershell
   docker network create sp23-bcs-009-jenkins-network
   docker volume create sp23-bcs-009-jenkins-home
   docker volume create sp23-bcs-009-agent-workspace
   ```
2. Run Controller (with CPU/memory limits and `0` built-in executors configured in Jenkins UI):
   ```powershell
   docker run -d --name sp23-bcs-009-jenkins-controller `
     --network sp23-bcs-009-jenkins-network `
     -p 8080:8080 -p 50000:50000 `
     --cpus="1.5" --memory="1536m" `
     -v sp23-bcs-009-jenkins-home:/var/jenkins_home `
     jenkins/jenkins:lts
   ```
3. Run the Python-enabled Jenkins Agent container (`sp23-bcs-009-jenkins-agent`) with `--cpus="1.0" --memory="1024m"`, volume `sp23-bcs-009-agent-workspace:/home/jenkins/agent`, and `--add-host=host.docker.internal:host-gateway` so it can reach `http://host.docker.internal:5001/report`.

---

## 4. Jenkins Pipeline Stages (`Jenkinsfile`)

Configured with **SCM Polling** (`* * * * *`) on `sp23-bcs-009-assignment-pipeline`:

1. **Checkout** — Checks out the triggering GitHub revision.
2. **Environment Check** — Prints `JOB_NAME`, `BUILD_NUMBER`, `NODE_NAME`, and `python3 --version`.
3. **Install Dependencies** — Creates `.venv` and installs `requirements.txt`.
4. **Test** — Runs `pytest -v --junitxml=junit.xml` (marks build `FAILURE` on test failure while continuing to reporting stages).
5. **Generate Report** — Runs `build_report.py junit.xml report.json` with real pass/fail counts.
6. **Archive Artifacts** — Archives `report.json` and `junit.xml` in Jenkins.
7. **Send Report** — POSTs `report.json` to `http://host.docker.internal:5001/report`.
