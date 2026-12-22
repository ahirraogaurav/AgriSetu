import sqlite3

from contextlib import closing
from django.conf import settings


DATABASE = (
    settings.BASE_DIR
    / "data"
    / "locations.sqlite3"
)


def fetch_options(query, parameters=()):

    if not DATABASE.exists():

        raise FileNotFoundError(
            "Run scripts/import_locations.py first."
        )

    with closing(
        sqlite3.connect(
            DATABASE.resolve().as_uri() + "?mode=ro",
            uri=True
        )
    ) as connection:

        rows = connection.execute(
            query, parameters
        ).fetchall()

    return [row[0] for row in rows]


def get_states():

    return fetch_options("""
        SELECT DISTINCT state
        FROM locations
        ORDER BY state COLLATE NOCASE
    """)


def get_districts(state):

    return fetch_options("""
        SELECT DISTINCT district
        FROM locations
        WHERE state = ?
        ORDER BY district COLLATE NOCASE
    """, (state,))


def get_villages(state, district):

    return fetch_options("""
        SELECT DISTINCT village
        FROM locations
        WHERE state = ?
        AND district = ?
        ORDER BY village COLLATE NOCASE
    """, (state, district))