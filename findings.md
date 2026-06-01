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

## Known Frontend Blockers
- `CallChainResult.tsx` contains malformed JSX and blocks `npm run build`.
- `Pagination.tsx` calls a hook after an early return.
- `ProjectMetrics.tsx` synchronously updates state inside an effect.
- The analysis route is not discoverable through normal navigation.

## Known Cross-Layer Drift
- `.env.example` uses a synchronous SQLite URL while the backend creates an async engine.
- `.env.example` documents comma-separated CORS origins while settings parsing expects a list representation.
- `.env.example` advertises source-file uploads, but the upload API currently accepts only document formats.
- The frontend exposes `basic_module_summary`, but the backend Agent type mapping does not register it.
- Low-health warning task constants are duplicated and inconsistent.

## Backend Test Baseline
- Fresh backend suite result before stabilization: `16 failed, 201 passed, 1 warning`.
- Some failures are stale tests: dependency overrides use string keys, patched symbols moved, and old routes remain in integration tests.
- Confirmed implementation risk: risk-handover enum values are not normalized when LLM JSON contains invalid strings.
- Question classification has overlapping keyword behavior that requires an explicit regression decision.

## Documentation Drift
- The old root planning files described the question-roadmap implementation as incomplete even though most code exists.
- The technical-debt document understates the implemented candidate-file recall and long-context assembly in call-chain analysis.
