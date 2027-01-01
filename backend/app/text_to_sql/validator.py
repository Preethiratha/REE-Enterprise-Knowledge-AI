from typing import Tuple
import sqlglot
from sqlglot import exp

APPROVED_TABLES = {
    "departments",
    "employees",
    "projects",
    "customers",
    "sales",
    "expenses",
    "project_assignments",
}

FORBIDDEN_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
)


def validate_readonly_sql(sql: str) -> Tuple[bool, str, str]:
    """
    Validate that SQL is a single read-only SELECT against approved analytics.* tables.
    Returns (is_valid, sanitized_sql, reason).
    """
    cleaned = sql.strip().rstrip(";")
    if not cleaned:
        return False, "", "Empty SQL query."

    if ";" in cleaned:
        return False, "", "Multiple SQL statements are not allowed."

    try:
        parsed = sqlglot.parse(cleaned, read="postgres")
    except Exception as exc:
        return False, "", f"SQL parse error: {exc}"

    if len(parsed) != 1 or parsed[0] is None:
        return False, "", "Exactly one SELECT statement is required."

    tree = parsed[0]
    if not isinstance(tree, exp.Select):
        return False, "", "Only SELECT queries are permitted."

    for node in tree.walk():
        if isinstance(node, FORBIDDEN_EXPRESSIONS):
            return False, "", f"Forbidden SQL operation: {type(node).__name__}"

    # Verify all referenced tables are in APPROVED_TABLES
    for table in tree.find_all(exp.Table):
        tname = table.name.lower()
        if tname not in APPROVED_TABLES:
            return False, "", f"Access to table '{tname}' is not permitted."

    # Enforce LIMIT 100 if no LIMIT is present
    if tree.args.get("limit") is None:
        cleaned = f"{cleaned} LIMIT 100"

    return True, cleaned, "Approved"
