#!/bin/bash
# Run the web server

cd "$(dirname "$0")"
source venv/bin/activate
python -m web.server


