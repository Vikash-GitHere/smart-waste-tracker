"""Database helpers: one SQLite connection per request, plus schema setup and seeding."""
import sqlite3

import click
from flask import current_app, g


def get_db():
    """Return the connection for the current request, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # rows behave like dictionaries
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables if they do not exist yet."""
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))
    db.commit()


SAMPLE_REPORTS = [
    ("Anna Nagar 2nd Avenue", "Plastic", "Plastic bottles piled near bus stop", "High", "Reported"),
    ("T. Nagar Pondy Bazaar", "Mixed", "Overflowing public bin", "Medium", "In Progress"),
    ("Velachery Main Road", "E-waste", "Old monitors dumped on footpath", "High", "Reported"),
    ("Adyar Gandhi Nagar", "Organic", "Vegetable waste near market", "Low", "Resolved"),
    ("Tambaram Railway Station", "Plastic", "Plastic covers blocking drain", "High", "In Progress"),
    ("Guindy Industrial Estate", "Hazardous", "Paint cans left open", "High", "Reported"),
    ("Anna Nagar 2nd Avenue", "Organic", "Garden waste not collected", "Medium", "Resolved"),
]


def seed_db():
    """Insert sample reports so the dashboard has data to show."""
    db = get_db()
    db.executemany(
        "INSERT INTO reports (location, waste_type, description, priority, status) "
        "VALUES (?, ?, ?, ?, ?)",
        SAMPLE_REPORTS,
    )
    db.commit()


@click.command("init-db")
def init_db_command():
    init_db()
    click.echo("Database initialised.")


@click.command("seed-db")
def seed_db_command():
    init_db()
    seed_db()
    click.echo(f"Inserted {len(SAMPLE_REPORTS)} sample reports.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)
