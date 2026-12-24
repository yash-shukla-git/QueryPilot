from .db import admin, run_readonly
from .llm import embed

COLUMNS_SQL = """
SELECT c.table_name, obj_description(c.table_name::regclass) AS comment,
       string_agg(c.column_name || ' ' || c.data_type, ', ' ORDER BY c.ordinal_position) AS columns
FROM information_schema.columns c
WHERE c.table_schema = 'public' AND c.table_name <> 'schema_embeddings'
GROUP BY c.table_name
"""

CONSTRAINTS_SQL = """
SELECT conrelid::regclass::text, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace AND contype IN ('f', 'c')
"""


def describe_tables(conn):
    constraints = {}
    for table, definition in conn.execute(CONSTRAINTS_SQL):
        constraints.setdefault(table, []).append(definition)
    tables = {}
    for name, comment, columns in conn.execute(COLUMNS_SQL):
        lines = [f"Table {name}: {comment}", f"Columns: {columns}", *constraints.get(name, [])]
        tables[name] = "\n".join(lines)
    return tables


def vector_literal(values):
    return "[" + ",".join(str(v) for v in values) + "]"


def ensure_index():
    with admin() as conn:
        tables = describe_tables(conn)
        indexed = conn.execute("SELECT count(*) FROM schema_embeddings").fetchone()[0]
        if indexed == len(tables):
            return
        names = list(tables)
        vectors = embed([tables[n] for n in names], "RETRIEVAL_DOCUMENT")
        conn.execute("TRUNCATE schema_embeddings")
        for name, vector in zip(names, vectors):
            conn.execute(
                "INSERT INTO schema_embeddings VALUES (%s, %s, %s::vector)",
                (name, tables[name], vector_literal(vector)),
            )


def retrieve_tables(question, k):
    vector = embed([question], "RETRIEVAL_QUERY")[0]
    with admin() as conn:
        return conn.execute(
            "SELECT table_name, description FROM schema_embeddings ORDER BY embedding <=> %s::vector LIMIT %s",
            (vector_literal(vector), k),
        ).fetchall()


def dataset_preview(sample_rows=5):
    with admin() as conn:
        tables = [(name, comment) for name, comment, _ in conn.execute(COLUMNS_SQL + " ORDER BY c.table_name")]
    preview = []
    for name, comment in tables:
        # Sample rows go through the read-only role, like every other query shown to users.
        # A fixed pseudo-random sample: the first rows of a table are often unrepresentative.
        columns, rows = run_readonly(
            f"SELECT * FROM (SELECT * FROM {name} t ORDER BY md5(t::text) LIMIT {sample_rows}) s ORDER BY 1"
        )
        preview.append({"name": name, "description": comment, "columns": columns, "rows": rows})
    return preview
