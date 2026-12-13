# 📊 Agentless Live Evaluation Dashboard

**Scenario:** `agentless_swerank` | **Model:** `qwen2.5-coder-14b` | **Backend:** `qwen` | **Base URL:** `http://127.0.0.1:1234/v1`
**Last Updated:** `2026-11-06T17:02:32.643432` | **Tasks Processed:** `300`

## 🎯 Performance Metrics Across All Phases (Paper Align)

| Metric | Paper Phase | Performance | Count |
| :--- | :--- | :--- | :--- |
| **File Localization (Top-1)** | Phase 1 (File FL) | **100.0%** | 300/300 |
| **File Localization (Top-3)** | Phase 1 (File FL) | **100.0%** | 300/300 |
| **File Localization (Top-5)** | Phase 1 (File FL) | **100.0%** | 300/300 |
| **Edit Line Overlap** | Phase 1 (Line FL) | **91.3%** | 274/300 |
| **Valid Git Diff Rate** | Phase 2 (Repair) | **64.7%** | 194/300 |
| **Touches GT Modified File** | Phase 2 (Repair) | **64.7%** | 194/300 |
| **Average Latency per Task** | Efficiency | **65.5s** | Total: 327.3m |
| **Total Tokens Consumed** | Efficiency | **0** | P: 0 / C: 0 |

## 📋 Task-by-Task Real-Time Results

| # | Task ID | File Top-1 | File Top-3 | Line Match | Diff Valid | Touches GT | Tokens | Latency | Status |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 300 | `sympy__sympy-24909` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 82.02s | **SUCCESS** |
| 299 | `sympy__sympy-24213` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 97.0s | **PARTIAL** |
| 298 | `sympy__sympy-24152` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 75.43s | **SUCCESS** |
| 297 | `sympy__sympy-24102` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 156.09s | **SUCCESS** |
| 296 | `sympy__sympy-24066` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 75.51s | **SUCCESS** |
| 295 | `sympy__sympy-23262` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 64.26s | **PARTIAL** |
| 294 | `sympy__sympy-23191` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 147.99s | **SUCCESS** |
| 293 | `sympy__sympy-23117` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 63.7s | **SUCCESS** |
| 292 | `sympy__sympy-22840` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 112.56s | **PARTIAL** |
| 291 | `sympy__sympy-22714` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 82.09s | **PARTIAL** |
| 290 | `sympy__sympy-22005` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 85.21s | **SUCCESS** |
| 289 | `sympy__sympy-21847` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 107.8s | **PARTIAL** |
| 288 | `sympy__sympy-21627` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 102.04s | **SUCCESS** |
| 287 | `sympy__sympy-21614` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 97.14s | **PARTIAL** |
| 286 | `sympy__sympy-21612` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 71.83s | **PARTIAL** |
| 285 | `sympy__sympy-21379` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 145.53s | **SUCCESS** |
| 284 | `sympy__sympy-21171` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 77.96s | **PARTIAL** |
| 283 | `sympy__sympy-21055` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 52.55s | **PARTIAL** |
| 282 | `sympy__sympy-20639` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 82.31s | **PARTIAL** |
| 281 | `sympy__sympy-20590` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 60.98s | **PARTIAL** |
| 280 | `sympy__sympy-20442` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 109.77s | **SUCCESS** |
| 279 | `sympy__sympy-20322` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 108.63s | **PARTIAL** |
| 278 | `sympy__sympy-20212` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 79.41s | **SUCCESS** |
| 277 | `sympy__sympy-20154` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 65.87s | **SUCCESS** |
| 276 | `sympy__sympy-20049` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 105.97s | **SUCCESS** |
| 275 | `sympy__sympy-19487` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 52.37s | **PARTIAL** |
| 274 | `sympy__sympy-19254` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 106.06s | **SUCCESS** |
| 273 | `sympy__sympy-19007` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 85.65s | **SUCCESS** |
| 272 | `sympy__sympy-18835` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 131.12s | **SUCCESS** |
| 271 | `sympy__sympy-18698` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 91.75s | **SUCCESS** |
| 270 | `sympy__sympy-18621` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 76.01s | **SUCCESS** |
| 269 | `sympy__sympy-18532` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 80.7s | **SUCCESS** |
| 268 | `sympy__sympy-18199` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 67.6s | **SUCCESS** |
| 267 | `sympy__sympy-18189` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 73.18s | **PARTIAL** |
| 266 | `sympy__sympy-18087` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 93.35s | **PARTIAL** |
| 265 | `sympy__sympy-18057` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 63.71s | **PARTIAL** |
| 264 | `sympy__sympy-17655` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 53.09s | **PARTIAL** |
| 263 | `sympy__sympy-17630` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 55.59s | **PARTIAL** |
| 262 | `sympy__sympy-17139` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 58.88s | **PARTIAL** |
| 261 | `sympy__sympy-17022` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 55.85s | **PARTIAL** |
| 260 | `sympy__sympy-16988` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 70.38s | **SUCCESS** |
| 259 | `sympy__sympy-16792` | ✓ | ✓ | ✓ | ✗ | ✗ | 0 | 145.32s | **PARTIAL** |
| 258 | `sympy__sympy-16503` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 93.37s | **SUCCESS** |
| 257 | `sympy__sympy-16281` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 120.43s | **SUCCESS** |
| 256 | `sympy__sympy-16106` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 49.14s | **PARTIAL** |
| 255 | `sympy__sympy-15678` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 142.94s | **SUCCESS** |
| 254 | `sympy__sympy-15609` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 78.14s | **SUCCESS** |
| 253 | `sympy__sympy-15346` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 100.45s | **SUCCESS** |
| 252 | `sympy__sympy-15345` | ✓ | ✓ | ✓ | ✓ | ✓ | 0 | 84.11s | **SUCCESS** |
| 251 | `sympy__sympy-15308` | ✓ | ✓ | ✗ | ✗ | ✗ | 0 | 49.47s | **PARTIAL** |

*(Showing latest 50 tasks. See `live_summary.csv` for all 300 tasks)*
