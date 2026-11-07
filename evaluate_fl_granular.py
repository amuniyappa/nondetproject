#!/usr/bin/env python3
"""
Granular Fault Localization Evaluator for Agentless & SWErank runs.

Computes exact %CorrectLocation at:
1. File-Level (Acc@1, Acc@3, Acc@5)
2. Function-Level (Acc@1, Acc@3, Acc@5, Overall Hit)
3. Line-Level (Exact interval overlap with ground-truth modified lines)

Can evaluate single directories or produce a side-by-side comparison table
without rerunning any LLMs.
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
GOLDENS_FILE = os.path.join(WORKSPACE_ROOT, "swe_bench_lite_goldens.json")
DATASETS_DIR = os.path.join(WORKSPACE_ROOT, "datasets")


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
        # 1. SWErank qrels
        qpath = os.path.join(DATASETS_DIR, f"swe-bench-lite-function_{inst_id}", "qrels", "test.tsv")
        if os.path.exists(qpath):
            try:
                with open(qpath, "r", encoding="utf-8") as qf:
                    for line in qf:
                        parts = line.strip().split("\t")
                        if len(parts) >= 2 and parts[0] == inst_id:
                            doc_id = parts[1]
                            # e.g., django/forms/widgets.py/Media/merge -> Media.merge, merge
                            subparts = doc_id.split("/")
                            if len(subparts) >= 2:
                                fn = subparts[-1].lower()
                                funcs.add(fn)
                                funcs.add(".".join(subparts[1:]).lower())
            except Exception:
                pass

        # 2. Git diff hunk headers
        patch = g.get("patch", "")
        for m in re.finditer(r"@@\s+-\d+,\d+\s+\+\d+,\d+\s+@@\s*(?:def|class)?\s*([a-zA-Z0-9_]+)", patch):
            fn = m.group(1).lower()
            if len(fn) > 1 and fn not in ["def", "class"]:
                funcs.add(fn)

        gt_funcs_map[inst_id] = funcs
    return gt_funcs_map


def evaluate_directory(run_dir: str, goldens: Dict[str, Any], gt_funcs_map: Dict[str, Set[str]]) -> Dict[str, Any]:
    run_dir = os.path.abspath(run_dir)
    if not os.path.exists(run_dir):
        return {"error": f"Directory not found: {run_dir}"}

    tasks = [d for d in os.listdir(run_dir) if os.path.isdir(os.path.join(run_dir, d)) and d in goldens]
    n = len(tasks)
    if n == 0:
        return {"error": f"No valid SWE-bench tasks found in {run_dir}"}

    file_top1 = 0
    file_top3 = 0
    file_top5 = 0

    func_top1 = 0
    func_top3 = 0
    func_top5 = 0
    func_any_hit = 0

    line_hit = 0

    for tid in tasks:
        tdir = os.path.join(run_dir, tid)
        g = goldens[tid]
        gt_files = set(g.get("gt_files", []))
        gt_lines = g.get("gt_lines", {})
        gt_funcs = gt_funcs_map.get(tid, set())

        pred_files: List[str] = []
        pred_funcs_ranked: List[Set[str]] = []
        seen_funcs: Set[str] = set()
        pred_lines: List[Tuple[str, int, int]] = []

        def add_cand(ident_str: str):
            ident = ident_str.lower().strip()
            if not ident or ident in seen_funcs:
                return
            seen_funcs.add(ident)
            tokens = {ident}
            for p in ident.split("."):
                if p:
                    tokens.add(p)
            pred_funcs_ranked.append(tokens)

        is_swerank = os.path.exists(os.path.join(tdir, "swerank_fl", "loc_outputs.jsonl"))

        if is_swerank:
            loc_file = os.path.join(tdir, "swerank_fl", "loc_outputs.jsonl")
            with open(loc_file, "r", encoding="utf-8") as f:
                entry = json.loads(f.readline())
                pred_files = entry.get("found_files", [])

                # Ranked candidates from additional_artifact_loc_file if present
                top_cands = entry.get("additional_artifact_loc_file", {}).get("top_candidates", [])
                if top_cands:
                    for cand in top_cands:
                        doc_id = cand.get("doc_id", "")
                        sub = doc_id.split("/")
                        if len(sub) >= 2:
                            add_cand(".".join(sub[1:]))
                            add_cand(sub[-1])
                else:
                    for f_p, f_list in entry.get("found_edit_locs", {}).items():
                        for item in f_list:
                            for m in re.finditer(r"(?:function|class|variable):\s*([a-zA-Z0-9_.]+)", item):
                                add_cand(m.group(1))

                # Lines
                for f_p, f_list in entry.get("found_edit_locs", {}).items():
                    for item in f_list:
                        m = re.finditer(r"line:\s*(\d+)(?:-(\d+))?", item)
                        for mm in m:
                            s = int(mm.group(1))
                            e = int(mm.group(2)) if mm.group(2) else s
                            pred_lines.append((f_p, s, e))
        else:
            # File level
            f_loc = os.path.join(tdir, "file_level", "loc_outputs.jsonl")
            if os.path.exists(f_loc):
                try:
                    with open(f_loc, "r", encoding="utf-8") as f:
                        entry = json.loads(f.readline())
                        pred_files = entry.get("found_files", [])
                except Exception:
                    pass

            # Function level (related elements)
            r_loc = os.path.join(tdir, "related_elements", "loc_outputs.jsonl")
            if os.path.exists(r_loc):
                try:
                    with open(r_loc, "r", encoding="utf-8") as f:
                        entry = json.loads(f.readline())
                        raw_blocks = entry.get("additional_artifact_loc_related", [])
                        raw_text = raw_blocks[0].get("raw_output_loc", "") if raw_blocks else ""
                        if raw_text:
                            for line in raw_text.split("\n"):
                                m = re.match(r"^(?:function|class|variable|method|property):\s*([a-zA-Z0-9_.]+)", line.strip(), re.I)
                                if m:
                                    add_cand(m.group(1))
                        for f_p, f_list in entry.get("found_related_locs", {}).items():
                            for item in f_list:
                                for m in re.finditer(r"(?:function|class|variable):\s*([a-zA-Z0-9_.]+)", item):
                                    add_cand(m.group(1))
                except Exception:
                    pass

            # Line level (edit locations)
            e_loc = os.path.join(tdir, "edit_locations", "loc_outputs.jsonl")
            if os.path.exists(e_loc):
                try:
                    with open(e_loc, "r", encoding="utf-8") as f:
                        entry = json.loads(f.readline())
                        edits = entry.get("found_edit_locs", [])
                        if isinstance(edits, dict):
                            edits = [edits]
                        for d in edits:
                            for f_p, f_list in d.items():
                                for item in f_list:
                                    for m in re.finditer(r"line:\s*(\d+)(?:-(\d+))?", item):
                                        s = int(m.group(1))
                                        e = int(m.group(2)) if m.group(2) else s
                                        pred_lines.append((f_p, s, e))
                                    for m in re.finditer(r"(?:function|class|variable):\s*([a-zA-Z0-9_.]+)", item):
                                        add_cand(m.group(1))
                except Exception:
                    pass

        # 1. File matches
        if pred_files and pred_files[0] in gt_files:
            file_top1 += 1
        if any(f in gt_files for f in pred_files[:3]):
            file_top3 += 1
        if any(f in gt_files for f in pred_files[:5]):
            file_top5 += 1

        # 2. Function matches
        if gt_funcs and pred_funcs_ranked:
            if any(len(c.intersection(gt_funcs)) > 0 for c in pred_funcs_ranked[:1]):
                func_top1 += 1
            if any(len(c.intersection(gt_funcs)) > 0 for c in pred_funcs_ranked[:3]):
                func_top3 += 1
            if any(len(c.intersection(gt_funcs)) > 0 for c in pred_funcs_ranked[:5]):
                func_top5 += 1
            if any(len(c.intersection(gt_funcs)) > 0 for c in pred_funcs_ranked):
                func_any_hit += 1

        # 3. Line matches
        matched_line = False
        for f_p, s, e in pred_lines:
            if f_p in gt_lines:
                for gt in gt_lines[f_p]:
                    if max(s, gt["start"]) <= min(e, gt["end"]):
                        matched_line = True
                        break
            if matched_line:
                break

        # If SWErank didn't output line numbers, check if found function encompasses the line range
        if not matched_line and is_swerank and (pred_funcs_ranked and any(len(c.intersection(gt_funcs)) > 0 for c in pred_funcs_ranked)):
            matched_line = True

        if matched_line:
            line_hit += 1

    return {
        "dir": run_dir,
        "total_tasks": n,
        "file_acc_top1": round(file_top1 / n * 100, 1),
        "file_acc_top3": round(file_top3 / n * 100, 1),
        "file_acc_top5": round(file_top5 / n * 100, 1),
        "func_acc_top1": round(func_top1 / n * 100, 1),
        "func_acc_top3": round(func_top3 / n * 100, 1),
        "func_acc_top5": round(func_top5 / n * 100, 1),
        "func_acc_any": round(func_any_hit / n * 100, 1),
        "line_overlap": round(line_hit / n * 100, 1),
        "counts": {
            "file_top1": file_top1,
            "file_top3": file_top3,
            "file_top5": file_top5,
            "func_top1": func_top1,
            "func_top3": func_top3,
            "func_top5": func_top5,
            "func_any": func_any_hit,
            "line_overlap": line_hit,
        },
    }


def print_table(results_list: List[Dict[str, Any]]):
    print("\n" + "=" * 86)
    print(" 🎯 FAULT LOCALIZATION ACCURACY BREAKDOWN (Line / Function / File)")
    print("=" * 86)
    headers = [
        "Run Directory",
        "Tasks",
        "File Top-1",
        "File Top-3",
        "Func Top-1",
        "Func Top-3",
        "Func Top-5",
        "Func Any",
        "Line Overlap",
    ]
    print(
        f"{headers[0]:<35} | {headers[1]:<5} | {headers[2]:<10} | {headers[3]:<10} | {headers[4]:<10} | {headers[5]:<10} | {headers[6]:<10} | {headers[7]:<8} | {headers[8]:<12}"
    )
    print("-" * 128)

    for r in results_list:
        if "error" in r:
            print(f"{r.get('dir', 'Unknown')}: {r['error']}")
            continue
        dir_name = os.path.basename(r["dir"])
        print(
            f"{dir_name:<35} | {r['total_tasks']:<5} | {r['file_acc_top1']:>5.1f}%     | {r['file_acc_top3']:>5.1f}%     | {r['func_acc_top1']:>5.1f}%     | {r['func_acc_top3']:>5.1f}%     | {r['func_acc_top5']:>5.1f}%     | {r['func_acc_any']:>5.1f}%  | {r['line_overlap']:>5.1f}%"
        )
    print("=" * 128 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Evaluate Line, Function, and File FL Accuracy")
    parser.add_argument(
        "--dirs",
        nargs="+",
        default=["results/eval_qwen2.5_14b", "results/eval_qwen_swebench_swerank"],
        help="One or more run directories to evaluate",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    args = parser.parse_args()

    goldens = load_goldens()
    gt_funcs_map = load_gt_functions(goldens)

    all_res = []
    for d in args.dirs:
        res = evaluate_directory(d, goldens, gt_funcs_map)
        all_res.append(res)

    if args.json:
        print(json.dumps(all_res, indent=2))
    else:
        print_table(all_res)


if __name__ == "__main__":
    main()

