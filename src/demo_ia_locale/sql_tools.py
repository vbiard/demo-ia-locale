"""MCP server of the SQL tools: lets an agent read the cafe's sales database.

One tool, run_sql, which runs a single SELECT query and returns the rows.
The safety does not depend on the model:
- the connection uses the cafe_reader role, which can only read a few
  tables and views (db/reader.sql);
- each query runs in a read-only transaction, as a prepared statement, so a
  second statement (for example after a semicolon) is refused;
- the role cancels queries that run more than 5 seconds, and at most
  MAX_ROWS rows are returned.

The tool description includes the schema of the database, so any MCP client
gets it with the list of tools.

    sql-tools        # serves MCP over HTTP on port 8000, path /mcp
"""

import datetime
import decimal
import hmac
import json
import os
import time
from importlib.resources import files

import psycopg
import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from demo_ia_locale.config import reader_conninfo

MAX_ROWS = 100

SCHEMA = files("demo_ia_locale").joinpath("schema.md").read_text()

RUN_SQL_DESCRIPTION = f"""Run one read-only SQL query (PostgreSQL 18) on the
cafe's sales database and return the result as JSON: columns, rows (at most
{MAX_ROWS}), row_count, truncated, duration_ms. Only SELECT (or WITH ...
SELECT) is allowed, one statement per call. On error, the result contains
the database error message: correct the query and call the tool again.

{SCHEMA}"""


def to_json_value(value):
    """Convert the values returned by psycopg to JSON values."""
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (datetime.date, datetime.datetime, datetime.time)):
        return value.isoformat()
    if isinstance(value, datetime.timedelta):
        return str(value)
    return value


def run_query(query: str, conninfo: str | None = None) -> dict:
    """Run one read-only query and return its result, or the error."""
    start = time.perf_counter()
    try:
        with psycopg.connect(conninfo or reader_conninfo()) as conn:
            conn.read_only = True
            with conn.cursor() as cur:
                # A prepared statement cannot contain several statements.
                cur.execute(query.strip().rstrip(";"), prepare=True)
                if cur.description is None:
                    return {"error": "The query returned no rows: only SELECT queries are allowed."}
                columns = [column.name for column in cur.description]
                rows = cur.fetchmany(MAX_ROWS + 1)
    except psycopg.Error as error:
        message = str(error).strip() or type(error).__name__
        return {"error": message}
    truncated = len(rows) > MAX_ROWS
    rows = rows[:MAX_ROWS]
    return {
        "columns": columns,
        "rows": [[to_json_value(value) for value in row] for row in rows],
        "row_count": len(rows),
        "truncated": truncated,
        "duration_ms": round((time.perf_counter() - start) * 1000),
    }


server = MCPServer(
    "cafe-sales",
    title="Ventes du café",
    description="Read-only SQL access to the sales database of the cafe.",
)


@server.tool(
    description=RUN_SQL_DESCRIPTION,
    annotations=ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False),
    structured_output=False,
)
def run_sql(query: str) -> str:
    return json.dumps(run_query(query), ensure_ascii=False)


class BearerAuth:
    """Refuse the requests that do not carry the expected API key."""

    def __init__(self, app, api_key: str):
        self.app = app
        self.expected = f"Bearer {api_key}".encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope["headers"])
            if not hmac.compare_digest(headers.get(b"authorization", b""), self.expected):
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"text/plain")]})
                await send({"type": "http.response.body", "body": b"Unauthorized"})
                return
        await self.app(scope, receive, send)


def main() -> None:
    app = server.streamable_http_app(
        stateless_http=True,
        json_response=True,
        host="0.0.0.0",
        # Host names under which the other containers and this machine
        # reach the server.
        transport_security=TransportSecuritySettings(
            allowed_hosts=["sql-tools", "sql-tools:*", "localhost:*", "127.0.0.1:*"],
            allowed_origins=[],
        ),
    )
    uvicorn.run(BearerAuth(app, os.environ["SQL_TOOLS_API_KEY"]), host="0.0.0.0", port=8000)
