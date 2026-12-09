# ♻️ Smart Waste Tracker

A web application built with **Python (Flask)** and **SQL** that lets citizens report waste issues in their area and helps municipal teams track them from *Reported* to *Resolved*.

It extends the idea of my Smart Waste Management hackathon project (SRM Next Gen AI Club) with a Python backend, a SQL database and a REST API.

## Screenshots

![Reports page](docs/reports.png)
![Dashboard](docs/dashboard.png)

## Features

- **Report waste issues**: location, waste type (Plastic, Organic, E-waste, Hazardous, Mixed), priority and description
- **Track status**: move each report through *Reported → In Progress → Resolved*
- **Filter** reports by status and waste type
- **Dashboard** with total reports, resolution rate, open high-priority issues, breakdowns by status and type, and the top open hotspots
- **REST API** with JSON responses and input validation
- **Automated tests** with pytest

## Tech stack

| Layer      | Technology |
|------------|------------|
| Backend    | Python 3, Flask |
| Database   | SQLite with plain SQL: `CREATE TABLE` with `CHECK` constraints, indexes, `GROUP BY`, `CASE`, parameterised queries |
| Front end  | HTML5, CSS3 (Grid, Flexbox, media queries), JavaScript (`fetch` API, DOM) |
| Testing    | pytest |
| Deployment | Gunicorn (Render or any cloud host) |

## Project structure

```
smart-waste-tracker/
├── app.py            # Flask app: page routes, REST API, validation, SQL queries
├── db.py             # Database connection, schema setup, sample data
├── schema.sql        # Table definition
├── templates/        # Jinja2 HTML templates
├── static/           # CSS and JavaScript
├── tests/            # pytest tests
└── requirements.txt
```

## Run locally

```bash
git clone https://github.com/<your-username>/smart-waste-tracker.git
cd smart-waste-tracker
python -m venv venv
venv\Scripts\activate          # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt

flask --app app seed-db          # optional: load sample data
flask --app app run --debug      # open http://127.0.0.1:5000
```

Run the tests:

```bash
pytest -v
```

## REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET    | `/api/reports?status=&waste_type=` | List reports (optional filters) |
| POST   | `/api/reports` | Create a report |
| GET    | `/api/reports/<id>` | Get one report |
| PATCH  | `/api/reports/<id>` | Update status, priority or other fields |
| DELETE | `/api/reports/<id>` | Delete a report |
| GET    | `/api/stats` | Dashboard statistics |

Example:

```bash
curl -X POST http://127.0.0.1:5000/api/reports \
  -H "Content-Type: application/json" \
  -d '{"location": "Velachery Main Road", "waste_type": "Plastic", "priority": "High"}'
```

## Example SQL used

```sql
-- Resolution figures in one query
SELECT COUNT(*) AS total,
       SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) AS resolved
FROM reports;

-- Locations with the most open issues
SELECT location, COUNT(*) AS total
FROM reports
WHERE status <> 'Resolved'
GROUP BY location
ORDER BY total DESC
LIMIT 5;
```

## Deploy (free) on Render

1. Push this repository to GitHub.
2. On [render.com](https://render.com), choose **New → Web Service** and connect the repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`

On Render's free plan the SQLite file is reset whenever the service restarts. That's fine for a demo. For permanent data, switch to a managed database such as PostgreSQL or AWS RDS.

## Author

**Vikash M**: B.Tech Computer Science, SRM Institute of Science & Technology
