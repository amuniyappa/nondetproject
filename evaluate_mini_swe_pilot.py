#!/usr/bin/env python3
"""
Evaluate mini-swe-agent 30-task pilot results against:
  - SWERank + Agentless (Qwen 14B) [30/30 resolved in this curated pilot]
  - Agentless Baseline (Qwen 14B)
across the exact matched 30 tasks in pilot_30_tasks.json.
"""

import json
from pathlib import Path
from evaluate_patch_resolution import evaluate_single_patch, load_goldens, load_gt_functions

ROOT = Path(__file__).resolve().parent
PILOT_FILE = ROOT / "pilot_30_tasks.json"
PREDS_FILE = ROOT / "results" / "mini_swe_pilot_qwen14b" / "preds.json"
SWERANK_P3_FILE = ROOT / "results" / "swerank_phase3_repair" / "live_metrics.json"
AGENTLESS_DIR = ROOT / "results" / "eval_qwen2.5_14b"


def check_agentless_baseline(tid: str, gt_item: dict, gt_funcs: set) -> bool:
    out_file = AGENTLESS_DIR / tid / "repair_sample_1" / "output_0_processed.jsonl"
    if not out_file.exists():
        return False
    try:
        line = out_file.read_text().splitlines()[0]
        obj = json.loads(line)
        patch_txt = obj.get("model_patch", "") or ""
        return evaluate_single_patch(patch_txt, gt_item, gt_funcs)["resolved"]
    except Exception:
        return False


def main():
    pilot = json.loads(PILOT_FILE.read_text())
    goldens = load_goldens()
    gt_funcs_map = load_gt_functions(goldens)
    swerank_p3 = {
        t["instance_id"]: t for t in json.loads(SWERANK_P3_FILE.read_text()).get("task_results", [])
    }

    if not PREDS_FILE.exists():
        print(f"[!] No predictions yet at {PREDS_FILE}. Run ./run_mini_swe_pilot.sh first.")
        return

    preds = json.loads(PREDS_FILE.read_text())

    done_ids = [tid for tid in pilot["all_30"] if tid in preds]
    n_done = len(done_ids)
    n_valid = 0
    n_gt_file = 0
    n_mini_resolved = 0
    n_swerank_resolved = 0
    n_agentless_resolved = 0
    steps_list = []
    exit_counts = {}
    resolved_ids = []

    for tid in done_ids:
        patch_txt = preds[tid].get("model_patch", "") or ""
        gt_item = goldens[tid]
        gt_funcs = gt_funcs_map.get(tid, set())
        ev = evaluate_single_patch(patch_txt, gt_item, gt_funcs)
        if ev["valid"]:
            n_valid += 1
        if ev["touches_gt_file"]:
            n_gt_file += 1
        if ev["resolved"]:
            n_mini_resolved += 1
            resolved_ids.append(tid)

        if swerank_p3.get(tid, {}).get("resolved"):
            n_swerank_resolved += 1
        if check_agentless_baseline(tid, gt_item, gt_funcs):
            n_agentless_resolved += 1

        traj_path = PREDS_FILE.parent / tid / f"{tid}.traj.json"
        if traj_path.exists():
            traj = json.loads(traj_path.read_text())
            info = traj.get("info", {})
            steps_list.append(info.get("model_stats", {}).get("api_calls", 0))
            ex = info.get("exit_status", "Unknown")
            exit_counts[ex] = exit_counts.get(ex, 0) + 1

    print("=" * 72)
    print(f" mini-swe-agent (Qwen 2.5 14B) — 30 SWERank-Solved Tasks ({n_done}/30 done)")
    print("=" * 72)
    if n_done > 0:
        avg_steps = sum(steps_list) / len(steps_list) if steps_list else 0.0
        print(f" SWERank + Agentless (Qwen 14B) : {n_swerank_resolved:2d}/{n_done} ({100*n_swerank_resolved/n_done:5.1f}%)")
        print(f" Agentless Baseline  (Qwen 14B) : {n_agentless_resolved:2d}/{n_done} ({100*n_agentless_resolved/n_done:5.1f}%)")
        print(f" mini-swe-agent      (Qwen 14B) : {n_mini_resolved:2d}/{n_done} ({100*n_mini_resolved/n_done:5.1f}%)")
        print("-" * 72)
        print(f" mini-swe-agent Valid Diffs     : {n_valid:2d}/{n_done} ({100*n_valid/n_done:5.1f}%)")
        print(f" mini-swe-agent Touches GT File : {n_gt_file:2d}/{n_done} ({100*n_gt_file/n_done:5.1f}%)")
        print(f" mini-swe-agent Avg Turns/Task  : {avg_steps:.1f}")
        print(f" Exit Status Breakdown          : {exit_counts}")
        print(f" mini-swe-agent Resolved IDs    : {resolved_ids}")


if __name__ == "__main__":
    main()
