# ========================================
# Project Insight Copilot v0.2
# API 路由模块
# ========================================
# 所有 FastAPI 路由定义在此模块中
# ========================================

from app.api.projects import router as projects_router
from app.api.files import router as files_router
from app.api.search import router as search_router

__all__ = ["projects_router", "files_router", "search_router"]
