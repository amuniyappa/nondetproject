#!/bin/bash
set -e

WORKSPACE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$WORKSPACE_ROOT/run_swerank_phase2_rerank.py" "$@"
