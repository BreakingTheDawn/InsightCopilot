# ========================================
# Project Insight Copilot v0.2
# 向量库服务
# ========================================
# 使用 Chroma 作为向量数据库
# 支持：新增、查询、删除、按项目隔离
# ========================================

import os
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from app.config import get_settings

# 尝试导入 Chroma
try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False


@dataclass
class VectorSearchResult:
    """
    向量检索结果
    """
    id: str                         # 向量 ID
    content: str                    # 原始内容
    score: float                    # 相似度分数（0-1，越高越相似）
    metadata: Dict[str, Any] = None  # 元数据
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class VectorAddResult:
    """
    向量添加结果
    """
    success: bool
    ids: List[str] = None           # 添加的向量 ID 列表
    error_message: str = ""
    
    def __post_init__(self):
        if self.ids is None:
            self.ids = []


class BaseVectorStore(ABC):
    """
    向量库基类
    """
    
    @abstractmethod
    def add_embeddings(
        self,
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str] = None,
        project_id: str = None
    ) -> VectorAddResult:
        """
        添加向量到向量库
        """
        pass
    
    @abstractmethod
    def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        project_id: str = None,
        where_filter: Dict[str, Any] = None
    ) -> List[VectorSearchResult]:
        """
        语义检索
        """
        pass
    
    @abstractmethod
    def delete(self, ids: List[str], project_id: str = None) -> bool:
        """
        删除向量
        """
        pass
    
    @abstractmethod
    def delete_by_project(self, project_id: str) -> bool:
        """
        删除项目下的所有向量
        """
        pass
    
    @abstractmethod
    def delete_by_file(self, file_id: str, project_id: str = None) -> bool:
        """
        删除文件下的所有向量
        """
        pass


class ChromaVectorStore(BaseVectorStore):
    """
    Chroma 向量库实现
    """
    
    def __init__(
        self,
        persist_directory: str = None,
        collection_name: str = None
    ):
        settings = get_settings()
        
        self.persist_directory = persist_directory or settings.VECTOR_STORE_PATH
        self.collection_name = collection_name or settings.VECTOR_STORE_COLLECTION
        
        # 确保目录存在
        os.makedirs(self.persist_directory, exist_ok=True)
        
        # 延迟初始化客户端和集合
        self._client = None
        self._collection = None
    
    def _get_client(self):
        """
        获取 Chroma 客户端（延迟初始化）
        """
        if self._client is None:
            if not HAS_CHROMA:
                raise ImportError("需要安装 chromadb: pip install chromadb")
            
            # 创建客户端
            self._client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=ChromaSettings(
                    is_persistent=True,
                    allow_reset=False,
                )
            )
        
        return self._client
    
    def _get_collection(self):
        """
        获取或创建集合
        """
        if self._collection is None:
            client = self._get_client()
            
            # 尝试获取集合，不存在则创建
            try:
                self._collection = client.get_collection(self.collection_name)
            except Exception:
                # 集合不存在，创建
                self._collection = client.create_collection(
                    name=self.collection_name,
                    # 使用余弦相似度
                    metadata={"hnsw:space": "cosine"}
                )
        
        return self._collection
    
    def add_embeddings(
        self,
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str] = None,
        project_id: str = None
    ) -> VectorAddResult:
        """
        添加向量到 Chroma
        
        重要：metadatas 中必须包含 project_id，用于隔离不同项目的数据
        """
        if not embeddings or not documents:
            return VectorAddResult(success=True, ids=[])
        
        # 确保长度一致
        if len(embeddings) != len(documents) or len(embeddings) != len(metadatas):
            return VectorAddResult(
                success=False,
                error_message="embeddings、documents、metadatas 长度必须一致"
            )
        
        # 生成 ID（如果未提供）
        if ids is None:
            import uuid
            ids = [str(uuid.uuid4()) for _ in embeddings]
        
        # 确保每个 metadata 包含 project_id
        if project_id:
            for i, meta in enumerate(metadatas):
                if "project_id" not in meta:
                    meta["project_id"] = project_id
        
        try:
            collection = self._get_collection()
            
            # 添加到 Chroma
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
            
            return VectorAddResult(
                success=True,
                ids=ids
            )
            
        except Exception as e:
            return VectorAddResult(
                success=False,
                error_message=f"向量添加失败: {str(e)}"
            )
    
    def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        project_id: str = None,
        where_filter: Dict[str, Any] = None
    ) -> List[VectorSearchResult]:
        """
        语义检索
        
        参数：
        - query_embedding: 查询向量
        - n_results: 返回结果数量
        - project_id: 项目过滤（仅返回该项目的结果）
        - where_filter: 额外过滤条件
        
        返回：
        - 按相似度排序的结果列表
        """
        try:
            collection = self._get_collection()
            
            # 构建 where 条件
            where = {}
            if project_id:
                where["project_id"] = project_id
            if where_filter:
                where.update(where_filter)
            
            # 执行查询
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where if where else None,
                include=["documents", "metadatas", "distances"]
            )
            
            # 转换为统一格式
            search_results: List[VectorSearchResult] = []
            
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    # Chroma 的 distance 是余弦距离（0-2），转为相似度分数（0-1）
                    # distance = 0 → 完全相同（score=1）
                    # distance = 2 → 完全相反（score=0）
                    distance = results["distances"][0][i]
                    score = 1.0 - (distance / 2.0)
                    
                    search_results.append(VectorSearchResult(
                        id=results["ids"][0][i],
                        content=results["documents"][0][i],
                        score=score,
                        metadata=results["metadatas"][0][i] if results["metadatas"] else {}
                    ))
            
            return search_results
            
        except Exception as e:
            # 失败时返回空列表
            print(f"向量检索失败: {str(e)}")
            return []
    
    def delete(self, ids: List[str], project_id: str = None) -> bool:
        """
        按 ID 删除向量
        """
        if not ids:
            return True
        
        try:
            collection = self._get_collection()
            collection.delete(ids=ids)
            return True
        except Exception as e:
            print(f"向量删除失败: {str(e)}")
            return False
    
    def delete_by_project(self, project_id: str) -> bool:
        """
        删除项目下的所有向量
        """
        try:
            collection = self._get_collection()
            
            # 先查询该项目的所有 ID
            results = collection.get(
                where={"project_id": project_id},
                include=[]  # 只需要 ID
            )
            
            if results["ids"]:
                collection.delete(ids=results["ids"])
            
            return True
        except Exception as e:
            print(f"按项目删除向量失败: {str(e)}")
            return False
    
    def delete_by_file(self, file_id: str, project_id: str = None) -> bool:
        """
        删除文件下的所有向量
        需要 metadata 中包含 file_id
        """
        try:
            collection = self._get_collection()
            
            # 构建查询条件
            where = {"file_id": file_id}
            if project_id:
                where["project_id"] = project_id
            
            results = collection.get(
                where=where,
                include=[]
            )
            
            if results["ids"]:
                collection.delete(ids=results["ids"])
            
            return True
        except Exception as e:
            print(f"按文件删除向量失败: {str(e)}")
            return False
    
    def count(self, project_id: str = None) -> int:
        """
        统计向量数量
        """
        try:
            collection = self._get_collection()
            
            if project_id:
                # 按项目统计
                results = collection.get(
                    where={"project_id": project_id},
                    include=[]
                )
                return len(results["ids"])
            else:
                # 全库统计
                return collection.count()
        except Exception as e:
            print(f"统计向量数量失败: {str(e)}")
            return 0


class VectorStoreFactory:
    """
    向量库服务工厂
    """
    
    _instance: Optional[BaseVectorStore] = None
    
    @classmethod
    def get_instance(cls) -> BaseVectorStore:
        """
        获取单例实例
        """
        if cls._instance is None:
            settings = get_settings()
            provider = settings.VECTOR_STORE_PROVIDER.lower()
            
            if provider == "chroma":
                cls._instance = ChromaVectorStore()
            else:
                # 默认 Chroma
                cls._instance = ChromaVectorStore()
        
        return cls._instance
    
    @classmethod
    def reset(cls):
        """
        重置实例（用于测试）
        """
        cls._instance = None


# 便捷函数
def create_vector_store() -> BaseVectorStore:
    return VectorStoreFactory.get_instance()
