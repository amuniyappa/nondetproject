# 📊 Comparative Patch Resolution Live Dashboard

**Run 1:** `Agentless (Qwen 14B)` (`eval_qwen2.5_14b`)
**Run 2:** `SWErank Oracle (Qwen 14B)` (`eval_qwen_swebench_swerank_precomputed`)
**Last Updated:** `2026-11-20T05:44:36.172567` | **Tasks Compared:** `5`

## 🎯 Final Resolution & Patch Quality Comparison

| Evaluation Metric | Run 1: Agentless | Run 2: SWErank Oracle | Net Difference |
| :--- | :---: | :---: | :---: |
| **Valid Git Diff Rate** | **60.0%** (3/5) | **100.0%** (5/5) | **+40.0%** |
| **Touches GT Modified File** | **60.0%** (3/5) | **100.0%** (5/5) | **+40.0%** |
| **Hunk / Line Overlap** | **40.0%** (2/5) | **100.0%** (5/5) | **+60.0%** |
| 🏆 **Final Resolve Rate** | **40.0%** (2/5) | **100.0%** (5/5) | **+60.0%** |

### 🔀 Synergy & Divergence Breakdown

- **Both Resolved**: `2` tasks (40.0%)
- **Fixed by SWErank Oracle Only**: `3` tasks (60.0%) ⭐ *(Oracle fixed bugs that Agentless missed)*
- **Fixed by Agentless Only**: `0` tasks (0.0%)
- **Neither Resolved**: `0` tasks (0.0%)

## 📋 Task-by-Task Resolution Results (Latest 50)

| # | Task ID | Agentless Patch | SWErank Oracle Patch | Comparison Outcome |
| :-: | :--- | :---: | :---: | :--- |
| 1 | `astropy__astropy-12907` | ✗ Failed | ✓ Resolved | **SWErank Oracle Only (Fixed)** |
| 2 | `astropy__astropy-14182` | ✗ Failed | ✓ Resolved | **SWErank Oracle Only (Fixed)** |
| 3 | `astropy__astropy-14365` | ✓ Resolved | ✓ Resolved | **Both Resolved** |
| 4 | `astropy__astropy-14995` | ✓ Resolved | ✓ Resolved | **Both Resolved** |
| 5 | `astropy__astropy-6938` | △ Off-target | ✓ Resolved | **SWErank Oracle Only (Fixed)** |

*(Showing latest 50 tasks. See `live_summary.csv` for full list of 5 tasks)*
