"""
Shared backend contract for uploadable and parseable file extensions.

Keep parser capabilities here so Settings, API policy responses, and parser
dispatch cannot drift into separate extension allowlists.
"""

import re
from pathlib import Path
from typing import Iterable, List


# ========================================
# Parser-supported extension groups
# ========================================
TEXT_SOURCE_EXTENSIONS = (
    ".txt",
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".json",
    ".yaml",
    ".yml",
)
MARKDOWN_EXTENSIONS = (".md", ".markdown")
PDF_EXTENSIONS = (".pdf",)
DOCX_EXTENSIONS = (".docx",)

PARSER_SUPPORTED_EXTENSIONS = (
    *TEXT_SOURCE_EXTENSIONS,
    *MARKDOWN_EXTENSIONS,
    *PDF_EXTENSIONS,
    *DOCX_EXTENSIONS,
)
PARSER_SUPPORTED_EXTENSION_SET = frozenset(PARSER_SUPPORTED_EXTENSIONS)

_EXTENSION_PATTERN = re.compile(r"^\.[a-z0-9][a-z0-9_+-]*$")


# ========================================
# Settings normalization helpers
# ========================================
def normalize_extension(extension: str) -> str:
    """Return a lowercase dotted extension or reject malformed input."""
    if not isinstance(extension, str):
        raise ValueError("File extensions must be strings")

    normalized = extension.strip().lower()
    if not normalized.startswith("."):
        normalized = f".{normalized}"

    if not _EXTENSION_PATTERN.fullmatch(normalized):
        raise ValueError(f"Malformed file extension: {extension!r}")

    return normalized


def normalize_allowed_extensions(extensions: Iterable[str]) -> List[str]:
    """Normalize, deduplicate, and validate extensions against parser support."""
    normalized_extensions: List[str] = []
    seen = set()

    for extension in extensions:
        normalized = normalize_extension(extension)
        if normalized not in PARSER_SUPPORTED_EXTENSION_SET:
            raise ValueError(f"Parser does not support file extension: {normalized}")
        if normalized not in seen:
            normalized_extensions.append(normalized)
            seen.add(normalized)

    return normalized_extensions


# ========================================
# Upload root containment helpers
# ========================================
def resolve_contained_upload_path(path: str | Path, upload_dir: str | Path) -> Path:
    """Resolve a storage path or reject values outside the configured upload root."""
    resolved_upload_dir = Path(upload_dir).resolve()
    resolved_path = Path(path).resolve()
    resolved_path.relative_to(resolved_upload_dir)
    return resolved_path


def is_contained_upload_path(path: str | Path, upload_dir: str | Path) -> bool:
    """Return whether a storage path stays inside the configured upload root."""
    try:
        resolve_contained_upload_path(path, upload_dir)
    except (OSError, ValueError):
        return False
    return True
