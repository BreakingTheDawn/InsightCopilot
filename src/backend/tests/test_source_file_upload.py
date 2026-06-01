# ========================================
# Source file upload contract tests
# ========================================
# Keep upload validation, Settings, and text parsing aligned for source files.
# ========================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.api import files as files_api
from app.config import Settings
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
