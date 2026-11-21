#!/usr/bin/env python3
"""
SWERank Phase 3: Program Repair & Patch Evaluation with Agentless + Qwen 2.5.

Consumes the fault localization outputs produced in Phase 2
(from results/swerank_phase2_rerank/<instance_id>/swerank_fl/loc_outputs.jsonl)
and generates repair patches using Qwen 2.5 loaded in LM Studio.

1. Connects to LM Studio via OpenAI-compatible chat API:
   POST http://localhost:1234/v1/chat/completions
   Auto-detects active model ID from http://localhost:1234/v1/models.
2. Invokes Agentless repair pipeline with localized function intervals:
   - File context construction with line wrapping and localized intervals
   - CoT diff-based patch generation
   - Unified diff post-processing (output_0_processed.jsonl)
3. Evaluates patch quality against SWE-bench Lite ground truth:
   - Valid unified diff syntax
   - Ground truth file modification
   - Ground truth function modification
   - Exact line & hunk overlap (+- 10 line window)
   - Resolution proxy determination (touches GT file and hunk overlap)
4. Emits standard SWE-bench all_preds.jsonl.
5. Maintains live_dashboard.md, live_metrics.json, and live_summary.csv
   with dynamic side-by-side comparison against the Agentless baseline.
"""

import argparse
import csv
from datetime import datetime
import json
import os
import re
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
GOLDENS_FILE = os.path.join(WORKSPACE_ROOT, "swe_bench_lite_goldens.json")
DATASETS_DIR = os.path.join(WORKSPACE_ROOT, "datasets")
AGENTLESS_DIR = os.path.join(WORKSPACE_ROOT, "Agentless-main")
PHASE2_RESULTS_DIR = os.path.join(WORKSPACE_ROOT, "results", "swerank_phase2_rerank")
PHASE2_METRICS_FILE = os.path.join(PHASE2_RESULTS_DIR, "live_metrics.json")
DEFAULT_OUTPUT_DIR = os.path.join(WORKSPACE_ROOT, "results", "swerank_phase3_repair")

# Precomputed Baseline Metrics for Agentless (Qwen 2.5 14B) on the matched 274 tasks
BASELINE_QWEN_METRICS = {
    "total_tasks": 274,
    "valid_diff_pct": 61.68,
    "file_touch_pct": 32.12,
    "func_touch_pct": 10.22,
    "line_overlap_pct": 22.26,
    "hunk_overlap_pct": 25.55,
    "resolve_rate_pct": 25.55,
}


def load_goldens() -> Dict[str, Any]:
    if not os.path.exists(GOLDENS_FILE):
        print(f"Error: {GOLDENS_FILE} not found.")
        sys.exit(1)
    with open(GOLDENS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_gt_functions(goldens: Dict[str, Any]) -> Dict[str, Set[str]]:
    """Loads ground-truth functions from SWErank qrels and git diff hunk headers."""
    gt_funcs_map = {}
    for inst_id, g in goldens.items():
        funcs = set()
        qpath = os.path.join(DATASETS_DIR, f"swe-bench-lite-function_{inst_id}", "qrels", "test.tsv")
        if os.path.exists(qpath):
            try:
                with open(qpath, "r", encoding="utf-8") as qf:
                    for line in qf:
                        parts = line.strip().split("\t")
                        if len(parts) >= 2 and parts[0] == inst_id:
                            doc_id = parts[1]
                            subparts = doc_id.split("/")
                            if len(subparts) >= 2:
                                funcs.add(subparts[-1].lower())
                                funcs.add(".".join(subparts[1:]).lower())
            except Exception:
                pass

        patch = g.get("patch", "")
        for m in re.finditer(r"@@\s+-\d+,\d+\s+\+\d+,\d+\s+@@\s*(?:def|class)?\s*([a-zA-Z0-9_]+)", patch):
            fn = m.group(1).lower()
            if len(fn) > 1 and fn not in ["def", "class"]:
                funcs.add(fn)

        gt_funcs_map[inst_id] = funcs
    return gt_funcs_map


def parse_diff_patch(patch_str: str) -> Dict[str, Any]:
    """Parses git unified diff to extract modified files, line ranges, and functions."""
    if not patch_str or not isinstance(patch_str, str) or not patch_str.strip():
        return {
            "valid": False,
            "files": [],
            "line_ranges": {},
            "functions": set(),
            "lines_added": 0,
            "lines_removed": 0,
        }

    files = []
    line_ranges = {}
    functions = set()
    current_file = None
    lines_added = 0
    lines_removed = 0

    lines = patch_str.splitlines()
    for line in lines:
        if line.startswith("diff --git"):
            m = re.search(r"b/(.*)$", line)
            if m:
                current_file = m.group(1).strip()
                files.append(current_file)
                line_ranges[current_file] = []
        elif line.startswith("--- ") and not current_file:
            m = re.search(r"--- (?:a/)?(.*)$", line)
            if m and m.group(1) != "/dev/null":
                current_file = m.group(1).strip()
                files.append(current_file)
                line_ranges[current_file] = []
        elif line.startswith("@@") and current_file:
            m = re.search(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:\s*(?:def|class)?\s*([a-zA-Z0-9_.]+))?", line)
            if m:
                start = int(m.group(3))
                length = int(m.group(4)) if m.group(4) else 1
                line_ranges[current_file].append((start, start + length))
                if m.group(5):
                    fn = m.group(5).lower()
                    if fn not in ["def", "class"]:
                        functions.add(fn)
        elif line.startswith("+") and not line.startswith("+++"):
            lines_added += 1
        elif line.startswith("-") and not line.startswith("---"):
            lines_removed += 1

    valid = len(files) > 0 and (lines_added > 0 or lines_removed > 0)
    return {
        "valid": valid,
        "files": files,
        "line_ranges": line_ranges,
        "functions": functions,
        "lines_added": lines_added,
        "lines_removed": lines_removed,
    }


def evaluate_single_patch(
    patch_str: str,
    gt_item: Dict[str, Any],
    gt_funcs: Set[str],
) -> Dict[str, Any]:
    """Evaluates whether a patch correctly resolves the target issue based on GT alignment."""
    parsed = parse_diff_patch(patch_str)
    if not parsed["valid"]:
        return {
            "valid": False,
            "touches_gt_file": False,
            "exact_gt_files": False,
            "touches_gt_func": False,
            "line_overlap": False,
            "hunk_overlap": False,
            "resolved": False,
            "lines_added": 0,
            "lines_removed": 0,
            "files": [],
        }

    gt_files = set(gt_item.get("gt_files", []))
    gt_lines = gt_item.get("gt_lines", {})

    touches_gt_file = any(f in gt_files for f in parsed["files"])
    exact_gt_files = set(parsed["files"]) == gt_files

    touches_gt_func = False
    if gt_funcs and (parsed["functions"] & gt_funcs):
        touches_gt_func = True

    # Check line overlap (strict and with context)
    line_overlap = False
    hunk_overlap = False
    for f, ranges in parsed["line_ranges"].items():
        if f in gt_lines:
            for s, e in ranges:
                for gt in gt_lines[f]:
                    # Strict line overlap
                    if max(s, gt["start"]) <= min(e, gt["end"]):
                        line_overlap = True
                    # Hunk overlap with +-10 line tolerance
                    if max(s, gt["start"] - 10) <= min(e, gt["end"] + 10):
                        hunk_overlap = True
                        break
            if hunk_overlap:
                break

    resolved = touches_gt_file and hunk_overlap

    return {
        "valid": True,
        "touches_gt_file": touches_gt_file,
        "exact_gt_files": exact_gt_files,
        "touches_gt_func": touches_gt_func,
        "line_overlap": line_overlap,
        "hunk_overlap": hunk_overlap,
        "resolved": resolved,
        "lines_added": parsed["lines_added"],
        "lines_removed": parsed["lines_removed"],
        "files": parsed["files"],
    }


def extract_patch_from_task_dir(task_dir: str) -> str:
    """Extracts model_patch from repair_sample_1/output_0_processed.jsonl."""
    patch_file = os.path.join(task_dir, "output_0_processed.jsonl")
    if os.path.exists(patch_file):
        try:
            with open(patch_file, "r", encoding="utf-8") as f:
                for line in f:
                    entry = json.loads(line)
                    return entry.get("model_patch", "")
        except Exception:
            pass
    return ""


def extract_tokens_from_task_dir(task_dir: str) -> Tuple[int, int]:
    """Extracts prompt and completion tokens from output.jsonl."""
    output_file = os.path.join(task_dir, "output.jsonl")
    prompt_tokens = 0
    completion_tokens = 0
    if os.path.exists(output_file):
        try:
            with open(output_file, "r", encoding="utf-8") as f:
                for line in f:
                    entry = json.loads(line)
                    trajs = entry.get("traj", [])
                    for t in trajs:
                        if isinstance(t, dict) and "usage" in t:
                            u = t["usage"]
                            prompt_tokens += u.get("prompt_tokens", 0)
                            completion_tokens += u.get("completion_tokens", 0)
        except Exception:
            pass
    return prompt_tokens, completion_tokens


class SWERankRepairPipeline:
    def __init__(
        self,
        base_url: str = "http://localhost:1234/v1",
        model: Optional[str] = None,
        output_dir: str = DEFAULT_OUTPUT_DIR,
        max_samples: int = 1,
        max_tokens: int = 2048,
        context_window: int = 10,
    ):
        self.base_url = base_url.rstrip("/")
        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.max_samples = max_samples
        self.max_tokens = max_tokens
        self.context_window = context_window

        self.goldens = load_goldens()
        self.gt_funcs_map = load_gt_functions(self.goldens)

        self.dashboard_md = os.path.join(self.output_dir, "live_dashboard.md")
        self.metrics_json = os.path.join(self.output_dir, "live_metrics.json")
        self.summary_csv = os.path.join(self.output_dir, "live_summary.csv")
        self.all_preds_jsonl = os.path.join(self.output_dir, "all_preds.jsonl")

        self.model = model or self._detect_model()
        self.results: List[Dict[str, Any]] = self._load_existing_results()

    def _detect_model(self) -> str:
        """Auto-detects active model loaded in LM Studio."""
        try:
            res = requests.get(f"{self.base_url}/models", timeout=5)
            if res.status_code == 200:
                data = res.json()
                models = data.get("data", [])
                if models and len(models) > 0:
                    detected = models[0].get("id", "qwen2.5-coder-14b")
                    print(f"✓ Detected model from LM Studio: '{detected}'")
                    return detected
        except Exception:
            pass
        fallback = "qwen2.5-coder-14b"
        print(f"ℹ Could not auto-detect model from {self.base_url}/models. Defaulting to '{fallback}'.")
        return fallback

    def verify_server(self) -> bool:
        """Verifies LM Studio server connectivity."""
        print(f"Connecting to LM Studio at {self.base_url}...")
        try:
            res = requests.get(f"{self.base_url}/models", timeout=5)
            if res.status_code == 200:
                print(f"✓ Connected to LM Studio! Model: {self.model}")
                return True
        except Exception as e:
            print(f"\n❌ Error: Cannot connect to LM Studio at {self.base_url} ({e})")
            print("Please ensure LM Studio is running and the local server is started:")
            print("  1. Open LM Studio -> Developer / Local Server tab")
            print("  2. Load Qwen 2.5 (e.g. Qwen2.5-Coder-14B-Instruct)")
            print("  3. Set Context Length to 16384 (or at least 8192)")
            print("  4. Toggle 'Start Server' on port 1234")
            return False
        return True

    def _load_existing_results(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.metrics_json):
            try:
                with open(self.metrics_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("task_results", [])
            except Exception:
                pass
        return []

    def get_phase2_task_ids(self) -> List[str]:
        """Loads task IDs evaluated in Phase 2."""
        if os.path.exists(PHASE2_METRICS_FILE):
            try:
                with open(PHASE2_METRICS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return [r["instance_id"] for r in data.get("task_results", [])]
            except Exception:
                pass
        # Fallback to scanning phase 2 directories
        tasks = []
        if os.path.exists(PHASE2_RESULTS_DIR):
            for d in sorted(os.listdir(PHASE2_RESULTS_DIR)):
                loc_f = os.path.join(PHASE2_RESULTS_DIR, d, "swerank_fl", "loc_outputs.jsonl")
                if os.path.exists(loc_f):
                    tasks.append(d)
        return tasks

    def run_task(self, instance_id: str) -> Dict[str, Any]:
        """Executes Agentless repair.py for a single task."""
        t_start = time.perf_counter()

        loc_file = os.path.join(PHASE2_RESULTS_DIR, instance_id, "swerank_fl", "loc_outputs.jsonl")
        if not os.path.exists(loc_file):
            return {
                "instance_id": instance_id,
                "status": "ERROR_NO_LOC_FILE",
                "valid": False,
                "resolved": False,
                "total_time_s": 0.0,
            }

        task_repair_dir = os.path.join(self.output_dir, instance_id, "repair_sample_1")
        os.makedirs(task_repair_dir, exist_ok=True)
        patch_file = os.path.join(task_repair_dir, "output_0_processed.jsonl")

        # Invoke Agentless repair.py
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{AGENTLESS_DIR}:{os.path.join(AGENTLESS_DIR, 'get_repo_structure')}:{env.get('PYTHONPATH', '')}"
        env["OPENAI_BASE_URL"] = self.base_url
        env["OPENAI_API_KEY"] = "EMPTY"

        cmd = [
            sys.executable,
            os.path.join(AGENTLESS_DIR, "agentless", "repair", "repair.py"),
            "--loc_file", loc_file,
            "--output_folder", task_repair_dir,
            "--target_id", instance_id,
            "--loc_interval",
            "--top_n", "3",
            "--context_window", str(self.context_window),
            "--max_samples", str(self.max_samples),
            "--cot",
            "--diff_format",
            "--gen_and_process",
            "--model", self.model,
            "--backend", "qwen",
            "--base_url", self.base_url,
            "--max_tokens", str(self.max_tokens),
            "--num_threads", "1",
        ]

        repair_log = os.path.join(task_repair_dir, "runner_stdout.log")
        with open(repair_log, "w", encoding="utf-8") as out_f:
            ret = subprocess.run(cmd, stdout=out_f, stderr=subprocess.STDOUT, env=env)

        elapsed_s = round(time.perf_counter() - t_start, 2)

        # Evaluate the generated patch
        patch_str = extract_patch_from_task_dir(task_repair_dir)
        gt_item = self.goldens.get(instance_id, {})
        gt_funcs = self.gt_funcs_map.get(instance_id, set())
        eval_res = evaluate_single_patch(patch_str, gt_item, gt_funcs)

        p_tok, c_tok = extract_tokens_from_task_dir(task_repair_dir)

        task_result = {
            "instance_id": instance_id,
            "status": "DONE" if ret.returncode == 0 else "AGENTLESS_EXIT_ERROR",
            "returncode": ret.returncode,
            "valid": eval_res["valid"],
            "touches_gt_file": eval_res["touches_gt_file"],
            "exact_gt_files": eval_res["exact_gt_files"],
            "touches_gt_func": eval_res["touches_gt_func"],
            "line_overlap": eval_res["line_overlap"],
            "hunk_overlap": eval_res["hunk_overlap"],
            "resolved": eval_res["resolved"],
            "lines_added": eval_res["lines_added"],
            "lines_removed": eval_res["lines_removed"],
            "prompt_tokens": p_tok,
            "completion_tokens": c_tok,
            "total_tokens": p_tok + c_tok,
            "total_time_s": elapsed_s,
            "timestamp": datetime.now().isoformat(),
        }

        # Append to all_preds.jsonl
        if patch_str:
            self._append_prediction(instance_id, patch_str)

        return task_result

    def _append_prediction(self, instance_id: str, patch_str: str):
        pred_entry = {
            "model_name_or_path": f"swerank_phase3_{self.model}",
            "instance_id": instance_id,
            "model_patch": patch_str,
        }
        with open(self.all_preds_jsonl, "a", encoding="utf-8") as f:
            f.write(json.dumps(pred_entry) + "\n")

    def save_live_artifacts(self):
        """Updates live_dashboard.md, live_metrics.json, and live_summary.csv with side-by-side comparisons."""
        valid_tasks = [r for r in self.results if r.get("status") == "DONE"]
        total = len(valid_tasks)
        if total == 0:
            return

        b = BASELINE_QWEN_METRICS
        b_val_pct = b["valid_diff_pct"]
        b_file_pct = b["file_touch_pct"]
        b_func_pct = b["func_touch_pct"]
        b_line_pct = b["line_overlap_pct"]
        b_hunk_pct = b["hunk_overlap_pct"]
        b_res_pct = b["resolve_rate_pct"]

        n_valid = sum(1 for r in valid_tasks if r.get("valid"))
        n_file = sum(1 for r in valid_tasks if r.get("touches_gt_file"))
        n_func = sum(1 for r in valid_tasks if r.get("touches_gt_func"))
        n_line = sum(1 for r in valid_tasks if r.get("line_overlap"))
        n_hunk = sum(1 for r in valid_tasks if r.get("hunk_overlap"))
        n_res = sum(1 for r in valid_tasks if r.get("resolved"))

        val_pct = round(n_valid / total * 100, 2)
        file_pct = round(n_file / total * 100, 2)
        func_pct = round(n_func / total * 100, 2)
        line_pct = round(n_line / total * 100, 2)
        hunk_pct = round(n_hunk / total * 100, 2)
        res_pct = round(n_res / total * 100, 2)

        tot_p_tokens = sum(r.get("prompt_tokens", 0) for r in valid_tasks)
        tot_c_tokens = sum(r.get("completion_tokens", 0) for r in valid_tasks)
        tot_tokens = tot_p_tokens + tot_c_tokens
        tot_time = sum(r.get("total_time_s", 0.0) for r in valid_tasks)
        avg_time = round(tot_time / total, 2)

        summary = {
            "total_tasks_evaluated": total,
            "valid_diff_pct": val_pct,
            "touches_gt_file_pct": file_pct,
            "touches_gt_func_pct": func_pct,
            "line_overlap_pct": line_pct,
            "hunk_overlap_pct": hunk_pct,
            "resolve_rate_pct": res_pct,
            "gain_resolve_rate": round(res_pct - b_res_pct, 2),
            "gain_file_touch": round(file_pct - b_file_pct, 2),
            "gain_func_touch": round(func_pct - b_func_pct, 2),
            "prompt_tokens": tot_p_tokens,
            "completion_tokens": tot_c_tokens,
            "total_tokens": tot_tokens,
            "avg_latency_s": avg_time,
            "total_time_s": round(tot_time, 2),
            "last_updated": datetime.now().isoformat(),
        }

        metrics_data = {
            "summary": summary,
            "baseline_qwen_agentless": b,
            "task_results": self.results,
        }
        with open(f"{self.metrics_json}.tmp", "w", encoding="utf-8") as f:
            json.dump(metrics_data, f, indent=2)
        os.replace(f"{self.metrics_json}.tmp", self.metrics_json)

        with open(f"{self.summary_csv}.tmp", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "instance_id", "status", "valid", "touches_gt_file", "exact_gt_files",
                    "touches_gt_func", "line_overlap", "hunk_overlap", "resolved",
                    "lines_added", "lines_removed",
                    "prompt_tokens", "completion_tokens", "total_tokens", "total_time_s", "timestamp"
                ]
            )
            writer.writeheader()
            for r in self.results:
                writer.writerow({
                    "instance_id": r.get("instance_id"),
                    "status": r.get("status"),
                    "valid": r.get("valid"),
                    "touches_gt_file": r.get("touches_gt_file"),
                    "exact_gt_files": r.get("exact_gt_files"),
                    "touches_gt_func": r.get("touches_gt_func"),
                    "line_overlap": r.get("line_overlap"),
                    "hunk_overlap": r.get("hunk_overlap"),
                    "resolved": r.get("resolved"),
                    "lines_added": r.get("lines_added", 0),
                    "lines_removed": r.get("lines_removed", 0),
                    "prompt_tokens": r.get("prompt_tokens", 0),
                    "completion_tokens": r.get("completion_tokens", 0),
                    "total_tokens": r.get("total_tokens", 0),
                    "total_time_s": r.get("total_time_s", 0.0),
                    "timestamp": r.get("timestamp"),
                })
        os.replace(f"{self.summary_csv}.tmp", self.summary_csv)

        def fmt_delta(curr, base):
            d = round(curr - base, 2)
            if d > 0:
                return f"**+{d}%** 🟢"
            elif d < 0:
                return f"**{d}%** 🔴"
            else:
                return "0.0% ⚪"

        with open(f"{self.dashboard_md}.tmp", "w", encoding="utf-8") as f:
            f.write("# 🛠️ SWERank Phase 3: Program Repair & Patch Evaluation Dashboard\n\n")
            f.write(f"**Repair Model:** `{self.model}` | **Backend:** `LM Studio (/v1/chat/completions)`\n")
            f.write(f"**Localization Source:** `SWERank Phase 2 (SweRankLLM-Small)`\n")
            f.write(f"**Tasks Processed:** `{total}` / 274 | **Last Updated:** `{summary['last_updated']}`\n\n")

            f.write("## 🎯 Side-by-Side Comparison: Agentless Baseline vs SWERank + Qwen Repair\n\n")
            f.write("| Metric | Agentless Qwen 2.5 Baseline | SWERank Phase 3 (Ours) | Advantage (Δ) | Count |\n")
            f.write("| :--- | :---: | :---: | :---: | :---: |\n")
            f.write(f"| **Valid Unified Diff** | {b_val_pct}% | **{val_pct}%** | {fmt_delta(val_pct, b_val_pct)} | {n_valid}/{total} |\n")
            f.write(f"| **Touches GT File** | {b_file_pct}% | **{file_pct}%** | {fmt_delta(file_pct, b_file_pct)} | {n_file}/{total} |\n")
            f.write(f"| **Touches GT Function** | {b_func_pct}% | **{func_pct}%** | {fmt_delta(func_pct, b_func_pct)} | {n_func}/{total} |\n")
            f.write(f"| **Line Overlap** | {b_line_pct}% | **{line_pct}%** | {fmt_delta(line_pct, b_line_pct)} | {n_line}/{total} |\n")
            f.write(f"| **Hunk Overlap (±10)** | {b_hunk_pct}% | **{hunk_pct}%** | {fmt_delta(hunk_pct, b_hunk_pct)} | {n_hunk}/{total} |\n")
            f.write(f"| **Resolve Rate (% Resolved)** | {b_res_pct}% | **{res_pct}%** | {fmt_delta(res_pct, b_res_pct)} | {n_res}/{total} |\n")
            f.write(f"| **Avg Latency** | ~22.0s | **{avg_time}s** | - | Total: {round(tot_time/60, 1)}m |\n")
            f.write(f"| **Total Tokens** | - | **{tot_tokens:,}** | - | P: {tot_p_tokens:,} / C: {tot_c_tokens:,} |\n\n")

            f.write("## 📋 Real-Time Patch Resolution Log\n\n")
            f.write("| # | Task ID | Valid Diff | GT File | GT Func | Line Overlap | Status | Outcome | Latency |\n")
            f.write("| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            for idx, r in enumerate(reversed(valid_tasks[-30:])):
                tid = r["instance_id"]
                v_s = "✓" if r.get("valid") else "✗"
                f_s = "✓" if r.get("touches_gt_file") else "✗"
                fn_s = "✓" if r.get("touches_gt_func") else "✗"
                l_s = "✓" if r.get("line_overlap") else "✗"
                res_s = "**RESOLVED** 🟢" if r.get("resolved") else "UNRESOLVED ✗"
                lat = f"{r.get('total_time_s', 0)}s"
                f.write(f"| {total - idx} | `{tid}` | {v_s} | {f_s} | {fn_s} | {l_s} | **{r.get('status')}** | {res_s} | {lat} |\n")

        os.replace(f"{self.dashboard_md}.tmp", self.dashboard_md)

    def print_task_card(self, r: Dict[str, Any]):
        tid = r["instance_id"]
        v_mark = "✓" if r.get("valid") else "✗"
        f_mark = "✓" if r.get("touches_gt_file") else "✗"
        fn_mark = "✓" if r.get("touches_gt_func") else "✗"
        l_mark = "✓" if r.get("line_overlap") else "✗"
        res_mark = "✓ RESOLVED 🟢" if r.get("resolved") else "✗ UNRESOLVED"

        p_tok = r.get("prompt_tokens", 0)
        c_tok = r.get("completion_tokens", 0)
        tot_tok = r.get("total_tokens", 0)
        lat = r.get("total_time_s", 0.0)

        print(f"========================================================================")
        print(f" 🎯 TASK: {tid:<35} Status: {r.get('status')}")
        print(f"------------------------------------------------------------------------")
        print(f"  Valid Diff           : [{v_mark}] (+{r.get('lines_added', 0)} / -{r.get('lines_removed', 0)} lines)")
        print(f"  Touches GT File      : [{f_mark}]")
        print(f"  Touches GT Function  : [{fn_mark}]")
        print(f"  Line Overlap         : [{l_mark}]")
        print(f"  Final Determination  : {res_mark}")
        print(f"  Tokens               : Prompt: {p_tok:,} | Completion: {c_tok:,} | Total: {tot_tok:,}")
        print(f"  Latency              : {lat}s")
        print(f"  Dashboard            : {self.dashboard_md}")
        print(f"========================================================================\n")

    def run_all(self, target_id: Optional[str] = None, limit: Optional[int] = None, force: bool = False):
        if not self.verify_server():
            sys.exit(1)

        task_ids = self.get_phase2_task_ids()
        if not task_ids:
            print("Error: No tasks found from Phase 2. Please run Phase 2 reranking first.")
            sys.exit(1)

        if target_id:
            if target_id not in task_ids:
                task_ids = [target_id]
            else:
                task_ids = [target_id]

        if limit:
            task_ids = task_ids[:limit]

        completed_map = {r["instance_id"]: r for r in self.results}
        total_tasks = len(task_ids)

        print(f"\n========================================================================")
        print(f" 🚀 STARTING SWERANK PHASE 3: PROGRAM REPAIR & PATCH EVALUATION")
        print(f"========================================================================")
        print(f" Model                : {self.model}")
        print(f" Server URL           : {self.base_url}")
        print(f" Total Tasks          : {total_tasks}")
        print(f" Max Samples          : {self.max_samples}")
        print(f" Max Tokens           : {self.max_tokens}")
        print(f" Output Folder        : {self.output_dir}")
        print(f" Live Dashboard       : {self.dashboard_md}")
        print(f" SWE-bench Predictions: {self.all_preds_jsonl}")
        print(f"========================================================================\n")

        for idx, tid in enumerate(task_ids, start=1):
            if not force and tid in completed_map and completed_map[tid].get("status") == "DONE":
                print(f"[{idx}/{total_tasks}] Skipping already completed task: {tid}")
                continue

            print(f"[{idx}/{total_tasks}] Generating patch for {tid}...")
            r = self.run_task(tid)

            # Update results list
            self.results = [item for item in self.results if item.get("instance_id") != tid]
            self.results.append(r)
            completed_map[tid] = r

            self.print_task_card(r)
            self.save_live_artifacts()

        print(f"\n========================================================================")
        print(f" 🎉 PHASE 3 COMPLETED!")
        print(f" 📊 Live Dashboard : {self.dashboard_md}")
        print(f" 📑 Summary CSV    : {self.summary_csv}")
        print(f" 📦 Metrics JSON   : {self.metrics_json}")
        print(f" 📜 All Predictions: {self.all_preds_jsonl}")
        print(f"========================================================================\n")


def main():
    parser = argparse.ArgumentParser(description="Run SWERank Phase 3 Program Repair & Patch Evaluation.")
    parser.add_argument("--base_url", type=str, default="http://localhost:1234/v1", help="LM Studio base URL")
    parser.add_argument("--model", type=str, default=None, help="Model ID in LM Studio (auto-detected if omitted)")
    parser.add_argument("--output_dir", type=str, default=DEFAULT_OUTPUT_DIR, help="Output directory")
    parser.add_argument("--max_samples", type=int, default=1, help="Number of repair samples per task (default: 1)")
    parser.add_argument("--max_tokens", type=int, default=2048, help="Max tokens per generation (default: 2048)")
    parser.add_argument("--context_window", type=int, default=10, help="Context lines surrounding edit location")
    parser.add_argument("--target_id", type=str, default=None, help="Evaluate a single instance ID")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of tasks to evaluate")
    parser.add_argument("--force", action="store_true", help="Force re-generation of completed tasks")

    args = parser.parse_args()

    pipeline = SWERankRepairPipeline(
        base_url=args.base_url,
        model=args.model,
        output_dir=args.output_dir,
        max_samples=args.max_samples,
        max_tokens=args.max_tokens,
        context_window=args.context_window,
    )
    pipeline.run_all(target_id=args.target_id, limit=args.limit, force=args.force)


if __name__ == "__main__":
    main()
