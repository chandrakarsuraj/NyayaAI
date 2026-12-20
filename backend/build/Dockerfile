
FROM public.ecr.aws/lambda/python:3.12

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Application root
WORKDIR /var/task

# Copy dependency files
COPY backend/pyproject.toml backend/uv.lock ./backend/

# Copy shared modules
COPY datamodel/ ./datamodel/
COPY rag/ ./rag/
COPY ingestion/ ./ingestion/

# Install dependencies into Lambda's Python environment
WORKDIR /var/task/backend

RUN uv export --frozen --no-dev --no-emit-project -o requirements.txt \
    && uv pip install --system -r requirements.txt

# Copy backend application, including lambda_handler.py
COPY backend/ ./

# Allow imports from backend and shared project modules
ENV PYTHONPATH="/var/task:/var/task/backend"

# AWS Lambda handler
CMD ["lambda_handler.handler"]
