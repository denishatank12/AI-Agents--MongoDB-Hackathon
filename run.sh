#!/bin/bash
# Simple run script - no need to activate venv manually

cd "$(dirname "$0")"
source venv/bin/activate
exec "$@"


