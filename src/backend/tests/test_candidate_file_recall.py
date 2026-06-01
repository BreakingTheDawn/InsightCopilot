# ========================================
# Project Insight Copilot v0.2
# 候选文件召回服务测试
# ========================================
# 测试：
# 1. 关键词提取功能
# 2. 关键词召回逻辑
# 3. 向量检索辅助召回
# 4. 长上下文组装规则
# 5. 资料不足处理
# ========================================

import pytest
import asyncio
import os
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch
from typing import List, Dict, Any, Optional
from uuid import uuid4

from app.services.candidate_file_recall_service import (
    CandidateFileRecallService,
    RecallResult,
    CandidateFile,
    FileContextSlice,
    FileSizeCategory,
    RecallConfig,
    recall_candidate_files,
)
from app.models.file_asset import FileAsset
from app.services.vector_store import VectorSearchResult


# ========================================
# 测试配置
# ========================================
TEST_PROJECT_ID = "test-project-recall"


# ========================================
# 辅助函数
# ========================================
def create_mock_file_asset(
    file_id: str = None,
    file_name: str = "test.py",
    file_size: int = 1000,
    storage_path: str = "/tmp/test.py",
    file_type: str = "py",
    parse_status: str = "parsed",
) -> FileAsset:
    """创建模拟的 FileAsset 对象"""
    file = MagicMock(spec=FileAsset)
    file.id = file_id or str(uuid4())
    file.project_id = TEST_PROJECT_ID
    file.file_name = file_name
    file.file_size = file_size
    file.storage_path = storage_path
    file.file_type = file_type
    file.parse_status = parse_status
    return file


def create_temp_test_file(content: str, suffix: str = ".py") -> str:
    """创建临时测试文件"""
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(content)
    return path


# ========================================
# 关键词提取测试
# ========================================
class TestKeywordExtraction:
    """关键词提取测试类"""

    def setup_method(self):
        """每个测试前初始化服务"""
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)

    def test_extract_keywords_with_filename(self):
        """
        测试场景：问题中包含文件名
        预期结果：能正确提取文件名
        """
        question = "请分析 main.py 中的用户登录调用链"
        
        keywords = self.service._extract_keywords(question)
        
        print(f"\n=== 测试用例：提取文件名 ===")
        print(f"问题: {question}")
        print(f"提取的文件名: {keywords['filenames']}")
        
        assert "main.py" in keywords["filenames"]

    def test_extract_keywords_with_path(self):
        """
        测试场景：问题中包含文件路径
        预期结果：能正确提取文件路径
        """
        question = "请分析 src/services/auth.py 中的认证流程"
        
        keywords = self.service._extract_keywords(question)
        
        print(f"\n=== 测试用例：提取文件路径 ===")
        print(f"问题: {question}")
        print(f"提取的路径: {keywords['file_paths']}")
        
        assert len(keywords["file_paths"]) > 0
        assert "src/services/auth.py" in keywords["file_paths"]

    def test_extract_keywords_with_module_name(self):
        """
        测试场景：问题中包含模块名
        预期结果：能正确提取模块名
        """
        question = "UserAuthService 这个类的调用关系是怎样的？"
        
        keywords = self.service._extract_keywords(question)
        
        print(f"\n=== 测试用例：提取模块名 ===")
        print(f"问题: {question}")
        print(f"提取的模块名: {keywords['module_names']}")
        
        # 驼峰命名应该被提取
        assert any("UserAuthService" in m for m in keywords["module_names"]) or \
               any("userauthservice" in m.lower() for m in keywords["module_names"])

    def test_extract_keywords_general(self):
        """
        测试场景：普通关键词提取
        预期结果：能过滤停用词，提取有效关键词
        """
        question = "用户登录的时候，数据是怎么从前端传到后端数据库的？"
        
        keywords = self.service._extract_keywords(question)
        
        print(f"\n=== 测试用例：普通关键词提取 ===")
        print(f"问题: {question}")
        print(f"提取的关键词: {keywords['general_keywords']}")
        
        # 应该包含业务相关关键词
        assert len(keywords["general_keywords"]) > 0
        # 不应该包含停用词
        stopwords = {"的", "是", "在", "有", "和", "了", "不", "这", "中", "为"}
        for kw in keywords["general_keywords"]:
            assert kw not in stopwords

    def test_extract_keywords_empty(self):
        """
        测试场景：空问题
        预期结果：返回空的关键词列表
        """
        keywords = self.service._extract_keywords("")
        
        print(f"\n=== 测试用例：空问题 ===")
        print(f"关键词结果: {keywords}")
        
        assert keywords["general_keywords"] == []
        assert keywords["filenames"] == []
        assert keywords["file_paths"] == []
        assert keywords["module_names"] == []


# ========================================
# 文件大小分类测试
# ========================================
class TestFileSizeCategorization:
    """文件大小分类测试类"""

    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)

    def test_small_file(self):
        """
        测试场景：小文件（< 50KB）
        预期结果：分类为 SMALL
        """
        size = 10 * 1024  # 10KB
        category = self.service._categorize_file_size(size)
        
        print(f"\n=== 测试用例：小文件 ===")
        print(f"文件大小: {size} 字节")
        print(f"分类结果: {category}")
        
        assert category == FileSizeCategory.SMALL

    def test_medium_file(self):
        """
        测试场景：中等文件（50KB - 200KB）
        预期结果：分类为 MEDIUM
        """
        size = 100 * 1024  # 100KB
        category = self.service._categorize_file_size(size)
        
        print(f"\n=== 测试用例：中等文件 ===")
        print(f"文件大小: {size} 字节")
        print(f"分类结果: {category}")
        
        assert category == FileSizeCategory.MEDIUM

    def test_large_file(self):
        """
        测试场景：大文件（> 200KB）
        预期结果：分类为 LARGE
        """
        size = 300 * 1024  # 300KB
        category = self.service._categorize_file_size(size)
        
        print(f"\n=== 测试用例：大文件 ===")
        print(f"文件大小: {size} 字节")
        print(f"分类结果: {category}")
        
        assert category == FileSizeCategory.LARGE


# ========================================
# 文件内容切片测试
# ========================================
class TestFileSlicing:
    """文件内容切片测试类"""

    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)

    def test_slice_large_file(self):
        """
        测试场景：大文件行级切片
        预期结果：正确切片，包含重叠，行号正确
        """
        # 创建 500 行的内容
        lines = [f"line {i+1}: content" for i in range(500)]
        content = "\n".join(lines)
        
        slices = self.service._slice_file_content(
            content,
            "/path/to/large_file.py",
            "large_file.py"
        )
        
        print(f"\n=== 测试用例：大文件切片 ===")
        print(f"总行数: 500")
        print(f"切片数量: {len(slices)}")
        for i, s in enumerate(slices):
            print(f"  切片 {i+1}: 行 {s.start_line}-{s.end_line}")
        
        # 验证基本属性
        assert len(slices) > 1
        assert slices[0].start_line == 1
        assert slices[-1].end_line == 500
        
        # 验证行号连续性（考虑重叠）
        for i in range(len(slices) - 1):
            assert slices[i+1].start_line <= slices[i].end_line + 1

    def test_slice_empty_file(self):
        """
        测试场景：空文件切片
        预期结果：返回空列表
        """
        slices = self.service._slice_file_content(
            "",
            "/path/to/empty.py",
            "empty.py"
        )
        
        print(f"\n=== 测试用例：空文件切片 ===")
        print(f"切片数量: {len(slices)}")
        
        assert slices == []


# ========================================
# 资料充足性检查测试
# ========================================
class TestSufficiencyCheck:
    """资料充足性检查测试类"""

    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)

    def test_insufficient_no_files(self):
        """
        测试场景：没有召回任何文件
        预期结果：资料不足
        """
        candidates = []
        keywords = {
            "general_keywords": ["登录"],
            "filenames": [],
            "file_paths": [],
            "module_names": [],
        }
        
        is_sufficient, reason, suggestions = self.service._check_sufficiency(
            candidates,
            keywords
        )
        
        print(f"\n=== 测试用例：无召回文件 ===")
        print(f"充足: {is_sufficient}")
        print(f"原因: {reason}")
        print(f"建议: {suggestions}")
        
        assert is_sufficient == False
        assert reason is not None
        assert len(suggestions) > 0

    def test_insufficient_no_code_files(self):
        """
        测试场景：召回了文件但没有代码文件，且问题中包含代码相关关键词
        预期结果：资料不足
        """
        candidates = [
            CandidateFile(
                file_id="1",
                file_path="/docs/README.md",
                file_name="README.md",
                file_type="md",
                file_size=1000,
                relevance_score=0.8,
                match_reasons=["关键词匹配"],
            )
        ]
        keywords = {
            "general_keywords": [],
            "filenames": ["auth.py"],
            "file_paths": [],
            "module_names": ["UserAuth"],
        }
        
        is_sufficient, reason, suggestions = self.service._check_sufficiency(
            candidates,
            keywords
        )
        
        print(f"\n=== 测试用例：无代码文件 ===")
        print(f"充足: {is_sufficient}")
        print(f"原因: {reason}")
        
        assert is_sufficient == False
        assert "代码文件" in reason

    def test_insufficient_low_relevance(self):
        """
        测试场景：召回文件但相关性太低
        预期结果：资料不足
        """
        candidates = [
            CandidateFile(
                file_id="1",
                file_path="/src/utils.py",
                file_name="utils.py",
                file_type="py",
                file_size=1000,
                relevance_score=0.1,
                match_reasons=["弱匹配"],
            )
        ]
        keywords = {
            "general_keywords": ["登录"],
            "filenames": [],
            "file_paths": [],
            "module_names": [],
        }
        
        is_sufficient, reason, suggestions = self.service._check_sufficiency(
            candidates,
            keywords
        )
        
        print(f"\n=== 测试用例：低相关性 ===")
        print(f"充足: {is_sufficient}")
        print(f"原因: {reason}")
        print(f"相关性分数: {candidates[0].relevance_score}")
        
        assert is_sufficient == False
        assert "相关性" in reason

    def test_sufficient(self):
        """
        测试场景：资料充足
        预期结果：资料充足
        """
        candidates = [
            CandidateFile(
                file_id="1",
                file_path="/src/auth.py",
                file_name="auth.py",
                file_type="py",
                file_size=1000,
                relevance_score=0.8,
                match_reasons=["文件名精确匹配"],
            )
        ]
        keywords = {
            "general_keywords": ["登录"],
            "filenames": ["auth.py"],
            "file_paths": [],
            "module_names": [],
        }
        
        is_sufficient, reason, suggestions = self.service._check_sufficiency(
            candidates,
            keywords
        )
        
        print(f"\n=== 测试用例：资料充足 ===")
        print(f"充足: {is_sufficient}")
        print(f"原因: {reason}")
        
        assert is_sufficient == True
        assert reason is None
        assert suggestions == []


# ========================================
# Unknown Step 结构测试
# ========================================
class TestUnknownStepInfo:
    """Unknown Step 结构测试类"""

    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)

    def test_build_unknown_step_info(self):
        """
        测试场景：构建 Unknown Step 结构
        预期结果：结构符合规范
        """
        keywords = {
            "general_keywords": ["登录", "认证"],
            "filenames": ["auth.py"],
            "file_paths": [],
            "module_names": ["UserAuthService"],
        }
        reason = "未找到相关代码文件"
        suggestions = ["上传 auth.py", "上传接口文档"]
        
        unknown_info = self.service._build_unknown_step_info(
            keywords,
            reason,
            suggestions
        )
        
        print(f"\n=== 测试用例：构建 Unknown Step 结构 ===")
        print(f"Unknown Step 信息: {unknown_info}")
        
        # 验证结构
        assert "unknown_steps" in unknown_info
        assert "missing_information" in unknown_info
        assert "extracted_keywords" in unknown_info
        assert "evidence_level" in unknown_info
        assert unknown_info["evidence_level"] == "unknown"
        assert len(unknown_info["unknown_steps"]) > 0
        assert len(unknown_info["missing_information"]) > 0


# ========================================
# 长上下文组装测试
# ========================================
class TestLongContextAssembly:
    """长上下文组装测试类"""

    def test_assemble_context_with_small_files(self):
        """
        测试场景：小文件完整内容组装
        预期结果：包含完整文件内容和元数据
        """
        # 创建临时文件
        file_content = """def login(username, password):
    # 用户登录函数
    if verify_user(username, password):
        return generate_token(username)
    return None
"""
        temp_file = create_temp_test_file(file_content, suffix=".py")
        
        try:
            mock_db = MagicMock()
            service = CandidateFileRecallService(mock_db, TEST_PROJECT_ID)
            
            # 模拟文件资产
            file_asset = create_mock_file_asset(
                file_name="auth.py",
                file_size=len(file_content.encode('utf-8')),
                storage_path=temp_file,
            )
            
            # 手动构建候选文件
            candidate = CandidateFile(
                file_id=file_asset.id,
                file_path=temp_file,
                file_name="auth.py",
                file_type="py",
                file_size=file_asset.file_size,
                relevance_score=0.9,
                match_reasons=["文件名精确匹配: auth.py"],
                is_keyword_match=True,
            )
            
            # 构建上下文切片
            service._project_files = [file_asset]
            
            # 由于 _build_context_slices 是异步方法，我们手动模拟
            size_category = service._categorize_file_size(file_asset.file_size)
            assert size_category == FileSizeCategory.SMALL
            
            # 直接读取文件内容（避免异步问题）
            with open(temp_file, 'r', encoding='utf-8') as f:
                content = f.read()
            lines = content.split('\n')
            candidate.context_slices.append(FileContextSlice(
                file_path=temp_file,
                file_name="auth.py",
                start_line=1,
                end_line=len(lines),
                content=content,
                is_complete_file=True,
            ))
            
            # 组装上下文
            recall_result = RecallResult(
                candidate_files=[candidate],
                is_sufficient=True,
            )
            
            assembled = service.assemble_long_context(recall_result)
            
            print(f"\n=== 测试用例：小文件上下文组装 ===")
            print(f"组装后的上下文长度: {len(assembled)} 字符")
            print(f"上下文预览:\n{assembled[:500]}...")
            
            # 验证元数据
            assert "auth.py" in assembled
            assert "完整文件内容" in assembled
            assert "行范围: 1-" in assembled
            # 验证内容
            assert "def login" in assembled
            assert "verify_user" in assembled
            
        finally:
            os.unlink(temp_file)

    def test_assemble_context_with_large_file_slices(self):
        """
        测试场景：大文件切片内容组装
        预期结果：包含多个文件片段，每个片段有行号
        """
        mock_db = MagicMock()
        service = CandidateFileRecallService(mock_db, TEST_PROJECT_ID)
        
        # 创建 500 行的大文件内容
        lines = [f"def func_{i}(): pass" for i in range(500)]
        content = "\n".join(lines)
        
        slices = service._slice_file_content(
            content,
            "/src/large_module.py",
            "large_module.py"
        )
        
        candidate = CandidateFile(
            file_id="1",
            file_path="/src/large_module.py",
            file_name="large_module.py",
            file_type="py",
            file_size=len(content.encode('utf-8')),
            relevance_score=0.7,
            match_reasons=["关键词匹配"],
            context_slices=slices,
        )
        
        recall_result = RecallResult(
            candidate_files=[candidate],
            is_sufficient=True,
        )
        
        assembled = service.assemble_long_context(recall_result)
        
        print(f"\n=== 测试用例：大文件切片上下文组装 ===")
        print(f"切片数量: {len(slices)}")
        print(f"组装后的上下文长度: {len(assembled)} 字符")
        
        # 验证包含多个片段
        assert "文件片段 1" in assembled or "完整文件内容" in assembled
        # 验证行号范围
        assert "行范围:" in assembled


# ========================================
# 召回结果合并测试
# ========================================
class TestCandidateMerge:
    """候选文件合并测试类"""

    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)

    def test_merge_keyword_and_vector_candidates(self):
        """
        测试场景：合并关键词召回和向量召回结果
        预期结果：正确合并，加权评分，去重
        """
        # 关键词召回结果
        keyword_candidates = [
            CandidateFile(
                file_id="1",
                file_path="/src/auth.py",
                file_name="auth.py",
                file_type="py",
                file_size=1000,
                relevance_score=0.8,
                match_reasons=["文件名精确匹配"],
                is_keyword_match=True,
            ),
            CandidateFile(
                file_id="2",
                file_path="/src/user.py",
                file_name="user.py",
                file_type="py",
                file_size=1500,
                relevance_score=0.6,
                match_reasons=["关键词匹配"],
                is_keyword_match=True,
            ),
        ]
        
        # 向量召回结果
        vector_candidates = [
            CandidateFile(
                file_id="1",  # 与关键词召回重复
                file_path="/src/auth.py",
                file_name="auth.py",
                file_type="py",
                file_size=1000,
                relevance_score=0.9,
                match_reasons=["向量检索匹配"],
                is_vector_match=True,
            ),
            CandidateFile(
                file_id="3",  # 新文件
                file_path="/src/database.py",
                file_name="database.py",
                file_type="py",
                file_size=2000,
                relevance_score=0.7,
                match_reasons=["向量检索匹配"],
                is_vector_match=True,
            ),
        ]
        
        merged = self.service._merge_candidates(
            keyword_candidates,
            vector_candidates
        )
        
        print(f"\n=== 测试用例：合并召回结果 ===")
        print(f"关键词召回: {[c.file_name for c in keyword_candidates]}")
        print(f"向量召回: {[c.file_name for c in vector_candidates]}")
        print(f"合并后: {[(c.file_name, c.relevance_score) for c in merged]}")
        
        # 验证去重
        assert len(merged) == 3
        # 验证重复文件的标记
        auth_file = next(c for c in merged if c.file_id == "1")
        assert auth_file.is_keyword_match == True
        assert auth_file.is_vector_match == True
        # 验证排序（按相关性降序）
        scores = [c.relevance_score for c in merged]
        assert scores == sorted(scores, reverse=True)

    def test_merge_respects_max_candidates(self):
        """
        测试场景：合并结果不超过最大候选文件数
        预期结果：只保留 Top N 个
        """
        # 创建 5 个候选文件
        keyword_candidates = [
            CandidateFile(
                file_id=str(i),
                file_path=f"/src/file_{i}.py",
                file_name=f"file_{i}.py",
                file_type="py",
                file_size=1000,
                relevance_score=0.9 - i * 0.1,
                match_reasons=["关键词匹配"],
                is_keyword_match=True,
            )
            for i in range(5)
        ]
        
        merged = self.service._merge_candidates(keyword_candidates, [])
        
        print(f"\n=== 测试用例：最大候选文件数限制 ===")
        print(f"输入候选数: {len(keyword_candidates)}")
        print(f"输出候选数: {len(merged)}")
        print(f"最大限制: {self.service.config.MAX_CANDIDATE_FILES}")
        
        assert len(merged) <= self.service.config.MAX_CANDIDATE_FILES


# ========================================
# 完整召回流程测试
# ========================================
class TestFullRecallFlow:
    """完整召回流程测试类"""

    @pytest.mark.asyncio
    async def test_full_recall_flow_with_mock_data(self):
        """
        测试场景：完整的召回流程（使用模拟数据）
        预期结果：流程正常执行，返回正确的 RecallResult
        """
        # 模拟项目文件
        mock_files = [
            create_mock_file_asset(
                file_id="1",
                file_name="auth.py",
                file_size=5000,
                storage_path="/tmp/auth.py",
            ),
            create_mock_file_asset(
                file_id="2",
                file_name="user.py",
                file_size=8000,
                storage_path="/tmp/user.py",
            ),
            create_mock_file_asset(
                file_id="3",
                file_name="README.md",
                file_size=3000,
                storage_path="/tmp/README.md",
            ),
        ]
        
        mock_db = MagicMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_files
        mock_db.execute = AsyncMock(return_value=mock_result)
        
        service = CandidateFileRecallService(mock_db, TEST_PROJECT_ID)
        
        # 模拟向量检索（返回空，只测试关键词召回）
        with patch.object(
            service,
            '_vector_recall',
            new_callable=AsyncMock,
            return_value=[]
        ):
            # 模拟文件读取
            def mock_read_file(file_asset):
                if file_asset.file_name == "auth.py":
                    return "def login(username, password): pass"
                return ""
            
            service._read_file_content = AsyncMock(side_effect=mock_read_file)
            
            question = "请分析 auth.py 中的登录调用链"
            result = await service.recall(question)
            
            print(f"\n=== 测试用例：完整召回流程 ===")
            print(f"问题: {question}")
            print(f"召回结果:")
            print(f"  充足: {result.is_sufficient}")
            print(f"  候选文件数: {len(result.candidate_files)}")
            for i, cand in enumerate(result.candidate_files):
                print(f"  [{i+1}] {cand.file_name} (score={cand.relevance_score:.3f})")
            
            # 验证基本属性
            assert isinstance(result, RecallResult)
            assert len(result.candidate_files) > 0
            # auth.py 应该被召回
            auth_found = any(c.file_name == "auth.py" for c in result.candidate_files)
            assert auth_found == True


# ========================================
# 向量检索集成测试（P0-2: 验证 VectorStoreFactory 集成）
# ========================================
class TestVectorRecallIntegration:
    """向量检索集成测试类"""
    
    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)
    
    @pytest.mark.asyncio
    async def test_vector_recall_with_mock_vector_store(self):
        """
        测试场景：向量检索返回结果时，能够正确合并到候选文件
        预期结果：向量检索结果能够被正确处理和合并
        """
        # 模拟项目文件
        mock_files = [
            create_mock_file_asset(
                file_id="1",
                file_name="auth.py",
                file_size=5000,
                storage_path="/tmp/auth.py",
            ),
            create_mock_file_asset(
                file_id="2",
                file_name="user_service.py",
                file_size=12000,
                storage_path="/tmp/user_service.py",
            ),
        ]
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_files
        self.mock_db.execute = AsyncMock(return_value=mock_result)
        
        # 模拟向量检索结果（使用正确的 VectorSearchResult 结构）
        mock_vector_results = [
            VectorSearchResult(
                id="chunk-2",
                content="def authenticate_user(user): pass",
                score=0.85,
                metadata={"file_id": "2", "file_name": "user_service.py"}
            ),
            VectorSearchResult(
                id="chunk-1",
                content="def login(): pass",
                score=0.75,
                metadata={"file_id": "1", "file_name": "auth.py"}
            ),
        ]
        
        # 直接模拟 _vector_recall 方法返回结果（避免导入 create_embedding 的问题）
        vector_candidates = [
            CandidateFile(
                file_id="2",
                file_path="/tmp/user_service.py",
                file_name="user_service.py",
                file_type="py",
                file_size=12000,
                relevance_score=0.85,
                match_reasons=["向量检索匹配 (Top 1 个片段)"],
                is_vector_match=True,
            ),
            CandidateFile(
                file_id="1",
                file_path="/tmp/auth.py",
                file_name="auth.py",
                file_type="py",
                file_size=5000,
                relevance_score=0.75,
                match_reasons=["向量检索匹配 (Top 1 个片段)"],
                is_vector_match=True,
            ),
        ]
        
        # 模拟关键词召回返回空，只测试向量召回
        with patch.object(
            self.service,
            '_keyword_recall',
            new_callable=AsyncMock,
            return_value=[]
        ):
            with patch.object(
                self.service,
                '_vector_recall',
                new_callable=AsyncMock,
                return_value=vector_candidates
            ):
                # 模拟文件读取
                self.service._read_file_content = AsyncMock(return_value="test content")
                
                question = "用户认证流程是怎样的？"
                result = await self.service.recall(question)
                
                print(f"\n=== 测试用例：向量检索集成 ===")
                print(f"问题: {question}")
                print(f"向量检索结果数: {len(mock_vector_results)}")
                print(f"召回候选文件数: {len(result.candidate_files)}")
                for i, cand in enumerate(result.candidate_files):
                    print(f"  [{i+1}] {cand.file_name} (score={cand.relevance_score:.3f}, vector_match={cand.is_vector_match})")
                
                # 验证结果
                assert isinstance(result, RecallResult)
                assert len(result.candidate_files) == 2
                # 验证向量匹配标记
                assert all(c.is_vector_match for c in result.candidate_files)
                # 验证相似度高的排在前面
                assert result.candidate_files[0].file_name == "user_service.py"
                assert result.candidate_files[1].file_name == "auth.py"
    
    @pytest.mark.asyncio
    async def test_vector_recall_with_exception_handling(self):
        """
        测试场景：向量检索抛出异常时，能够优雅降级
        预期结果：不抛出异常，继续使用关键词召回结果
        """
        mock_files = [
            create_mock_file_asset(
                file_id="1",
                file_name="auth.py",
                file_size=5000,
                storage_path="/tmp/auth.py",
            ),
        ]
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_files
        self.mock_db.execute = AsyncMock(return_value=mock_result)
        
        # 模拟 VectorStoreFactory 抛出异常
        with patch('app.services.candidate_file_recall_service.VectorStoreFactory') as mock_factory:
            mock_factory.get_vector_store = MagicMock(side_effect=Exception("Vector store unavailable"))
            
            # 模拟关键词召回返回结果
            keyword_candidates = [
                CandidateFile(
                    file_id="1",
                    file_path="/tmp/auth.py",
                    file_name="auth.py",
                    file_type="py",
                    file_size=5000,
                    relevance_score=0.8,
                    match_reasons=["关键词匹配"],
                    is_keyword_match=True,
                )
            ]
            
            with patch.object(
                self.service,
                '_keyword_recall',
                new_callable=AsyncMock,
                return_value=keyword_candidates
            ):
                # 模拟文件读取
                self.service._read_file_content = AsyncMock(return_value="test content")
                
                question = "auth.py 中的登录流程"
                result = await self.service.recall(question)
                
                print(f"\n=== 测试用例：向量检索异常降级 ===")
                print(f"问题: {question}")
                print(f"召回候选文件数: {len(result.candidate_files)}")
                
                # 验证结果：即使向量检索失败，关键词召回结果仍然可用
                assert isinstance(result, RecallResult)
                assert len(result.candidate_files) == 1
                assert result.candidate_files[0].file_name == "auth.py"
    
    @pytest.mark.asyncio
    async def test_vector_recall_returns_nonexistent_file(self):
        """
        测试场景：向量检索返回的 file_id 不存在于项目文件中
        预期结果：忽略不存在的文件，不报错
        """
        mock_files = [
            create_mock_file_asset(
                file_id="1",
                file_name="auth.py",
                file_size=5000,
                storage_path="/tmp/auth.py",
            ),
        ]
        
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_files
        self.mock_db.execute = AsyncMock(return_value=mock_result)
        
        # 向量检索返回一个不存在的 file_id（使用正确的 VectorSearchResult 结构）
        mock_vector_results = [
            VectorSearchResult(
                id="chunk-999",
                content="test",
                score=0.9,
                metadata={"file_id": "999", "file_name": "nonexistent.py"}  # 不存在的 file_id
            ),
        ]
        
        with patch('app.services.candidate_file_recall_service.VectorStoreFactory') as mock_factory:
            mock_vector_store = MagicMock()
            mock_vector_store.search = AsyncMock(return_value=mock_vector_results)
            mock_factory.get_vector_store = MagicMock(return_value=mock_vector_store)
            
            # 关键词召回返回空
            with patch.object(
                self.service,
                '_keyword_recall',
                new_callable=AsyncMock,
                return_value=[]
            ):
                self.service._read_file_content = AsyncMock(return_value="test content")
                
                question = "测试"
                result = await self.service.recall(question)
                
                print(f"\n=== 测试用例：向量检索返回不存在文件 ===")
                print(f"向量返回文件数: {len(mock_vector_results)}")
                print(f"实际召回文件数: {len(result.candidate_files)}")
                
                # 验证：不存在的文件被忽略，不报错
                assert isinstance(result, RecallResult)
                assert len(result.candidate_files) == 0
                assert result.is_sufficient == False


# ========================================
# P0-P1 新功能测试
# ========================================
class TestP0P1Features:
    """P0 和 P1 新功能测试类"""
    
    def setup_method(self):
        self.mock_db = MagicMock()
        self.service = CandidateFileRecallService(self.mock_db, TEST_PROJECT_ID)
    
    def test_code_file_priority_bonus(self):
        """
        测试场景：P0-1 代码文件优先级加分
        预期结果：相同分数下，代码文件排在文档文件前面
        """
        from app.services.candidate_file_recall_service import CandidateFile
        
        # 创建两个候选文件，一个代码文件，一个文档文件
        code_file = CandidateFile(
            file_id="1",
            file_path="/tmp/auth.py",
            file_name="auth.py",
            file_type="py",
            file_size=1000,
            relevance_score=0.5,
            match_reasons=["关键词匹配"],
            is_keyword_match=True,
        )
        
        doc_file = CandidateFile(
            file_id="2",
            file_path="/tmp/README.md",
            file_name="README.md",
            file_type="md",
            file_size=1000,
            relevance_score=0.5,  # 初始分数相同
            match_reasons=["关键词匹配"],
            is_keyword_match=True,
        )
        
        # 调用合并方法
        merged = self.service._merge_candidates([code_file, doc_file], [])
        
        print(f"\n=== 测试用例：代码文件优先级 ===")
        print(f"代码文件初始分数: 0.5")
        print(f"文档文件初始分数: 0.5")
        print(f"合并后排在第一的文件: {merged[0].file_name} (score={merged[0].relevance_score:.3f})")
        print(f"合并后排在第二的文件: {merged[1].file_name} (score={merged[1].relevance_score:.3f})")
        
        # 验证代码文件加分后排在前面
        assert len(merged) == 2
        assert merged[0].file_name == "auth.py"
        assert merged[0].relevance_score > merged[1].relevance_score
        assert "代码文件优先级" in merged[0].match_reasons
    
    def test_synonym_expansion(self):
        """
        测试场景：P1-1 同义词扩展
        预期结果：关键词能够被正确扩展为同义词
        """
        # 测试中文到英文的扩展
        keywords = ["鉴权"]
        expanded = self.service._expand_with_synonyms(keywords)
        
        print(f"\n=== 测试用例：同义词扩展 ===")
        print(f"原始关键词: {keywords}")
        print(f"扩展后: {expanded}")
        
        assert len(expanded) > 1
        assert "auth" in expanded or "authentication" in expanded
        
        # 测试英文到中文的扩展
        keywords_en = ["login"]
        expanded_en = self.service._expand_with_synonyms(keywords_en)
        
        print(f"原始关键词: {keywords_en}")
        print(f"扩展后: {expanded_en}")
        
        assert len(expanded_en) > 1
        assert "登录" in expanded_en
    
    def test_fuzzy_match_keyword(self):
        """
        测试场景：P1-1 模糊匹配
        预期结果：支持大小写不敏感、包含匹配、前后缀匹配
        """
        # 测试大小写不敏感
        matched, score = self.service._fuzzy_match_keyword("Auth", "auth.py", "contains")
        assert matched == True
        assert score > 0
        
        # 测试后缀匹配（关键词在前）
        matched, score = self.service._fuzzy_match_keyword("auth", "auth_service.py", "suffix")
        assert matched == True
        assert score > 0
        
        # 测试前缀匹配（关键词在目标末尾）
        matched, score = self.service._fuzzy_match_keyword("service.py", "auth_service.py", "prefix")
        assert matched == True
        assert score > 0
        
        # 测试不匹配
        matched, score = self.service._fuzzy_match_keyword("xyz", "auth.py", "contains")
        assert matched == False
        assert score == 0
        
        print(f"\n=== 测试用例：模糊匹配 ===")
        print(f"大小写不敏感匹配: Auth ~ auth.py -> {matched}, score={score:.3f}")
        print(f"后缀匹配: auth ~ auth_service.py -> {matched}, score={score:.3f}")
        print(f"前缀匹配: service ~ auth_service.py -> {matched}, score={score:.3f}")
    
    def test_smart_slicing_with_keywords(self):
        """
        测试场景：P1-2 智能切片
        预期结果：包含关键词的切片被优先返回
        """
        # 创建一个大文件内容，关键词出现在第 500 行附近
        lines = []
        for i in range(1000):
            if i == 499:
                lines.append("def authenticate_user(username, password):")
            elif i == 500:
                lines.append('    """验证用户身份"""')
            elif i == 501:
                lines.append("    user = find_user_by_username(username)")
            else:
                lines.append(f"# Line {i+1}")
        
        content = "\n".join(lines)
        keywords = ["authenticate", "login"]
        
        # 调用智能切片
        slices = self.service._slice_file_content(
            content,
            "/tmp/large_file.py",
            "large_file.py",
            keywords=keywords
        )
        
        print(f"\n=== 测试用例：智能切片 ===")
        print(f"文件总行数: 1000")
        print(f"关键词位置: 第 500 行附近")
        print(f"返回切片数: {len(slices)}")
        for i, s in enumerate(slices):
            print(f"  [{i+1}] 行范围: {s.start_line}-{s.end_line}")
        
        # 验证第一个切片包含关键词行
        assert len(slices) > 0
        # 关键词在第 500 行，第一个切片应该覆盖这个范围
        assert slices[0].start_line <= 500 <= slices[0].end_line
        # 验证切片内容包含关键词
        assert "authenticate_user" in slices[0].content


# ========================================
# 运行测试
# ========================================
if __name__ == "__main__":
    print("=" * 60)
    print("Project Insight Copilot - 候选文件召回服务测试")
    print("=" * 60)
    
    # 手动运行部分测试
    async def run_manual_tests():
        print("\n" + "=" * 60)
        print("手动测试：关键词提取")
        print("=" * 60)
        
        keyword_test = TestKeywordExtraction()
        keyword_test.setup_method()
        keyword_test.test_extract_keywords_with_filename()
        keyword_test.test_extract_keywords_with_path()
        keyword_test.test_extract_keywords_with_module_name()
        keyword_test.test_extract_keywords_general()
        keyword_test.test_extract_keywords_empty()
        
        print("\n" + "=" * 60)
        print("手动测试：文件大小分类")
        print("=" * 60)
        
        size_test = TestFileSizeCategorization()
        size_test.setup_method()
        size_test.test_small_file()
        size_test.test_medium_file()
        size_test.test_large_file()
        
        print("\n" + "=" * 60)
        print("手动测试：文件切片")
        print("=" * 60)
        
        slice_test = TestFileSlicing()
        slice_test.setup_method()
        slice_test.test_slice_large_file()
        slice_test.test_slice_empty_file()
        
        print("\n" + "=" * 60)
        print("手动测试：资料充足性检查")
        print("=" * 60)
        
        sufficiency_test = TestSufficiencyCheck()
        sufficiency_test.setup_method()
        sufficiency_test.test_insufficient_no_files()
        sufficiency_test.test_insufficient_no_code_files()
        sufficiency_test.test_insufficient_low_relevance()
        sufficiency_test.test_sufficient()
        
        print("\n" + "=" * 60)
        print("手动测试：Unknown Step 结构")
        print("=" * 60)
        
        unknown_test = TestUnknownStepInfo()
        unknown_test.setup_method()
        unknown_test.test_build_unknown_step_info()
        
        print("\n" + "=" * 60)
        print("手动测试：候选文件合并")
        print("=" * 60)
        
        merge_test = TestCandidateMerge()
        merge_test.setup_method()
        merge_test.test_merge_keyword_and_vector_candidates()
        merge_test.test_merge_respects_max_candidates()
        
        print("\n" + "=" * 60)
        print("手动测试：长上下文组装")
        print("=" * 60)
        
        context_test = TestLongContextAssembly()
        context_test.test_assemble_context_with_small_files()
        context_test.test_assemble_context_with_large_file_slices()
        
        print("\n" + "=" * 60)
        print("所有手动测试完成！")
        print("=" * 60)
        print("\n注意：完整测试请使用 pytest 运行")
        print("命令: pytest src/backend/tests/test_candidate_file_recall.py -v")
    
    asyncio.run(run_manual_tests())
