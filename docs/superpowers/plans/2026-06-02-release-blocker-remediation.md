# InsightCopilot Release-Blocker Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the final review release blockers by securing uploads, making upload policy dynamic, aligning Agent outputs, and activating frontend unit tests.

**Architecture:** The backend owns the upload contract through a shared file-contract module and a read-only policy endpoint. Upload routes reuse one streaming storage helper. Agent services adapt internal results to the frontend presentation contract at serialization boundaries. The frontend loads upload policy at runtime and validates against the returned extensions.

**Tech Stack:** FastAPI, Pydantic Settings, aiofiles, pytest, Next.js, React, TypeScript, Jest, React Testing Library

**Execution Status:** Completed on 2026-06-02. Verified results are recorded in `progress.md`.

---

### Task 1: Secure Backend Upload Storage And Expose Policy

**Files:**
- Create: `src/backend/app/file_contract.py`
- Modify: `src/backend/app/config.py`
- Modify: `src/backend/app/api/files.py`
- Modify: `src/backend/app/schemas/file_asset.py`
- Modify: `src/backend/app/schemas/__init__.py`
- Modify: `src/backend/app/services/document_parser.py`
- Test: `src/backend/tests/test_source_file_upload.py`

- [ ] **Step 1: Write failing upload-policy, configuration, traversal, and streaming tests**

Add tests covering:

```python
def test_settings_rejects_extension_without_parser_support():
    with pytest.raises(ValidationError):
        Settings(ALLOWED_FILE_TYPES=[".java"], _env_file=None)

def test_upload_policy_exposes_runtime_contract():
    response = client.get("/api/files/upload-policy")
    assert response.json()["allowed_extensions"] == files_api._get_allowed_extensions()

def test_sanitize_upload_filename_rejects_path_components():
    with pytest.raises(HTTPException):
        files_api._sanitize_upload_filename(r"..\..\outside.py")

@pytest.mark.asyncio
async def test_stream_upload_stops_after_limit(tmp_path):
    ...
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_source_file_upload.py -q
```

Expected: fail because the policy endpoint, validated shared contract, sanitization helper, and streaming helper do not exist.

- [ ] **Step 3: Add the shared file contract and validated Settings**

Create `app/file_contract.py` with normalized parser-supported extension constants and helpers. Add a `field_validator` in Settings that rejects malformed or unsupported configured extensions.

- [ ] **Step 4: Add upload policy schema and endpoint**

Return:

```python
FileUploadPolicyResponse(
    allowed_extensions=_get_allowed_extensions(),
    max_file_size_mb=settings.MAX_FILE_SIZE_MB,
)
```

- [ ] **Step 5: Add safe streaming storage helper**

Use:

```python
UPLOAD_CHUNK_SIZE = 1024 * 1024

async def _store_upload_file(file: UploadFile, upload_dir: str) -> StoredUpload:
    filename = _sanitize_upload_filename(file.filename)
    ...
    while chunk := await file.read(UPLOAD_CHUNK_SIZE):
        file_size += len(chunk)
        if file_size > max_size:
            raise HTTPException(status_code=413, ...)
        await temp_file.write(chunk)
    ...
```

Ensure temp cleanup on all failures and atomic move on success. Reuse it in single and batch routes.

- [ ] **Step 6: Run focused tests and verify GREEN**

Run:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_source_file_upload.py -q
```

Expected: pass.

- [ ] **Step 7: Commit**

```powershell
git add src/backend/app src/backend/tests/test_source_file_upload.py
git commit -m "fix(backend): secure upload policy and storage"
```

### Task 2: Align Agent Serialized Outputs With Frontend Validators

**Files:**
- Modify: `src/backend/app/services/overview_agent_service.py`
- Modify: `src/backend/app/services/question_roadmap_agent_service.py`
- Modify: `src/backend/tests/test_overview_agent.py`
- Modify: `src/backend/tests/test_question_roadmap_agent.py`

- [ ] **Step 1: Write failing serialized-contract tests**

Require overview output keys:

```python
{
    "one_sentence_summary",
    "project_goals",
    "target_users",
    "core_modules",
    "main_workflow",
    "key_files",
    "uncertain_information",
    "recommended_questions",
    "confidence_level",
}
```

Require roadmap output keys:

```python
assert output["generated_at"]
assert output["phases"][0]["phase"] == "product_business_logic"
assert output["phases"][0]["questions"][0]["rationale"]
assert output["phases"][0]["expected_output"]
assert output["phases"][0]["priority"] in {"high", "medium", "low"}
```

- [ ] **Step 2: Run focused tests and verify RED**

Run:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_overview_agent.py tests/test_question_roadmap_agent.py -q
```

Expected: fail because backend serialization still exposes internal field names.

- [ ] **Step 3: Adapt overview serialization**

Convert internal values into the frontend evidence-item and string presentation shapes. Keep internal dataclasses unchanged.

- [ ] **Step 4: Adapt roadmap serialization**

Add an ISO timestamp, map phase IDs including `product_business` to `product_business_logic`, map question reasons to `rationale`, map outcomes to `expected_output`, and derive each phase priority from its questions.

- [ ] **Step 5: Run focused tests and verify GREEN**

Run:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_overview_agent.py tests/test_question_roadmap_agent.py -q
```

Expected: pass.

- [ ] **Step 6: Commit**

```powershell
git add src/backend/app/services src/backend/tests
git commit -m "fix(backend): align agent output contracts"
```

### Task 3: Load Upload Policy Dynamically In Frontend

**Files:**
- Modify: `src/frontend/src/types/index.ts`
- Modify: `src/frontend/src/lib/api.ts`
- Modify: `src/frontend/src/components/FileUpload.tsx`
- Modify: `src/frontend/src/app/projects/[projectId]/page.tsx`

- [ ] **Step 1: Add typed upload policy API**

Add:

```typescript
export interface FileUploadPolicy {
  allowed_extensions: string[];
  max_file_size_mb: number;
}
```

and:

```typescript
export async function getFileUploadPolicy(): Promise<FileUploadPolicy> {
  const response = await fetch(`${API_BASE_URL}/api/files/upload-policy`);
  return handleResponse<FileUploadPolicy>(response);
}
```

- [ ] **Step 2: Replace local upload allowlist**

In `FileUpload`, load policy on mount. Until resolved, disable file selection and show a loading state. On failure, keep upload disabled and show an actionable error. Use `policy.allowed_extensions` for picker `accept`, drag-and-drop filtering, validation errors, and format hints.

- [ ] **Step 3: Remove duplicate static hints**

Delete the hardcoded upload-format list from the project detail page so the backend policy remains the visible source of truth.

- [ ] **Step 4: Run static checks**

Run:

```powershell
npm run lint
npx tsc --noEmit
```

Expected: pass.

- [ ] **Step 5: Commit**

```powershell
git add src/frontend/src
git commit -m "feat(frontend): load upload policy dynamically"
```

### Task 4: Activate Frontend Unit Tests

**Files:**
- Create: `src/frontend/jest.config.mjs`
- Create: `src/frontend/jest.setup.ts`
- Modify: `src/frontend/package.json`
- Modify: `src/frontend/package-lock.json`
- Test: `src/frontend/src/__tests__/FileUpload.test.tsx`
- Modify as needed: existing `src/frontend/src/__tests__/*.test.tsx`

- [ ] **Step 1: Install test dependencies and add script**

Install Jest, jsdom environment, ts-jest, identity proxy, and React Testing Library packages. Add:

```json
"test": "jest"
```

- [ ] **Step 2: Add Jest config and setup**

Configure jsdom, `@/` module aliases, CSS stubs, TypeScript transform, and `@testing-library/jest-dom`.

- [ ] **Step 3: Write FileUpload policy tests**

Verify:

```typescript
test("loads backend upload extensions before enabling selection", async () => ...)
test("keeps upload disabled when the policy request fails", async () => ...)
```

- [ ] **Step 4: Run tests and repair only harness-level compatibility failures**

Run:

```powershell
npm test -- --runInBand
```

Expected: pass.

- [ ] **Step 5: Commit**

```powershell
git add src/frontend
git commit -m "test(frontend): activate jest verification"
```

### Task 5: Synchronize Documentation And Verify

**Files:**
- Modify: `README.md`
- Modify: `findings.md`
- Modify: `progress.md`
- Modify: `task_plan.md`
- Modify as needed: QA and technical-debt documentation

- [ ] **Step 1: Update documentation**

Record the dynamic policy endpoint, upload hardening, Agent contract repair, runnable frontend tests, and remaining residual risks.

- [ ] **Step 2: Run full verification**

Run:

```powershell
.\venv\Scripts\python.exe -m pytest tests -q
npm test -- --runInBand
npm run lint
npx tsc --noEmit
npm run build
npm audit --audit-level=high
git diff --check origin/main...HEAD
```

- [ ] **Step 3: Run tracked-secret audit**

Ensure only `.env.example` is tracked among secret-pattern filenames.

- [ ] **Step 4: Commit**

```powershell
git add README.md findings.md progress.md task_plan.md docs
git commit -m "docs: record release blocker remediation"
```
