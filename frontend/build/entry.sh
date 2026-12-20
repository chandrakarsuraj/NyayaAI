#!/bin/sh
set -e

echo "Starting NyayaAI frontend..."

exec uv run --no-sync streamlit run app.py \
    --server.address=0.0.0.0 \
    --server.port="${PORT:-8501}"