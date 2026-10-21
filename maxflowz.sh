#!/usr/bin/env bash
set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment using uv..."
    /home/max/.local/bin/uv venv .venv
    /home/max/.local/bin/uv pip install -e .
fi

echo "Starting Maxflowz AI Dictation..."
exec .venv/bin/python3 -m scribeflow.app "$@"
