#!/bin/bash
set -e

cd "$(dirname "$0")"

# Activate virtual environment
source .venv/bin/activate

# Start the FastAPI server
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
