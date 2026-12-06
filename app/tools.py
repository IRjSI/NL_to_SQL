import sqlite3
import time

import sqlglot # type: ignore
from sqlglot import exp # type: ignore
from sqlglot.errors import ParseError # type: ignore
from langchain_core.tools import tool


MAX_ROWS = 100
TIMEOUT_SECONDS = 5


def get_allowed_tables():
    conn = sqlite3.connect(
        "file:database/shop.db?mode=ro",
        uri=True
    )

    try:
        cursor = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """)

        return {row[0].lower() for row in cursor.fetchall()}

    finally:
        conn.close()


def validate_sql(sql_query: str) -> str:
    """Validate that SQL is a permitted read-only query."""

    try:
        parsed = sqlglot.parse(sql_query, read="sqlite")

        if len(parsed) != 1 or parsed[0] is None:
            return "Exactly one SQL statement is required."

        query = parsed[0]

        if query.key != "select":
            return "Only SELECT queries are allowed."

        for table in query.find_all(exp.Table):
            if table.db or table.catalog:
                return "Qualified table access is not allowed."

        ctes = {
            cte.alias_or_name.lower()
            for cte in query.find_all(exp.CTE)
        }

        tables = {
            table.name.lower()
            for table in query.find_all(exp.Table)
            if table.name.lower() not in ctes
        }

        if not tables.issubset(get_allowed_tables()):
            return "Table access denied."

        return ""

    except ParseError:
        return "Invalid SQL syntax."


@tool
def execute_sql(sql_query: str) -> str:
    """
    Execute a validated, read-only SQLite SELECT query
    against the e-commerce database.

    Use this tool whenever database information is needed.
    """

    error = validate_sql(sql_query)

    if error:
        return f"SQL validation failed: {error}"

    conn = sqlite3.connect(
        "file:database/shop.db?mode=ro",
        uri=True
    )

    start_time = time.monotonic()

    def progress_handler():
        return int(
            time.monotonic() - start_time > TIMEOUT_SECONDS
        )

    conn.set_progress_handler(progress_handler, 1000)

    try:
        cursor = conn.cursor()
        cursor.execute(sql_query)

        if cursor.description is None:
            return "Query returned no result columns."

        columns = [
            description[0]
            for description in cursor.description
        ]

        rows = cursor.fetchmany(MAX_ROWS)

        results = [
            dict(zip(columns, row))
            for row in rows
        ]

        return str({
            "success": True,
            "results": results,
            "rows_returned": len(results),
            "row_limit": MAX_ROWS
        })

    except sqlite3.OperationalError as e:

        if "interrupted" in str(e).lower():
            return "Query execution timed out."

        return f"SQL execution error: {e}"

    except sqlite3.Error as e:
        return f"SQL execution error: {e}"

    finally:
        conn.close()
