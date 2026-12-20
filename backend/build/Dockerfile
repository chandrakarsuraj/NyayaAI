FROM python:3.12-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy backend dependency files
COPY backend/pyproject.toml backend/uv.lock ./backend/

# Copy shared modules
COPY datamodel/ ./datamodel/
COPY rag/ ./rag/
COPY ingestion/ ./ingestion/

# Install dependencies
WORKDIR /app/backend

RUN uv sync --frozen

# Copy backend application
COPY backend/ ./

# Entrypoint
COPY backend/build/entry.sh /entry.sh
RUN chmod +x /entry.sh

EXPOSE 8000

ENTRYPOINT ["/entry.sh"]