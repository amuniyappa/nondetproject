# 📊 Agentless Live Evaluation Dashboard

**Model:** `qwen2.5-coder-14b-instruct` | **Backend:** `qwen` | **Base URL:** `http://127.0.0.1:1234/v1`
**Last Updated:** `2026-10-27T02:58:31.364886` | **Tasks Processed:** `300`

## 🎯 Performance Metrics Across All Phases (Paper Align)

| Metric | Paper Phase | Performance | Count |
| :--- | :--- | :--- | :--- |
| **File Localization (Top-1)** | Phase 1 (File FL) | **52.3%** | 157/300 |
| **File Localization (Top-3)** | Phase 1 (File FL) | **63.7%** | 191/300 |
| **File Localization (Top-5)** | Phase 1 (File FL) | **66.3%** | 199/300 |
| **Edit Line Overlap** | Phase 1 (Line FL) | **34.7%** | 104/300 |
| **Valid Git Diff Rate** | Phase 2 (Repair) | **61.7%** | 185/300 |
| **Touches GT Modified File** | Phase 2 (Repair) | **44.0%** | 132/300 |
| **Average Latency per Task** | Efficiency | **201.8s** | Total: 1008.9m |
| **Total Tokens Consumed** | Efficiency | **5,585,618** | P: 5,536,885 / C: 48,733 |

## 📋 Task-by-Task Real-Time Results

| # | Task ID | File Top-1 | File Top-3 | Line Match | Diff Valid | Touches GT | Tokens | Latency | Status |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 300 | `sympy__sympy-14317` | ✓ | ✓ | ✗ | ✗ | ✗ | 4,326 | 191.96s | **PARTIAL** |
| 299 | `sympy__sympy-14024` | ✗ | ✗ | ✗ | ✓ | ✗ | 59,086 | 293.43s | **FAILED** |
| 298 | `sympy__sympy-13915` | ✗ | ✗ | ✗ | ✗ | ✗ | 4,173 | 183.34s | **FAILED** |
| 297 | `sympy__sympy-13895` | ✗ | ✗ | ✗ | ✗ | ✗ | 51,803 | 230.36s | **FAILED** |
| 296 | `sympy__sympy-13773` | ✗ | ✗ | ✗ | ✗ | ✗ | 4,159 | 184.63s | **FAILED** |
| 295 | `sympy__sympy-13647` | ✗ | ✗ | ✗ | ✗ | ✗ | 7,092 | 203.52s | **FAILED** |
| 294 | `sympy__sympy-13471` | ✓ | ✓ | ✓ | ✓ | ✓ | 29,078 | 215.66s | **SUCCESS** |
| 293 | `sympy__sympy-13177` | ✓ | ✓ | ✓ | ✓ | ✓ | 47,135 | 167.12s | **SUCCESS** |
| 292 | `sympy__sympy-13146` | ✗ | ✗ | ✗ | ✗ | ✗ | 24,305 | 209.83s | **PARTIAL** |
| 291 | `sympy__sympy-12454` | ✓ | ✓ | ✓ | ✓ | ✓ | 33,339 | 190.49s | **SUCCESS** |
| 290 | `sympy__sympy-12236` | ✗ | ✗ | ✗ | ✗ | ✗ | 58,698 | 207.42s | **FAILED** |
| 289 | `sympy__sympy-11897` | ✓ | ✓ | ✗ | ✗ | ✗ | 4,866 | 456.23s | **PARTIAL** |
| 288 | `sphinx-doc__sphinx-8721` | ✓ | ✓ | ✗ | ✓ | ✓ | 24,154 | 118.85s | **SUCCESS** |
| 287 | `sphinx-doc__sphinx-8595` | ✗ | ✗ | ✗ | ✓ | ✗ | 20,053 | 113.23s | **FAILED** |
| 286 | `sphinx-doc__sphinx-8506` | ✗ | ✗ | ✗ | ✓ | ✗ | 18,336 | 86.2s | **FAILED** |
| 285 | `sphinx-doc__sphinx-8474` | ✗ | ✗ | ✗ | ✗ | ✗ | 1,260 | 68.29s | **FAILED** |
| 284 | `sphinx-doc__sphinx-8435` | ✗ | ✗ | ✗ | ✗ | ✗ | 1,361 | 183.81s | **FAILED** |
| 283 | `sphinx-doc__sphinx-8282` | ✗ | ✗ | ✗ | ✓ | ✗ | 19,980 | 84.8s | **FAILED** |
| 282 | `sphinx-doc__sphinx-7975` | ✗ | ✗ | ✗ | ✓ | ✗ | 23,196 | 107.92s | **FAILED** |
| 281 | `sphinx-doc__sphinx-7738` | ✓ | ✓ | ✗ | ✓ | ✓ | 27,680 | 146.11s | **SUCCESS** |
| 280 | `sphinx-doc__sphinx-10451` | ✓ | ✓ | ✓ | ✗ | ✗ | 19,826 | 127.81s | **PARTIAL** |
| 279 | `sphinx-doc__sphinx-10325` | ✗ | ✗ | ✗ | ✓ | ✗ | 18,913 | 184.6s | **FAILED** |
| 278 | `scikit-learn__scikit-learn-14983` | ✓ | ✓ | ✗ | ✓ | ✓ | 21,247 | 134.98s | **SUCCESS** |
| 277 | `scikit-learn__scikit-learn-14092` | ✓ | ✓ | ✗ | ✗ | ✗ | 22,192 | 149.18s | **PARTIAL** |
| 276 | `scikit-learn__scikit-learn-14087` | ✓ | ✓ | ✗ | ✓ | ✓ | 24,360 | 141.08s | **SUCCESS** |
| 275 | `django__django-13033` | ✗ | ✓ | ✗ | ✗ | ✗ | 33,027 | 186.76s | **PARTIAL** |
| 274 | `django__django-13028` | ✗ | ✓ | ✗ | ✗ | ✗ | 8,586 | 173.1s | **PARTIAL** |
| 273 | `django__django-12856` | ✗ | ✗ | ✗ | ✓ | ✗ | 11,772 | 167.85s | **FAILED** |
| 272 | `django__django-12589` | ✗ | ✗ | ✗ | ✗ | ✗ | 14,347 | 193.97s | **FAILED** |
| 271 | `django__django-12497` | ✗ | ✗ | ✗ | ✗ | ✗ | 57,090 | 186.23s | **FAILED** |
| 270 | `django__django-12470` | ✗ | ✓ | ✗ | ✗ | ✗ | 26,214 | 227.95s | **PARTIAL** |
| 269 | `django__django-12308` | ✓ | ✓ | ✓ | ✗ | ✗ | 47,372 | 179.72s | **PARTIAL** |
| 268 | `django__django-12284` | ✓ | ✓ | ✓ | ✓ | ✗ | 63,820 | 224.2s | **SUCCESS** |
| 267 | `django__django-12125` | ✓ | ✓ | ✓ | ✓ | ✓ | 35,201 | 202.45s | **SUCCESS** |
| 266 | `django__django-12113` | ✗ | ✗ | ✗ | ✗ | ✗ | 51,721 | 213.58s | **FAILED** |
| 265 | `django__django-11999` | ✓ | ✓ | ✓ | ✓ | ✓ | 25,672 | 222.9s | **SUCCESS** |
| 264 | `django__django-11964` | ✓ | ✓ | ✗ | ✗ | ✗ | 58,299 | 258.99s | **PARTIAL** |
| 263 | `django__django-11905` | ✓ | ✓ | ✗ | ✗ | ✗ | 4,877 | 172.89s | **PARTIAL** |
| 262 | `django__django-11797` | ✗ | ✗ | ✗ | ✓ | ✗ | 36,957 | 181.82s | **FAILED** |
| 261 | `django__django-11742` | ✓ | ✓ | ✗ | ✓ | ✓ | 64,005 | 309.2s | **SUCCESS** |
| 260 | `django__django-11630` | ✗ | ✗ | ✗ | ✓ | ✗ | 30,982 | 211.96s | **FAILED** |
| 259 | `django__django-11019` | ✓ | ✓ | ✓ | ✓ | ✓ | 48,303 | 204.78s | **SUCCESS** |
| 258 | `django__django-11001` | ✓ | ✓ | ✗ | ✗ | ✗ | 10,792 | 184.05s | **PARTIAL** |
| 257 | `astropy__astropy-7746` | ✓ | ✓ | ✗ | ✗ | ✗ | 7,970 | 131.2s | **PARTIAL** |
| 256 | `astropy__astropy-12907` | ✓ | ✓ | ✗ | ✗ | ✗ | 35,246 | 250.52s | **PARTIAL** |
| 255 | `sympy__sympy-24909` | ✓ | ✓ | ✓ | ✓ | ✓ | 12,616 | 222.07s | **SUCCESS** |
| 254 | `sympy__sympy-24213` | ✓ | ✓ | ✓ | ✓ | ✓ | 15,939 | 282.07s | **SUCCESS** |
| 253 | `sympy__sympy-24152` | ✓ | ✓ | ✓ | ✓ | ✓ | 14,138 | 268.06s | **SUCCESS** |
| 252 | `sympy__sympy-24102` | ✓ | ✓ | ✗ | ✗ | ✗ | 5,491 | 247.05s | **PARTIAL** |
| 251 | `sympy__sympy-24066` | ✗ | ✗ | ✗ | ✓ | ✗ | 14,050 | 295.42s | **FAILED** |

*(Showing latest 50 tasks. See `live_summary.csv` for all 300 tasks)*
