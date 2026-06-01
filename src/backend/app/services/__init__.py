# ========================================
# Project Insight Copilot v0.2
# 服务模块
# ========================================
# 所有业务逻辑服务定义在此模块中
# ========================================

from app.services.document_parser import create_parser, DocumentParserService
from app.services.chunker import create_chunker, ChunkerService
from app.services.embedding import create_embedding_service, EmbeddingServiceFactory
from app.services.vector_store import create_vector_store, VectorStoreFactory
from app.services.citation_binder import (
    get_citation_binder,
    CitationBinder,
    Citation,
    EvidenceStatus,
    BindResult,
)

__all__ = [
    "create_parser",
    "DocumentParserService",
    "create_chunker",
    "ChunkerService",
    "create_embedding_service",
    "EmbeddingServiceFactory",
    "create_vector_store",
    "VectorStoreFactory",
    "get_citation_binder",
    "CitationBinder",
    "Citation",
    "EvidenceStatus",
    "BindResult",
]
