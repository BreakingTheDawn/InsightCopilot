# InsightCopilot Release-Blocker Remediation Design

## Context

The final stabilization review found release blockers after the initial repair wave:

- Project overview and question roadmap Agent outputs do not match the frontend runtime validators.
- File uploads accept client-controlled paths and read full request bodies into memory before applying size limits.
- Upload allowlists are duplicated across backend configuration, parser registration, and frontend code.
- Frontend unit tests exist but are not part of a runnable standard verification command.

This remediation remains a stabilization task. It does not add new product capabilities.

## Decision

Use the backend as the single runtime source of truth for the upload contract.

The backend exposes a read-only upload policy endpoint. The frontend loads that policy before accepting files and uses the returned extension list for file-picker filtering, drag-and-drop validation, and user-facing hints. If the policy cannot be loaded, upload remains disabled and the error is visible.

The backend rejects invalid upload configuration during settings validation. Every configured upload extension must be supported by the document parser.

## Upload Security

The file API must treat `UploadFile.filename` as untrusted input.

- Reject empty names, absolute paths, drive-qualified paths, path separators, and `.` or `..`.
- Resolve the final storage path and verify that it remains inside the project upload directory.
- Stream uploads to a temporary file in bounded chunks.
- Stop reading immediately when the configured byte limit is exceeded.
- Remove temporary files after rejection or failure.
- Atomically move a completed temporary file into its collision-resolved final path.
- Apply the same storage helper to single and batch upload routes.

Batch upload keeps its current partial-success behavior: invalid files are skipped while valid files are stored.

## Dynamic Upload Policy

Create a shared backend file-contract module containing parser-supported extensions and normalization helpers. Backend Settings validation uses this module to ensure `ALLOWED_FILE_TYPES` contains normalized, parser-supported extensions only.

Add:

```text
GET /api/files/upload-policy
```

Response:

```json
{
  "allowed_extensions": [".md", ".txt", ".pdf", ".docx", ".py"],
  "max_file_size_mb": 50
}
```

The frontend API client exposes a typed policy loader. `FileUpload` fetches the policy on mount and does not use a fallback hardcoded extension list. The project detail page no longer duplicates extension hints outside `FileUpload`.

## Agent Output Contracts

Keep the frontend types and validators as the public presentation contract. Adapt backend Agent dictionaries at the service boundary.

Project overview mapping:

| Backend internal field | Frontend output field |
|---|---|
| `summary` | `one_sentence_summary` |
| `goals` and `business_value` | `project_goals` evidence items |
| `main_flow_steps` | `main_workflow` text |
| `uncertainties` | `uncertain_information` strings |

Question roadmap mapping:

| Backend internal field | Frontend output field |
|---|---|
| execution timestamp | `generated_at` ISO string |
| `phase_id` | `phase` |
| `recommended_questions` | `questions` |
| question `reason` | question `rationale` |
| `expected_outcome` | `expected_output` |
| calculated phase priority | `priority` |

Tests assert the serialized output shape consumed by frontend validators.

## Frontend Test Harness

Add a runnable Jest setup compatible with the existing React tests:

- Add `test` script.
- Add required Jest, jsdom, React Testing Library, and TypeScript transform dependencies.
- Add Jest configuration and shared setup.
- Add focused `FileUpload` policy-loading tests.

`npm test -- --runInBand` becomes part of final verification.

## Verification

Run:

```text
backend focused upload and Agent contract tests
backend full pytest suite
frontend npm test -- --runInBand
frontend npm run lint
frontend npx tsc --noEmit
frontend npm run build
frontend npm audit --audit-level=high
git diff --check origin/main...HEAD
tracked-secret audit
```

## Out Of Scope

- Replacing multipart limits at the reverse-proxy layer.
- Removing the remaining Next.js internal PostCSS moderate advisory by forcing a breaking dependency downgrade.
- Refactoring unrelated frontend navigation duplication.
- Adding a backend executor for `basic_module_summary`.
