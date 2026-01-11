#!/bin/bash
# Run the API server

cd "$(dirname "$0")"
source venv/bin/activate
python -m api.server


