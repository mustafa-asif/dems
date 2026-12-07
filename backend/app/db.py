import os

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

# prepare_threshold=None: Supabase's pooler (PgBouncer) can't keep prepared statements
pool = ConnectionPool(
    os.environ["DATABASE_URL"],
    min_size=1,
    max_size=5,
    kwargs={"row_factory": dict_row, "prepare_threshold": None},
    open=False,
)


def query(sql, params=()):
    """Run one statement in its own transaction; return the rows (empty list if none)."""
    with pool.connection() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else []
