# ========================================
# Project Insight Copilot v0.2
# Candidate File Recall Service - 候选文件召回服务
# ========================================
# 实现：
# 1. 根据用户问题中的关键词、文件名、路径、模块名召回候选文件
# 2. 结合向量检索结果辅助召回
# 3. 优先选择 2-3 个最相关文件
# 4. 判断文件大小和上下文长度
# 5. 小文件输入完整内容
# 6. 大文件使用行级切片
# 7. 保留 file_path、file_name、start_line、end_line
# 8. 如果候选资料不足，输出 Unknown Step 所需结构
# ========================================
# 遵循文档：
# - 02_TDD_开发实现版.md 第 4.9 节 调用链分析技术方案
# - 03_Agent_Guardrail_AI实现版.md 第 5.6 节 调用链分析专属约束
# ========================================
# 禁止：
# - 不要把语义相似文件直接当成调用链证据
# - 不要编造未上传文件
# - 不要引入 AST / tree-sitter
# ========================================

import logging
import re
import os
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.file_asset import FileAsset
from app.models.document_chunk import DocumentChunk
from app.services.vector_store import VectorStoreFactory, VectorSearchResult
from app.config import get_settings
from app.file_contract import is_contained_upload_path


# ========================================
# 日志配置
# ========================================
logger = logging.getLogger(__name__)


# ========================================
# 数据类定义
# ========================================
class FileSizeCategory(str, Enum):
    """
    文件大小分类
    """
    # 小文件：完整读取
    SMALL = "small"
    # 中等文件：可完整读取或切片
    MEDIUM = "medium"
    # 大文件：必须行级切片
    LARGE = "large"


@dataclass
class FileContextSlice:
    """
    文件上下文切片
    用于表示从文件中提取的一段内容
    """
    file_path: str
    file_name: str
    start_line: int
    end_line: int
    content: str
    is_complete_file: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "file_name": self.file_name,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "content": self.content,
            "is_complete_file": self.is_complete_file,
        }


@dataclass
class CandidateFile:
    """
    候选文件
    包含文件元数据、相关性评分、上下文切片
    """
    file_id: str
    file_path: str
    file_name: str
    file_type: Optional[str]
    file_size: int
    relevance_score: float  # 0-1，越高越相关
    match_reasons: List[str] = field(default_factory=list)
    context_slices: List[FileContextSlice] = field(default_factory=list)
    is_vector_match: bool = False  # 是否来自向量检索
    is_keyword_match: bool = False  # 是否来自关键词匹配
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_id": self.file_id,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "relevance_score": self.relevance_score,
            "match_reasons": self.match_reasons,
            "context_slices": [s.to_dict() for s in self.context_slices],
            "is_vector_match": self.is_vector_match,
            "is_keyword_match": self.is_keyword_match,
        }


@dataclass
class RecallResult:
    """
    召回结果
    """
    # 召回的候选文件列表（已排序，最相关在前）
    candidate_files: List[CandidateFile] = field(default_factory=list)
    
    # 资料是否充足
    is_sufficient: bool = False
    
    # 资料不足时的原因
    insufficient_reason: Optional[str] = None
    
    # 建议补充的资料类型
    suggested_materials: List[str] = field(default_factory=list)
    
    # Unknown Step 所需结构
    unknown_step_info: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_files": [f.to_dict() for f in self.candidate_files],
            "is_sufficient": self.is_sufficient,
            "insufficient_reason": self.insufficient_reason,
            "suggested_materials": self.suggested_materials,
            "unknown_step_info": self.unknown_step_info,
        }


# ========================================
# 配置常量
# ========================================
class RecallConfig:
    """
    召回配置（P1-3: 权重配置化，从 settings 读取）
    """
    def __init__(self):
        """
        初始化召回配置，从 settings 读取配置值
        """
        from app.config import get_settings
        settings = get_settings()
        
        # 小文件阈值（字节）：小于此值的文件完整读取
        self.SMALL_FILE_THRESHOLD = settings.RECALL_SMALL_FILE_THRESHOLD
        
        # 中等文件阈值（字节）：小于此值的文件可考虑完整读取
        self.MEDIUM_FILE_THRESHOLD = settings.RECALL_MEDIUM_FILE_THRESHOLD
        
        # 大文件切片行数
        self.LARGE_FILE_CHUNK_LINES = settings.RECALL_LARGE_FILE_CHUNK_LINES
        
        # 大文件切片重叠行数
        self.LARGE_FILE_CHUNK_OVERLAP = settings.RECALL_LARGE_FILE_CHUNK_OVERLAP
        
        # 最大候选文件数量
        self.MAX_CANDIDATE_FILES = settings.RECALL_MAX_CANDIDATE_FILES
        
        # 最小候选文件数量（低于此值视为资料不足）
        self.MIN_CANDIDATE_FILES = 1
        
        # 关键词匹配权重
        self.KEYWORD_MATCH_WEIGHT = settings.RECALL_KEYWORD_MATCH_WEIGHT
        
        # 向量检索匹配权重
        self.VECTOR_MATCH_WEIGHT = settings.RECALL_VECTOR_MATCH_WEIGHT
        
        # 文件名精确匹配权重加成
        self.FILENAME_EXACT_MATCH_BONUS = settings.RECALL_FILENAME_EXACT_MATCH_BONUS
        
        # 文件路径匹配权重加成
        self.PATH_MATCH_BONUS = settings.RECALL_PATH_MATCH_BONUS
        
        # 向量检索结果数量
        self.VECTOR_SEARCH_TOP_K = settings.RECALL_VECTOR_SEARCH_TOP_K
        
        # 每个大文件最多返回的切片数（P1-2: 智能切片）
        self.MAX_SLICES_PER_FILE = settings.RECALL_MAX_SLICES_PER_FILE
        
        # 代码文件优先级加分（P0-1: 代码文件优先）
        self.CODE_FILE_PRIORITY_BONUS = settings.RECALL_CODE_FILE_PRIORITY_BONUS
    
    # 同义词映射（P1-1: 关键词模糊匹配）
    # 用于中文/英文术语映射，以及常见缩写
    SYNONYM_MAP = {
        # 认证/登录相关
        '鉴权': ['auth', 'authentication', 'authorize', 'jwt', 'token'],
        'auth': ['鉴权', '认证', 'authentication', 'authorize'],
        'authentication': ['鉴权', '认证', 'auth', 'authorize'],
        '登录': ['login', 'signin', 'sign_in', '登录', 'log in'],
        'login': ['登录', 'signin', 'sign_in', 'log in'],
        '登出': ['logout', 'signout', 'sign_out', 'log out'],
        'logout': ['登出', 'signout', 'sign_out', 'log out'],
        
        # 用户相关
        '用户': ['user', 'account', 'member'],
        'user': ['用户', 'account', 'member'],
        
        # 权限相关
        '权限': ['permission', 'privilege', 'role', 'acl', 'rbac'],
        'permission': ['权限', 'privilege', 'role'],
        '角色': ['role', 'permission'],
        'role': ['角色', 'permission'],
        
        # API/接口相关
        '接口': ['api', 'interface', 'endpoint', 'route'],
        'api': ['接口', 'endpoint', 'route'],
        '接口文档': ['swagger', 'openapi', 'api doc'],
        'swagger': ['接口文档', 'openapi'],
        
        # 数据库相关
        '数据库': ['database', 'db', 'mysql', 'postgres', 'sql'],
        'database': ['数据库', 'db', 'mysql', 'postgres', 'sql'],
        '缓存': ['cache', 'redis', 'memcached'],
        'cache': ['缓存', 'redis', 'memcached'],
        
        # 配置相关
        '配置': ['config', 'configuration', 'setting', 'env'],
        'config': ['配置', 'configuration', 'setting', 'env'],
        
        # 服务相关
        '服务': ['service', 'server', '微服务', 'microservice'],
        'service': ['服务', 'server', 'microservice'],
        
        # 控制器相关
        '控制器': ['controller', 'handler', 'view'],
        'controller': ['控制器', 'handler', 'view'],
        
        # 中间件相关
        '中间件': ['middleware', 'filter', 'interceptor'],
        'middleware': ['中间件', 'filter', 'interceptor'],
        
        # 日志相关
        '日志': ['log', 'logger', 'logging', 'audit', '审计'],
        'log': ['日志', 'logger', 'logging', 'audit'],
        'audit': ['审计', 'log', 'logger'],
        
        # 测试相关
        '测试': ['test', 'spec', 'unittest', '测试用例'],
        'test': ['测试', 'spec', 'unittest'],
        
        # 部署相关
        '部署': ['deploy', 'deployment', 'release', '发布'],
        'deploy': ['部署', 'deployment', 'release'],
        '发布': ['deploy', 'release', 'publish'],
        'release': ['发布', 'deploy', 'publish'],
    }
    
    # 代码文件扩展名
    CODE_EXTENSIONS = {
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
        '.hpp', '.cs', '.go', '.rs', '.rb', '.php', '.swift', '.kt',
        '.scala', '.m', '.mm', '.vue', '.svelte', '.astro'
    }
    
    # 文档文件扩展名
    DOC_EXTENSIONS = {
        '.md', '.txt', '.pdf', '.docx', '.doc', '.rst', '.org'
    }


# ========================================
# 候选文件召回服务类
# ========================================
class CandidateFileRecallService:
    """
    候选文件召回服务
    
    MVP 阶段职责：
    1. 从用户问题中提取关键词、文件名、路径、模块名
    2. 在项目文件中进行关键词匹配召回
    3. 结合向量检索结果辅助召回
    4. 对召回结果进行相关性评分和排序
    5. 选择 Top 2-3 个最相关文件
    6. 根据文件大小决定完整读取或行级切片
    7. 输出包含 file_path、file_name、start_line、end_line 的上下文
    8. 资料不足时输出 Unknown Step 结构
    
    遵循约束（03_Agent_Guardrail_AI实现版.md 第 5.6 节）：
    - 不得编造入口文件
    - 不得编造类名和方法名
    - 不得把框架通用流程当作当前项目事实
    - 不得输出没有证据的确定调用链
    """
    
    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化候选文件召回服务
        
        参数：
        - db: 数据库会话
        - project_id: 项目 ID
        """
        self.db = db
        self.project_id = project_id
        self.settings = get_settings()
        self.config = RecallConfig()
        
        # 加载项目所有文件（缓存）
        self._project_files: Optional[List[FileAsset]] = None
    
    async def _load_project_files(self) -> List[FileAsset]:
        """
        加载项目的所有文件
        
        返回：
        - List[FileAsset]: 项目文件列表
        """
        if self._project_files is not None:
            return self._project_files
        
        query = select(FileAsset).where(
            FileAsset.project_id == self.project_id,
            FileAsset.parse_status.in_(["parsed", "indexed"])
        )
        result = await self.db.execute(query)
        self._project_files = result.scalars().all()
        
        logger.info(
            f"[CandidateFileRecall] 加载项目文件，数量: {len(self._project_files)}"
        )
        
        return self._project_files
    
    def _expand_with_synonyms(self, keywords: List[str]) -> List[str]:
        """
        使用同义词映射扩展关键词列表（P1-1: 关键词模糊匹配）
        
        参数：
        - keywords: 原始关键词列表
        
        返回：
        - List[str]: 扩展后的关键词列表（包含同义词）
        """
        expanded = []
        for kw in keywords:
            kw_lower = kw.lower()
            expanded.append(kw)
            
            # 查找同义词
            if kw_lower in self.config.SYNONYM_MAP:
                for syn in self.config.SYNONYM_MAP[kw_lower]:
                    if syn not in expanded and syn != kw:
                        expanded.append(syn)
        
        # 去重并保持顺序
        seen = set()
        result = []
        for kw in expanded:
            if kw.lower() not in seen:
                seen.add(kw.lower())
                result.append(kw)
        
        return result
    
    def _fuzzy_match_keyword(
        self,
        keyword: str,
        target: str,
        match_type: str = "exact"
    ) -> Tuple[bool, float]:
        """
        模糊匹配关键词（P1-1: 关键词模糊匹配）
        
        支持的匹配类型：
        - exact: 精确匹配（大小写不敏感）
        - contains: 包含匹配（关键词出现在目标中）
        - suffix: 后缀匹配（如 "auth" 匹配 "auth_service"）
        - prefix: 前缀匹配（如 "service" 匹配 "auth_service"）
        
        参数：
        - keyword: 关键词
        - target: 目标字符串（文件名、路径、内容等）
        - match_type: 匹配类型
        
        返回：
        - Tuple[bool, float]: (是否匹配, 匹配分数 0~1.0)
        """
        kw_lower = keyword.lower()
        target_lower = target.lower()
        
        if match_type == "exact":
            # 精确匹配（大小写不敏感）
            if kw_lower == target_lower:
                return True, 1.0
            return False, 0.0
            
        elif match_type == "contains":
            # 包含匹配
            if kw_lower in target_lower:
                # 关键词占比越大，分数越高
                ratio = len(kw_lower) / max(len(target_lower), 1)
                score = 0.5 + ratio * 0.5  # 0.5 ~ 1.0
                return True, score
            return False, 0.0
            
        elif match_type == "suffix":
            # 后缀匹配（关键词在目标开头）
            if target_lower.startswith(kw_lower):
                score = 0.8 if len(kw_lower) >= 3 else 0.6
                return True, score
            return False, 0.0
            
        elif match_type == "prefix":
            # 前缀匹配（关键词在目标末尾）
            if target_lower.endswith(kw_lower):
                score = 0.7 if len(kw_lower) >= 3 else 0.5
                return True, score
            return False, 0.0
        
        return False, 0.0
    
    def _extract_keywords(self, question: str) -> Dict[str, List[str]]:
        """
        从用户问题中提取关键词
        
        提取类型：
        - general_keywords: 通用关键词（函数名、类名、模块名等）
        - filenames: 可能的文件名
        - file_paths: 可能的文件路径
        - module_names: 可能的模块名
        
        参数：
        - question: 用户问题
        
        返回：
        - Dict[str, List[str]]: 提取的关键词分类
        """
        if not question:
            return {
                "general_keywords": [],
                "filenames": [],
                "file_paths": [],
                "module_names": [],
            }
        
        question_lower = question.lower()
        question_clean = re.sub(r'[^\w\s/\\.-]', ' ', question_lower)
        tokens = question_clean.split()
        
        general_keywords = []
        filenames = []
        file_paths = []
        module_names = []
        
        # 1. 提取可能的文件路径（包含 / 或 \）
        path_pattern = r'[\w\.-]+(?:/[\w\.-]+)+|[\w\.-]+(?:\\[\w\.-]+)+'
        paths = re.findall(path_pattern, question)
        for p in paths:
            if p not in file_paths:
                file_paths.append(p)
        
        # 2. 提取可能的文件名（包含扩展名）
        file_pattern = r'[\w-]+\.(py|js|ts|jsx|tsx|java|cpp|c|h|md|txt|pdf|docx|vue|svelte|go|rs|rb|php)'
        files = re.findall(file_pattern, question_lower)
        for match in re.finditer(file_pattern, question_lower):
            fname = match.group(0)
            if fname not in filenames:
                filenames.append(fname)
        
        # 3. 提取可能的模块名（驼峰命名或下划线命名）
        module_pattern = r'\b(?:[a-z][a-z0-9_]*|[A-Z][a-z0-9]+){2,}\b'
        modules = re.findall(module_pattern, question)
        for m in modules:
            if m not in module_names and len(m) > 3:
                module_names.append(m)
        
        # 4. 提取通用关键词（过滤停用词）
        stopwords = {
            '的', '是', '在', '有', '和', '了', '不', '人', '这', '中', '大', '为',
            '上', '个', '国', '我', '以', '要', '他', '时', '来', '用', '们', '生',
            '到', '作', '地', '于', '出', '就', '分', '对', '成', '会', '可', '主',
            '发', '年', '动', '同', '工', '也', '能', '下', '过', '子', '说', '产',
            '种', '面', '而', '方', '后', '多', '定', '行', '学', '法', '所', '民',
            '得', '经', '十', '三', '之', '进', '着', '等', '部', '度', '家', '电',
            '力', '里', '如', '水', '化', '高', '自', '二', '理', '起', '小', '物',
            '现', '实', '加', '量', '都', '两', '体', '制', '机', '当', '使', '点',
            '从', '业', '本', '去', '把', '性', '好', '应', '开', '它', '合', '还',
            '因', '由', '其', '些', '然', '前', '外', '天', '政', '四', '日', '那',
            '社', '义', '事', '平', '形', '相', '全', '表', '间', '样', '与', '关',
            '各', '重', '新', '线', '内', '数', '正', '心', '反', '你', '明', '看',
            '原', '又', '么', '利', '比', '或', '但', '质', '气', '第', '向', '道',
            '命', '此', '变', '条', '只', '没', '结', '解', '问', '意', '建', '月',
            '公', '无', '系', '军', '很', '情', '最', '何', '手', '知', '话', '者',
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare',
            'ought', 'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by',
            'from', 'up', 'about', 'into', 'over', 'after', 'beneath', 'under',
            'above', 'and', 'but', 'or', 'as', 'if', 'when', 'than', 'because',
            'while', 'although', 'though', 'that', 'this', 'these', 'those',
            'it', 'its', 'they', 'them', 'their', 'we', 'us', 'our', 'you', 'your',
            'he', 'him', 'his', 'she', 'her', 'hers', 'i', 'me', 'my', 'mine',
            'what', 'which', 'who', 'whom', 'whose', 'where', 'when', 'why', 'how',
            'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some',
            'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too',
            'very', 'just', 'also', 'now', 'here', 'there', 'then', 'once', 'if'
        }
        
        for token in tokens:
            token = token.strip()
            if (len(token) > 2 
                and token not in stopwords 
                and token not in filenames
                and token not in file_paths
                and token not in module_names):
                general_keywords.append(token)
        
        # 去重
        general_keywords = list(dict.fromkeys(general_keywords))
        
        result = {
            "general_keywords": general_keywords[:20],  # 最多保留 20 个关键词
            "filenames": filenames,
            "file_paths": file_paths,
            "module_names": module_names,
        }
        
        logger.info(
            f"[CandidateFileRecall] 提取关键词: "
            f"general={len(result['general_keywords'])}, "
            f"files={result['filenames']}, "
            f"paths={result['file_paths']}, "
            f"modules={result['module_names']}"
        )
        
        return result
    
    async def _keyword_recall(
        self,
        keywords: Dict[str, List[str]]
    ) -> List[CandidateFile]:
        """
        基于关键词的召回
        
        参数：
        - keywords: 提取的关键词
        
        返回：
        - List[CandidateFile]: 关键词召回的候选文件列表
        """
        project_files = await self._load_project_files()
        if not project_files:
            return []
        
        candidates: Dict[str, CandidateFile] = {}
        
        # 合并所有关键词并使用同义词扩展（P1-1: 关键词模糊匹配）
        all_keywords_raw = (
            keywords["general_keywords"] + 
            keywords["filenames"] + 
            keywords["file_paths"] + 
            keywords["module_names"]
        )
        all_keywords = self._expand_with_synonyms(all_keywords_raw)
        
        for file_asset in project_files:
            file_path = file_asset.storage_path or ""
            file_name = file_asset.file_name
            file_name_lower = file_name.lower()
            file_name_no_ext = os.path.splitext(file_name_lower)[0]
            
            score = 0.0
            match_reasons = []
            
            # 1. 文件名匹配（使用模糊匹配）
            for fname in keywords["filenames"]:
                # 精确匹配（大小写不敏感）
                matched, match_score = self._fuzzy_match_keyword(fname, file_name, "exact")
                if matched:
                    score += self.config.FILENAME_EXACT_MATCH_BONUS
                    match_reasons.append(f"文件名精确匹配: {fname}")
                else:
                    # 包含匹配
                    matched, match_score = self._fuzzy_match_keyword(fname, file_name, "contains")
                    if matched:
                        score += 0.15 * match_score
                        match_reasons.append(f"文件名包含: {fname}")
            
            # 2. 文件名（无扩展名）匹配模块名（使用模糊匹配）
            for mod_name in keywords["module_names"]:
                matched, match_score = self._fuzzy_match_keyword(mod_name, file_name_no_ext, "exact")
                if matched:
                    score += 0.25
                    match_reasons.append(f"模块名匹配文件名: {mod_name}")
                else:
                    # 后缀匹配（mod_name 是文件名前缀，如 "AuthService"
                    matched, match_score = self._fuzzy_match_keyword(mod_name, file_name_no_ext, "suffix")
                    if matched:
                        score += 0.15 * match_score
                        match_reasons.append(f"模块名前缀匹配: {mod_name}")
            
            # 3. 路径匹配（使用模糊匹配）
            for path in keywords["file_paths"]:
                matched, match_score = self._fuzzy_match_keyword(path, file_path, "contains")
                if matched:
                    score += self.config.PATH_MATCH_BONUS * match_score
                    match_reasons.append(f"路径包含: {path}")
            
            # 4. 通用关键词匹配文件名或路径（使用模糊匹配）
            for kw in all_keywords:
                # 检查文件名
                matched, match_score = self._fuzzy_match_keyword(kw, file_name, "contains")
                if matched:
                    score += 0.1 * match_score
                    reason = f"关键词匹配: {kw}"
                    if reason not in match_reasons:
                        match_reasons.append(reason)
                    continue
                
                # 检查路径
                matched, match_score = self._fuzzy_match_keyword(kw, file_path, "contains")
                if matched:
                    score += 0.08 * match_score
                    reason = f"关键词匹配: {kw}"
                    if reason not in match_reasons:
                        match_reasons.append(reason)
            
            # 5. 尝试读取文件内容进行关键词匹配（仅小文件）
            if file_asset.file_size < self.config.SMALL_FILE_THRESHOLD:
                try:
                    content = await self._read_file_content(file_asset)
                    if content:
                        content_lower = content.lower()
                        content_matches = 0
                        for kw in all_keywords:
                            if kw.lower() in content_lower:
                                content_matches += 1
                        if content_matches > 0:
                            score += min(0.3, content_matches * 0.05)
                            match_reasons.append(f"内容匹配 {content_matches} 个关键词")
                except Exception as e:
                    logger.warning(
                        f"[CandidateFileRecall] 读取文件内容失败: {file_name}, 错误: {e}"
                    )
            
            # 如果有匹配，加入候选
            if score > 0:
                candidate = CandidateFile(
                    file_id=file_asset.id,
                    file_path=file_path,
                    file_name=file_asset.file_name,
                    file_type=file_asset.file_type,
                    file_size=file_asset.file_size,
                    relevance_score=min(1.0, score),
                    match_reasons=match_reasons,
                    is_keyword_match=True,
                )
                candidates[file_asset.id] = candidate
        
        result = list(candidates.values())
        logger.info(
            f"[CandidateFileRecall] 关键词召回完成，候选文件数: {len(result)}"
        )
        return result
    
    async def _vector_recall(
        self,
        question: str,
        top_k: int = None
    ) -> List[CandidateFile]:
        """
        基于向量检索的召回
        
        参数：
        - question: 用户问题
        - top_k: 返回结果数量
        
        返回：
        - List[CandidateFile]: 向量召回的候选文件列表
        """
        if top_k is None:
            top_k = self.config.VECTOR_SEARCH_TOP_K
        
        try:
            from app.services.embedding import create_embedding
            
            # 1. 生成问题向量
            query_embedding = await create_embedding(question)
            if not query_embedding:
                logger.warning("[CandidateFileRecall] 生成问题向量失败")
                return []
            
            # 2. 向量检索
            vector_store = VectorStoreFactory.get_instance()
            search_results = vector_store.search(
                query_embedding=query_embedding,
                n_results=top_k,
                project_id=self.project_id
            )
            
            if not search_results:
                logger.info("[CandidateFileRecall] 向量检索无结果")
                return []
            
            # 3. 按文件聚合检索结果
            file_scores: Dict[str, Tuple[float, List[VectorSearchResult]]] = {}
            
            for result in search_results:
                file_id = result.metadata.get("file_id", "")
                if not file_id:
                    continue
                
                if file_id not in file_scores:
                    file_scores[file_id] = (0.0, [])
                
                current_score, results = file_scores[file_id]
                # 累加分数（乘以权重衰减）
                new_score = current_score + result.score * (0.9 ** len(results))
                results.append(result)
                file_scores[file_id] = (new_score, results)
            
            # 4. 获取文件信息并创建候选
            candidates: List[CandidateFile] = []
            project_files = await self._load_project_files()
            file_map = {f.id: f for f in project_files}
            
            for file_id, (total_score, chunk_results) in file_scores.items():
                file_asset = file_map.get(file_id)
                if not file_asset:
                    continue
                
                candidate = CandidateFile(
                    file_id=file_id,
                    file_path=file_asset.storage_path or "",
                    file_name=file_asset.file_name,
                    file_type=file_asset.file_type,
                    file_size=file_asset.file_size,
                    relevance_score=min(1.0, total_score),
                    match_reasons=[
                        f"向量检索匹配 (Top {len(chunk_results)} 个片段)"
                    ],
                    is_vector_match=True,
                )
                candidates.append(candidate)
            
            # 5. 按分数排序
            candidates.sort(key=lambda x: x.relevance_score, reverse=True)
            
            logger.info(
                f"[CandidateFileRecall] 向量召回完成，候选文件数: {len(candidates)}"
            )
            return candidates
            
        except Exception as e:
            logger.error(
                f"[CandidateFileRecall] 向量检索失败: {e}",
                exc_info=True
            )
            return []
    
    def _merge_candidates(
        self,
        keyword_candidates: List[CandidateFile],
        vector_candidates: List[CandidateFile]
    ) -> List[CandidateFile]:
        """
        合并关键词召回和向量召回的结果
        
        参数：
        - keyword_candidates: 关键词召回结果
        - vector_candidates: 向量召回结果
        
        返回：
        - List[CandidateFile]: 合并并排序后的候选文件列表
        """
        merged: Dict[str, CandidateFile] = {}
        
        # 1. 添加关键词召回结果
        for cand in keyword_candidates:
            merged[cand.file_id] = cand
        
        # 2. 合并向量召回结果
        for vec_cand in vector_candidates:
            if vec_cand.file_id in merged:
                # 已存在，合并分数和信息
                existing = merged[vec_cand.file_id]
                # 加权合并分数
                existing.relevance_score = (
                    existing.relevance_score * self.config.KEYWORD_MATCH_WEIGHT +
                    vec_cand.relevance_score * self.config.VECTOR_MATCH_WEIGHT
                )
                existing.is_vector_match = True
                existing.match_reasons.extend(vec_cand.match_reasons)
            else:
                # 新文件，直接添加
                merged[vec_cand.file_id] = vec_cand
        
        # 3. 转换为列表并应用代码文件优先级加分（P0-1: 代码文件优先）
        result = list(merged.values())
        for cand in result:
            file_ext = os.path.splitext(cand.file_name)[1].lower()
            if file_ext in self.config.CODE_EXTENSIONS:
                cand.relevance_score += self.config.CODE_FILE_PRIORITY_BONUS
                cand.match_reasons.append("代码文件优先级")
        
        # 4. 按分数排序
        result.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # 5. 只保留 Top N
        result = result[:self.config.MAX_CANDIDATE_FILES]
        
        logger.info(
            f"[CandidateFileRecall] 合并完成，最终候选文件数: {len(result)}"
        )
        for i, cand in enumerate(result):
            logger.info(
                f"  [{i+1}] {cand.file_name} (score={cand.relevance_score:.3f}, "
                f"keyword={cand.is_keyword_match}, vector={cand.is_vector_match})"
            )
        
        return result
    
    async def _read_file_content(self, file_asset: FileAsset) -> Optional[str]:
        """
        读取文件内容
        
        参数：
        - file_asset: 文件资产
        
        返回：
        - Optional[str]: 文件内容，如果读取失败返回 None
        """
        storage_path = file_asset.storage_path
        if not storage_path or not is_contained_upload_path(
            storage_path,
            self.settings.UPLOAD_DIR,
        ):
            logger.warning(
                f"[CandidateFileRecall] 跳过上传目录外文件: {storage_path}"
            )
            return None

        if not os.path.exists(storage_path):
            logger.warning(f"[CandidateFileRecall] 文件不存在: {storage_path}")
            return None
        
        try:
            # 尝试以 UTF-8 读取
            with open(storage_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            try:
                # 尝试以 GBK 读取
                with open(storage_path, 'r', encoding='gbk') as f:
                    return f.read()
            except Exception as e:
                logger.warning(
                    f"[CandidateFileRecall] 读取文件编码失败: {storage_path}, 错误: {e}"
                )
                return None
        except Exception as e:
            logger.warning(
                f"[CandidateFileRecall] 读取文件失败: {storage_path}, 错误: {e}"
            )
            return None
    
    def _categorize_file_size(self, file_size: int) -> FileSizeCategory:
        """
        根据文件大小分类
        
        参数：
        - file_size: 文件大小（字节）
        
        返回：
        - FileSizeCategory: 文件大小分类
        """
        if file_size <= self.config.SMALL_FILE_THRESHOLD:
            return FileSizeCategory.SMALL
        elif file_size <= self.config.MEDIUM_FILE_THRESHOLD:
            return FileSizeCategory.MEDIUM
        else:
            return FileSizeCategory.LARGE
    
    def _find_keyword_lines(
        self,
        lines: List[str],
        keywords: List[str]
    ) -> List[int]:
        """
        查找包含关键词的行号（P1-2: 智能切片）
        
        参数：
        - lines: 文件行列表
        - keywords: 关键词列表
        
        返回：
        - List[int]: 包含关键词的行号列表（从 0 开始）
        """
        keyword_lines = []
        if not keywords:
            return keyword_lines
        
        keywords_lower = [kw.lower() for kw in keywords]
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            for kw in keywords_lower:
                if kw in line_lower:
                    keyword_lines.append(i)
                    break  # 一个行只要匹配一个关键词就够了
        
        return keyword_lines
    
    def _slice_file_content(
        self,
        content: str,
        file_path: str,
        file_name: str,
        keywords: Optional[List[str]] = None
    ) -> List[FileContextSlice]:
        """
        对大文件进行行级切片（P1-2: 智能切片）
        
        智能切片策略：
        1. 如果有关键词，优先返回包含关键词的切片
        2. 每个包含关键词的切片以关键词行为中心，前后扩展
        3. 如果没有关键词或关键词切片不足，补充默认顺序切片
        
        参数：
        - content: 文件内容
        - file_path: 文件路径
        - file_name: 文件名
        - keywords: 关键词列表（用于智能切片）
        
        返回：
        - List[FileContextSlice]: 切片列表
        """
        lines = content.split('\n')
        total_lines = len(lines)
        
        # 空文件或只有空行的文件返回空列表
        if total_lines == 0 or (total_lines == 1 and lines[0] == ''):
            return []
        
        slices: List[FileContextSlice] = []
        chunk_size = self.config.LARGE_FILE_CHUNK_LINES
        overlap = self.config.LARGE_FILE_CHUNK_OVERLAP
        max_slices = self.config.MAX_SLICES_PER_FILE
        
        # P1-2: 智能切片 - 优先返回包含关键词的切片
        if keywords:
            keyword_lines = self._find_keyword_lines(lines, keywords)
            
            if keyword_lines:
                logger.info(
                    f"[CandidateFileRecall] 智能切片: {file_name} 找到 {len(keyword_lines)} 行包含关键词"
                )
                
                # 为每个关键词行创建以其为中心的切片
                used_ranges = []  # 记录已使用的行范围，避免重复
                for kw_line in keyword_lines:
                    # 以关键词行为中心，前后各取一半
                    half_chunk = chunk_size // 2
                    start = max(0, kw_line - half_chunk)
                    end = min(total_lines, start + chunk_size)
                    
                    # 调整 start 确保切片大小
                    if end - start < chunk_size:
                        start = max(0, end - chunk_size)
                    
                    # 检查是否与已有切片重叠太多
                    is_duplicate = False
                    for used_start, used_end in used_ranges:
                        overlap_start = max(start, used_start)
                        overlap_end = min(end, used_end)
                        if overlap_start < overlap_end:
                            overlap_ratio = (overlap_end - overlap_start) / (end - start)
                            if overlap_ratio > 0.7:  # 重叠超过 70% 认为重复
                                is_duplicate = True
                                break
                    
                    if not is_duplicate:
                        chunk_content = '\n'.join(lines[start:end])
                        slices.append(FileContextSlice(
                            file_path=file_path,
                            file_name=file_name,
                            start_line=start + 1,
                            end_line=end,
                            content=chunk_content,
                            is_complete_file=False
                        ))
                        used_ranges.append((start, end))
                        
                        if len(slices) >= max_slices:
                            break
                
                logger.info(
                    f"[CandidateFileRecall] 智能切片: {file_name} 生成 {len(slices)} 个关键词相关切片"
                )
        
        # 如果关键词切片不足，补充默认顺序切片
        if len(slices) < max_slices:
            remaining = max_slices - len(slices)
            start = 0
            default_slices = []
            
            while start < total_lines and len(default_slices) < remaining:
                end = min(start + chunk_size, total_lines)
                
                # 检查是否与已有切片重叠太多
                is_duplicate = False
                for s in slices:
                    s_start = s.start_line - 1
                    s_end = s.end_line
                    overlap_start = max(start, s_start)
                    overlap_end = min(end, s_end)
                    if overlap_start < overlap_end:
                        overlap_ratio = (overlap_end - overlap_start) / (end - start)
                        if overlap_ratio > 0.7:
                            is_duplicate = True
                            break
                
                if not is_duplicate:
                    chunk_content = '\n'.join(lines[start:end])
                    default_slices.append(FileContextSlice(
                        file_path=file_path,
                        file_name=file_name,
                        start_line=start + 1,
                        end_line=end,
                        content=chunk_content,
                        is_complete_file=False
                    ))
                
                # 移动到下一个切片（减去重叠部分）
                start = end - overlap
                if start >= total_lines or start <= 0:
                    break
            
            slices.extend(default_slices)
        
        logger.info(
            f"[CandidateFileRecall] 文件切片完成: {file_name}, "
            f"总行数: {total_lines}, 切片数: {len(slices)}"
        )
        
        return slices
    
    async def _build_context_slices(
        self,
        candidates: List[CandidateFile],
        keywords: Optional[Dict[str, List[str]]] = None
    ) -> None:
        """
        为候选文件构建上下文切片
        
        参数：
        - candidates: 候选文件列表（会被修改，添加 context_slices）
        - keywords: 关键词字典（用于智能切片）
        """
        # 收集所有关键词用于智能切片
        all_keywords = []
        if keywords:
            for kw_list in keywords.values():
                all_keywords.extend(kw_list)
        all_keywords = list(set(all_keywords)) if all_keywords else None
        project_files = await self._load_project_files()
        file_map = {f.id: f for f in project_files}
        
        for candidate in candidates:
            file_asset = file_map.get(candidate.file_id)
            if not file_asset:
                continue
            
            # 读取文件内容
            content = await self._read_file_content(file_asset)
            if not content:
                logger.warning(
                    f"[CandidateFileRecall] 无法读取文件内容: {candidate.file_name}"
                )
                continue
            
            # 根据文件大小决定处理方式
            size_category = self._categorize_file_size(file_asset.file_size)
            
            if size_category == FileSizeCategory.SMALL:
                # 小文件：完整读取
                lines = content.split('\n')
                candidate.context_slices.append(FileContextSlice(
                    file_path=candidate.file_path,
                    file_name=candidate.file_name,
                    start_line=1,
                    end_line=len(lines),
                    content=content,
                    is_complete_file=True,
                ))
                candidate.match_reasons.append("小文件，完整读取")
            
            elif size_category == FileSizeCategory.MEDIUM:
                # 中等文件：完整读取（可后续优化为智能切片）
                lines = content.split('\n')
                candidate.context_slices.append(FileContextSlice(
                    file_path=candidate.file_path,
                    file_name=candidate.file_name,
                    start_line=1,
                    end_line=len(lines),
                    content=content,
                    is_complete_file=True,
                ))
                candidate.match_reasons.append("中等文件，完整读取")
            
            else:  # LARGE
                # 大文件：行级切片（P1-2: 智能切片，传递关键词）
                slices = self._slice_file_content(
                    content,
                    candidate.file_path,
                    candidate.file_name,
                    keywords=all_keywords
                )
                candidate.context_slices = slices
                candidate.match_reasons.append(
                    f"大文件，已切分为 {len(slices)} 个片段"
                )
    
    def _check_sufficiency(
        self,
        candidates: List[CandidateFile],
        keywords: Dict[str, List[str]]
    ) -> Tuple[bool, Optional[str], List[str]]:
        """
        检查召回资料是否充足
        
        参数：
        - candidates: 候选文件列表
        - keywords: 提取的关键词
        
        返回：
        - Tuple[bool, Optional[str], List[str]]: 
          - 是否充足
          - 不足原因（如果不充足）
          - 建议补充的资料类型
        """
        if len(candidates) < self.config.MIN_CANDIDATE_FILES:
            reason = "未找到任何相关文件"
            suggestions = [
                "上传核心业务代码文件（.py/.js/.ts等）",
                "上传接口定义文档",
                "上传数据流转说明文档",
                "确保文件名和路径与问题中的描述匹配",
            ]
            return False, reason, suggestions
        
        # 检查是否有代码文件（调用链分析通常需要代码文件）
        has_code_file = False
        for cand in candidates:
            ext = os.path.splitext(cand.file_name)[1].lower()
            if ext in self.config.CODE_EXTENSIONS:
                has_code_file = True
                break
        
        if not has_code_file and (keywords["filenames"] or keywords["module_names"]):
            reason = "未找到相关的代码文件"
            suggestions = [
                "上传与问题相关的代码文件",
                "确保代码文件已正确解析和索引",
            ]
            return False, reason, suggestions
        
        # 检查最高分是否足够高
        if candidates and candidates[0].relevance_score < 0.2:
            reason = "候选文件相关性较低"
            suggestions = [
                "使用更具体的关键词提问",
                "提供准确的文件名或路径",
                "补充更多相关资料",
            ]
            return False, reason, suggestions
        
        return True, None, []
    
    def assemble_long_context(
        self,
        recall_result: RecallResult
    ) -> str:
        """
        组装长上下文
        
        根据召回的候选文件，按照以下规则组装：
        1. 小文件：完整内容
        2. 大文件：行级切片内容
        3. 每个文件片段包含 file_path、file_name、start_line、end_line 元数据
        
        参数：
        - recall_result: 召回结果
        
        返回：
        - str: 组装后的长上下文文本
        """
        if not recall_result.candidate_files:
            return ""
        
        context_parts = []
        
        for i, candidate in enumerate(recall_result.candidate_files):
            context_parts.append(
                f"{'=' * 60}\n"
                f"[文件 {i+1}/{len(recall_result.candidate_files)}]\n"
                f"文件名: {candidate.file_name}\n"
                f"文件路径: {candidate.file_path}\n"
                f"文件大小: {candidate.file_size} 字节\n"
                f"相关性评分: {candidate.relevance_score:.3f}\n"
                f"匹配原因: {', '.join(candidate.match_reasons)}\n"
                f"{'=' * 60}"
            )
            
            for j, slice_ctx in enumerate(candidate.context_slices):
                if slice_ctx.is_complete_file:
                    context_parts.append(
                        f"\n[完整文件内容]\n"
                        f"文件: {slice_ctx.file_name}\n"
                        f"行范围: {slice_ctx.start_line}-{slice_ctx.end_line}\n"
                        f"{'-' * 40}\n"
                        f"{slice_ctx.content}\n"
                        f"{'-' * 40}"
                    )
                else:
                    context_parts.append(
                        f"\n[文件片段 {j+1}]\n"
                        f"文件: {slice_ctx.file_name}\n"
                        f"行范围: {slice_ctx.start_line}-{slice_ctx.end_line}\n"
                        f"{'-' * 40}\n"
                        f"{slice_ctx.content}\n"
                        f"{'-' * 40}"
                    )
            
            context_parts.append("\n")
        
        assembled_context = "\n".join(context_parts)
        
        logger.info(
            f"[CandidateFileRecall] 长上下文组装完成，"
            f"总长度: {len(assembled_context)} 字符"
        )
        
        return assembled_context
    
    def _build_unknown_step_info(
        self,
        keywords: Dict[str, List[str]],
        insufficient_reason: str,
        suggested_materials: List[str]
    ) -> Dict[str, Any]:
        """
        构建 Unknown Step 所需结构
        
        遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节：
        - 没有直接证据时必须标记为 Inferred Call Step 或 Unknown Step
        
        参数：
        - keywords: 提取的关键词
        - insufficient_reason: 资料不足原因
        - suggested_materials: 建议补充的资料
        
        返回：
        - Dict[str, Any]: Unknown Step 结构
        """
        return {
            "unknown_steps": [
                f"当前资料缺少相关文件，无法确认调用链"
            ],
            "missing_information": [
                insufficient_reason,
                *suggested_materials
            ],
            "extracted_keywords": keywords,
            "evidence_level": "unknown",
        }
    
    async def recall(
        self,
        question: str
    ) -> RecallResult:
        """
        执行完整的候选文件召回流程
        
        流程：
        1. 从问题中提取关键词
        2. 关键词召回
        3. 向量召回（辅助）
        4. 合并召回结果
        5. 为候选文件构建上下文切片
        6. 检查资料充足性
        7. 输出结果
        
        参数：
        - question: 用户问题
        
        返回：
        - RecallResult: 召回结果
        """
        logger.info(
            f"[CandidateFileRecall] 开始召回，问题: {question[:100]}..."
        )
        
        # 1. 提取关键词
        keywords = self._extract_keywords(question)
        
        # 2. 关键词召回
        keyword_candidates = await self._keyword_recall(keywords)
        
        # 3. 向量召回（辅助）
        vector_candidates = await self._vector_recall(question)
        
        # 4. 合并结果
        merged_candidates = self._merge_candidates(
            keyword_candidates,
            vector_candidates
        )
        
        # 5. 为候选文件构建上下文切片（P1-2: 传递关键词用于智能切片）
        if merged_candidates:
            await self._build_context_slices(merged_candidates, keywords)
        
        # 6. 检查资料充足性
        is_sufficient, insufficient_reason, suggested_materials = self._check_sufficiency(
            merged_candidates,
            keywords
        )
        
        # 7. 构建结果
        result = RecallResult(
            candidate_files=merged_candidates,
            is_sufficient=is_sufficient,
            insufficient_reason=insufficient_reason,
            suggested_materials=suggested_materials,
        )
        
        # 8. 如果资料不足，构建 Unknown Step 信息
        if not is_sufficient:
            result.unknown_step_info = self._build_unknown_step_info(
                keywords,
                insufficient_reason or "资料不足",
                suggested_materials
            )
        
        logger.info(
            f"[CandidateFileRecall] 召回完成，充足: {is_sufficient}, "
            f"候选文件数: {len(merged_candidates)}"
        )
        
        return result


# ========================================
# 便捷函数
# ========================================
async def recall_candidate_files(
    db: AsyncSession,
    project_id: str,
    question: str
) -> RecallResult:
    """
    便捷函数：执行候选文件召回
    
    参数：
    - db: 数据库会话
    - project_id: 项目 ID
    - question: 用户问题
    
    返回：
    - RecallResult: 召回结果
    """
    service = CandidateFileRecallService(db, project_id)
    return await service.recall(question)
