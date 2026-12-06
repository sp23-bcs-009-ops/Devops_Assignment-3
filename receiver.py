"""Local Flask HTTP receiver for Jenkins CI test reports.

Runs on the host machine outside Docker, listens on 0.0.0.0:5001, and
accepts JSON test reports posted to http://host.docker.internal:5001/report.
Saves the latest report as test-report.json and keeps per-run copies in
reports/<build_id>-<status>.json.
"""
import hmac
import json
import os
from datetime import datetime

from flask import Flask, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_FILE = os.path.join(BASE_DIR, "test-report.json")
HISTORY_DIR = os.path.join(BASE_DIR, "reports")
PORT = int(os.environ.get("RECEIVER_PORT", "5001"))
HOST = os.environ.get("RECEIVER_HOST", "0.0.0.0")

TOKEN_FILE = os.path.join(BASE_DIR, ".report_token")
TOKEN = os.environ.get("REPORT_TOKEN", "")
if not TOKEN and os.path.exists(TOKEN_FILE):
    with open(TOKEN_FILE, encoding="utf-8") as f:
        TOKEN = f.read().strip()

app = Flask(__name__)


@app.get("/")
@app.get("/report")
def health():
    return jsonify({"message": "Receiver is running. POST test reports to /report."}), 200


@app.post("/report")
def receive_report():
    if TOKEN and not hmac.compare_digest(request.headers.get("X-Report-Token", ""), TOKEN):
        return jsonify({"message": "Invalid or missing token."}), 401

    report = request.get_json(silent=True)
    if not isinstance(report, dict) or "tests" not in report:
        return jsonify({"message": "JSON body is missing or not a test report."}), 400

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    os.makedirs(HISTORY_DIR, exist_ok=True)
    raw_id = report.get("build_number") or report.get("run_id") or "unknown"
    build_id = "".join(c for c in str(raw_id) if c.isalnum()) or "unknown"
    status = "passed" if report.get("status") == "passed" else "failed"
    history_path = os.path.join(HISTORY_DIR, f"{build_id}-{status}.json")
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    s = report.get("summary", {})
    print(
        f"[{datetime.now():%H:%M:%S}] Report saved: {status.upper()} | "
        f"job {report.get('job_name', report.get('repository', 'local'))} | "
        f"build #{build_id} | commit {str(report.get('commit_sha', ''))[:7]} | "
        f"{s.get('passed')}/{s.get('total')} passed, {s.get('failed')} failed",
        flush=True,
    )
    return jsonify({"message": "Report saved.", "status": status, "file": REPORT_FILE}), 200


if __name__ == "__main__":
    print(f"Flask report receiver listening on http://{HOST}:{PORT}/report", flush=True)
    print("Token check:", "ON" if TOKEN else "OFF (set REPORT_TOKEN to enable)", flush=True)
    print(f"Reports will be saved to {REPORT_FILE}", flush=True)
    app.run(host=HOST, port=PORT, debug=False)
