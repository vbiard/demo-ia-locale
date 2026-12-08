# Image of the sql-tools service (MCP server of the SQL tools) and of the
# one-off commands of the tools service (reader-setup, webui-setup).
FROM astral/uv:0.13.12-python3.15-trixie-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY db ./db
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
CMD ["sql-tools"]
