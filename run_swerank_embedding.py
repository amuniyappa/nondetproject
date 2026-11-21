#!/usr/bin/env python3
"""
SWERank Phase 1: Embedding-Based Fault Localization & Candidate Retrieval.

Connects to LM Studio's OpenAI-compatible /v1/embeddings endpoint to:
1. Embed the SWE-bench issue description (with SWERank's official instruction prefix).
2. Embed candidate function snippets from the pre-indexed BEIR corpus in datasets/.
3. Compute cosine similarity scores and rank candidate functions and files.
4. Track token consumption (queries + corpus) and execution latency per task.
5. Record granular localization metrics: File@1, File@3, File@5, Function@1, Function@3, Function@5.
6. Export results in formats compatible with both:
   - SWERank Phase 2 Reranker (retriever_results.json / convert_format.py)
   - Agentless Phase 3 Program Repair (loc_outputs.jsonl)
7. Maintain live_dashboard.md, live_metrics.json, and live_summary.csv.
"""

import argparse
import csv
from datetime import datetime
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import requests

WORKSPACE_ROOT = os.path.dirname(os.path.abspath(__file__))
GOLDENS_FILE = os.path.join(WORKSPACE_ROOT, "swe_bench_lite_goldens.json")
DATASETS_DIR = os.path.join(WORKSPACE_ROOT, "datasets")

SWERANK_LARGE_QUERY_PREFIX = (
    "Instruct: Given a github issue, identify the code that needs to be changed to fix the issue.\nQuery: "
)


def parse_doc_id(doc_id: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Parses SWErank document IDs like:
      - 'django/forms/widgets.py/Media/merge' -> ('django/forms/widgets.py', 'Media.merge')
      - 'sympy/core/expr.py/Expr/diff' -> ('sympy/core/expr.py', 'Expr.diff')
      - 'astropy/modeling/separable.py/_cstack' -> ('astropy/modeling/separable.py', '_cstack')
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


class EmbeddingCache:
    """Persistent SQLite cache for text embeddings to eliminate redundant calls."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self._init_db()

    def _init_db(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    hash TEXT PRIMARY KEY,
                    embedding BLOB,
                    dim INTEGER
                )
            """)

    def get(self, text: str) -> Optional[np.ndarray]:
        h = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cur = self.conn.cursor()
        cur.execute("SELECT embedding, dim FROM embeddings WHERE hash = ?", (h,))
        row = cur.fetchone()
        if row:
            raw, dim = row
            return np.frombuffer(raw, dtype=np.float32)
        return None

    def set_batch(self, items: List[Tuple[str, np.ndarray]]):
        records = []
        for text, vec in items:
            h = hashlib.sha256(text.encode("utf-8")).hexdigest()
            raw = vec.astype(np.float32).tobytes()
            records.append((h, raw, vec.shape[0]))
        with self.conn:
            self.conn.executemany("""
                INSERT OR REPLACE INTO embeddings (hash, embedding, dim)
                VALUES (?, ?, ?)
            """, records)

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass


class LMStudioEmbeddingClient:
    """Client for LM Studio OpenAI-compatible /v1/embeddings endpoint."""

    def __init__(self, base_url: str = "http://localhost:1234/v1", model: str = "swerankembed-large", timeout: int = 120):
        self.base_url = base_url.rstrip("/")
        if not self.base_url.endswith("/v1"):
            self.base_url += "/v1"
        self.endpoint = f"{self.base_url}/embeddings"
        self.model = model
        self.timeout = timeout
        self.session = requests.Session()

    def embed_texts(self, texts: List[str]) -> Tuple[List[np.ndarray], int]:
        """
        Sends texts in a batch to LM Studio and returns normalized numpy embeddings and tokens used.
        Automatically splits batches or truncates texts if context limits are encountered.
        """
        if not texts:
            return [], 0

        # Safety cap: no single text should exceed 8,000 chars (~2,000 tokens)
        texts = [t[:8000] if len(t) > 8000 else t for t in texts]

        payload = {
            "model": self.model,
            "input": texts if len(texts) > 1 else texts[0],
        }

        retries = 3
        backoff = 2
        for attempt in range(retries):
            try:
                res = self.session.post(self.endpoint, json=payload, timeout=self.timeout)
                if res.status_code == 200:
                    data = res.json()
                    embs_data = data.get("data", [])
                    # Sort by index if returned
                    embs_data = sorted(embs_data, key=lambda x: x.get("index", 0))
                    vecs = []
                    for item in embs_data:
                        v = np.array(item["embedding"], dtype=np.float32)
                        norm = np.linalg.norm(v)
                        if norm > 1e-12:
                            v = v / norm
                        vecs.append(v)

                    # Tokens tracking
                    usage = data.get("usage", {})
                    tokens = usage.get("prompt_tokens") or usage.get("total_tokens")
                    if not tokens:
                        # Fallback heuristic: ~1 token per 3.8 chars
                        tokens = sum(max(1, len(t) // 4) for t in texts)

                    return vecs, tokens
                elif res.status_code in (400, 413, 500) and any(kw in res.text.lower() for kw in ["context", "size", "exceeded", "limit", "exceed_context_size_error"]):
                    # Context size exceeded: adaptively split batch or truncate single text
                    if len(texts) > 1:
                        mid = len(texts) // 2
                        v1, t1 = self.embed_texts(texts[:mid])
                        v2, t2 = self.embed_texts(texts[mid:])
                        return v1 + v2, t1 + t2
                    else:
                        # Single text exceeded context length, truncate in half and retry
                        truncated = texts[0][: max(100, len(texts[0]) // 2)]
                        return self.embed_texts([truncated])
                else:
                    err_msg = res.text
                    if attempt < retries - 1:
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    raise RuntimeError(f"Embedding request failed [{res.status_code}]: {err_msg}")
            except Exception as e:
                if attempt < retries - 1:
                    time.sleep(backoff)
                    backoff *= 2
                    continue
                raise e
        return [], 0


class SWERankEmbeddingPipeline:
    def __init__(
        self,
        base_url: str = "http://localhost:1234/v1",
        model_name: str = "swerankembed-large",
        output_dir: str = "results/swerank_phase1_embedding",
        dataset_dir: str = DATASETS_DIR,
        goldens_file: str = GOLDENS_FILE,
        batch_size: int = 32,
        top_k: int = 100,
    ):
        self.client = LMStudioEmbeddingClient(base_url=base_url, model=model_name)
        self.output_dir = os.path.abspath(output_dir)
        self.dataset_dir = os.path.abspath(dataset_dir)
        self.goldens_file = os.path.abspath(goldens_file)
        self.batch_size = batch_size
        self.top_k = top_k

        os.makedirs(self.output_dir, exist_ok=True)
        self.cache_db = os.path.join(self.output_dir, ".cache_embeddings.sqlite")
        self.cache = EmbeddingCache(self.cache_db)

        self.dashboard_md = os.path.join(self.output_dir, "live_dashboard.md")
        self.metrics_json = os.path.join(self.output_dir, "live_metrics.json")
        self.summary_csv = os.path.join(self.output_dir, "live_summary.csv")
        self.retriever_results_file = os.path.join(self.output_dir, "retriever_results.json")

        self.goldens = self._load_goldens()
        self.gt_funcs_map = self._load_gt_functions()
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
            # 1. From qrels
            qpath = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{inst_id}", "qrels", "test.tsv")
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
            # 2. From patch diff headers
            patch = g.get("patch", "")
            for m in re.finditer(r"@@\s+-\d+,\d+\s+\+\d+,\d+\s+@@\s*(?:def|class)?\s*([a-zA-Z0-9_]+)", patch):
                fn = m.group(1).lower()
                if len(fn) > 1 and fn not in ["def", "class"]:
                    funcs.add(fn)
            gt_funcs[inst_id] = funcs
        return gt_funcs

    def _load_existing_results(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.metrics_json):
            try:
                with open(self.metrics_json, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("task_results", [])
            except Exception:
                pass
        return []

    def get_task_list(self) -> List[str]:
        """Discovers tasks that have BEIR corpora in datasets/ matching swe-bench-lite-function_*."""
        prefix = "swe-bench-lite-function_"
        tasks = []
        if os.path.exists(self.dataset_dir):
            for d in sorted(os.listdir(self.dataset_dir)):
                if d.startswith(prefix):
                    inst_id = d[len(prefix):]
                    tasks.append(inst_id)
        # Fallback to all goldens if no prefix found
        if not tasks:
            tasks = sorted(list(self.goldens.keys()))
        return tasks

    def embed_corpus_cached(self, docs: List[Dict[str, str]]) -> Tuple[np.ndarray, int]:
        """Fetches embeddings from cache or calls LM Studio in batches with live progress."""
        vecs = [None] * len(docs)
        uncached_indices = []
        uncached_texts = []

        for idx, doc in enumerate(docs):
            text = doc["text"]
            cached_vec = self.cache.get(text)
            if cached_vec is not None:
                vecs[idx] = cached_vec
            else:
                uncached_indices.append(idx)
                uncached_texts.append(text)

        total_docs = len(docs)
        cached_count = total_docs - len(uncached_texts)
        if cached_count > 0:
            print(f"  [Cache Hit] Reusing {cached_count:,}/{total_docs:,} precomputed embeddings ({round(cached_count/total_docs*100, 1)}%)")

        total_tokens = 0
        n_uncached = len(uncached_texts)
        if n_uncached > 0:
            print(f"  [Embedding] Processing {n_uncached:,} new snippets in batches of {self.batch_size}...")
            new_cache_items = []
            t_batch_start = time.perf_counter()

            for b_start in range(0, n_uncached, self.batch_size):
                b_texts = uncached_texts[b_start : b_start + self.batch_size]
                b_indices = uncached_indices[b_start : b_start + self.batch_size]
                batch_vecs, b_tokens = self.client.embed_texts(b_texts)
                total_tokens += b_tokens
                for orig_idx, vec, text in zip(b_indices, batch_vecs, b_texts):
                    vecs[orig_idx] = vec
                    new_cache_items.append((text, vec))

                # Periodically save to SQLite every 256 items to prevent data loss
                if len(new_cache_items) >= 256:
                    self.cache.set_batch(new_cache_items)
                    new_cache_items = []

                # Progress calculation
                done_count = min(b_start + len(b_texts), n_uncached)
                elapsed_b = time.perf_counter() - t_batch_start
                rate = done_count / elapsed_b if elapsed_b > 0 else 0
                remaining = n_uncached - done_count
                eta_s = int(remaining / rate) if rate > 0 else 0
                eta_str = f"{eta_s//60}m {eta_s%60:02d}s" if eta_s >= 60 else f"{eta_s}s"

                pct = (done_count / n_uncached) * 100
                sys.stdout.write(
                    f"\r  --> [{done_count:,}/{n_uncached:,} ({pct:5.1f}%)] "
                    f"Speed: {rate:4.1f} snips/s | Tokens: {total_tokens:,} | ETA: {eta_str}   "
                )
                sys.stdout.flush()

            if new_cache_items:
                self.cache.set_batch(new_cache_items)
            print()  # New line after progress bar finishes

        matrix = np.vstack(vecs)
        return matrix, total_tokens

    def run_task(self, instance_id: str) -> Dict[str, Any]:
        """Performs embedding retrieval and evaluation for a single instance."""
        t_start = time.perf_counter()
        inst_dir = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{instance_id}")
        corpus_file = os.path.join(inst_dir, "corpus.jsonl")
        query_file = os.path.join(inst_dir, "queries.jsonl")

        if not os.path.exists(corpus_file) or not os.path.exists(query_file):
            return {
                "instance_id": instance_id,
                "status": "SKIPPED_NO_DATA",
                "error": f"Missing corpus or query in {inst_dir}",
                "total_time_s": 0.0,
                "total_tokens": 0,
            }

        # 1. Read Query
        query_text = ""
        with open(query_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    q = json.loads(line)
                    if q.get("_id") == instance_id:
                        query_text = q.get("text", "")
                        break
                except Exception:
                    pass

        if not query_text and instance_id in self.goldens:
            query_text = self.goldens[instance_id].get("problem_statement", "")

        query_with_prefix = f"{SWERANK_LARGE_QUERY_PREFIX}{query_text}"

        # 2. Read Corpus
        corpus_docs = []
        with open(corpus_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    item = json.loads(line)
                    doc_id = item.get("_id", "")
                    text = item.get("text", "")
                    if doc_id and text:
                        if len(text) > 8000:
                            text = text[:8000]
                        corpus_docs.append({"doc_id": doc_id, "text": text})
                except Exception:
                    pass

        if not corpus_docs:
            return {
                "instance_id": instance_id,
                "status": "ERROR_EMPTY_CORPUS",
                "total_time_s": round(time.perf_counter() - t_start, 2),
                "total_tokens": 0,
            }

        # 3. Embed Query
        q_vecs, q_tokens = self.client.embed_texts([query_with_prefix])
        q_vec = q_vecs[0]

        # 4. Embed Corpus (Cached)
        doc_matrix, corpus_tokens = self.embed_corpus_cached(corpus_docs)
        total_tokens = q_tokens + corpus_tokens

        # 5. Compute Cosine Similarity (both query and corpus vectors are unit normalized)
        # dot product between (dim,) and (N, dim) -> (N,)
        scores = np.dot(doc_matrix, q_vec)

        # Sort descending
        ranked_indices = np.argsort(-scores)

        # Ranked document IDs
        ranked_docs = [corpus_docs[idx]["doc_id"] for idx in ranked_indices]
        ranked_scores = [float(scores[idx]) for idx in ranked_indices]

        # Save top-K for SWERank reranker
        top_k_docs = ranked_docs[: self.top_k]

        # 6. Extract Files and Functions for Agentless
        found_files = []
        found_edit_locs = {}
        seen_files = set()
        seen_funcs = set()
        top_candidate_artifacts = []

        for doc_id, score in zip(ranked_docs[:50], ranked_scores[:50]):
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

            top_candidate_artifacts.append({"doc_id": doc_id, "score": score})

        # Keep top-3 files and top-5 functions per file for Agentless output
        agentless_files = found_files[:3]
        agentless_locs = {f: found_edit_locs.get(f, [])[:5] for f in agentless_files}

        # 7. Evaluate Granular Metrics
        g = self.goldens.get(instance_id, {})
        gt_files = set(g.get("gt_files", []))
        gt_funcs = self.gt_funcs_map.get(instance_id, set())

        file_top1 = any(f in gt_files for f in found_files[:1])
        file_top3 = any(f in gt_files for f in found_files[:3])
        file_top5 = any(f in gt_files for f in found_files[:5])

        # Evaluate function accuracy
        pred_funcs = []
        for doc_id in ranked_docs:
            _, func = parse_doc_id(doc_id)
            if func:
                for sub in func.lower().split("."):
                    if sub and sub not in pred_funcs:
                        pred_funcs.append(sub)

        func_top1 = any(fn in gt_funcs for fn in pred_funcs[:1]) if gt_funcs else False
        func_top3 = any(fn in gt_funcs for fn in pred_funcs[:3]) if gt_funcs else False
        func_top5 = any(fn in gt_funcs for fn in pred_funcs[:5]) if gt_funcs else False

        elapsed_s = round(time.perf_counter() - t_start, 2)

        # 8. Export per-task Agentless loc_outputs.jsonl
        task_out_dir = os.path.join(self.output_dir, instance_id, "swerank_fl")
        os.makedirs(task_out_dir, exist_ok=True)
        loc_file = os.path.join(task_out_dir, "loc_outputs.jsonl")

        loc_entry = {
            "instance_id": instance_id,
            "found_files": agentless_files,
            "found_edit_locs": agentless_locs,
            "found_related_locs": agentless_locs,
            "additional_artifact_loc_file": {
                "source": "SWErank_Embedding",
                "top_candidates": top_candidate_artifacts[:20],
            },
            "file_traj": {"source": "SWErank_Embedding", "usage": {"prompt_tokens": q_tokens, "completion_tokens": 0}},
            "related_loc_traj": [{"source": "SWErank_Embedding", "usage": {"prompt_tokens": corpus_tokens, "completion_tokens": 0}}],
            "edit_loc_traj": [{"source": "SWErank_Embedding", "usage": {"prompt_tokens": total_tokens, "completion_tokens": 0}}],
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
            "corpus_size": len(corpus_docs),
            "top_docs": top_k_docs,
            "query_tokens": q_tokens,
            "corpus_tokens": corpus_tokens,
            "total_tokens": total_tokens,
            "total_time_s": elapsed_s,
            "timestamp": datetime.now().isoformat(),
        }

        return task_result

    def save_live_artifacts(self):
        """Updates live_dashboard.md, live_metrics.json, live_summary.csv, and retriever_results.json."""
        valid_tasks = [r for r in self.results if r.get("status") == "DONE"]
        total = len(valid_tasks)
        if total == 0:
            return

        f1 = sum(1 for r in valid_tasks if r.get("fl_file_top1"))
        f3 = sum(1 for r in valid_tasks if r.get("fl_file_top3"))
        f5 = sum(1 for r in valid_tasks if r.get("fl_file_top5"))

        fn1 = sum(1 for r in valid_tasks if r.get("fl_func_top1"))
        fn3 = sum(1 for r in valid_tasks if r.get("fl_func_top3"))
        fn5 = sum(1 for r in valid_tasks if r.get("fl_func_top5"))

        tot_tokens = sum(r.get("total_tokens", 0) for r in valid_tasks)
        tot_time = sum(r.get("total_time_s", 0.0) for r in valid_tasks)
        avg_time = round(tot_time / total, 2)

        summary = {
            "total_tasks_evaluated": total,
            "file_loc_top1_pct": round(f1 / total * 100, 2),
            "file_loc_top3_pct": round(f3 / total * 100, 2),
            "file_loc_top5_pct": round(f5 / total * 100, 2),
            "func_loc_top1_pct": round(fn1 / total * 100, 2),
            "func_loc_top3_pct": round(fn3 / total * 100, 2),
            "func_loc_top5_pct": round(fn5 / total * 100, 2),
            "total_tokens": tot_tokens,
            "avg_latency_s": avg_time,
            "total_time_s": round(tot_time, 2),
            "last_updated": datetime.now().isoformat(),
        }

        # 1. Write live_metrics.json
        metrics_data = {
            "summary": summary,
            "task_results": self.results,
        }
        with open(f"{self.metrics_json}.tmp", "w", encoding="utf-8") as f:
            json.dump(metrics_data, f, indent=2)
        os.replace(f"{self.metrics_json}.tmp", self.metrics_json)

        # 2. Write live_summary.csv
        with open(f"{self.summary_csv}.tmp", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "instance_id", "status", "fl_file_top1", "fl_file_top3", "fl_file_top5",
                    "fl_func_top1", "fl_func_top3", "fl_func_top5", "corpus_size",
                    "total_tokens", "total_time_s", "timestamp"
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
                    "corpus_size": r.get("corpus_size", 0),
                    "total_tokens": r.get("total_tokens", 0),
                    "total_time_s": r.get("total_time_s", 0.0),
                    "timestamp": r.get("timestamp"),
                })
        os.replace(f"{self.summary_csv}.tmp", self.summary_csv)

        # 3. Write live_dashboard.md
        with open(f"{self.dashboard_md}.tmp", "w", encoding="utf-8") as f:
            f.write("# 📊 SWERank Phase 1: Embedding Retrieval Live Dashboard\n\n")
            f.write(f"**Model:** `{self.client.model}` | **Backend:** `LM Studio (/v1/embeddings)`\n")
            f.write(f"**Tasks Processed:** `{total}` | **Last Updated:** `{summary['last_updated']}`\n\n")

            f.write("## 🎯 Fault Localization Metrics (Paper Aligned)\n\n")
            f.write("| Metric | Paper Target | Performance | Count |\n")
            f.write("| :--- | :--- | :--- | :--- |\n")
            f.write(f"| **File@1** | % Correct File | **{summary['file_loc_top1_pct']}%** | {f1}/{total} |\n")
            f.write(f"| **File@3** | Top-3 Files | **{summary['file_loc_top3_pct']}%** | {f3}/{total} |\n")
            f.write(f"| **File@5** | Top-5 Files | **{summary['file_loc_top5_pct']}%** | {f5}/{total} |\n")
            f.write(f"| **Function@1** | % Correct Function | **{summary['func_loc_top1_pct']}%** | {fn1}/{total} |\n")
            f.write(f"| **Function@3** | Top-3 Functions | **{summary['func_loc_top3_pct']}%** | {fn3}/{total} |\n")
            f.write(f"| **Function@5** | Top-5 Functions | **{summary['func_loc_top5_pct']}%** | {fn5}/{total} |\n")
            f.write(f"| **Average Latency** | Efficiency | **{avg_time}s** | Total: {round(tot_time/60, 1)}m |\n")
            f.write(f"| **Total Tokens Consumed** | Efficiency | **{tot_tokens:,}** | Embedding tokens |\n\n")

            f.write("## 📋 Recent Tasks Real-Time Log\n\n")
            f.write("| # | Task ID | File@1 | File@3 | Func@1 | Func@5 | Corpus | Tokens | Time | Status |\n")
            f.write("| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            for idx, r in enumerate(reversed(valid_tasks[-30:])):
                f1_s = "✓" if r.get("fl_file_top1") else "✗"
                f3_s = "✓" if r.get("fl_file_top3") else "✗"
                fn1_s = "✓" if r.get("fl_func_top1") else "✗"
                fn5_s = "✓" if r.get("fl_func_top5") else "✗"
                c_sz = f"{r.get('corpus_size', 0):,}"
                tok = f"{r.get('total_tokens', 0):,}"
                lat = f"{r.get('total_time_s', 0)}s"
                f.write(f"| {total - idx} | `{r['instance_id']}` | {f1_s} | {f3_s} | {fn1_s} | {fn5_s} | {c_sz} | {tok} | {lat} | **{r.get('status')}** |\n")

        os.replace(f"{self.dashboard_md}.tmp", self.dashboard_md)

        # 4. Write retriever_results.json (for SWERank Phase 2 Reranker)
        retriever_records = []
        for r in valid_tasks:
            if "top_docs" in r:
                retriever_records.append({
                    "instance_id": r["instance_id"],
                    "docs": r["top_docs"],
                })
        with open(f"{self.retriever_results_file}.tmp", "w", encoding="utf-8") as f:
            json.dump(retriever_records, f, indent=2)
        os.replace(f"{self.retriever_results_file}.tmp", self.retriever_results_file)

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
        c_sz = r.get("corpus_size", 0)

        print("\n" + "=" * 70)
        print(f" 🎯 SWERANK EMBEDDING TASK COMPLETED: {inst}")
        print("=" * 70)
        print(f"  File Localization    : File@1 [{f1}] | File@3 [{f3}] | File@5 [{'✓' if r.get('fl_file_top5') else '✗'}]")
        print(f"  Function Localization: Func@1 [{fn1}] | Func@3 [{'✓' if r.get('fl_func_top3') else '✗'}] | Func@5 [{fn5}]")
        print(f"  Corpus Snippets      : {c_sz:,} functions embedded")
        print(f"  Execution Time       : {tot_s}s")
        print(f"  Token Usage          : {tok:,} tokens (Query: {r.get('query_tokens', 0):,}, Corpus: {r.get('corpus_tokens', 0):,})")
        print(f"  Live Dashboard       : {self.dashboard_md}")
        print("=" * 70 + "\n")

    def run_all(self, target_id: Optional[str] = None, limit: Optional[int] = None, force: bool = False):
        all_tasks = self.get_task_list()
        if target_id:
            tasks_to_run = [target_id]
        else:
            tasks_to_run = all_tasks

        if limit and limit > 0:
            tasks_to_run = tasks_to_run[:limit]

        completed_ids = {r["instance_id"] for r in self.results if r.get("status") == "DONE"}
        print(f"[*] Starting SWERank Phase 1: Embedding Retrieval on {len(tasks_to_run)} tasks...")
        print(f"[*] LM Studio Endpoint: {self.client.endpoint} | Model: {self.client.model}")
        print(f"[*] Output Directory  : {self.output_dir}\n")

        for idx, tid in enumerate(tasks_to_run, 1):
            if not force and tid in completed_ids:
                print(f"[{idx}/{len(tasks_to_run)}] Skipping already completed task: {tid}")
                continue

            print(f"[{idx}/{len(tasks_to_run)}] Processing {tid}...")
            res = self.run_task(tid)

            # Update results
            self.results = [r for r in self.results if r.get("instance_id") != tid]
            self.results.append(res)

            self.print_task_card(res)
            self.save_live_artifacts()


def main():
    parser = argparse.ArgumentParser(description="Run SWERank Phase 1 Embedding Retrieval via LM Studio.")
    parser.add_argument("--base_url", type=str, default="http://localhost:1234/v1", help="LM Studio base URL")
    parser.add_argument("--model", type=str, default="swerankembed-large", help="Model ID in LM Studio")
    parser.add_argument("--output_dir", type=str, default="results/swerank_phase1_embedding", help="Output directory")
    parser.add_argument("--dataset_dir", type=str, default=DATASETS_DIR, help="BEIR dataset directory")
    parser.add_argument("--goldens_file", type=str, default=GOLDENS_FILE, help="SWE-bench Lite goldens JSON")
    parser.add_argument("--batch_size", type=int, default=32, help="Embedding batch size for LM Studio")
    parser.add_argument("--target_id", type=str, default=None, help="Evaluate a single instance ID")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of tasks to evaluate")
    parser.add_argument("--force", action="store_true", help="Force re-evaluation of completed tasks")

    args = parser.parse_args()

    pipeline = SWERankEmbeddingPipeline(
        base_url=args.base_url,
        model_name=args.model,
        output_dir=args.output_dir,
        dataset_dir=args.dataset_dir,
        goldens_file=args.goldens_file,
        batch_size=args.batch_size,
    )

    pipeline.run_all(target_id=args.target_id, limit=args.limit, force=args.force)


if __name__ == "__main__":
    main()

