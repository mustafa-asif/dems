"""
Set up the database: create tables, the admin account, and demo data.

Run from backend/:   python -m app.seed
Needs DATABASE_URL, ADMIN_USERNAME and ADMIN_PASSWORD (in .env or the environment).
Safe to re-run: tables are created only if missing, demo data is added only to empty tables,
and the admin password is reset to ADMIN_PASSWORD.
"""
import csv
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

import psycopg

from .auth import hash_password

BACKEND = Path(__file__).parent.parent
DATASET = BACKEND.parent / "ml" / "data" / "processed" / "disasters.csv"
PER_CATEGORY = 35  # newest events of each disaster type from the dataset
ACTIVE = 7         # the newest of those per type are marked Active, the rest Resolved

RESOURCES = [
    ("Drinking water", 50000, "litres"),
    ("Food packs", 8000, "packs"),
    ("Medical kits", 1200, "kits"),
    ("Tents", 600, "tents"),
    ("Blankets", 5000, "blankets"),
    ("Generators", 40, "units"),
]


def quake_severity(magnitude):
    m = float(magnitude)
    return "Critical" if m >= 8 else "High" if m >= 7 else "Medium"


def demo_incidents():
    with open(DATASET, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))  # sorted oldest -> newest
    for category in sorted({r["category"] for r in rows}):
        newest = [r for r in rows if r["category"] == category][-PER_CATEGORY:][::-1]
        for i, r in enumerate(newest):
            severity = quake_severity(r["magnitude"]) if category == "Earthquakes" else "Medium"
            yield (r["title"], category, severity, "Active" if i < ACTIVE else "Resolved",
                   float(r["latitude"]), float(r["longitude"]), r["date"])


def main():
    username, password = os.environ["ADMIN_USERNAME"], os.environ["ADMIN_PASSWORD"]
    with psycopg.connect(os.environ["DATABASE_URL"], prepare_threshold=None) as conn:
        conn.execute((BACKEND / "schema.sql").read_text(encoding="utf-8"))

        conn.execute(
            """insert into users (username, password_hash) values (%s, %s)
               on conflict (username) do update set password_hash = excluded.password_hash""",
            (username, hash_password(password)),
        )
        print(f"admin user: {username}")

        cur = conn.cursor()
        if conn.execute("select count(*) from resources").fetchone()[0] == 0:
            cur.executemany("insert into resources (name, quantity, unit) values (%s, %s, %s)", RESOURCES)
            print(f"resources: added {len(RESOURCES)}")
        if conn.execute("select count(*) from incidents").fetchone()[0] == 0:
            incidents = list(demo_incidents())
            cur.executemany(
                """insert into incidents (title, category, severity, status, latitude, longitude, occurred_on)
                   values (%s, %s, %s, %s, %s, %s, %s)""",
                incidents,
            )
            print(f"incidents: added {len(incidents)} from {DATASET.name}")


if __name__ == "__main__":
    main()
