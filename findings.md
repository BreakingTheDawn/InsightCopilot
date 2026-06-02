# InsightCopilot Stabilization Findings

## Repository Baseline
- The project root originally had no Git repository.
- `src/frontend` originally contained a nested Git repository with only the Create Next App scaffold committed.
- The nested frontend Git metadata was backed up outside the project before root initialization.
- Public repository: `https://github.com/BreakingTheDawn/InsightCopilot`
- Baseline commit: `23cc12a chore: establish project baseline`

## Verified Runtime Exclusions
- `src/backend/.env`
- `src/backend/data/`
- `src/backend/e2e_test_output.txt`
- `src/backend/e2e_test_data/e2e_test_results.json`
- `src/frontend/node_modules/`
- `src/frontend/.next/`
- `src/frontend/*.tsbuildinfo`
- `/.worktrees/`

## Resolved Frontend Blockers
- Closed malformed JSX sections in `CallChainResult.tsx`.
- Moved pagination hooks ahead of conditional returns.
- Removed synchronous effect-driven pagination refreshes in `ProjectMetrics.tsx`.
- Corrected `CitationItem` field usage in risk-handover Markdown export.
- Cleared all frontend Lint warnings and TypeScript errors.

## Resolved Cross-Layer Drift
- `.env.example` now uses an async SQLite URL and JSON-array CORS syntax.
- Upload validation, text parsing, frontend file selection, and documentation share the source-file extension set.
- Frontend Agent routing uses an explicit route map.
- `basic_module_summary` is visibly unavailable until a backend executor exists.
- Low-health warning task constants are centralized.
- Overview and roadmap services emit the frontend-consumed `health_warning` field.

## Backend Test Baseline
- Fresh backend suite result before stabilization: `16 failed, 201 passed, 1 warning`.
- Some failures are stale tests: dependency overrides use string keys, patched symbols moved, and old routes remain in integration tests.
- Confirmed implementation risk: risk-handover enum values are not normalized when LLM JSON contains invalid strings.
- Question classification has overlapping keyword behavior that requires an explicit regression decision.

## Isolated Workspace Baseline
- The execution worktree reuses the ignored root dependency directories through junctions.
- Frontend lint reproduces the expected baseline: `3 errors, 10 warnings`.
- Backend collection succeeds: `217 tests collected`.

## Documentation Drift
- The old root planning files described the question-roadmap implementation as incomplete even though most code exists.
- The technical-debt document understates the implemented candidate-file recall and long-context assembly in call-chain analysis.

## Verified Stabilization Results
- Frontend: Lint, TypeScript type-check, and production build pass.
- Frontend Jest harness is active: `67 passed`.
- Backend: `255 passed, 1 warning`.
- Configuration probe loads JSON-array CORS origins, async SQLite URL, and source-file extensions.
- `next` upgraded from `16.2.4` to `16.2.7`, removing high-risk audit findings.

## Residual Risks
- `npm audit` reports 2 moderate findings from Next.js internal PostCSS. The offered `--force` fix would downgrade Next.js to `9.3.3`, so it was not applied.
- Backend tests still report one `datetime.utcnow()` deprecation warning.

## Resolved Final Review Release Blockers
- Overview and question-roadmap services serialize frontend-compatible output contracts.
- Upload routes reject path-bearing filenames and verify resolved storage containment.
- Upload routes enforce size limits while streaming into temporary files and clean up rejected uploads.
- Upload routes atomically reserve same-name targets and clean finalized files after request-level storage or database failures.
- Backend settings validation rejects parser-incompatible extensions.
- `GET /api/files/upload-policy` is the frontend runtime source of truth for file selection and hints.
- Frontend file selection rejects oversized files before submit while backend streaming limits remain authoritative.
- Frontend Jest verification is runnable and covers upload-policy loading plus Agent polling behavior.
- `useAgentRun` stores the active task ID in a ref so the immediate first poll sees newly created runs; exponential polling now starts at the configured first interval.
