#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="$WORKSPACE_ROOT/results/mini_swe_pilot_qwen14b"
CONFIG_OVERRIDE="$WORKSPACE_ROOT/mini_swe_qwen_local.yaml"
PILOT_JSON="$WORKSPACE_ROOT/pilot_30_tasks.json"

# 1. Verify Docker daemon is installed & running
if ! command -v docker >/dev/null 2>&1; then
    echo "[ERROR] 'docker' command not found in WSL."
    echo "Install Docker first (see instructions), then re-run this script."
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    echo "[ERROR] Docker daemon is not running or permission denied."
    echo "Run: sudo service docker start && sudo usermod -aG docker \$USER"
    exit 1
fi

# 2. Verify LM Studio endpoint is serving
if ! curl -sf http://127.0.0.1:1234/v1/models >/dev/null 2>&1; then
    echo "[ERROR] LM Studio server is not reachable at http://127.0.0.1:1234/v1"
    echo "Start LM Studio Local Server with Qwen2.5-Coder-14B-Instruct (recommend 32k context) and try again."
    exit 1
fi

MINI_EXTRA="$(command -v mini-extra || true)"
if [[ -z "$MINI_EXTRA" && -x "/home/qazer/miniconda3/bin/mini-extra" ]]; then
    MINI_EXTRA="/home/qazer/miniconda3/bin/mini-extra"
fi
if [[ -z "$MINI_EXTRA" ]]; then
    echo "[ERROR] mini-extra executable not found in PATH or /home/qazer/miniconda3/bin/"
    exit 1
fi

mkdir -p "$OUT_DIR"

# Optional --smoke mode runs only django__django-15498 first
if [[ "${1:-}" == "--smoke" ]]; then
    echo ">>> Running 1-task smoke test: django__django-15498"
    "$MINI_EXTRA" swebench \
        --subset lite \
        --split test \
        --filter "^django__django-15498$" \
        -c swebench_backticks.yaml \
        -c "$CONFIG_OVERRIDE" \
        -w 1 \
        -o "$OUT_DIR"
    exit 0
fi

# Build exact regex matching all 30 stratified pilot tasks
FILTER_REGEX="$(python3 -c "
import json
d = json.load(open('$PILOT_JSON'))
print('^(' + '|'.join(d['all_30']) + ')$')
")"

echo ">>> Launching mini-swe-agent 30-task pilot (all 30 resolved by SWERank + Agentless)"
echo ">>> Output directory: $OUT_DIR"

"$MINI_EXTRA" swebench \
    --subset lite \
    --split test \
    --filter "$FILTER_REGEX" \
    -c swebench_backticks.yaml \
    -c "$CONFIG_OVERRIDE" \
    -w 1 \
    -o "$OUT_DIR"
