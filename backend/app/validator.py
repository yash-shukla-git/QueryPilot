import sqlglot
from sqlglot import exp

WRITE_NODES = (exp.Insert, exp.Update, exp.Delete, exp.Into, exp.Lock, exp.Command)
BLOCKED_FUNCTION_PREFIXES = ("pg_", "lo_", "dblink", "set_config")


def check_sql(sql):
    """Return an error message, or None if the SQL is a single safe SELECT."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        return f"SQL parse error: {e}"
    if len(statements) != 1:
        return "Exactly one SQL statement is allowed."
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        return "Only SELECT statements are allowed."
    if tree.find(*WRITE_NODES):
        return "Only read-only SELECT statements are allowed."
    for func in tree.find_all(exp.Anonymous):
        if func.name.lower().startswith(BLOCKED_FUNCTION_PREFIXES):
            return f"Function {func.name} is not allowed."
    return None
