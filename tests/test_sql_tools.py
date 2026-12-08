"""Safety and results of the SQL tools, against the database of the Données
demo (skipped when it cannot be reached).

    uv run pytest
"""

import psycopg
import pytest

from demo_ia_locale.config import reader_conninfo
from demo_ia_locale.sql_tools import MAX_ROWS, run_query


@pytest.fixture(scope="module", autouse=True)
def database():
    try:
        psycopg.connect(reader_conninfo(), connect_timeout=3).close()
    except (KeyError, psycopg.Error) as error:
        pytest.skip(f"Database of the Données demo not reachable: {error}")


def test_select_returns_columns_and_rows():
    result = run_query("SELECT sum(total_amount) AS revenue, count(*) AS sales FROM sales")
    assert result["columns"] == ["revenue", "sales"]
    assert result["rows"] == [[80041.5, 9064]]
    assert result["truncated"] is False


def test_views_are_readable():
    assert run_query("SELECT sales_count FROM sales_kpis")["rows"] == [[9064]]


def test_trailing_semicolon_and_like_patterns_are_accepted():
    assert run_query("SELECT count(*) FROM sales WHERE item LIKE '%offee%';")["rows"] == [[1241]]


def test_rows_are_limited():
    result = run_query("SELECT sale_id FROM sales")
    assert result["row_count"] == MAX_ROWS
    assert result["truncated"] is True


@pytest.mark.parametrize(
    "query, message",
    [
        ("SELECT 1; SELECT 2", "multiple commands"),
        ("COMMIT; DELETE FROM sales", "multiple commands"),
        ("DELETE FROM sales WHERE sale_id = 1", "read-only transaction"),
        ("UPDATE sales SET quantity = 2 WHERE sale_id = 1", "read-only transaction"),
        ("SET statement_timeout = 0", "only SELECT"),
        ("SELECT * FROM import_log", "permission denied"),
        ("SELECT pg_sleep(10)", "statement timeout"),
        ("SELEC 1", "syntax error"),
    ],
)
def test_unsafe_or_invalid_queries_return_an_error(query, message):
    assert message in run_query(query)["error"]


def test_role_cannot_write_even_outside_read_only_transactions():
    with psycopg.connect(reader_conninfo(), autocommit=True) as conn:
        conn.execute("SET default_transaction_read_only = off")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DELETE FROM sales WHERE sale_id = 1")
