#!/bin/sh
set -e

echo "Starting ScoutAI backend..."

exec uv run uvicorn main:app \
    --host 0.0.0.0 \
    --port 8000