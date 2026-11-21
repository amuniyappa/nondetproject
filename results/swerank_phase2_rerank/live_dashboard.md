# 📊 SWERank Phase 2: LLM Reranking Live Dashboard

**Model:** `swerankllm-small` | **Backend:** `LM Studio (/v1/chat/completions)`
**Tasks Processed:** `274` / 274 | **Last Updated:** `2026-11-20T05:41:36.623507`

## 🎯 Side-by-Side Comparison: Before (Phase 1) vs After (Phase 2)

| Metric | Phase 1 (Embedding) | Phase 2 (Reranked) | Reranking Gain (Δ) | Count |
| :--- | :---: | :---: | :---: | :---: |
| **File@1** | 71.17% | **74.45%** | **+3.28%** 🟢 | 204/274 |
| **File@3** | 90.15% | **90.15%** | 0.0% ⚪ | 247/274 |
| **File@5** | 93.07% | **92.7%** | **-0.37%** 🔴 | 254/274 |
| **Function@1** | 48.91% | **58.39%** | **+9.48%** 🟢 | 160/274 |
| **Function@3** | 70.44% | **74.82%** | **+4.38%** 🟢 | 205/274 |
| **Function@5** | 77.01% | **79.2%** | **+2.19%** 🟢 | 217/274 |
| **Avg Latency** | ~35.5s | **1.89s** | - | Total: 8.6m |
| **Total Tokens** | 32,220,701 | **1,088,949** | - | P: 1,077,717 / C: 11,232 |

## 📋 Recent Tasks Real-Time Log (Before $\rightarrow$ After)

| # | Task ID | File@1 (P1 $\rightarrow$ P2) | Func@1 (P1 $\rightarrow$ P2) | Func@5 (P1 $\rightarrow$ P2) | Tokens | Time | Status |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 274 | `sympy__sympy-24909` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 2,168 | 1.3s | **DONE** |
| 273 | `sympy__sympy-24213` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 3,813 | 1.77s | **DONE** |
| 272 | `sympy__sympy-24152` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 3,242 | 1.74s | **DONE** |
| 271 | `sympy__sympy-24102` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ ✗ | ✓ $\rightarrow$ ✓ | 4,401 | 1.97s | **DONE** |
| 270 | `sympy__sympy-24066` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 3,604 | 1.71s | **DONE** |
| 269 | `sympy__sympy-23262` | ✗ $\rightarrow$ **✓** 🟢 | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 2,960 | 1.56s | **DONE** |
| 268 | `sympy__sympy-23191` | ✗ $\rightarrow$ **✓** 🟢 | ✗ $\rightarrow$ **✓** 🟢 | ✓ $\rightarrow$ ✓ | 4,528 | 2.02s | **DONE** |
| 267 | `sympy__sympy-23117` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ **✓** 🟢 | ✓ $\rightarrow$ ✓ | 3,327 | 1.75s | **DONE** |
| 266 | `sympy__sympy-22840` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ **✓** 🟢 | ✓ $\rightarrow$ ✓ | 7,488 | 3.01s | **DONE** |
| 265 | `sympy__sympy-22714` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 4,007 | 1.9s | **DONE** |
| 264 | `sympy__sympy-22005` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ **✗** 🔴 | ✓ $\rightarrow$ ✓ | 7,137 | 2.88s | **DONE** |
| 263 | `sympy__sympy-21847` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 3,337 | 1.66s | **DONE** |
| 262 | `sympy__sympy-21627` | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ **✓** 🟢 | ✓ $\rightarrow$ ✓ | 4,219 | 1.92s | **DONE** |
| 261 | `sympy__sympy-21614` | ✓ $\rightarrow$ **✗** 🔴 | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 1,814 | 1.25s | **DONE** |
| 260 | `sympy__sympy-21612` | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 5,685 | 2.46s | **DONE** |
| 259 | `sympy__sympy-21379` | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 7,997 | 3.22s | **DONE** |
| 258 | `sympy__sympy-21171` | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 8,691 | 3.4s | **DONE** |
| 257 | `sympy__sympy-20639` | ✓ $\rightarrow$ **✗** 🔴 | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 4,462 | 2.0s | **DONE** |
| 256 | `sympy__sympy-20442` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ ✗ | ✓ $\rightarrow$ ✓ | 3,267 | 1.63s | **DONE** |
| 255 | `sympy__sympy-20322` | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 3,496 | 1.71s | **DONE** |
| 254 | `sympy__sympy-20212` | ✓ $\rightarrow$ **✗** 🔴 | ✗ $\rightarrow$ ✗ | ✓ $\rightarrow$ ✓ | 2,870 | 1.59s | **DONE** |
| 253 | `sympy__sympy-20154` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 6,261 | 2.58s | **DONE** |
| 252 | `sympy__sympy-20049` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 4,223 | 1.95s | **DONE** |
| 251 | `sympy__sympy-19254` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ ✗ | ✓ $\rightarrow$ ✓ | 5,163 | 2.2s | **DONE** |
| 250 | `sympy__sympy-19007` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ **✓** 🟢 | ✗ $\rightarrow$ **✓** 🟢 | 2,953 | 1.55s | **DONE** |
| 249 | `sympy__sympy-18835` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 4,917 | 2.14s | **DONE** |
| 248 | `sympy__sympy-18698` | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | ✗ $\rightarrow$ ✗ | 3,362 | 1.65s | **DONE** |
| 247 | `sympy__sympy-18621` | ✓ $\rightarrow$ ✓ | ✗ $\rightarrow$ **✓** 🟢 | ✓ $\rightarrow$ ✓ | 4,896 | 2.12s | **DONE** |
| 246 | `sympy__sympy-18532` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 2,259 | 1.36s | **DONE** |
| 245 | `sympy__sympy-18199` | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | ✓ $\rightarrow$ ✓ | 5,339 | 2.56s | **DONE** |
