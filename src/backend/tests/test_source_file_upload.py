# ========================================
# Source file upload contract tests
# ========================================
# Keep upload validation, Settings, and text parsing aligned for source files.
# ========================================

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, UploadFile
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import select

from app.api import files as files_api
from app.config import Settings
from app.database import get_db
from app.main import app
from app.models.file_asset import FileAsset
from app.services.candidate_file_recall_service import CandidateFileRecallService
from app.services.document_parser import create_parser


# ----------------------------------------
# Representative text source formats
# ----------------------------------------
SOURCE_TEXT_CASES = [
    (".py", "# GBK encoded comment: \u7f16\u7801\u6d4b\u8bd5\nprint('hello')\n", "gbk"),
    (".ts", "export const answer: number = 42;\n", "utf-8"),
    (".json", '{"enabled": true, "name": "insight"}\n', "utf-8"),
]


# ========================================
# Settings-driven upload validation
# ========================================
def test_settings_default_allows_representative_source_extensions():
    """Settings exposes the source extensions required by the upload contract."""
    settings = Settings(_env_file=None)

    assert {".py", ".ts", ".json"}.issubset(set(settings.ALLOWED_FILE_TYPES))


def test_env_example_loads_async_sqlite_and_json_list_settings():
    """The documented environment sample loads with Pydantic list settings."""
    env_example = Path(__file__).parents[3] / ".env.example"

    settings = Settings(_env_file=env_example)

    assert settings.DATABASE_URL == "sqlite+aiosqlite:///./data/insight_copilot.db"
    assert settings.CORS_ORIGINS == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    assert {".py", ".ts", ".json"}.issubset(set(settings.ALLOWED_FILE_TYPES))


def test_upload_validation_uses_settings_allowed_file_types(monkeypatch):
    """The upload API reads its extension allowlist from Settings."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(ALLOWED_FILE_TYPES=[".py"]),
    )

    assert files_api._is_allowed_file("main.py")
    assert not files_api._is_allowed_file("main.ts")


def test_settings_normalizes_and_deduplicates_allowed_file_types():
    """Settings stores one canonical lowercase dotted form per extension."""
    settings = Settings(
        _env_file=None,
        ALLOWED_FILE_TYPES=["PY", ".py", " .TS "],
    )

    assert settings.ALLOWED_FILE_TYPES == [".py", ".ts"]


@pytest.mark.parametrize("extension", [".java", "py/../txt", ".", ""])
def test_settings_rejects_malformed_or_parser_unsupported_extensions(extension):
    """Settings cannot expose upload formats that the parser contract rejects."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ALLOWED_FILE_TYPES=[extension])


# ========================================
# Text source parsing
# ========================================
@pytest.mark.parametrize("extension,content,encoding", SOURCE_TEXT_CASES)
def test_source_files_are_accepted_and_parsed_as_text(
    tmp_path,
    extension,
    content,
    encoding,
):
    """Representative source files are accepted, typed, and decoded as text."""
    source_path = tmp_path / f"sample{extension}"
    source_path.write_bytes(content.encode(encoding))

    assert files_api._is_allowed_file(source_path.name, "application/octet-stream")
    assert files_api._get_file_type_from_extension(source_path.name) == extension.lstrip(".")

    result = create_parser().parse(str(source_path), extension.lstrip("."))

    assert result.success is True
    assert result.content == content


# ========================================
# Runtime upload policy API
# ========================================
@pytest.mark.asyncio
async def test_upload_policy_returns_runtime_settings(monkeypatch):
    """The frontend can discover the backend's active upload contract."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py", ".ts"],
            MAX_FILE_SIZE_MB=7,
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/files/upload-policy")

    assert response.status_code == 200
    assert response.json() == {
        "allowed_extensions": [".py", ".ts"],
        "max_file_size_mb": 7,
    }


# ========================================
# Secure upload storage
# ========================================
@pytest.mark.parametrize(
    "filename",
    [
        r"..\..\outside.py",
        "../outside.py",
        "/tmp/outside.py",
        r"C:\outside.py",
        "nested/file.py",
        r"nested\file.py",
        ".",
        "..",
    ],
)
def test_sanitize_upload_filename_rejects_paths(filename):
    """Storage accepts a plain basename only, never a client-supplied path."""
    with pytest.raises(HTTPException) as exc_info:
        files_api._sanitize_upload_filename(filename)

    assert exc_info.value.status_code == 400


class _ObservedStreamingUpload:
    """Expose read calls so the test can prove oversized streams stop early."""

    filename = "large.py"
    content_type = "text/x-python"

    def __init__(self, chunks):
        self._chunks = list(chunks)
        self.read_sizes = []

    async def read(self, size=-1):
        self.read_sizes.append(size)
        return self._chunks.pop(0) if self._chunks else b""


@pytest.mark.asyncio
async def test_store_upload_stops_immediately_and_cleans_temp_file_on_size_limit(
    tmp_path,
    monkeypatch,
):
    """Oversized streams stop after the first overflowing chunk and leave no temp file."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
        ),
    )
    upload = _ObservedStreamingUpload(
        [
            b"a" * files_api.UPLOAD_CHUNK_SIZE_BYTES,
            b"b",
            b"must-not-be-read",
        ]
    )

    with pytest.raises(HTTPException) as exc_info:
        await files_api._store_upload(upload, tmp_path)

    assert exc_info.value.status_code == 413
    assert upload.read_sizes == [
        files_api.UPLOAD_CHUNK_SIZE_BYTES,
        files_api.UPLOAD_CHUNK_SIZE_BYTES,
    ]
    assert list(tmp_path.iterdir()) == []


def test_resolve_storage_path_reserves_unique_paths_for_same_name(tmp_path):
    """Repeated reservations never return the same target path to concurrent workers."""
    first_path = files_api._resolve_storage_path(tmp_path, "same.py")
    second_path = files_api._resolve_storage_path(tmp_path, "same.py")

    try:
        assert first_path != second_path
        assert first_path.exists()
        assert second_path.exists()
    finally:
        first_path.unlink(missing_ok=True)
        second_path.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_store_upload_cleans_reserved_path_when_finalize_fails(tmp_path, monkeypatch):
    """A failed atomic finalize removes its temporary file and reserved placeholder."""
    upload = UploadFile(filename="main.py", file=BytesIO(b"print('stored')\n"))

    def fail_replace(source, destination):
        raise OSError("replace failed")

    monkeypatch.setattr(files_api.os, "replace", fail_replace)

    with pytest.raises(OSError, match="replace failed"):
        await files_api._store_upload(upload, tmp_path)

    assert list(tmp_path.iterdir()) == []


class _CommitFailureDb:
    """Minimal database stub that fails after files have been finalized."""

    def add(self, item):
        pass

    async def commit(self):
        raise RuntimeError("commit failed")

    async def refresh(self, item):
        raise AssertionError("refresh must not run after a failed commit")


class _AddFailureDb:
    """Minimal database stub that fails while attaching a finalized upload."""

    def add(self, item):
        raise RuntimeError("add failed")

    async def commit(self):
        raise AssertionError("commit must not run after a failed add")

    async def refresh(self, item):
        raise AssertionError("refresh must not run after a failed add")


class _UnexpectedCommitDb:
    """Minimal database stub that rejects commits after unexpected storage failures."""

    def add(self, item):
        pass

    async def commit(self):
        raise AssertionError("commit must not run after a storage failure")

    async def refresh(self, item):
        raise AssertionError("refresh must not run after a storage failure")


async def _existing_project(project_id, db):
    """Return a project placeholder for direct upload-route unit tests."""
    return SimpleNamespace(id=project_id)


@pytest.mark.asyncio
async def test_upload_api_cleans_final_file_when_db_commit_fails(tmp_path, monkeypatch):
    """Single upload removes a finalized file when its database record cannot commit."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )
    monkeypatch.setattr(files_api, "_get_project_or_404", _existing_project)

    upload = UploadFile(filename="main.py", file=BytesIO(b"print('stored')\n"))

    with pytest.raises(RuntimeError, match="commit failed"):
        await files_api.upload_file("project-id", upload, _CommitFailureDb())

    assert list((tmp_path / "project-id").iterdir()) == []


@pytest.mark.asyncio
async def test_batch_upload_cleans_final_files_when_db_commit_fails(tmp_path, monkeypatch):
    """Batch upload removes all finalized files when its database records cannot commit."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )
    monkeypatch.setattr(files_api, "_get_project_or_404", _existing_project)

    uploads = [
        UploadFile(filename="first.py", file=BytesIO(b"print('first')\n")),
        UploadFile(filename="second.py", file=BytesIO(b"print('second')\n")),
    ]

    with pytest.raises(RuntimeError, match="commit failed"):
        await files_api.upload_files_batch("project-id", uploads, _CommitFailureDb())

    assert list((tmp_path / "project-id").iterdir()) == []


@pytest.mark.asyncio
async def test_upload_api_cleans_final_file_when_db_add_fails(tmp_path, monkeypatch):
    """Single upload removes a finalized file when attaching its database record fails."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )
    monkeypatch.setattr(files_api, "_get_project_or_404", _existing_project)

    upload = UploadFile(filename="main.py", file=BytesIO(b"print('stored')\n"))

    with pytest.raises(RuntimeError, match="add failed"):
        await files_api.upload_file("project-id", upload, _AddFailureDb())

    assert list((tmp_path / "project-id").iterdir()) == []


@pytest.mark.asyncio
async def test_batch_upload_cleans_prior_files_when_later_storage_fails(tmp_path, monkeypatch):
    """Batch upload removes earlier files when a later storage operation fails unexpectedly."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )
    monkeypatch.setattr(files_api, "_get_project_or_404", _existing_project)
    original_store_upload = files_api._store_upload
    store_count = 0

    async def fail_second_store(upload, upload_dir):
        nonlocal store_count
        store_count += 1
        if store_count == 2:
            raise OSError("storage failed")
        return await original_store_upload(upload, upload_dir)

    monkeypatch.setattr(files_api, "_store_upload", fail_second_store)
    uploads = [
        UploadFile(filename="first.py", file=BytesIO(b"print('first')\n")),
        UploadFile(filename="second.py", file=BytesIO(b"print('second')\n")),
    ]

    with pytest.raises(OSError, match="storage failed"):
        await files_api.upload_files_batch("project-id", uploads, _UnexpectedCommitDb())

    assert list((tmp_path / "project-id").iterdir()) == []


async def _create_project(client: AsyncClient) -> str:
    """Create an isolated project through the real API."""
    response = await client.post("/api/projects", json={"name": "upload-contract"})
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.asyncio
async def test_upload_api_rejects_traversal_filename(tmp_path, monkeypatch):
    """The API rejects traversal before a file can escape the project directory."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        project_id = await _create_project(client)
        response = await client.post(
            f"/api/projects/{project_id}/files",
            files={"file": ("../outside.py", b"print('blocked')\n", "text/x-python")},
        )

    assert response.status_code == 400
    assert not (tmp_path / "outside.py").exists()


@pytest.mark.asyncio
async def test_upload_api_stores_normal_file_inside_project_directory(tmp_path, monkeypatch):
    """A normal upload is persisted under its project directory and recorded."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        project_id = await _create_project(client)
        response = await client.post(
            f"/api/projects/{project_id}/files",
            files={"file": ("main.py", b"print('stored')\n", "text/x-python")},
        )

    assert response.status_code == 201
    assert response.json()["file_name"] == "main.py"
    assert (tmp_path / project_id / "main.py").read_bytes() == b"print('stored')\n"


@pytest.mark.asyncio
async def test_batch_upload_skips_invalid_files_and_stores_valid_file(tmp_path, monkeypatch):
    """Batch uploads preserve partial success while applying secure storage rules."""
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(tmp_path),
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        project_id = await _create_project(client)
        response = await client.post(
            f"/api/projects/{project_id}/files/batch",
            files=[
                ("files", ("../outside.py", b"print('blocked')\n", "text/x-python")),
                ("files", ("large.py", b"x" * (1024 * 1024 + 1), "text/x-python")),
                ("files", ("valid.py", b"print('stored')\n", "text/x-python")),
            ],
        )

    assert response.status_code == 201
    assert [item["file_name"] for item in response.json()] == ["valid.py"]
    assert not (tmp_path / "outside.py").exists()
    assert (tmp_path / project_id / "valid.py").read_bytes() == b"print('stored')\n"
    assert list((tmp_path / project_id).glob("*.tmp")) == []


@pytest.mark.asyncio
async def test_delete_api_does_not_unlink_historical_storage_path_outside_upload_root(
    tmp_path,
    monkeypatch,
):
    """Deleting a legacy record never removes a physical file outside UPLOAD_DIR."""
    upload_root = tmp_path / "uploads"
    outside_path = tmp_path / "outside.py"
    outside_path.write_bytes(b"must remain")
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(upload_root),
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        project_id = await _create_project(client)
        upload_response = await client.post(
            f"/api/projects/{project_id}/files",
            files={"file": ("legacy.py", b"print('legacy')\n", "text/x-python")},
        )
        file_id = upload_response.json()["id"]

        override_get_db = app.dependency_overrides[get_db]
        async for db in override_get_db():
            result = await db.execute(select(FileAsset).where(FileAsset.id == file_id))
            file_asset = result.scalar_one()
            file_asset.storage_path = str(outside_path)
            await db.commit()
            break

        delete_response = await client.delete(f"/api/files/{file_id}")

    assert delete_response.status_code == 200
    assert outside_path.read_bytes() == b"must remain"


@pytest.mark.asyncio
async def test_parse_api_rejects_historical_storage_path_outside_upload_root(
    tmp_path,
    monkeypatch,
):
    """Parsing a legacy record never reads a physical file outside UPLOAD_DIR."""
    upload_root = tmp_path / "uploads"
    outside_path = tmp_path / "outside.py"
    outside_path.write_bytes(b"print('must not be parsed')\n")
    monkeypatch.setattr(
        files_api,
        "settings",
        SimpleNamespace(
            ALLOWED_FILE_TYPES=[".py"],
            MAX_FILE_SIZE_MB=1,
            UPLOAD_DIR=str(upload_root),
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        project_id = await _create_project(client)
        upload_response = await client.post(
            f"/api/projects/{project_id}/files",
            files={"file": ("legacy.py", b"print('legacy')\n", "text/x-python")},
        )
        file_id = upload_response.json()["id"]

        override_get_db = app.dependency_overrides[get_db]
        async for db in override_get_db():
            result = await db.execute(select(FileAsset).where(FileAsset.id == file_id))
            file_asset = result.scalar_one()
            file_asset.storage_path = str(outside_path)
            await db.commit()
            break

        parse_response = await client.post(f"/api/files/{file_id}/parse")

    assert parse_response.status_code == 400


@pytest.mark.asyncio
async def test_candidate_recall_skips_storage_path_outside_upload_root(tmp_path):
    """Candidate recall safely skips legacy records whose files escape UPLOAD_DIR."""
    upload_root = tmp_path / "uploads"
    outside_path = tmp_path / "outside.py"
    outside_path.write_text("must not be recalled", encoding="utf-8")
    service = CandidateFileRecallService(SimpleNamespace(), "project-id")
    service.settings = SimpleNamespace(UPLOAD_DIR=str(upload_root))
    file_asset = SimpleNamespace(storage_path=str(outside_path))

    content = await service._read_file_content(file_asset)

    assert content is None
