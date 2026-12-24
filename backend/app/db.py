from datetime import date, datetime
from decimal import Decimal

import psycopg

from .config import ADMIN_DSN, MAX_ROWS, READONLY_DSN, TIMEOUT_MS


def admin():
    return psycopg.connect(ADMIN_DSN, autocommit=True)


def to_json(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def run_readonly(sql):
    # Wrapping enforces the row limit even when the generated SQL has its own LIMIT.
    wrapped = f"SELECT * FROM (\n{sql}\n) AS q LIMIT {MAX_ROWS}"
    with psycopg.connect(READONLY_DSN) as conn:
        # Set per session: pooled hosts reject startup options.
        conn.execute(f"SET statement_timeout = {TIMEOUT_MS}")
        cur = conn.execute(wrapped)
        columns = [d.name for d in cur.description]
        rows = [[to_json(v) for v in row] for row in cur.fetchall()]
    return columns, rows
