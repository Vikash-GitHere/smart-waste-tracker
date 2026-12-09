"""Smart Waste Tracker - a Flask + SQL web app for reporting and tracking waste issues.

Run locally:
    pip install -r requirements.txt
    flask --app app seed-db      # optional: add sample data
    flask --app app run --debug
"""
import os

from flask import Flask, abort, jsonify, render_template, request

import db

WASTE_TYPES = ["Plastic", "Organic", "E-waste", "Hazardous", "Mixed"]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Reported", "In Progress", "Resolved"]


# ---------------------------------------------------------------- validation
def validate_report(data, partial=False):
    """Check incoming JSON. Returns (clean_data, errors)."""
    errors = {}
    clean = {}

    if not partial or "location" in data:
        location = str(data.get("location", "")).strip()
        if not location:
            errors["location"] = "Location is required."
        elif len(location) > 120:
            errors["location"] = "Location must be 120 characters or fewer."
        clean["location"] = location

    if not partial or "waste_type" in data:
        if data.get("waste_type") not in WASTE_TYPES:
            errors["waste_type"] = f"Waste type must be one of: {', '.join(WASTE_TYPES)}."
        clean["waste_type"] = data.get("waste_type")

    if "description" in data:
        description = str(data.get("description") or "").strip()
        if len(description) > 500:
            errors["description"] = "Description must be 500 characters or fewer."
        clean["description"] = description

    if "priority" in data or not partial:
        priority = data.get("priority", "Medium")
        if priority not in PRIORITIES:
            errors["priority"] = f"Priority must be one of: {', '.join(PRIORITIES)}."
        clean["priority"] = priority

    if "status" in data:
        if data.get("status") not in STATUSES:
            errors["status"] = f"Status must be one of: {', '.join(STATUSES)}."
        clean["status"] = data.get("status")

    return clean, errors


# ---------------------------------------------------------------- queries
def fetch_report(report_id):
    row = db.get_db().execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if row is None:
        abort(404, description="Report not found.")
    return dict(row)


def get_stats():
    """Aggregate figures for the dashboard, computed with SQL GROUP BY queries."""
    conn = db.get_db()

    totals = conn.execute(
        """
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved,
               SUM(CASE WHEN priority = 'High' AND status <> 'Resolved' THEN 1 ELSE 0 END) AS open_high
        FROM reports
        """
    ).fetchone()

    by_status = conn.execute(
        "SELECT status, COUNT(*) AS total FROM reports GROUP BY status"
    ).fetchall()

    by_type = conn.execute(
        "SELECT waste_type, COUNT(*) AS total FROM reports "
        "GROUP BY waste_type ORDER BY total DESC, waste_type"
    ).fetchall()

    hotspots = conn.execute(
        """
        SELECT location, COUNT(*) AS total
        FROM reports
        WHERE status <> 'Resolved'
        GROUP BY location
        ORDER BY total DESC, location
        LIMIT 5
        """
    ).fetchall()

    total = totals["total"]
    resolved = totals["resolved"] or 0
    status_counts = {s: 0 for s in STATUSES}
    status_counts.update({r["status"]: r["total"] for r in by_status})

    return {
        "total": total,
        "resolved": resolved,
        "open_high_priority": totals["open_high"] or 0,
        "resolution_rate": round(resolved * 100 / total, 1) if total else 0.0,
        "by_status": status_counts,
        "by_waste_type": {r["waste_type"]: r["total"] for r in by_type},
        "hotspots": [dict(r) for r in hotspots],
    }


# ---------------------------------------------------------------- app factory
def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.root_path, "waste.db")),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    with app.app_context():
        db.init_db()

    # ---------- pages
    @app.get("/")
    def index():
        return render_template(
            "index.html", waste_types=WASTE_TYPES, priorities=PRIORITIES, statuses=STATUSES
        )

    @app.get("/dashboard")
    def dashboard():
        return render_template("dashboard.html", stats=get_stats(), statuses=STATUSES)

    # ---------- REST API
    @app.get("/api/reports")
    def list_reports():
        sql = "SELECT * FROM reports WHERE 1 = 1"
        params = []
        status = request.args.get("status")
        waste_type = request.args.get("waste_type")
        if status:
            sql += " AND status = ?"
            params.append(status)
        if waste_type:
            sql += " AND waste_type = ?"
            params.append(waste_type)
        # High priority first, then newest first
        sql += (" ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,"
                " created_at DESC, id DESC")
        rows = db.get_db().execute(sql, params).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.post("/api/reports")
    def create_report():
        data, errors = validate_report(request.get_json(silent=True) or {})
        if errors:
            return jsonify({"errors": errors}), 400
        conn = db.get_db()
        cur = conn.execute(
            "INSERT INTO reports (location, waste_type, description, priority) VALUES (?, ?, ?, ?)",
            (data["location"], data["waste_type"], data.get("description", ""), data["priority"]),
        )
        conn.commit()
        return jsonify(fetch_report(cur.lastrowid)), 201

    @app.get("/api/reports/<int:report_id>")
    def get_report(report_id):
        return jsonify(fetch_report(report_id))

    @app.patch("/api/reports/<int:report_id>")
    def update_report(report_id):
        fetch_report(report_id)  # 404 if missing
        data, errors = validate_report(request.get_json(silent=True) or {}, partial=True)
        if errors:
            return jsonify({"errors": errors}), 400
        if not data:
            return jsonify({"errors": {"body": "Nothing to update."}}), 400

        # Column names come from our own validated keys, never from user input
        assignments = ", ".join(f"{column} = ?" for column in data)
        conn = db.get_db()
        conn.execute(
            f"UPDATE reports SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (*data.values(), report_id),
        )
        conn.commit()
        return jsonify(fetch_report(report_id))

    @app.delete("/api/reports/<int:report_id>")
    def delete_report(report_id):
        fetch_report(report_id)
        conn = db.get_db()
        conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
        conn.commit()
        return "", 204

    @app.get("/api/stats")
    def stats():
        return jsonify(get_stats())

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": error.description}), 404
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
