# InsightCopilot Stabilization Design

## Context

InsightCopilot already contains the main product structure: FastAPI APIs, document parsing and indexing, health checks, RAG chat, asynchronous Agent runs, and a Next.js frontend. The current goal is not to add a new product area. It is to restore a reproducible development baseline and remove the confirmed blockers that prevent the existing MVP from being exercised reliably.

The baseline repository is preserved at:

- Commit: `23cc12a chore: establish project baseline`
- Tag: `baseline-2026-06-01`
- Public repository: `https://github.com/BreakingTheDawn/InsightCopilot`

## Goals

1. Make the frontend lint, type-check, and production build complete successfully.
2. Make source-file upload behavior consistent across configuration, backend validation, parsing, and frontend selection.
3. Make Agent task names and health-warning fields consistent across frontend and backend.
4. Remove invalid UI actions for Agent types that do not have backend executors.
5. Repair the backend pytest baseline by updating stale test infrastructure and fixing confirmed implementation defects.
6. Synchronize project documentation with verified behavior.

## Non-Goals

- Implement a new `basic_module_summary` backend Agent.
- Turn call-chain MVP output into a full LLM-generated call graph.
- Redesign the UI.
- Change the health-score formula.
- Refactor unrelated modules.

## Design Decisions

### 1. Preserve a Narrow Stabilization Scope

Each change must address a confirmed blocker, contract mismatch, stale test, or stale document. Product enhancements remain documented as follow-up work.

### 2. Restore Frontend Buildability First

The frontend cannot be trusted until parser and lint blockers are removed:

- Close malformed conditional-rendering blocks in `CallChainResult.tsx`.
- Move pagination hooks above conditional returns.
- Replace effect-driven synchronous state mirroring in `ProjectMetrics.tsx` with derived state or event-driven updates.

After this batch, run:

```powershell
npm run lint
npx tsc --noEmit
npm run build
```

### 3. Use Configuration as the Upload Contract

The upload API currently hard-codes document extensions while `.env.example` advertises source files. Stabilization will define one supported extension set and apply it consistently:

- Backend settings expose the allowed extension list.
- Upload validation reads settings instead of a separate hard-coded list.
- The parser treats supported text source files as UTF-8 text with a safe decoding fallback.
- The frontend file picker and help text advertise the same set.
- Regression tests prove that source files can be accepted and parsed.

### 4. Normalize Existing Agent Contracts

Agent task routing must use explicit mappings rather than inferred string transforms. The frontend API client will map frontend task identifiers to the backend route names accepted by `agents.py`.

The UI currently exposes `basic_module_summary`, but the backend has no corresponding executor. Stabilization will render that task as unavailable instead of sending a request that returns `400`.

Health warning output will use one field name: `health_warning`. Existing overview and roadmap services will emit the frontend-consumed field.

### 5. Repair Tests Before Expanding Behavior

The backend suite contains stale tests that patch old symbols, use invalid FastAPI dependency override keys, or call moved routes. Test infrastructure will be corrected first. Production code changes are allowed only when a regression test identifies a real implementation defect.

Confirmed production defect:

- Risk-handover JSON parsing must normalize unsupported enum values instead of leaking invalid values into typed output.

Question classification keyword overlap will be resolved with a regression test that prioritizes service-specific intent over generic explanation wording.

### 6. Keep Documentation Honest

Documentation updates will describe the verified MVP:

- Candidate-file recall and long-context assembly exist.
- Full call-step generation remains incomplete.
- `basic_module_summary` is not yet an executable async Agent.
- Source-file upload support matches the implemented extension list.

## Execution Boundaries

The implementation is split into write-disjoint batches:

| Batch | Responsibility | Primary Files |
|---|---|---|
| A | Frontend JSX repair | `CallChainResult.tsx` |
| B | Frontend blocking lint repair | `Pagination.tsx`, `ProjectMetrics.tsx` |
| C | Source-file upload contract | `.env.example`, backend upload/parser/config files, frontend upload files, upload tests |
| D | Backend stale test infrastructure | backend tests and test helpers |
| E | Agent routing and warning contract | frontend Agent files, backend Agent API, focused tests |
| F | Agent health-warning output | overview and roadmap services, focused tests |
| G | Remaining frontend warnings | warning-only frontend files |
| H | Documentation synchronization | README and project docs |

The coordinator exclusively owns:

- `task_plan.md`
- `findings.md`
- `progress.md`
- integration verification
- Git commits and pushes

## Error Handling

- Invalid upload extensions return a clear `400` response listing supported formats.
- Text source parsing failures return parse errors without corrupting stored metadata.
- Unknown Agent types return the existing explicit validation error.
- Invalid LLM enum output is normalized to safe defaults while preserving uncertainty in the result.

## Verification

The final stabilization gate is:

```powershell
cd src/frontend
npm run lint
npx tsc --noEmit
npm run build

cd ..\backend
.\venv\Scripts\python.exe -m pytest tests -q
```

The coordinator will also run focused tests after each batch and review `git diff --check` before publishing.

