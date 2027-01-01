from app.text_to_sql.validator import validate_readonly_sql


def test_valid_select_query_gets_limit():
    ok, sql, reason = validate_readonly_sql("SELECT name, budget FROM analytics.departments")
    assert ok is True
    assert "LIMIT 100" in sql
    assert reason == "Approved"


def test_rejects_write_operations():
    for bad in [
        "DELETE FROM analytics.employees",
        "DROP TABLE analytics.departments",
        "INSERT INTO analytics.departments (name, budget, location) VALUES ('X', 1, 'Y')",
        "UPDATE analytics.employees SET salary = 0",
    ]:
        ok, _, _ = validate_readonly_sql(bad)
        assert ok is False


def test_rejects_multiple_statements():
    ok, _, reason = validate_readonly_sql("SELECT * FROM analytics.departments; DROP TABLE analytics.employees;")
    assert ok is False
    assert "Multiple" in reason


def test_rejects_unapproved_table():
    ok, _, reason = validate_readonly_sql("SELECT * FROM public.profiles")
    assert ok is False
    assert "not permitted" in reason
