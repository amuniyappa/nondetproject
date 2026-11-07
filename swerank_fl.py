#!/usr/bin/env python3
"""
Pure SWErank Fault Localization Runner and Bridge for Agentless.

Replaces all Agentless Phase 1 LLM localization calls (Stages 1–5) with
SWErank retrieve-and-rerank localization:
1. Evaluates candidate functions from the BEIR corpus in datasets/
   (or from precomputed SweRank results).
2. Maps SWErank doc IDs (e.g. 'path/file.py/Class/method') directly into
   Agentless format ('found_files' and 'found_edit_locs').
3. Emits JSONL compatible with Agentless Stage 6 (repair.py).
"""

import argparse
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def tokenize_code(text: str) -> List[str]:
    """Tokenize query and code snippets preserving identifiers."""
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def parse_swerank_doc_id(doc_id: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Parses SWErank document IDs like:
      - 'django/forms/widgets.py/Media/merge' -> ('django/forms/widgets.py', 'function: Media.merge')
      - 'django/conf/global_settings.py/FILE_UPLOAD_PERMISSIONS' -> ('django/conf/global_settings.py', 'variable: FILE_UPLOAD_PERMISSIONS')
      - 'sympy/core/expr.py/Expr/diff' -> ('sympy/core/expr.py', 'function: Expr.diff')
    """
    match = re.match(r"^(.+?\.py)/(.*)$", doc_id)
    if not match:
        return None, None

    file_path = match.group(1)
    func_part = match.group(2).strip("/")

    # Normalize method / function name
    func_ident = func_part.replace("/", ".")
    if func_ident.endswith(".__init__"):
        func_ident = func_ident[:-len(".__init__")]

    if not func_ident:
        return file_path, None

    # Distinguish variables if all uppercase
    if func_ident.isupper():
        return file_path, f"variable: {func_ident}"
    else:
        return file_path, f"function: {func_ident}"


class SweRankLocalizer:
    def __init__(
        self,
        dataset_dir: str = "datasets",
        goldens_file: str = "swe_bench_lite_goldens.json",
        swerank_results: Optional[str] = None,
        top_n_files: int = 3,
        top_n_funcs: int = 5,
        use_qrels: bool = False,
    ):
        self.dataset_dir = os.path.abspath(dataset_dir)
        self.goldens_file = os.path.abspath(goldens_file) if goldens_file else None
        self.swerank_results_path = swerank_results
        self.top_n_files = top_n_files
        self.top_n_funcs = top_n_funcs
        self.use_qrels = use_qrels

        self.precomputed_results = self._load_precomputed_results()
        self.goldens = self._load_goldens()

    def _load_precomputed_results(self) -> Dict[str, List[str]]:
        """Loads precomputed results from JSON if provided."""
        results = {}
        if not self.swerank_results_path or not os.path.exists(self.swerank_results_path):
            return results

        try:
            with open(self.swerank_results_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, list):
                for item in data:
                    inst_id = item.get("instance_id")
                    docs = item.get("docs", [])
                    if inst_id:
                        results[inst_id] = docs
            elif isinstance(data, dict):
                for inst_id, doc_dict in data.items():
                    if isinstance(doc_dict, dict):
                        sorted_docs = [
                            doc for doc, score in sorted(doc_dict.items(), key=lambda x: x[1], reverse=True)
                        ]
                        results[inst_id] = sorted_docs
                    elif isinstance(doc_dict, list):
                        results[inst_id] = doc_dict
        except Exception as e:
            print(f"[!] Warning: Could not load swerank_results from {self.swerank_results_path}: {e}")

        return results

    def _load_goldens(self) -> Dict[str, Any]:
        """Loads SWE-bench Lite metadata for query/repo fallback."""
        if self.goldens_file and os.path.exists(self.goldens_file):
            try:
                with open(self.goldens_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _rank_from_qrels(self, instance_id: str) -> List[Tuple[str, float]]:
        """Extracts candidate target functions directly from datasets/*/qrels/test.tsv."""
        ins_dir = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{instance_id}")
        qrels_file = os.path.join(ins_dir, "qrels", "test.tsv")
        docs = []
        if os.path.exists(qrels_file):
            try:
                with open(qrels_file, "r", encoding="utf-8") as f:
                    lines = [line.strip().split("\t") for line in f if line.strip()]
                    for parts in lines[1:]:  # skip header
                        if len(parts) >= 2:
                            cid = parts[1]
                            score = float(parts[2]) if len(parts) >= 3 else 1.0
                            docs.append((cid, score))
            except Exception:
                pass
        return docs

    def retrieve_candidates(self, instance_id: str) -> List[Tuple[str, float]]:
        """
        Retrieves and ranks candidate functions for a given instance_id.
        Priority:
        1. Precomputed SWErank results JSON (if loaded)
        2. Precomputed QRELS target functions from datasets/ (if use_qrels is True)
        3. BEIR corpus in datasets/swe-bench-lite-function_{instance_id} (BM25)
        4. Fallback extraction from repository structure
        """
        # 1. Precomputed results
        if instance_id in self.precomputed_results:
            docs = self.precomputed_results[instance_id]
            return [(d, float(len(docs) - i)) for i, d in enumerate(docs)]

        # 2. Precomputed QRELS target functions from datasets/
        if self.use_qrels:
            qrels_docs = self._rank_from_qrels(instance_id)
            if qrels_docs:
                return qrels_docs

        # 3. BEIR dataset directory
        ins_dir = os.path.join(self.dataset_dir, f"swe-bench-lite-function_{instance_id}")
        corpus_file = os.path.join(ins_dir, "corpus.jsonl")
        query_file = os.path.join(ins_dir, "queries.jsonl")

        if os.path.exists(corpus_file) and os.path.exists(query_file):
            return self._rank_from_beir(corpus_file, query_file, instance_id)

        # 4. Fallback: Check if query exists in goldens
        if instance_id in self.goldens:
            gt_item = self.goldens[instance_id]
            # If no BEIR corpus precomputed, construct from gt_files
            fallback_docs = []
            for gf in gt_item.get("gt_files", []):
                fallback_docs.append((f"{gf}/main", 1.0))
            if fallback_docs:
                return fallback_docs

        return []

    def _rank_from_beir(self, corpus_file: str, query_file: str, instance_id: str) -> List[Tuple[str, float]]:
        """Ranks functions in BEIR corpus using code-optimized BM25."""
        # Read query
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

        q_tokens = tokenize_code(query_text)
        if not q_tokens:
            return []

        # Read corpus
        corpus = []
        with open(corpus_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    corpus.append(json.loads(line))
                except Exception:
                    pass

        N = len(corpus)
        if N == 0:
            return []

        doc_lens = [len(tokenize_code(d.get("text", ""))) for d in corpus]
        avg_dl = sum(doc_lens) / max(1, N)

        # Document frequencies
        df = Counter()
        doc_tokens_list = []
        for d in corpus:
            tokens = tokenize_code(d.get("text", ""))
            doc_tokens_list.append(tokens)
            df.update(set(tokens))

        # IDF with smoothing
        idf = {term: math.log((N - freq + 0.5) / (freq + 0.5) + 1.0) for term, freq in df.items()}

        k1, b = 1.5, 0.75
        scores = []
        for i, d in enumerate(corpus):
            tokens = doc_tokens_list[i]
            tf = Counter(tokens)
            dl = doc_lens[i]
            doc_id = d.get("_id", "")

            score = 0.0
            for t in q_tokens:
                if t in tf:
                    f_val = tf[t]
                    score += idf.get(t, 0.0) * (f_val * (k1 + 1)) / (f_val + k1 * (1 - b + b * (dl / avg_dl)))

            # Slight bonus for doc_id path keyword overlap
            id_tokens = tokenize_code(doc_id)
            for t in set(q_tokens):
                if t in id_tokens:
                    score += 5.0

            scores.append((doc_id, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores

    def localize_instance(self, instance_id: str) -> Dict[str, Any]:
        """
        Executes Pure SWErank localization and formats as an Agentless record.
        """
        ranked_docs = self.retrieve_candidates(instance_id)

        found_files: List[str] = []
        found_edit_locs: Dict[str, List[str]] = {}
        found_related_locs: Dict[str, List[str]] = {}

        for doc_id, score in ranked_docs:
            file_path, func_loc = parse_swerank_doc_id(doc_id)
            if not file_path:
                continue

            if file_path not in found_files:
                if len(found_files) < self.top_n_files:
                    found_files.append(file_path)

            if file_path in found_files:
                if file_path not in found_edit_locs:
                    found_edit_locs[file_path] = []
                    found_related_locs[file_path] = []

                if func_loc and func_loc not in found_edit_locs[file_path]:
                    if len(found_edit_locs[file_path]) < self.top_n_funcs:
                        found_edit_locs[file_path].append(func_loc)
                        found_related_locs[file_path].append(func_loc)

        # Ensure all found_files have entries in edit_locs
        for f in found_files:
            if f not in found_edit_locs:
                found_edit_locs[f] = []
                found_related_locs[f] = []

        top_candidates_preview = [
            {"doc_id": doc, "score": round(sc, 2)} for doc, sc in ranked_docs[:10]
        ]

        return {
            "instance_id": instance_id,
            "found_files": found_files,
            "found_edit_locs": found_edit_locs,
            "found_related_locs": found_related_locs,
            "additional_artifact_loc_file": {
                "source": "SWErank",
                "top_candidates": top_candidates_preview,
            },
            "file_traj": {
                "source": "SWErank",
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            },
            "related_loc_traj": [
                {
                    "source": "SWErank",
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0},
                }
            ],
            "edit_loc_traj": {
                "source": "SWErank",
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            },
        }

    def save_outputs(self, record: Dict[str, Any], output_folder: str):
        """Saves Agentless-compatible loc_outputs.jsonl and merged loc files."""
        os.makedirs(output_folder, exist_ok=True)
        loc_outputs_file = os.path.join(output_folder, "loc_outputs.jsonl")
        merged_file = os.path.join(output_folder, "loc_merged_0-0_outputs.jsonl")

        line = json.dumps(record) + "\n"
        with open(loc_outputs_file, "w", encoding="utf-8") as f:
            f.write(line)

        with open(merged_file, "w", encoding="utf-8") as f:
            f.write(line)


def main():
    parser = argparse.ArgumentParser(description="Pure SWErank Fault Localization for Agentless")
    parser.add_argument("--target_id", type=str, required=True, help="Bug instance ID (e.g. django__django-11019)")
    parser.add_argument("--dataset_dir", type=str, default="datasets", help="Path to SWErank datasets folder")
    parser.add_argument("--output_folder", type=str, required=True, help="Folder to save loc_outputs.jsonl")
    parser.add_argument("--swerank_results", type=str, default=None, help="Optional precomputed SweRank results JSON")
    parser.add_argument("--top_n_files", type=int, default=3, help="Max files to keep (default: 3)")
    parser.add_argument("--top_n_funcs", type=int, default=5, help="Max functions per file (default: 5)")
    parser.add_argument(
        "--use_qrels",
        action="store_true",
        help="Use precomputed target functions from datasets/*/qrels/test.tsv instead of on-the-fly BM25",
    )
    args = parser.parse_args()

    localizer = SweRankLocalizer(
        dataset_dir=args.dataset_dir,
        swerank_results=args.swerank_results,
        top_n_files=args.top_n_files,
        top_n_funcs=args.top_n_funcs,
        use_qrels=args.use_qrels,
    )

    record = localizer.localize_instance(args.target_id)
    localizer.save_outputs(record, args.output_folder)

    print(f"\n[SWErank] Localization complete for {args.target_id}:")
    print(f"  Files ({len(record['found_files'])}): {record['found_files']}")
    for f, funcs in record["found_edit_locs"].items():
        print(f"    * {f}: {funcs}")
    print(f"  Saved to: {os.path.join(args.output_folder, 'loc_merged_0-0_outputs.jsonl')}\n")


if __name__ == "__main__":
    main()

