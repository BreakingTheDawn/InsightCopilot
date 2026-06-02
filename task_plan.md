# InsightCopilot Stabilization Plan

## Goal
Restore a reproducible development baseline, fix the known build and integration blockers, reduce backend test failures, and synchronize the project documentation with the verified implementation state.

## Scope Rules
- Use this file only for global phase tracking.
- Store implementation-level steps in `docs/superpowers/plans/`.
- Preserve local runtime data outside Git.
- Use focused commits after each verified phase.
- Keep fixes narrow: do not add new product features during stabilization.

## Phases

### Phase 1: Establish Version-Control Baseline
- Status: complete
- Back up the nested frontend Git metadata outside the project.
- Initialize a unified repository at the project root.
- Exclude local databases, generated outputs, caches, and worktrees.
- Create and push a public GitHub baseline.

### Phase 2: Write Stabilization Design and Implementation Plan
- Status: complete
- Confirm the repair boundaries and ordering.
- Write the approved design document.
- Write the execution-level implementation plan.
- Identify disjoint write scopes suitable for subagents.

### Phase 3: Restore Frontend Build and Lint Baseline
- Status: complete
- Fix the `CallChainResult.tsx` JSX structure error.
- Fix unconditional hook ordering in `Pagination.tsx`.
- Fix effect-driven state updates in `ProjectMetrics.tsx`.
- Run frontend lint and build checks.

### Phase 4: Restore Cross-Layer Configuration and Agent Consistency
- Status: complete
- Align upload validation with configured source-file support.
- Make `.env.example` directly usable by the backend settings parser.
- Resolve frontend and backend Agent type drift.
- Align low-health warning task coverage.

### Phase 5: Repair Backend Test Baseline
- Status: complete
- Correct stale dependency overrides and stale route patches.
- Separate real implementation defects from outdated test expectations.
- Fix confirmed robustness defects with regression tests.
- Run the backend test suite.

### Phase 6: Synchronize Documentation and Verify
- Status: complete
- Update stale technical-debt and planning references.
- Run final frontend and backend verification.
- Review Git diff and publish verified stabilization commits.

### Phase 7: Resolve Final Review Release Blockers
- Status: complete
- Harden upload path handling and stream file-size enforcement.
- Reserve same-name upload targets atomically and clean finalized files after request-level storage or database failures.
- Make the backend upload policy the frontend runtime source of truth.
- Reject oversized files during frontend selection while keeping backend streaming limits authoritative.
- Align overview and question-roadmap Agent output with frontend validators.
- Add a runnable frontend unit-test harness.
- Run the full verification matrix and final review.

## Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|
| Backup safety guard rejected `E:\jianzhi\InsightCopilot-git-backups` | 1 | The string-prefix guard was intentionally conservative. Switched to `E:\jianzhi\.codex-backups\InsightCopilot` and moved only the nested frontend `.git` directory. |
| Worktree safety guard rejected a valid local worktree path | 1 | Corrected the PowerShell directory-separator construction before creating the worktree. |
| `Remove-Item` failed to delete the frontend dependency junction | 1 | Verified the junction target and removed only the junction object with `[System.IO.Directory]::Delete()`. |
| Dependency commit used root-relative paths from the frontend directory | 1 | Re-ran `git add` with frontend-relative paths; no files were staged by the failed command. |

## Decisions
- Use one root Git repository for the full stack.
- Keep the original frontend Git metadata at `E:\jianzhi\.codex-backups\InsightCopilot\frontend-git-20260601-202133`.
- Use `planning-with-files` for global phases and `superpowers:writing-plans` for execution details.
- Use subagents only for bounded tasks with disjoint file ownership.
