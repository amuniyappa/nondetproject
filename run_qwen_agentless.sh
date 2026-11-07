#!/bin/bash
# Helper script to run Agentless using local Qwen3-8B-AWQ
# Supports both:
#   1. "agentless"          - Standard Agentless hierarchical localization (Stages 1–5)
#   2. "agentless_swerank"  - Pure SWErank retrieve-and-rerank localization (Variant 1)

set -e

# Target bug & Scenario configuration
TARGET_ID="${1:-django__django-11019}"
SCENARIO="${2:-${SCENARIO:-agentless}}"

# Model & Server configuration
export PYTHONPATH="${PYTHONPATH}:$(pwd)/Agentless-main"
export OPENAI_BASE_URL="${OPENAI_BASE_URL:-http://127.0.0.1:1234/v1}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-EMPTY}"
MODEL_NAME="${MODEL_NAME:-qwen3.5-4b-super-coder}"
BACKEND="qwen"

if [ "${SCENARIO}" = "agentless_swerank" ]; then
    OUTPUT_BASE="results/swe-bench-lite-qwen-swerank"
else
    OUTPUT_BASE="results/swe-bench-lite-qwen"
fi
mkdir -p "${OUTPUT_BASE}"

echo "=========================================================="
echo " Scenario:    ${SCENARIO}"
echo " Running with ${MODEL_NAME} via ${BACKEND}"
echo " Target Bug:  ${TARGET_ID}"
echo " Server URL:  ${OPENAI_BASE_URL}"
echo " Output Dir:  ${OUTPUT_BASE}"
echo "=========================================================="

if [ "${SCENARIO}" = "agentless_swerank" ]; then
    echo ">>> [Scenario: Pure SWErank] Localizing with SWErank Code Ranking..."
    SWERANK_OUT="${OUTPUT_BASE}/swerank_fl"
    python3 swerank_fl.py \
        --target_id "${TARGET_ID}" \
        --dataset_dir "datasets" \
        --output_folder "${SWERANK_OUT}" \
        --top_n_files 3 \
        --top_n_funcs 5 \
        ${USE_QRELS:+--use_qrels}

    REPAIR_LOC_FILE="${SWERANK_OUT}/loc_merged_0-0_outputs.jsonl"
else
    echo ">>> [Scenario: Agentless Standard] Running 5-Stage LLM Localization..."
    # 1. File-level localization
    echo ">>> Stage 1: File-level Localization..."
    python3 Agentless-main/agentless/fl/localize.py \
        --file_level \
        --target_id "${TARGET_ID}" \
        --output_folder "${OUTPUT_BASE}/file_level" \
        --model "${MODEL_NAME}" \
        --backend "${BACKEND}" \
        --base_url "${OPENAI_BASE_URL}" \
        --max_tokens 1500 \
        --num_threads 1 \
        --skip_existing

    # 2. Combine with precomputed retrieval embeddings
    echo ">>> Stage 2: Combining with Precomputed Retrieval..."
    mkdir -p "${OUTPUT_BASE}/file_level_combined"
    rm -f "${OUTPUT_BASE}/file_level_combined/combined_locs.jsonl"
    python3 Agentless-main/agentless/fl/combine.py \
        --retrieval_loc_file agentless_swebench_lite/retrievel_embedding/retrieve_locs.jsonl \
        --model_loc_file "${OUTPUT_BASE}/file_level/loc_outputs.jsonl" \
        --top_n 3 \
        --output_folder "${OUTPUT_BASE}/file_level_combined"

    # 3. Related elements localization
    echo ">>> Stage 3: Related Elements Localization..."
    python3 Agentless-main/agentless/fl/localize.py \
        --related_level \
        --target_id "${TARGET_ID}" \
        --output_folder "${OUTPUT_BASE}/related_elements" \
        --top_n 3 \
        --compress_assign \
        --compress \
        --start_file "${OUTPUT_BASE}/file_level_combined/combined_locs.jsonl" \
        --model "${MODEL_NAME}" \
        --backend "${BACKEND}" \
        --base_url "${OPENAI_BASE_URL}" \
        --max_tokens 1500 \
        --num_threads 1 \
        --skip_existing

    # 4. Fine-grain edit location localization
    echo ">>> Stage 4: Edit Location Localization..."
    python3 Agentless-main/agentless/fl/localize.py \
        --fine_grain_line_level \
        --target_id "${TARGET_ID}" \
        --output_folder "${OUTPUT_BASE}/edit_locations" \
        --top_n 3 \
        --compress \
        --temperature 0.7 \
        --num_samples 2 \
        --start_file "${OUTPUT_BASE}/related_elements/loc_outputs.jsonl" \
        --model "${MODEL_NAME}" \
        --backend "${BACKEND}" \
        --base_url "${OPENAI_BASE_URL}" \
        --max_tokens 1500 \
        --num_threads 1 \
        --skip_existing

    # 5. Merge edit locations
    echo ">>> Stage 5: Merging Edit Locations..."
    python3 Agentless-main/agentless/fl/localize.py \
        --merge \
        --output_folder "${OUTPUT_BASE}/edit_location_individual" \
        --top_n 3 \
        --num_samples 2 \
        --start_file "${OUTPUT_BASE}/edit_locations/loc_outputs.jsonl"

    REPAIR_LOC_FILE="${OUTPUT_BASE}/edit_location_individual/loc_merged_0-0_outputs.jsonl"
fi

# Stage 6: Repair / Patch Generation (Common to both scenarios)
echo ">>> Stage 6: Patch Generation..."
python3 Agentless-main/agentless/repair/repair.py \
    --loc_file "${REPAIR_LOC_FILE}" \
    --output_folder "${OUTPUT_BASE}/repair_sample_1" \
    --target_id "${TARGET_ID}" \
    --loc_interval \
    --top_n=3 \
    --context_window=10 \
    --max_samples 2 \
    --cot \
    --diff_format \
    --gen_and_process \
    --model "${MODEL_NAME}" \
    --backend "${BACKEND}" \
    --base_url "${OPENAI_BASE_URL}" \
    --max_tokens 1500 \
    --num_threads 1

echo "=========================================================="
echo " Finished run for ${TARGET_ID} in [${SCENARIO}]!"
echo " Patches and logs saved in ${OUTPUT_BASE}/repair_sample_1/"
echo "=========================================================="
