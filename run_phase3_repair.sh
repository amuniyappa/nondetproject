#!/bin/bash
set -e

WORKSPACE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${WORKSPACE_ROOT}/Agentless-main:${WORKSPACE_ROOT}/Agentless-main/get_repo_structure:${PYTHONPATH}"
export OPENAI_BASE_URL="${OPENAI_BASE_URL:-http://127.0.0.1:1234/v1}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-EMPTY}"

python3 "$WORKSPACE_ROOT/run_swerank_phase3_repair.py" "$@"
