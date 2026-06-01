# InsightCopilot Stabilization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore a reproducible, buildable, testable InsightCopilot MVP without adding unrelated product features.

**Architecture:** Stabilization is divided into write-disjoint batches so independent fixes can be implemented in parallel and integrated safely. Frontend buildability is restored first, cross-layer contracts are normalized second, stale backend tests are repaired third, and documentation is synchronized after verified behavior is stable.

**Tech Stack:** FastAPI, SQLAlchemy async, Pydantic Settings, pytest, Next.js, React, TypeScript, ESLint

---

## File Ownership Map

| Task | Owned Files |
|---|---|
| 1 | `src/frontend/src/components/CallChainResult.tsx` |
| 2 | `src/frontend/src/components/Pagination.tsx`, `src/frontend/src/components/ProjectMetrics.tsx` |
| 3 | `.env.example`, `src/backend/app/config.py`, `src/backend/app/api/files.py`, `src/backend/app/services/document_parser.py`, `src/frontend/src/components/FileUpload.tsx`, focused upload tests |
| 4 | backend test helpers and stale API tests only |
| 5 | `src/frontend/src/types/index.ts`, `src/frontend/src/lib/api.ts`, `src/frontend/src/components/LowHealthWarningModal.tsx`, `src/frontend/src/app/projects/[projectId]/analysis/page.tsx`, `src/backend/app/api/agents.py`, focused Agent tests |
| 6 | `src/backend/app/services/overview_agent_service.py`, `src/backend/app/services/question_roadmap_agent_service.py`, focused Agent tests |
| 7 | `src/backend/app/services/risk_handover_agent_service.py`, `src/backend/app/services/question_type_service.py`, focused backend tests |
| 8 | warning-only frontend files and `src/frontend/.gitignore` |
| 9 | project documentation |
| 10 | coordinator-owned planning files and integration review |

Workers must not edit `task_plan.md`, `findings.md`, or `progress.md`.

### Task 1: Repair Call-Chain JSX Structure

**Files:**
- Modify: `src/frontend/src/components/CallChainResult.tsx`

- [ ] Inspect each conditional rendering section starting near the confirmed parse failure.
- [ ] Add the missing `)}` terminators without changing component behavior.
- [ ] Run:

```powershell
cd src/frontend
npx tsc --noEmit
```

Expected: parse errors from `CallChainResult.tsx` are gone. Other pre-existing type errors may remain.

- [ ] Run:

```powershell
npm run lint -- --file src/components/CallChainResult.tsx
```

If the project lint command does not accept `--file`, run `npm run lint` and report only remaining errors.

### Task 2: Repair Blocking Frontend Hook Lint Errors

**Files:**
- Modify: `src/frontend/src/components/Pagination.tsx`
- Modify: `src/frontend/src/components/ProjectMetrics.tsx`

- [ ] Move pagination hook declarations above any conditional return so hooks execute in the same order on every render.
- [ ] Replace synchronous state mirroring inside the metrics effect with derived state or event-driven initialization.
- [ ] Run:

```powershell
cd src/frontend
npm run lint
```

Expected: the blocking hook errors from `Pagination.tsx` and `ProjectMetrics.tsx` are gone.

### Task 3: Align Source-File Upload Support

**Files:**
- Modify: `.env.example`
- Modify: `src/backend/app/config.py`
- Modify: `src/backend/app/api/files.py`
- Modify: `src/backend/app/services/document_parser.py`
- Modify: `src/frontend/src/components/FileUpload.tsx`
- Test: `src/backend/tests/test_source_file_upload.py`

- [ ] Add backend regression tests proving `.py`, `.ts`, and `.json` files are accepted and parsed as text.
- [ ] Run the new tests and verify they fail because upload validation or parsing does not support source extensions.
- [ ] Expose a typed allowed-extension setting with a directly usable default.
- [ ] Make upload validation read the setting.
- [ ] Treat configured source extensions as text input in the parser with a safe decoding fallback.
- [ ] Align the frontend file input `accept` value and explanatory copy.
- [ ] Correct `.env.example`:

```dotenv
DATABASE_URL=sqlite+aiosqlite:///./data/insight_copilot.db
CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]
```

- [ ] Run:

```powershell
cd src/backend
.\venv\Scripts\python.exe -m pytest tests/test_source_file_upload.py -q
```

Expected: all new upload tests pass.

- [ ] Verify settings parsing:

```powershell
$env:CORS_ORIGINS='["http://localhost:3000","http://127.0.0.1:3000"]'
$env:DATABASE_URL='sqlite+aiosqlite:///./data/config_probe.db'
.\venv\Scripts\python.exe -c "from app.config import Settings; from app.database import engine; print(Settings().CORS_ORIGINS); print(engine.url)"
```

Expected: settings load without exceptions.

### Task 4: Repair Stale Backend Test Infrastructure

**Files:**
- Modify: backend API tests that use stale dependency overrides or stale routes
- Create if needed: `src/backend/tests/conftest.py`

- [ ] Replace string dependency override keys with the imported `get_db` callable.
- [ ] Update stale Agent-run URLs to `/api/agent-runs/{run_id}`.
- [ ] Patch symbols where they are consumed rather than where they used to be defined.
- [ ] Keep fixture behavior isolated from the local development database.
- [ ] Run:

```powershell
cd src/backend
.\venv\Scripts\python.exe -m pytest tests/test_agent_run_api.py tests/test_chat_api.py tests/test_health_check_api.py tests/test_call_chain_api.py tests/test_risk_handover_api.py tests/test_risk_handover_api_integration.py -q
```

Expected: stale infrastructure failures are removed. Any remaining failures must identify real behavior differences.

### Task 5: Normalize Agent Route and Warning Contracts

**Files:**
- Modify: `src/frontend/src/types/index.ts`
- Modify: `src/frontend/src/lib/api.ts`
- Modify: `src/frontend/src/components/LowHealthWarningModal.tsx`
- Modify: `src/frontend/src/app/projects/[projectId]/analysis/page.tsx`
- Modify only if required: `src/backend/app/api/agents.py`
- Test: focused frontend or backend contract tests

- [ ] Add an explicit frontend mapping for accepted backend Agent route names.
- [ ] Verify `call_chain_analysis` requests use the accepted backend route.
- [ ] Render `basic_module_summary` as unavailable and prevent requests until a backend executor exists.
- [ ] Centralize or align low-health interception task identifiers, including `question_roadmap`.
- [ ] Run focused tests and then:

```powershell
cd src/frontend
npx tsc --noEmit
npm run lint
```

Expected: Agent contract changes type-check and do not introduce lint errors.

### Task 6: Normalize Agent Health-Warning Output

**Files:**
- Modify: `src/backend/app/services/overview_agent_service.py`
- Modify: `src/backend/app/services/question_roadmap_agent_service.py`
- Test: `src/backend/tests/test_overview_agent.py`
- Create or modify: focused roadmap Agent tests

- [ ] Add failing tests that assert `health_warning` is populated for low-health output.
- [ ] Replace `health_warning_message` output keys with `health_warning`.
- [ ] Run:

```powershell
cd src/backend
.\venv\Scripts\python.exe -m pytest tests/test_overview_agent.py -q
```

Expected: health-warning tests pass.

### Task 7: Fix Confirmed Backend Robustness Defects

**Files:**
- Modify: `src/backend/app/services/risk_handover_agent_service.py`
- Modify if required: `src/backend/app/services/question_type_service.py`
- Test: `src/backend/tests/test_risk_handover_agent.py`
- Test: `src/backend/tests/test_question_type_router.py`

- [ ] Add a failing test for invalid risk-handover enum values returned by LLM JSON.
- [ ] Normalize invalid enum values to safe defaults.
- [ ] Add a failing classifier regression test for a service-specific explanation question.
- [ ] Adjust intent precedence narrowly so service-specific intent wins over generic explanation wording.
- [ ] Run:

```powershell
cd src/backend
.\venv\Scripts\python.exe -m pytest tests/test_risk_handover_agent.py tests/test_question_type_router.py -q
```

Expected: focused robustness tests pass.

### Task 8: Clear Remaining Frontend Warnings and Ignore E2E Outputs

**Files:**
- Modify only warning-producing frontend files
- Modify: `src/frontend/.gitignore`

- [ ] Add:

```gitignore
/test-results/
/playwright-report/
/blob-report/
```

- [ ] Remove unused imports or variables.
- [ ] Correct hook dependency arrays without changing behavior.
- [ ] Run:

```powershell
cd src/frontend
npm run lint
npx tsc --noEmit
npm run build
```

Expected: all commands exit successfully.

### Task 9: Synchronize Documentation

**Files:**
- Modify: `README.md`
- Modify: `docs/技术债务记录.md`
- Modify additional project docs only when they contain verified stale claims

- [ ] Document source-file upload support.
- [ ] Document that candidate-file recall and long-context assembly exist.
- [ ] Preserve the remaining call-chain limitation: full call-step generation is not implemented.
- [ ] Document that `basic_module_summary` is unavailable until its backend executor is implemented.
- [ ] Remove stale planning statements that conflict with verified implementation state.

### Task 10: Run Integration Verification and Publish

**Files:**
- Modify: `task_plan.md`
- Modify: `findings.md`
- Modify: `progress.md`

- [ ] Run frontend verification:

```powershell
cd src/frontend
npm run lint
npx tsc --noEmit
npm run build
```

- [ ] Run backend verification:

```powershell
cd src/backend
.\venv\Scripts\python.exe -m pytest tests -q
```

- [ ] Run Git checks:

```powershell
git diff --check
git status --short
```

- [ ] Update global planning files with exact results.
- [ ] Commit verified batches with focused messages.
- [ ] Push `codex/stabilize-insightcopilot`.

