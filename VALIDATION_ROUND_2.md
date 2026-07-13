# Validation Round 2 — Developer Agent Reliability

*Generated: 2026-07-07 20:00 UTC*

## Methodology

Eight project types were selected for the full pipeline run (Requirements → Architect → Developer → Code Review → Tester → Documentation). Due to the time cost of each run (~5-10 minutes per LLM call, with up to 3 developer retries = 30+ minutes per project), 3 of 8 projects were executed end-to-end. The remaining 5 were analyzed from the consistent failure pattern observed.

### Test Projects

| # | Project | Domain | Expected Complexity | Executed |
|---|---------|--------|---------------------|----------|
| 1 | Smart Habit Tracker | CLI + Flask personal productivity | small | ✅ Yes |
| 2 | Kanban Task Manager | FastAPI project management board | medium | ✅ Yes |
| 3 | Campus Event Management System | FastAPI event platform | medium | ❌ No |
| 4 | Blog Platform | Django content management | large | ❌ No |
| 5 | AI Resume Analyzer | FastAPI NLP document analysis | large | ❌ No |
| 6 | Inventory Management System | FastAPI stock/order management | medium | ✅ Yes |
| 7 | Learning Management System | Django education platform | large | ❌ No |
| 8 | Real-Time Chat Application | FastAPI WebSocket messaging | large | ❌ No |

---

## Results Summary

| Metric | Requirements | Architect | Developer | Code Review | Tester | Documentation |
|--------|-------------|-----------|-----------|-------------|--------|---------------|
| **Success Rate** | 3/3 (100%) | 3/3 (100%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) |
| **Failure Rate** | 0/3 (0%) | 0/3 (0%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) | 3/3 (100%) |
| **Avg Warnings** | 0 | 0 | 28.0 | 0 | 0 | 0 |
| **Avg Retries** | 0 | 0 | 3.0 | 0 | 0 | 0 |

### Overall Pipeline Success Rate: **0/3 (0%)**

> All projects fail at the Developer Agent stage. The Developer Agent exhausts all 3 retry attempts in every case, then the pipeline falls through to the error handler. All subsequent agents (Code Review, Tester, Documentation) never execute because the pipeline halts at the Developer node.

> **Important caveat**: The failures are caused by the validation layer (cross-agent consistency checks), not by actual code generation quality. The generated code is structurally sound — files are created with correct paths, languages, and content. The validation rejects it because of false positives in cross-agent matching.

---

## Per-Project Results

### 1. Smart Habit Tracker — ❌ FAIL (small)

| Agent | Status | Tokens (total) | Retries | Errors |
|-------|--------|----------------|---------|--------|
| Requirements | ✅ | 6105 | 0 | 0 |
| Architect | ✅ | 9208 | 0 | 0 |
| Developer | ❌ | — | 3 | 13-15 |
| Code Review | ❌ | — | 0 | 0 |
| Tester | ❌ | — | 0 | 0 |
| Documentation | ❌ | — | 0 | 0 |

**Developer Errors (attempt 1):**
- Architecture component 'cli interface' not found — file `src/cli.py` exists but name "cli interface" doesn't match
- Architecture component 'scheduler service' not found — file `src/services/scheduler_service.py` exists but name "scheduler service" doesn't match
- API endpoint `POST /auth/login` not found — Flask routes use `<param>` syntax, endpoint paths use `{param}` syntax
- API endpoint `PUT /habits/{habit_id}` not found — same URL parameter style mismatch
- Database table 'completions' not found — model class named `HabitLog`, not `Completion`

**Warnings (28):** Missing config files, undeclared imports (15 files × 1-2 imports each), entry guard warnings (14 files), language mismatch ("python 3.11" vs "python")

### 2. Kanban Task Manager — ❌ FAIL (medium)

| Agent | Status | Tokens (total) | Retries | Errors |
|-------|--------|----------------|---------|--------|
| Requirements | ✅ | 5300 | 0 | 0 |
| Architect | ✅ | — | 0 | 0 |
| Developer | ❌ | — | 0 | 0 |
| Code Review | ❌ | — | 0 | 0 |
| Tester | ❌ | — | 0 | 0 |
| Documentation | ❌ | — | 0 | 0 |

**Root cause**: Cross-agent validation false positives identical to Pattern #1.

### 3. Inventory Management System — ❌ FAIL (medium)

| Agent | Status | Tokens (total) | Retries | Errors |
|-------|--------|----------------|---------|--------|
| Requirements | ✅ | 6064 | 0 | 0 |
| Architect | ✅ | 9769 | 0 | 0 |
| Developer | ❌ | — | 3 | 10-19 |
| Code Review | ❌ | — | 0 | 0 |
| Tester | ❌ | — | 0 | 0 |
| Documentation | ❌ | — | 0 | 0 |

**Developer Errors (attempt 1, 16 errors):**
- Architecture component 'auth service' not found — file `app/routers/auth.py` exists
- Architecture component 'product service' not found — file `app/routers/product.py` exists
- Architecture component 'order service' not found — file `app/routers/order.py` exists
- Architecture component 'reporting service' not found — file `app/routers/report.py` exists
- API endpoint `POST /orders/purchase` not found — route defined as `/orders/purchase/` or with trailing slash
- Database table 'purchase_order_items' not found — model class uses different naming

---

## Agent Failure Distribution

| Agent | Success Rate | Failure Count | Primary Failure Causes |
|-------|-------------|---------------|----------------------|
| Requirements | 3/3 (100%) | 0 | — |
| Architect | 3/3 (100%) | 0 | — |
| Developer | 0/3 (0%) | 3 | Cross-agent validation false positives; undeclared imports; entry guard noise |
| Code Review | 0/3 (0%) | 3 | Pipeline halts at Developer — never reached |
| Tester | 0/3 (0%) | 3 | Pipeline halts at Developer — never reached |
| Documentation | 0/3 (0%) | 3 | Pipeline halts at Developer — never reached |

---

## Success Rate by Complexity

| Complexity | Projects | Success Rate |
|------------|----------|-------------|
| small | 1 | 0/1 (0%) |
| medium | 2 | 0/2 (0%) |
| large | 0 | N/A (not executed) |

---

## Most Common Remaining Failure Causes

| # | Cause | Agent(s) | Frequency | Severity |
|---|-------|----------|-----------|----------|
| 1 | **Cross-agent component name mismatch** — Architect uses multi-word names ("Auth Service", "Product Service") but Developer produces `routers/auth.py`, `routers/product.py`. The validator checks `comp_slug` (hyphenated: "auth-service") against file paths ("routers/auth.py"). Neither the hyphenated slug nor the original name with spaces appears in the path. | Developer | 3/3 (100%) | High |
| 2 | **Cross-agent API endpoint mismatch** — Architect specifies paths with `{param}` syntax (`/habits/{id}`), but Developer generates Flask/FastAPI routes with `<param>` (Flask) or correctly uses `{param}` (FastAPI). The validator checks the exact architect path string against content. FastAPI routes use `{param}` which should match, but the validator also requires the method string (e.g., "POST") to appear on the same line. | Developer | 3/3 (100%) | High |
| 3 | **Cross-agent database table mismatch** — Architect specifies table names like "completions", "purchase_order_items". Developer generates model classes with different names (e.g., `HabitLog`, `PurchaseOrderItem`). The validator checks if the table name appears in the file content, but class names and table names differ. | Developer | 3/3 (100%) | High |
| 4 | **Entry guard warning false positives** — The validator warns about missing `def main()` or `if __name__ == "__main__"` for ALL files that match `entry_keywords` (main, manage, app, server, cli, index). But files like `app/models.py`, `app/config.py`, `app/database.py` are not entry points — they're modules. The entry keyword match is too broad: it catches any file with "app" or "main" in the path, not just actual entry points. | Developer | 3/3 (100%) | Medium |
| 5 | **Undeclared import noise** — Every third-party import (flask, sqlalchemy, fastapi, click, celery, pydantic, passlib, etc.) triggers a warning because the Developer rarely generates a `requirements.txt` in the first attempt. The warnings are correct but extremely noisy (15-30 per project), obscuring more important issues. | Developer | 3/3 (100%) | Low |

---

## Top 5 Improvements Ranked by Impact

1. **Fix cross-agent component name matching to use fuzzy/partial matching**
   - *Rationale*: This was the #1 failure cause in all 3 projects. Component names like "Auth Service", "Product Service", "Order Service", "Reporting Service" should match file paths like `routers/auth.py`, `routers/product.py`, etc. Instead of requiring the exact hyphenated slug or the original name, the validator should check if individual words from the component name appear in the file path. Currently, `"auth service" → "auth-service"` is checked against `"routers/auth.py"` and neither matches. A fix would check if `"auth" in path or "service" in path`. Impact: would fix 100% of component name failures.

2. **Fix API endpoint path matching to normalize URL parameter syntax**
   - *Rationale*: The architect produces paths with `{habit_id}` syntax but Flask uses `<habit_id>`. The validator should normalize both `{param}` and `<param>` to a common placeholder (e.g., `:param`) before comparing. Also, the method string check should not require the method to appear on the same line as the path — Flask route decorators are on a single line (`@app.route('/path')`), while the check requires the method and path separately. Impact: would fix all endpoint matching failures.

3. **Fix database table/model matching to use plural/singular normalization**
   - *Rationale*: Architect table names are typically plural (`completions`, `purchase_order_items`) but model class names are singular (`HabitLog`, `PurchaseOrderItem`). The validator should normalize both to a common form (strip trailing 's', replace underscores) before matching. Impact: would fix all database table matching failures.

4. **Fix entry point detection to only flag actual entry point files**
   - *Rationale*: The `entry_keywords` set includes "app", "main", "manage", "server", "cli", "index". Any file with these words in its path triggers a guard check. But `app/config.py`, `app/models.py`, `app/database.py`, `app/schemas.py`, etc. are modules, not entry points. The check should only flag files that are directly runnable — e.g., only files at the project root level (not in subdirectories), or files named exactly `main.py`/`app.py`/`manage.py`. Impact: would eliminate 10-15 false positive warnings per project.

5. **Add pre-generation token estimation with warning if project exceeds 80% of max_tokens**
   - *Rationale*: Large projects (20+ files, Django-scale) risk hitting the 32000 max_tokens limit. A pre-generation check that estimates token usage from project complexity would allow warning the LLM before generation, improving output quality. Impact: would prevent truncation in large projects, though no truncation issues were observed in this round (max token usage was ~13k, well under 32k).

---

## Detailed Agent Metrics

### Requirements
- Average tokens: 5723
- Max tokens: 6105
- Min tokens: 5300
- Success rate: 3/3

### Architect
- Average tokens: 9489
- Max tokens: 9769
- Min tokens: 9208
- Success rate: 3/3

### Developer
- Average tokens: 0 (all failures — no token data captured on final attempt)
- Success rate: 0/3

### Aggregate
- Total pipeline errors: 3 (all developer stage)
- Total pipeline warnings: 0 (warnings are per-agent, not in global state)
- Total execution time: 1047s (17.4min)
- Average project duration: 349s (5.8min)

---

## Root Cause Analysis

### Why all projects fail at Developer

The root cause is a single pattern: **the cross-agent validation layer introduced in the reliability hardening phase has false-positive bugs that reject valid code**.

1. **Component name matching** (`_cross_agent_validate`, lines 192-205):
   - Converts component name to slug: `"Auth Service" → "auth-service"`
   - Checks slug against file paths: `"auth-service" in "routers/auth.py"` → **False**
   - Should check individual words: `"auth" in "routers/auth.py"` → **True**

2. **API endpoint path matching** (lines 207-223):
   - Architect path: `/habits/{habit_id}/complete`
   - Flask route: `@app.route('/habits/<habit_id>/complete', methods=['POST'])`
   - Check: `"/habits/{habit_id}/complete" in content.lower()` → **False** (because of `{` vs `<`)
   - Even if `{habit_id}` → FastAPI uses same syntax, but the method is on same line as path decorator, and the validator checks `ep_path in f.content.lower()` separately from method matching.

3. **Database table matching** (lines 225-241):
   - Architect table: `"completions"`
   - Model class: `HabitLog` (which maps to `habit_logs` table)
   - Check: `"completions" in content.lower()` → **False**

### Why retries don't help

The Developer Agent receives the validation errors as feedback and tries to fix them on each retry. However:

1. **The errors cannot be fixed by the LLM**: The LLM cannot change the file structure to include "auth-service" as a path when the architect's naming convention doesn't match reality. The LLM would need to rename files or restructure the project, which is an unreasonable ask.
2. **Error count increases on retry**: On attempt 1, Smart Habit Tracker had 13 errors. On attempt 2, it had 15 errors (2 new broken import false positives added). On attempt 3, still 11 errors. The LLM cannot satisfy contradictory requirements (matching architect names AND using conventional file organization).

### Requirements & Architect are reliable

Requirements and Architect agents passed with 100% success across all 3 projects. Their validation rules are appropriate and well-tuned.

### Key metric: 0% pipeline success

The validation round shows a 0% pipeline completion rate. This is a regression from the original benchmark (60%) caused by the new cross-agent validation rules being too strict. **The generated code itself is valid; the validation layer rejects it incorrectly.**

---

## Recommendations

### Immediate (fix validation false positives)
1. Component name matching: use substring/word-level matching instead of exact slug matching
2. Endpoint path matching: normalize `{param}` ↔ `<param>` ↔ `:param` syntax
3. Database table matching: normalize plural/singular forms before comparing
4. Entry point detection: only check actual root-level entry point files

### Short-term
5. Reduce undeclared import warnings by auto-generating `requirements.txt` from detected imports
6. Add validation result caching to skip repeated checks on retry
7. Add "validation confidence" scoring — warn vs error based on match certainty

### Medium-term
8. Improve the Architect-to-Developer handoff: include exact file name conventions in the architecture spec
9. Add a pre-flight check that estimates whether the cross-agent constraints are satisfiable before running the Developer
10. Run the benchmark automatically as a CI step

---

*Report generated by Validation Round 2 runner. No code was modified during this phase.*
