# Closing the Local Gap: Neural Localization for Local Agentless Program Repair

Course project investigating automated software issue resolution using local open-weights models (`Qwen2.5-Coder-14B-Instruct`, `SWERankEmbed-Large`, `SweRankLLM-Small`) on consumer hardware (**16 GB VRAM** via LM Studio), evaluated on **SWE-bench Lite**.

---

## Key Results Summary

| Pipeline / System | Hardware / Model | File@1 | Func@5 | Resolve Rate | Avg Tokens / Task | Avg Cost / Task | Avg Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Agentless (Paper Ref.)** | Cloud (`GPT-4o`) | 69.7% | 52.0% | 32.0% *(96/300)* | 78,166 | $0.7000 | — |
| **Agentless Baseline** | Local (`Qwen2.5-14B`) | 52.3% | 45.0% | 24.7% *(74/300)* | 18,619 | $0.0062* | 201.8 s |
| **Oracle + Agentless** | Local (`Qwen2.5-14B`) | 100.0% | 100.0% | 38.7% *(116/300)* | — | — | — |
| **SWERank + Agentless (Ours)** | Local (`7B Q8` + `14B`) | **74.5%** | **79.2%** | **32.5%** *(89/274)* | **10,725** *(online)* | **$0.0052\*** | **42.3 s** *(online)* |

*\*API-equivalent token cost using hosted inference pricing (Together AI / DeepInfra); direct local API fee is $0.00.*

### 30-Task Docker Agentic Pilot (`mini-swe-agent` vs. Agentless vs. Ours)
Evaluated across 30 stratified SWE-bench Lite tasks solved by `SWERank + Agentless` (`pilot_30_tasks.json`), all running locally on `Qwen2.5-Coder-14B-Instruct`:
- **`SWERank + Agentless`:** **30 / 30 (100.0%)**, 10.7k online tokens/task, 42.3 s/task
- **`Agentless` Baseline:** **14 / 30 (46.7%)**, 18.6k tokens/task, 201.8 s/task
- **`mini-swe-agent` (Docker):** **4 / 30 (13.3%)** (`7/30` valid diffs, avg 29.0 turns, 239,821 tokens/task, 448.4 s/task; 17 timeouts at 600 s, 4 turn-limit hits)

---

## Repository Structure

### 1. Core Pipeline Scripts (`SWERank` + `Agentless`)
| File | Purpose |
| :--- | :--- |
| [`run_swerank_embedding.py`](run_swerank_embedding.py) / [`run_phase1_embedding.sh`](run_phase1_embedding.sh) | **Phase 1:** Full-body dense function retrieval using `SWERankEmbed-Large` (`Q8_0` GGUF) via LM Studio `/v1/embeddings` with SQLite caching & 8,192-token batch guard. |
| [`run_swerank_phase2_rerank.py`](run_swerank_phase2_rerank.py) / [`run_phase2_rerank.sh`](run_phase2_rerank.sh) | **Phase 2:** Listwise `CodeRanker` neural reranking over Top-20 functions using `SweRankLLM-Small` (`Q8_0` GGUF), emitting `Agentless`-compatible `loc_outputs.jsonl`. |
| [`run_swerank_phase3_repair.py`](run_swerank_phase3_repair.py) / [`run_phase3_repair.sh`](run_phase3_repair.sh) | **Phase 3:** Patch generation via `Agentless` (`repair.py`) with `Qwen2.5-Coder-14B-Instruct`. |
| [`run_qwen_agentless.sh`](run_qwen_agentless.sh) / [`evaluate_qwen_swebench.py`](evaluate_qwen_swebench.py) | Baseline local `Agentless` runner & evaluation harness for `Qwen2.5-Coder-14B`. |
| [`swerank_fl.py`](swerank_fl.py) | Precomputed SWERank Oracle fault localization integration for upper-bound experiments. |
| [`evaluate_fl_granular.py`](evaluate_fl_granular.py) | Computes granular localization metrics (`File@1/@3/@5`, `Function@1/@3/@5`). |
| [`evaluate_patch_resolution.py`](evaluate_patch_resolution.py) | Evaluates unified git diffs, ground-truth file touches, line overlap, and ±10-line hunk overlap. |
| [`serve_local.py`](serve_local.py) / [`test_local_inference.py`](test_local_inference.py) / [`start_embedding_server.bat`](start_embedding_server.bat) | Local LM Studio / server helpers and smoke tests. |

### 2. `mini-swe-agent` 30-Task Docker Pilot
| File | Purpose |
| :--- | :--- |
| [`pilot_30_tasks.json`](pilot_30_tasks.json) | 30 stratified SWE-bench Lite task IDs across 11 repositories (all resolved by `SWERank + Agentless`). |
| [`mini_swe_qwen_local.yaml`](mini_swe_qwen_local.yaml) | `mini-swe-agent` v2.4.6 YAML override (`litellm_textbased`, `Qwen2.5-14B` via LM Studio, `step_limit=50`, `temp=0.2`, `600s` timeout). |
| [`run_mini_swe_pilot.sh`](run_mini_swe_pilot.sh) | Docker + LM Studio validation and 30-task pilot runner (`--smoke` supported). |
| [`evaluate_mini_swe_pilot.py`](evaluate_mini_swe_pilot.py) | Compares `mini-swe-agent` predictions against `SWERank + Agentless` and `Agentless` baseline on the 30 pilot tasks. |

### 3. Lightweight Results & Live Dashboards (`results/`)
> *Note: Large binary caches (`*.sqlite`, `*.gguf`) and multi-hundred-megabyte raw trajectory folders are excluded via `.gitignore`.*

| Directory | Contents |
| :--- | :--- |
| [`results/swerank_phase1_embedding/`](results/swerank_phase1_embedding/) | Phase 1 retrieval dashboard (`live_dashboard.md`), `live_metrics.json`, `live_summary.csv`, and `retriever_results.json`. |
| [`results/swerank_phase2_rerank/`](results/swerank_phase2_rerank/) | Phase 2 reranking dashboard (`live_dashboard.md`), `live_metrics.json`, and `live_summary.csv` showing P1 → P2 lift. |
| [`results/swerank_phase3_repair/`](results/swerank_phase3_repair/) | End-to-end Phase 3 repair dashboard (`live_dashboard.md`), `live_metrics.json`, and `live_summary.csv` (`89/274` = 32.5%). |
| [`results/eval_qwen2.5_14b/`](results/eval_qwen2.5_14b/) | Local `Agentless` (`Qwen2.5-14B`) 300-task baseline summary (`live_dashboard.md`, `live_metrics.json`, `live_summary.csv`). |
| [`results/eval_qwen_swebench_swerank_precomputed/`](results/eval_qwen_swebench_swerank_precomputed/) | Oracle localization + `Qwen2.5-14B` upper-bound summary (`live_dashboard.md`, `live_metrics.json`, `live_summary.csv`). |
| [`results/mini_swe_pilot_qwen14b/`](results/mini_swe_pilot_qwen14b/) | 30-task `mini-swe-agent` pilot `preds.json`, `exit_statuses_*.yaml`, and `pilot_summary.txt`. |
| [`results/patch_evaluation/`](results/patch_evaluation/) | Patch comparison summary outputs. |

### 4. Final Report, Presentation, & Figures
| Path | Purpose |
| :--- | :--- |
| [`paperfiles/overleaf_project/`](paperfiles/overleaf_project/) | ACM `sigconf` LaTeX final report (`main.tex`, `references.bib`, `acmart.cls`, `ACM-Reference-Format.bst`, and PDF/PNG figures). |
| [`UT_SWERank_Agentless_Presentation.pptx`](UT_SWERank_Agentless_Presentation.pptx) | 13-slide UT Austin Cockrell-themed class presentation with speaker notes. |
| [`generate_paper_figures.py`](generate_paper_figures.py) / [`generate_presentation_plots.py`](generate_presentation_plots.py) / [`build_presentation.py`](build_presentation.py) | Reproducible scripts to generate all paper figures, slide plots, and the `.pptx` deck. |
| [`plot_progress_report.py`](plot_progress_report.py) / [`plot_cost_figure.py`](plot_cost_figure.py) / [`plot_matplotlib_figures.py`](plot_matplotlib_figures.py) | Progress report figure generators and cost modeling scripts. |
| [`report_figures/`](report_figures/) & [`presentation_assets/`](presentation_assets/) | Exported publication figures (PNG, SVG, PDF) and presentation graphics. |

### 5. Upstream Frameworks & Metadata
- [`Agentless-main/`](Agentless-main/): Modified `Agentless` localization/repair codebase (Xia et al., 2024).
- [`SweRank-main/`](SweRank-main/): Reference `SWERank` framework (Reddy et al., ICLR 2026).
- [`swe_bench_lite_goldens.json`](swe_bench_lite_goldens.json): Ground-truth files and patches from [SWE-bench Lite (`princeton-nlp/SWE-Bench_Lite`)](https://huggingface.co/datasets/princeton-nlp/SWE-Bench_Lite).
