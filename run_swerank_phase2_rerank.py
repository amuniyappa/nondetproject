#!/usr/bin/env python3
"""
SWERank Phase 2: LLM-Based Fault Localization & Reranking.

Consumes the Top-K candidate functions retrieved in Phase 1
(from results/swerank_phase1_embedding/retriever_results.json)
and reranks them using the fine-tuned SweRankLLM-Small model loaded in LM Studio.

1. Connects to LM Studio's standard OpenAI-compatible chat API:
   POST http://localhost:1234/v1/chat/completions
2. Formats listwise ranking prompts using SWERank's official CodeRanker prompt:
   - System: "You are CodeRanker, an intelligent code reviewer..."
   - User: Issues + [1]..[K] functions + permutation request "[2] > [1] > ..."
3. Parses permutation output and re-orders candidate functions and files.
4. Records granular localization metrics:
   File@1, File@3, File@5, Function@1, Function@3, Function@5.
5. Tracks prompt tokens, completion tokens, and latency per task.
6. Emits Phase 3 (Agentless repair.py) compatible loc_outputs.jsonl files.
7. Maintains live_dashboard.md, live_metrics.json, and live_summary.csv.
"""

import argparse
import csv
from datetime import datetime
import json
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import requests

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
GOLDENS_FILE = os.path.join(WORKSPACE_ROOT, "swe_bench_lite_goldens.json")
DATASETS_DIR = os.path.join(WORKSPACE_ROOT, "datasets")
DEFAULT_RETRIEVER_RESULTS = os.path.join(
    WORKSPACE_ROOT, "results", "swerank_phase1_embedding", "retriever_results.json"
)

SYSTEM_PROMPT = (
    "You are CodeRanker, an intelligent code reviewer that can analyze GitHub issues "
    "and rank code functions based on their relevance to contain the faults causing the GitHub issue."
)


def parse_doc_id(doc_id: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Parses SWErank document IDs like:
      - 'django/forms/widgets.py/Media/merge' -> ('django/forms/widgets.py', 'Media.merge')
      - 'sympy/core/expr.py/Expr/diff' -> ('sympy/core/expr.py', 'Expr.diff')
    """
    match = re.match(r"^(.+?\.py)/(.*)$", doc_id)
    if not match:
        return None, None

    file_path = match.group(1)
    func_part = match.group(2).strip("/")
    func_ident = func_part.replace("/", ".")
    if func_ident.endswith(".__init__"):
        func_ident = func_ident[:-len(".__init__")]

    return file_path, func_ident if func_ident else None


def parse_permutation_response(response_text: str, num_items: int) -> List[int]:
    """
    Parses strings like '[2] > [1] > [4] > [3]' into zero-indexed list of ranks: [1, 0, 3, 2].
    Falls back gracefully if response has missing or invalid items.
    """
    matches = re.findall(r"\[(\d+)\]", response_text)
    seen = set()
    order = []
    for m in matches:
        try:
            val = int(m) - 1  # 1-indexed to 0-indexed
            if 0 <= val < num_items and val not in seen:
                seen.add(val)
                order.append(val)
        except Exception:
            pass

    # Append any missing indices in original order
    for i in range(num_items):
        if i not in seen:
            order.append(i)

    return order


class LMStudioChatClient:
    """Client for LM Studio OpenAI-compatible /v1/chat/completions endpoint."""

    def __init__(self, base_url: str = "http://localhost:1234/v1", model: str = "swerankllm-small", timeout: int = 120):
        self.base_url = base_url.rstrip("/")
        if not self.base_url.endswith("/v1"):
            self.base_url += "/v1"
        self.endpoint = f"{self.base_url}/chat/completions"
        self.model = model
        self.timeout = timeout
        self.session = requests.Session()

    def generate_ranking(self, prompt: str, system_message: str = SYSTEM_PROMPT) -> Tuple[str, int, int]:
        """
        Sends ranking prompt to LM Studio and returns (response_text, prompt_tokens, completion_tokens).
        """
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.0,
            "max_tokens": 256,
        }

        retries = 3
        backoff = 2
        for attempt in range(retries):
            try:
                res = self.session.post(self.endpoint, json=payload, timeout=self.timeout)
                if res.status_code == 200:
                    data = res.json()
                    choices = data.get("choices", [])
                    content = choices[0].get("message", {}).get("content", "").strip() if choices else ""
                    usage = data.get("usage", {})
                    p_tok = usage.get("prompt_tokens", len(prompt) // 4)
                    c_tok = usage.get("completion_tokens", len(content) // 4)
                    return content, p_tok, c_tok
                else:
                    err_msg = res.text
                    if attempt < retries - 1:
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    raise RuntimeError(f"Chat completion failed [{res.status_code}]: {err_msg}")
            except Exception as e:
                if attempt < retries - 1:
                    time.sleep(backoff)
                    backoff *= 2
                    continue
                raise e
        return "", 0, 0


class SWERankRerankPipeline:
    def __init__(
        self,
        base_url: str = "http://localhost:1234/v1",
        model_name: str = "swerankllm-small",
        output_dir: str = "results/swerank_phase2_rerank",
        retriever_results_path: str = DEFAULT_RETRIEVER_RESULTS,
        dataset_dir: str = DATASETS_DIR,
        goldens_file: str = GOLDENS_FILE,
        top_k_rerank: int = 10,
        window_size: int = 10,
    ):
        self.client = LMStudioChatClient(base_url=base_url, model=model_name)
        self.output_dir = os.path.abspath(output_dir)
        self.retriever_results_path = os.path.abspath(retriever_results_path)
        self.dataset_dir = os.path.abspath(dataset_dir)
        self.goldens_file = os.path.abspath(goldens_file)
        self.top_k_rerank = top_k_rerank
        self.window_size = window_size

        os.makedirs(self.output_dir, exist_ok=True)
        self.dashboard_md = os.path.join(self.output_dir, "live_dashboard.md")
        self.metrics_json = os.path.join(self.output_dir, "live_metrics.json")
        self.summary_csv = os.path.join(self.output_dir, "live_summary.csv")
        self.rerank_results_file = os.path.join(self.output_dir, "rerank_results.json")

        self.goldens = self._load_goldens()
        self.gt_funcs_map = self._load_gt_functions()
        self.retriever_results = self._load_retriever_results()
        self.results: List[Dict[str, Any]] = self._load_existing_results()

    def _load_goldens(self) -> Dict[str, Any]:
        if os.path.exists(self.goldens_file):
            with open(self.goldens_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _load_gt_functions(self) -> Dict[str, Set[str]]:
        gt_funcs = {}
        for inst_id, g in self.goldens.items():
            funcs = set()
            qpath = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{inst_id}", "qrels", "test.tsv")
            if os.path.exists(qpath):
                try:
                    with open(qpath, "r", encoding="utf-8") as qf:
                        for line in qf:
                            parts = line.strip().split("\t")
                            if len(parts) >= 2 and parts[0] == inst_id:
                                sub = parts[1].split("/")
                                if len(sub) >= 2:
                                    funcs.add(sub[-1].lower())
                                    funcs.add(".".join(sub[1:]).lower())
                except Exception:
                    pass
            patch = g.get("patch", "")
            for m in re.finditer(r"@@\s+-\d+,\d+\s+\+\d+,\d+\s+@@\s*(?:def|class)?\s*([a-zA-Z0-9_]+)", patch):
                fn = m.group(1).lower()
                if len(fn) > 1 and fn not in ["def", "class"]:
                    funcs.add(fn)
            gt_funcs[inst_id] = funcs
        return gt_funcs

    def _load_retriever_results(self) -> Dict[str, List[str]]:
        if not os.path.exists(self.retriever_results_path):
            print(f"[!] Warning: Retriever results file not found at {self.retriever_results_path}")
            return {}
        with open(self.retriever_results_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        results = {}
        for item in data:
            results[item["instance_id"]] = item.get("docs", [])
        return results

    def _load_existing_results(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.metrics_json):
            try:
                with open(self.metrics_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("task_results", [])
            except Exception:
                pass
        return []

    def _load_corpus_docs(self, instance_id: str) -> Dict[str, str]:
        """Loads doc_id -> code snippet mapping from corpus.jsonl."""
        corpus_path = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{instance_id}", "corpus.jsonl")
        doc_map = {}
        if os.path.exists(corpus_path):
            with open(corpus_path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        obj = json.loads(line)
                        d_id = obj.get("_id")
                        txt = obj.get("text", "")
                        if d_id and txt:
                            # Cap single doc snippet to ~3,000 characters
                            doc_map[d_id] = txt[:3000]
                    except Exception:
                        pass
        return doc_map

    def _load_query(self, instance_id: str) -> str:
        q_path = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{instance_id}", "queries.jsonl")
        if os.path.exists(q_path):
            with open(q_path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        q = json.loads(line)
                        if q.get("_id") == instance_id:
                            return q.get("text", "")
                    except Exception:
                        pass
        if instance_id in self.goldens:
            return self.goldens[instance_id].get("problem_statement", "")
        return ""

    def build_rerank_prompt(self, query: str, candidate_docs: List[str], doc_map: Dict[str, str]) -> str:
        """Constructs SWERank's official listwise ranking prompt."""
        num = len(candidate_docs)
        # Cap query length to ~2,000 characters
        truncated_query = query[:2000]

        prompt_parts = [
            f"I will provide you with {num} code functions, each indicated by a numerical identifier [].",
            f" Rank the code functions based on their relevance to contain the faults causing the GitHub issue: {truncated_query}.\n\n"
        ]

        for idx, doc_id in enumerate(candidate_docs, 1):
            snippet = doc_map.get(doc_id, f"# Function identifier: {doc_id}")
            prompt_parts.append(f"[{idx}] {snippet}\n\n")

        example_ordering = " > ".join(f"[{i}]" for i in range(1, min(4, num + 1)))
        prompt_parts.append(
            f"GitHub Issue: {truncated_query}.\n"
            f"Rank the {num} code functions above based on their relevance to contain the faults causing the GitHub issue. "
            f"All the code functions should be included and listed using identifiers, in descending order of relevance. "
            f"The output format should be [] > [], e.g., {example_ordering}. "
            f"Only respond with the ranking results, do not say any word or explain."
        )

        return "".join(prompt_parts)

    def run_task(self, instance_id: str) -> Dict[str, Any]:
        """Executes Phase 2 LLM Reranking on the top candidates from Phase 1."""
        t_start = time.perf_counter()

        phase1_docs = self.retriever_results.get(instance_id, [])
        if not phase1_docs:
            return {
                "instance_id": instance_id,
                "status": "SKIPPED_NO_PHASE1_DATA",
                "total_time_s": 0.0,
                "total_tokens": 0,
            }

        query = self._load_query(instance_id)
        doc_map = self._load_corpus_docs(instance_id)

        # Select candidates for reranking (e.g. Top 10 from Phase 1)
        k = min(self.top_k_rerank, len(phase1_docs))
        cands_to_rerank = phase1_docs[:k]
        remaining_docs = phase1_docs[k:]

        prompt = self.build_rerank_prompt(query, cands_to_rerank, doc_map)

        # Query LM Studio LLM
        response_text, p_tok, c_tok = self.client.generate_ranking(prompt)
        tot_tok = p_tok + c_tok

        # Parse ranking order
        order = parse_permutation_response(response_text, len(cands_to_rerank))
        reranked_top = [cands_to_rerank[i] for i in order]
        final_ranked_docs = reranked_top + remaining_docs

        # Extract Files and Functions
        found_files = []
        found_edit_locs = {}
        seen_files = set()
        seen_funcs = set()
        top_artifacts = []

        for rank, doc_id in enumerate(final_ranked_docs[:50], 1):
            fpath, func = parse_doc_id(doc_id)
            if not fpath:
                continue
            if fpath not in seen_files:
                seen_files.add(fpath)
                found_files.append(fpath)
            if func:
                if fpath not in found_edit_locs:
                    found_edit_locs[fpath] = []
                func_entry = f"function: {func}"
                if func_entry not in found_edit_locs[fpath]:
                    found_edit_locs[fpath].append(func_entry)
            top_artifacts.append({"doc_id": doc_id, "rank": rank})

        agentless_files = found_files[:3]
        agentless_locs = {f: found_edit_locs.get(f, [])[:5] for f in agentless_files}

        # Evaluate Granular Metrics
        g = self.goldens.get(instance_id, {})
        gt_files = set(g.get("gt_files", []))
        gt_funcs = self.gt_funcs_map.get(instance_id, set())

        file_top1 = any(f in gt_files for f in found_files[:1])
        file_top3 = any(f in gt_files for f in found_files[:3])
        file_top5 = any(f in gt_files for f in found_files[:5])

        cand_funcs = []
        seen_cand = set()
        for doc_id in final_ranked_docs:
            _, func = parse_doc_id(doc_id)
            if func:
                f_clean = func.lower().strip()
                if f_clean not in seen_cand:
                    seen_cand.add(f_clean)
                    tokens = {f_clean, *[p for p in f_clean.split(".") if p]}
                    cand_funcs.append(tokens)

        func_top1 = any(any(fn in gt_funcs for fn in c) for c in cand_funcs[:1]) if gt_funcs else False
        func_top3 = any(any(fn in gt_funcs for fn in c) for c in cand_funcs[:3]) if gt_funcs else False
        func_top5 = any(any(fn in gt_funcs for fn in c) for c in cand_funcs[:5]) if gt_funcs else False

        elapsed_s = round(time.perf_counter() - t_start, 2)

        # Export Agentless Stage 6 loc_outputs.jsonl
        task_out_dir = os.path.join(self.output_dir, instance_id, "swerank_fl")
        os.makedirs(task_out_dir, exist_ok=True)
        loc_file = os.path.join(task_out_dir, "loc_outputs.jsonl")

        loc_entry = {
            "instance_id": instance_id,
            "found_files": agentless_files,
            "found_edit_locs": agentless_locs,
            "found_related_locs": agentless_locs,
            "additional_artifact_loc_file": {
                "source": "SWErank_Rerank",
                "top_candidates": top_artifacts[:20],
                "llm_ordering_raw": response_text,
            },
            "file_traj": {"source": "SWErank_Rerank", "usage": {"prompt_tokens": p_tok, "completion_tokens": c_tok}},
            "related_loc_traj": [{"source": "SWErank_Rerank", "usage": {"prompt_tokens": p_tok, "completion_tokens": c_tok}}],
            "edit_loc_traj": [{"source": "SWErank_Rerank", "usage": {"prompt_tokens": p_tok, "completion_tokens": c_tok}}],
        }

        with open(loc_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(loc_entry) + "\n")

        task_result = {
            "instance_id": instance_id,
            "status": "DONE",
            "fl_file_top1": file_top1,
            "fl_file_top3": file_top3,
            "fl_file_top5": file_top5,
            "fl_func_top1": func_top1,
            "fl_func_top3": func_top3,
            "fl_func_top5": func_top5,
            "rerank_order": order,
            "prompt_tokens": p_tok,
            "completion_tokens": c_tok,
            "total_tokens": tot_tok,
            "total_time_s": elapsed_s,
            "final_docs": final_ranked_docs[:100],
            "timestamp": datetime.now().isoformat(),
        }

        return task_result

    def save_live_artifacts(self):
        """Updates live_dashboard.md, live_metrics.json, live_summary.csv with side-by-side comparisons."""
        valid_tasks = [r for r in self.results if r.get("status") == "DONE"]
        total = len(valid_tasks)
        if total == 0:
            return

        # Load Phase 1 metrics for dynamic side-by-side comparison
        p1_metrics_file = os.path.join(WORKSPACE_ROOT, "results", "swerank_phase1_embedding", "live_metrics.json")
        p1_summary = {}
        p1_task_map = {}
        if os.path.exists(p1_metrics_file):
            try:
                with open(p1_metrics_file, "r", encoding="utf-8") as f:
                    p1_data = json.load(f)
                    p1_summary = p1_data.get("summary", {})
                    for item in p1_data.get("task_results", []):
                        p1_task_map[item["instance_id"]] = item
            except Exception:
                pass

        p1_f1_pct = p1_summary.get("file_loc_top1_pct", 71.17)
        p1_f3_pct = p1_summary.get("file_loc_top3_pct", 90.15)
        p1_f5_pct = p1_summary.get("file_loc_top5_pct", 93.07)
        p1_fn1_pct = p1_summary.get("func_loc_top1_pct", 15.33)
        p1_fn3_pct = p1_summary.get("func_loc_top3_pct", 61.31)
        p1_fn5_pct = p1_summary.get("func_loc_top5_pct", 70.80)

        f1 = sum(1 for r in valid_tasks if r.get("fl_file_top1"))
        f3 = sum(1 for r in valid_tasks if r.get("fl_file_top3"))
        f5 = sum(1 for r in valid_tasks if r.get("fl_file_top5"))

        fn1 = sum(1 for r in valid_tasks if r.get("fl_func_top1"))
        fn3 = sum(1 for r in valid_tasks if r.get("fl_func_top3"))
        fn5 = sum(1 for r in valid_tasks if r.get("fl_func_top5"))

        f1_pct = round(f1 / total * 100, 2)
        f3_pct = round(f3 / total * 100, 2)
        f5_pct = round(f5 / total * 100, 2)
        fn1_pct = round(fn1 / total * 100, 2)
        fn3_pct = round(fn3 / total * 100, 2)
        fn5_pct = round(fn5 / total * 100, 2)

        tot_tokens = sum(r.get("total_tokens", 0) for r in valid_tasks)
        tot_time = sum(r.get("total_time_s", 0.0) for r in valid_tasks)
        avg_time = round(tot_time / total, 2)

        summary = {
            "total_tasks_evaluated": total,
            "file_loc_top1_pct": f1_pct,
            "file_loc_top3_pct": f3_pct,
            "file_loc_top5_pct": f5_pct,
            "func_loc_top1_pct": fn1_pct,
            "func_loc_top3_pct": fn3_pct,
            "func_loc_top5_pct": fn5_pct,
            "gain_file_top1": round(f1_pct - p1_f1_pct, 2),
            "gain_func_top1": round(fn1_pct - p1_fn1_pct, 2),
            "gain_func_top5": round(fn5_pct - p1_fn5_pct, 2),
            "total_tokens": tot_tokens,
            "avg_latency_s": avg_time,
            "total_time_s": round(tot_time, 2),
            "last_updated": datetime.now().isoformat(),
        }

        metrics_data = {
            "summary": summary,
            "phase1_baseline": p1_summary,
            "task_results": self.results,
        }
        with open(f"{self.metrics_json}.tmp", "w", encoding="utf-8") as f:
            json.dump(metrics_data, f, indent=2)
        os.replace(f"{self.metrics_json}.tmp", self.metrics_json)

        with open(f"{self.summary_csv}.tmp", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "instance_id", "status", "fl_file_top1", "fl_file_top3", "fl_file_top5",
                    "fl_func_top1", "fl_func_top3", "fl_func_top5",
                    "prompt_tokens", "completion_tokens", "total_tokens", "total_time_s", "timestamp"
                ]
            )
            writer.writeheader()
            for r in self.results:
                writer.writerow({
                    "instance_id": r.get("instance_id"),
                    "status": r.get("status"),
                    "fl_file_top1": r.get("fl_file_top1"),
                    "fl_file_top3": r.get("fl_file_top3"),
                    "fl_file_top5": r.get("fl_file_top5"),
                    "fl_func_top1": r.get("fl_func_top1"),
                    "fl_func_top3": r.get("fl_func_top3"),
                    "fl_func_top5": r.get("fl_func_top5"),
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
            f.write("# 📊 SWERank Phase 2: LLM Reranking Live Dashboard\n\n")
            f.write(f"**Model:** `{self.client.model}` | **Backend:** `LM Studio (/v1/chat/completions)`\n")
            f.write(f"**Tasks Processed:** `{total}` / 274 | **Last Updated:** `{summary['last_updated']}`\n\n")

            f.write("## 🎯 Side-by-Side Comparison: Before (Phase 1) vs After (Phase 2)\n\n")
            f.write("| Metric | Phase 1 (Embedding) | Phase 2 (Reranked) | Reranking Gain (Δ) | Count |\n")
            f.write("| :--- | :---: | :---: | :---: | :---: |\n")
            f.write(f"| **File@1** | {p1_f1_pct}% | **{f1_pct}%** | {fmt_delta(f1_pct, p1_f1_pct)} | {f1}/{total} |\n")
            f.write(f"| **File@3** | {p1_f3_pct}% | **{f3_pct}%** | {fmt_delta(f3_pct, p1_f3_pct)} | {f3}/{total} |\n")
            f.write(f"| **File@5** | {p1_f5_pct}% | **{f5_pct}%** | {fmt_delta(f5_pct, p1_f5_pct)} | {f5}/{total} |\n")
            f.write(f"| **Function@1** | {p1_fn1_pct}% | **{fn1_pct}%** | {fmt_delta(fn1_pct, p1_fn1_pct)} | {fn1}/{total} |\n")
            f.write(f"| **Function@3** | {p1_fn3_pct}% | **{fn3_pct}%** | {fmt_delta(fn3_pct, p1_fn3_pct)} | {fn3}/{total} |\n")
            f.write(f"| **Function@5** | {p1_fn5_pct}% | **{fn5_pct}%** | {fmt_delta(fn5_pct, p1_fn5_pct)} | {fn5}/{total} |\n")
            f.write(f"| **Avg Latency** | ~35.5s | **{avg_time}s** | - | Total: {round(tot_time/60, 1)}m |\n")
            f.write(f"| **Total Tokens** | 32,220,701 | **{tot_tokens:,}** | - | P: {sum(r.get('prompt_tokens',0) for r in valid_tasks):,} / C: {sum(r.get('completion_tokens',0) for r in valid_tasks):,} |\n\n")

            f.write("## 📋 Recent Tasks Real-Time Log (Before $\\rightarrow$ After)\n\n")
            f.write("| # | Task ID | File@1 (P1 $\\rightarrow$ P2) | Func@1 (P1 $\\rightarrow$ P2) | Func@5 (P1 $\\rightarrow$ P2) | Tokens | Time | Status |\n")
            f.write("| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            for idx, r in enumerate(reversed(valid_tasks[-30:])):
                tid = r["instance_id"]
                p1_item = p1_task_map.get(tid, {})

                def comp_mark(p1_val, p2_val):
                    p1_s = "✓" if p1_val else "✗"
                    p2_s = "✓" if p2_val else "✗"
                    if not p1_val and p2_val:
                        return f"{p1_s} $\\rightarrow$ **{p2_s}** 🟢"
                    elif p1_val and not p2_val:
                        return f"{p1_s} $\\rightarrow$ **{p2_s}** 🔴"
                    else:
                        return f"{p1_s} $\\rightarrow$ {p2_s}"

                f1_str = comp_mark(p1_item.get("fl_file_top1"), r.get("fl_file_top1"))
                fn1_str = comp_mark(p1_item.get("fl_func_top1"), r.get("fl_func_top1"))
                fn5_str = comp_mark(p1_item.get("fl_func_top5"), r.get("fl_func_top5"))

                tok = f"{r.get('total_tokens', 0):,}"
                lat = f"{r.get('total_time_s', 0)}s"
                f.write(f"| {total - idx} | `{tid}` | {f1_str} | {fn1_str} | {fn5_str} | {tok} | {lat} | **{r.get('status')}** |\n")

        os.replace(f"{self.dashboard_md}.tmp", self.dashboard_md)

    def print_task_card(self, r: Dict[str, Any]):
        inst = r["instance_id"]
        status = r["status"]
        if status != "DONE":
            print(f"[!] Task {inst} failed or skipped: {r.get('error', status)}")
            return

        f1 = "✓" if r.get("fl_file_top1") else "✗"
        f3 = "✓" if r.get("fl_file_top3") else "✗"
        fn1 = "✓" if r.get("fl_func_top1") else "✗"
        fn5 = "✓" if r.get("fl_func_top5") else "✗"
        tok = r.get("total_tokens", 0)
        tot_s = r.get("total_time_s", 0)

        print("\n" + "=" * 70)
        print(f" 🎯 SWERANK PHASE 2 RERANK COMPLETED: {inst}")
        print("=" * 70)
        print(f"  File Localization    : File@1 [{f1}] | File@3 [{f3}] | File@5 [{'✓' if r.get('fl_file_top5') else '✗'}]")
        print(f"  Function Localization: Func@1 [{fn1}] | Func@3 [{'✓' if r.get('fl_func_top3') else '✗'}] | Func@5 [{fn5}]")
        print(f"  Execution Time       : {tot_s}s")
        print(f"  Token Usage          : {tok:,} tokens (P: {r.get('prompt_tokens', 0):,}, C: {r.get('completion_tokens', 0):,})")
        print(f"  Live Dashboard       : {self.dashboard_md}")
        print("=" * 70 + "\n")

    def run_all(self, target_id: Optional[str] = None, limit: Optional[int] = None, force: bool = False):
        all_tasks = sorted(list(self.retriever_results.keys()))
        if target_id:
            tasks_to_run = [target_id]
        else:
            tasks_to_run = all_tasks

        if limit and limit > 0:
            tasks_to_run = tasks_to_run[:limit]

        completed_ids = {r["instance_id"] for r in self.results if r.get("status") == "DONE"}
        print(f"[*] Starting SWERank Phase 2: LLM Reranking on {len(tasks_to_run)} tasks...")
        print(f"[*] LM Studio Endpoint: {self.client.endpoint} | Model: {self.client.model}")
        print(f"[*] Retriever Results : {self.retriever_results_path}")
        print(f"[*] Output Directory  : {self.output_dir}\n")

        for idx, tid in enumerate(tasks_to_run, 1):
            if not force and tid in completed_ids:
                print(f"[{idx}/{len(tasks_to_run)}] Skipping already completed task: {tid}")
                continue

            print(f"[{idx}/{len(tasks_to_run)}] Reranking {tid}...")
            res = self.run_task(tid)

            self.results = [r for r in self.results if r.get("instance_id") != tid]
            self.results.append(res)

            self.print_task_card(res)
            self.save_live_artifacts()


def main():
    parser = argparse.ArgumentParser(description="Run SWERank Phase 2 LLM Reranking via LM Studio.")
    parser.add_argument("--base_url", type=str, default="http://localhost:1234/v1", help="LM Studio base URL")
    parser.add_argument("--model", type=str, default="swerankllm-small", help="Model ID in LM Studio")
    parser.add_argument("--output_dir", type=str, default="results/swerank_phase2_rerank", help="Output directory")
    parser.add_argument("--retriever_results", type=str, default=DEFAULT_RETRIEVER_RESULTS, help="Phase 1 retriever results JSON")
    parser.add_argument("--dataset_dir", type=str, default=DATASETS_DIR, help="BEIR dataset directory")
    parser.add_argument("--goldens_file", type=str, default=GOLDENS_FILE, help="SWE-bench Lite goldens JSON")
    parser.add_argument("--top_k_rerank", type=int, default=10, help="Number of Phase 1 candidates to rerank")
    parser.add_argument("--target_id", type=str, default=None, help="Evaluate a single instance ID")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of tasks to evaluate")
    parser.add_argument("--force", action="store_true", help="Force re-evaluation of completed tasks")

    args = parser.parse_args()

    pipeline = SWERankRerankPipeline(
        base_url=args.base_url,
        model_name=args.model,
        output_dir=args.output_dir,
        retriever_results_path=args.retriever_results,
        dataset_dir=args.dataset_dir,
        goldens_file=args.goldens_file,
        top_k_rerank=args.top_k_rerank,
    )

    pipeline.run_all(target_id=args.target_id, limit=args.limit, force=args.force)


if __name__ == "__main__":
    main()
