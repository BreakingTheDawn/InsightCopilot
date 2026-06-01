# ========================================
# Citation Binder 测试脚本
# ========================================
# 用于验证 Citation Binder 的功能正确性
# ========================================

import json
import sys
import os

# 添加 app 模块路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.citation_binder import (
    get_citation_binder,
    Citation,
    EvidenceStatus,
    BindResult,
)


def test_citation_creation():
    """
    测试 Citation 数据结构的创建
    """
    print("=" * 60)
    print("测试 1: Citation 数据结构创建")
    print("=" * 60)
    
    cb = get_citation_binder()
    
    # 模拟一个检索片段
    chunk_data = {
        "chunk_id": "chunk_123",
        "content": "这是一个测试文档片段，包含项目的核心架构说明。系统采用微服务架构，主要包含用户服务、订单服务和支付服务。",
        "file_name": "README.md",
        "file_path": "docs/README.md",
        "section_title": "系统架构",
        "chunk_index": 0,
        "page_number": None,
        "start_line": 10,
        "end_line": 30,
        "similarity_score": 0.85,
        "metadata": {"file_id": "file_456", "language": "markdown"}
    }
    
    # 构建 Citation
    citation = cb.build_citation_from_chunk(chunk_data)
    
    # 验证所有必填字段
    print(f"file_name: {citation.file_name}")
    print(f"file_path: {citation.file_path}")
    print(f"section_title: {citation.section_title}")
    print(f"chunk_index: {citation.chunk_index}")
    print(f"page_number: {citation.page_number}")
    print(f"start_line: {citation.start_line}")
    print(f"end_line: {citation.end_line}")
    print(f"snippet: {citation.snippet}")
    print(f"similarity_score: {citation.similarity_score}")
    print(f"chunk_id: {citation.chunk_id}")
    print(f"evidence_status: {citation.evidence_status.value}")
    print(f"file_id (from metadata): {citation.metadata.get('file_id')}")
    
    # 验证 to_dict()
    print("\n--- to_dict() 输出 ---")
    citation_dict = citation.to_dict()
    print(json.dumps(citation_dict, indent=2, ensure_ascii=False))
    
    # 验证必填字段都存在
    required_fields = [
        "file_name", "file_path", "section_title", "chunk_index",
        "page_number", "start_line", "end_line", "snippet", "similarity_score"
    ]
    for field in required_fields:
        assert field in citation_dict, f"缺失字段: {field}"
    
    print("\n✓ 所有必填字段都存在")
    
    # 验证显示引用字符串
    print(f"\n显示引用: {citation.get_display_reference()}")
    
    return True


def test_evidence_status():
    """
    测试证据状态的判断
    """
    print("\n" + "=" * 60)
    print("测试 2: 证据状态判断")
    print("=" * 60)
    
    cb = get_citation_binder()
    
    # 高相似度片段 -> Confirmed Fact
    chunk_high_sim = {
        "chunk_id": "chunk_high",
        "content": "高相似度内容",
        "file_name": "high.md",
        "file_path": "docs/high.md",
        "similarity_score": 0.85,
        "metadata": {}
    }
    citation_high = cb.build_citation_from_chunk(chunk_high_sim)
    print(f"高相似度 (0.85): {citation_high.evidence_status.value}")
    assert citation_high.evidence_status == EvidenceStatus.CONFIRMED_FACT
    
    # 低相似度片段 -> Reasonable Inference
    chunk_low_sim = {
        "chunk_id": "chunk_low",
        "content": "低相似度内容",
        "file_name": "low.md",
        "file_path": "docs/low.md",
        "similarity_score": 0.5,
        "metadata": {}
    }
    citation_low = cb.build_citation_from_chunk(chunk_low_sim)
    print(f"低相似度 (0.5): {citation_low.evidence_status.value}")
    assert citation_low.evidence_status == EvidenceStatus.REASONABLE_INFERENCE
    
    # 测试手动标记
    citation_marked = cb.mark_inference_citation(citation_high, "需要更多证据")
    print(f"手动标记为推断: {citation_marked.evidence_status.value}")
    assert citation_marked.evidence_status == EvidenceStatus.REASONABLE_INFERENCE
    
    # 测试 Unknown 占位
    unknown_citation = cb.create_unknown_placeholder("缺少相关文档")
    print(f"Unknown 占位: {unknown_citation.evidence_status.value}")
    print(f"Unknown snippet: {unknown_citation.snippet}")
    assert unknown_citation.evidence_status == EvidenceStatus.UNKNOWN
    
    print("\n✓ 证据状态判断正确")
    return True


def test_citation_validation():
    """
    测试 Citation 验证
    """
    print("\n" + "=" * 60)
    print("测试 3: Citation 验证")
    print("=" * 60)
    
    cb = get_citation_binder()
    
    # 有效的 Citation
    valid_citation = Citation(
        file_name="test.md",
        file_path="docs/test.md",
        snippet="这是内容摘要",
        similarity_score=0.8,
        evidence_status=EvidenceStatus.CONFIRMED_FACT
    )
    valid, issues = cb.validate_citation(valid_citation)
    print(f"有效 Citation 验证: valid={valid}, issues={issues}")
    
    # 缺少来源的 Citation（非 Unknown 状态）
    invalid_citation = Citation(
        snippet="缺少文件信息",
        similarity_score=0.8,
        evidence_status=EvidenceStatus.CONFIRMED_FACT
    )
    valid, issues = cb.validate_citation(invalid_citation)
    print(f"无效 Citation 验证: valid={valid}, issues={issues}")
    assert not valid, "应该验证失败"
    
    # Unknown 状态的 Citation 允许没有文件信息
    unknown_citation = cb.create_unknown_placeholder("测试")
    valid, issues = cb.validate_citation(unknown_citation)
    print(f"Unknown Citation 验证: valid={valid}, issues={issues}")
    
    print("\n✓ Citation 验证正确")
    return True


def test_bind_citations():
    """
    测试引用绑定
    """
    print("\n" + "=" * 60)
    print("测试 4: 引用绑定")
    print("=" * 60)
    
    cb = get_citation_binder()
    
    # 创建多个 citations
    citations_data = [
        {
            "chunk_id": "chunk_1",
            "content": "用户服务负责用户认证和权限管理",
            "file_name": "user_service.md",
            "file_path": "docs/user_service.md",
            "section_title": "用户服务",
            "chunk_index": 0,
            "start_line": 1,
            "end_line": 50,
            "similarity_score": 0.9,
            "metadata": {}
        },
        {
            "chunk_id": "chunk_2",
            "content": "订单服务负责订单创建和支付流程",
            "file_name": "order_service.md",
            "file_path": "docs/order_service.md",
            "section_title": "订单服务",
            "chunk_index": 0,
            "start_line": 1,
            "end_line": 30,
            "similarity_score": 0.45,  # 低相似度
            "metadata": {}
        },
    ]
    
    # 构建 Citations
    citations = cb.build_citations_from_retrieval(citations_data)
    print(f"构建了 {len(citations)} 个 Citations")
    
    # 绑定到回答
    answer_content = """
    本项目采用微服务架构。
    用户服务负责用户认证和权限管理。
    订单服务可能负责订单处理。
    """
    
    bind_result = cb.bind_citations_to_answer(
        answer_content=answer_content,
        citations=citations,
        similarity_threshold=0.5
    )
    
    print(f"\n绑定结果:")
    print(f"  total_citations: {bind_result.total_citations}")
    print(f"  confirmed_count: {bind_result.confirmed_count}")
    print(f"  inferred_count: {bind_result.inferred_count}")
    print(f"  unknown_count: {bind_result.unknown_count}")
    
    # 验证：低相似度的应该被过滤掉
    assert bind_result.total_citations == 1, f"应该只保留 1 个高相似度引用，实际有 {bind_result.total_citations} 个"
    assert bind_result.confirmed_count == 1
    
    print("\n✓ 引用绑定正确")
    return True


def test_from_dict():
    """
    测试从字典恢复 Citation
    """
    print("\n" + "=" * 60)
    print("测试 5: 从字典恢复 Citation")
    print("=" * 60)
    
    cb = get_citation_binder()
    
    # 创建一个 Citation 并转为字典
    original_citation = cb.build_citation_from_chunk({
        "chunk_id": "test_1",
        "content": "测试内容",
        "file_name": "test.md",
        "file_path": "docs/test.md",
        "section_title": "测试标题",
        "chunk_index": 2,
        "page_number": 5,
        "start_line": 10,
        "end_line": 20,
        "similarity_score": 0.85,
        "metadata": {"key": "value"}
    })
    
    citation_dict = original_citation.to_dict()
    
    # 从字典恢复
    restored_citation = Citation.from_dict(citation_dict)
    
    # 验证字段一致
    assert restored_citation.file_name == original_citation.file_name
    assert restored_citation.file_path == original_citation.file_path
    assert restored_citation.section_title == original_citation.section_title
    assert restored_citation.chunk_index == original_citation.chunk_index
    assert restored_citation.page_number == original_citation.page_number
    assert restored_citation.start_line == original_citation.start_line
    assert restored_citation.end_line == original_citation.end_line
    assert restored_citation.similarity_score == original_citation.similarity_score
    assert restored_citation.evidence_status == original_citation.evidence_status
    
    print(f"原始: file_name={original_citation.file_name}, snippet={original_citation.snippet}")
    print(f"恢复: file_name={restored_citation.file_name}, snippet={restored_citation.snippet}")
    
    print("\n✓ 从字典恢复正确")
    return True


def main():
    """
    运行所有测试
    """
    print("=" * 60)
    print("Citation Binder 测试套件")
    print("=" * 60)
    
    tests = [
        ("Citation 数据结构创建", test_citation_creation),
        ("证据状态判断", test_evidence_status),
        ("Citation 验证", test_citation_validation),
        ("引用绑定", test_bind_citations),
        ("从字典恢复", test_from_dict),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n✗ 测试失败: {name}")
            print(f"  错误: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print("测试结果")
    print("=" * 60)
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    
    if failed == 0:
        print("\n✓ 所有测试通过!")
        return 0
    else:
        print("\n✗ 部分测试失败!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
