# 🛠️ SWERank Phase 3: Program Repair & Patch Evaluation Dashboard

**Repair Model:** `qwen2.5-coder-14b-instruct` | **Backend:** `LM Studio (/v1/chat/completions)`
**Localization Source:** `SWERank Phase 2 (SweRankLLM-Small)`
**Tasks Processed:** `274` / 274 | **Last Updated:** `2026-11-20T09:13:39.120433`

## 🎯 Side-by-Side Comparison: Agentless Baseline vs SWERank + Qwen Repair

| Metric | Agentless Qwen 2.5 Baseline | SWERank Phase 3 (Ours) | Advantage (Δ) | Count |
| :--- | :---: | :---: | :---: | :---: |
| **Valid Unified Diff** | 61.68% | **73.36%** | **+11.68%** 🟢 | 201/274 |
| **Touches GT File** | 32.12% | **41.24%** | **+9.12%** 🟢 | 113/274 |
| **Touches GT Function** | 10.22% | **15.33%** | **+5.11%** 🟢 | 42/274 |
| **Line Overlap** | 22.26% | **27.01%** | **+4.75%** 🟢 | 74/274 |
| **Hunk Overlap (±10)** | 25.55% | **32.48%** | **+6.93%** 🟢 | 89/274 |
| **Resolve Rate (% Resolved)** | 25.55% | **32.48%** | **+6.93%** 🟢 | 89/274 |
| **Avg Latency** | ~22.0s | **40.36s** | - | Total: 184.3m |
| **Total Tokens** | - | **1,849,665** | - | P: 1,718,733 / C: 130,932 |

## 📋 Real-Time Patch Resolution Log

| # | Task ID | Valid Diff | GT File | GT Func | Line Overlap | Status | Outcome | Latency |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 274 | `sympy__sympy-24909` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 35.25s |
| 273 | `sympy__sympy-24213` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 70.03s |
| 272 | `sympy__sympy-24152` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 52.41s |
| 271 | `sympy__sympy-24102` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 89.64s |
| 270 | `sympy__sympy-24066` | ✓ | ✓ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 56.59s |
| 269 | `sympy__sympy-23262` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 51.31s |
| 268 | `sympy__sympy-23191` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 99.56s |
| 267 | `sympy__sympy-23117` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 57.84s |
| 266 | `sympy__sympy-22840` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 111.86s |
| 265 | `sympy__sympy-22714` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 74.65s |
| 264 | `sympy__sympy-22005` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 88.04s |
| 263 | `sympy__sympy-21847` | ✓ | ✓ | ✓ | ✓ | **DONE** | **RESOLVED** 🟢 | 71.83s |
| 262 | `sympy__sympy-21627` | ✓ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 81.38s |
| 261 | `sympy__sympy-21614` | ✓ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 52.5s |
| 260 | `sympy__sympy-21612` | ✓ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 53.81s |
| 259 | `sympy__sympy-21379` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 172.82s |
| 258 | `sympy__sympy-21171` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 59.11s |
| 257 | `sympy__sympy-20639` | ✓ | ✓ | ✗ | ✗ | **DONE** | **RESOLVED** 🟢 | 74.26s |
| 256 | `sympy__sympy-20442` | ✓ | ✓ | ✓ | ✓ | **DONE** | **RESOLVED** 🟢 | 72.6s |
| 255 | `sympy__sympy-20322` | ✓ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 86.86s |
| 254 | `sympy__sympy-20212` | ✓ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 55.2s |
| 253 | `sympy__sympy-20154` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 138.76s |
| 252 | `sympy__sympy-20049` | ✓ | ✓ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 55.17s |
| 251 | `sympy__sympy-19254` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 62.73s |
| 250 | `sympy__sympy-19007` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 55.93s |
| 249 | `sympy__sympy-18835` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 66.03s |
| 248 | `sympy__sympy-18698` | ✓ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 58.56s |
| 247 | `sympy__sympy-18621` | ✗ | ✗ | ✗ | ✗ | **DONE** | UNRESOLVED ✗ | 48.23s |
| 246 | `sympy__sympy-18532` | ✓ | ✓ | ✗ | ✓ | **DONE** | **RESOLVED** 🟢 | 50.47s |
| 245 | `sympy__sympy-18199` | ✓ | ✓ | ✓ | ✓ | **DONE** | **RESOLVED** 🟢 | 90.49s |
