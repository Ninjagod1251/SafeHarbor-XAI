"""Flask API for the dashboard.  Owner: app person.

    python app/server.py            # http://127.0.0.1:5001  (5000 is AirPlay on macOS)

    POST /api/check     multipart "files" (C-CDA .xml), or JSON {"record": {...}}
                        for a fictional record typed into the form
    POST /api/explain   JSON finding (one item of "findings") -> explanation
    GET  /api/demo      the planted test patients
    GET  /              the built React dashboard (app/web/dist), if built
"""
from __future__ import annotations

import os
import sys
import tempfile
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from safeharbor.ccda import find_xml, parse_ccda  # noqa: E402
from safeharbor.engine import KBError, check  # noqa: E402
from safeharbor.facts import Record, age_on, patient_id  # noqa: E402
from safeharbor.llm import explain  # noqa: E402

DIST = ROOT / "app" / "web" / "dist"
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024


def record_from_form(form: dict) -> Record:
    """A typed-in fictional patient -> Record (same field names as the parser)."""
    rec = Record(patient_id(form.get("id") or "form"), source="form")
    for name in ("name", "street", "city", "state", "zip", "phone", "email", "ssn", "birth_date"):
        rec.add(name, (form.get(name) or "").strip())
    for dx in (form.get("diagnoses") or "").split(","):
        rec.add("diagnosis", dx.strip())
    for day in (form.get("encounter_dates") or "").split(","):
        rec.add("encounter_date", day.strip())
    birth = (form.get("birth_date") or "").strip()
    if len(birth) == 10:
        on = date.fromisoformat(form.get("record_date") or date.today().isoformat())
        rec.add("age", age_on(date.fromisoformat(birth), on))
    return rec


def run(records: list[Record]):
    try:
        return jsonify({"patients": check(records)})
    except KBError as e:
        return jsonify({"error": str(e)}), 500


@app.post("/api/check")
def api_check():
    if request.is_json:
        try:
            record = record_from_form(request.get_json().get("record", {}))
        except ValueError as e:          # e.g. a birth date that isn't YYYY-MM-DD
            return jsonify({"error": f"bad input: {e}"}), 400
        return run([record])
    records, errors = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for upload in request.files.getlist("files"):
            path = Path(tmp) / Path(upload.filename or "upload.xml").name
            upload.save(path)
            try:
                records.append(parse_ccda(path))
            except Exception as e:
                errors.append(f"{path.name}: {e}")
    if not records:
        return jsonify({"error": "no readable C-CDA files", "details": errors}), 400
    return run(records)


@app.get("/api/demo")
def api_demo():
    return run([parse_ccda(f) for f in find_xml([str(ROOT / "data" / "planted" / "xml")])])


@app.post("/api/explain")
def api_explain():
    return jsonify(explain(request.get_json()))


@app.get("/")
@app.get("/<path:path>")
def dashboard(path: str = "index.html"):
    if not DIST.exists():
        return ("Dashboard not built. Run: cd app/web && npm install && npm run build "
                "(or use npm run dev for live reload)"), 404
    return send_from_directory(DIST, path if (DIST / path).is_file() else "index.html")


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5001)), debug=True)
