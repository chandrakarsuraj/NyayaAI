FROM python:3.12-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install only the frontend runtime dependencies. Build with frontend/ as context.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# The frontend image contains no backend package or backend secrets.
COPY app.py ./app.py
COPY google_auth_component ./google_auth_component
COPY build/entry.sh /entry.sh
RUN chmod +x /entry.sh

EXPOSE 8501

ENTRYPOINT ["/entry.sh"]
