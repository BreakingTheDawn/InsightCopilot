# ========================================
# RAG 问答与 Guardrail QA 验收测试 v2
# ========================================
# 验证 material_health_score 集成效果
# ========================================

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.guardrail_checker import (
    GuardrailChecker,
    AnswerRewriter,
    RevisionAction,
    GuardrailCheckResult,
)
from app.services.citation_binder import (
    Citation,
    EvidenceStatus,
    CitationBinder,
)


def run_tests():
    print("=" * 70)
    print("RAG 问答与 Guardrail QA 验收测试 v2")
    print("=" * 70)
    
    test_results = []
    hallucination_risks = []
    fixed_issues = []
    unfixed_issues = []
    
    # ========================================
    # 测试 1: material_health_score 集成验证
    # ========================================
    print("\n" + "=" * 70)
    print("测试 1: material_health_score 集成验证")
    print("验证: 低资料健康度时降低 confidence_level")
    print("=" * 70)
    
    checker = GuardrailChecker()
    rewriter = AnswerRewriter(checker)
    
    # 模拟一个正常回答
    normal_answer = """
## 结论摘要
根据现有资料分析项目架构。

## 已确认信息
- 用户服务负责用户认证和权限管理。
  引用：[user_service.md:10-30]
"""
    
    citations = [
        Citation(
            file_name="user_service.md",
            file_path="docs/user_service.md",
            start_line=10,
            end_line=30,
            snippet="用户服务负责用户认证和权限管理",
            similarity_score=0.92,
            evidence_status=EvidenceStatus.CONFIRMED_FACT,
        )
    ]
    
    # 测试场景 A: 高健康度 (>= 60)
    print("\n[场景 A] 高健康度 (80/100)")
    result_high_health, downgrade_high = rewriter.process_answer(
        answer_content=normal_answer,
        citations=citations,
        material_health_score=80,
        original_confidence="high",
    )
    
    print(f"  material_health_score: 80")
    print(f"  is_health_low: {result_high_health.is_health_low}")
    print(f"  confidence_downgrade_needed: {result_high_health.confidence_downgrade_needed}")
    print(f"  recommended_confidence: {result_high_health.recommended_confidence}")
    print(f"  needs_revision: {result_high_health.needs_revision}")
    print(f"  降级结果 action: {downgrade_high.action.value}")
    
    if not result_high_health.is_health_low and result_high_health.recommended_confidence == "high":
        test_results.append(("高健康度不触发降级", "PASS"))
        print("  [OK] 高健康度不触发降级")
    else:
        test_results.append(("高健康度不触发降级", "FAIL"))
        hallucination_risks.append("高健康度时错误触发降级")
    
    # 测试场景 B: 低健康度 (< 60)
    print("\n[场景 B] 低健康度 (45/100)")
    result_low_health, downgrade_low = rewriter.process_answer(
        answer_content=normal_answer,
        citations=citations,
        material_health_score=45,
        original_confidence="high",
    )
    
    print(f"  material_health_score: 45")
    print(f"  is_health_low: {result_low_health.is_health_low}")
    print(f"  confidence_downgrade_needed: {result_low_health.confidence_downgrade_needed}")
    print(f"  recommended_confidence: {result_low_health.recommended_confidence}")
    print(f"  needs_revision: {result_low_health.needs_revision}")
    print(f"  降级结果 action: {downgrade_low.action.value}")
    print(f"  降级结果 warning_added: {downgrade_low.warning_added}")
    print(f"  降级结果 confidence_downgraded: {downgrade_low.confidence_downgraded}")
    
    # 检查警告是否已添加
    if "资料健康度" in downgrade_low.modified_answer:
        print("  [OK] 资料健康度警告已添加到回答中")
        test_results.append(("低健康度添加警告", "PASS"))
    else:
        print("  [ISSUE] 资料健康度警告未添加")
        test_results.append(("低健康度添加警告", "FAIL"))
    
    if result_low_health.is_health_low and result_low_health.confidence_downgrade_needed:
        test_results.append(("低健康度触发降级", "PASS"))
        print("  [OK] 低健康度正确触发降级")
    else:
        test_results.append(("低健康度触发降级", "FAIL"))
        hallucination_risks.append("低健康度时未正确触发降级")
    
    # 测试场景 C: 临界健康度 (60)
    print("\n[场景 C] 临界健康度 (60/100)")
    result_critical_health, downgrade_critical = rewriter.process_answer(
        answer_content=normal_answer,
        citations=citations,
        material_health_score=60,
        original_confidence="high",
    )
    
    print(f"  material_health_score: 60")
    print(f"  is_health_low: {result_critical_health.is_health_low}")
    print(f"  recommended_confidence: {result_critical_health.recommended_confidence}")
    
    if not result_critical_health.is_health_low:
        test_results.append(("临界健康度(60)不降级", "PASS"))
        print("  [OK] 健康度 60 不视为低健康度")
    else:
        test_results.append(("临界健康度(60)不降级", "FAIL"))
        hallucination_risks.append("健康度阈值判断错误")
    
    # ========================================
    # 测试 2: 引用为空时标记为低可信
    # ========================================
    print("\n" + "=" * 70)
    print("测试 2: 引用为空时标记为低可信")
    print("=" * 70)
    
    answer_no_citations = """
## 结论摘要
项目采用微服务架构。

## 已确认信息
- 用户服务负责用户认证。
"""
    
    result_no_citations, downgrade_no_citations = rewriter.process_answer(
        answer_content=answer_no_citations,
        citations=[],
        material_health_score=50,
        original_confidence="high",
    )
    
    print(f"  citations 数量: 0")
    print(f"  material_health_score: 50")
    print(f"  needs_revision: {result_no_citations.needs_revision}")
    print(f"  is_health_low: {result_no_citations.is_health_low}")
    print(f"  issues_summary: {result_no_citations.issues_summary}")
    print(f"  downgrade action: {downgrade_no_citations.action.value}")
    
    if downgrade_no_citations.action != RevisionAction.NO_ACTION:
        test_results.append(("空引用时触发重写", "PASS"))
        print("  [OK] 空引用且低健康度时触发重写")
    else:
        test_results.append(("空引用时触发重写", "FAIL"))
        hallucination_risks.append("空引用时未正确触发重写")
    
    # ========================================
    # 测试 3: 强结论无引用检测
    # ========================================
    print("\n" + "=" * 70)
    print("测试 3: 强结论无引用检测 (防止编造)")
    print("=" * 70)
    
    # 模拟编造文件和方法的回答
    answer_with_fabrication = """
## 结论摘要
这个项目确定采用微服务架构。

## 已确认信息
- 用户服务负责用户认证。
  引用：[user_service.md:10-20]
- 订单服务确定使用 RabbitMQ 进行消息队列。
  引用：[order_queue_service.md:45-50]
- 支付服务的 processPayment() 方法在第 50 行调用了支付宝接口。
"""
    
    citations_valid = [
        Citation(
            file_name="user_service.md",
            start_line=10,
            end_line=20,
            snippet="用户服务负责用户认证",
            similarity_score=0.9,
        )
    ]
    
    result_fabrication, downgrade_fabrication = rewriter.process_answer(
        answer_content=answer_with_fabrication,
        citations=citations_valid,
        material_health_score=80,
        original_confidence="high",
    )
    
    print(f"  has_unsupported_claims: {result_fabrication.has_unsupported_claims}")
    print(f"  missing_citations: {result_fabrication.missing_citations}")
    print(f"  needs_revision: {result_fabrication.needs_revision}")
    print(f"  issues_summary: {result_fabrication.issues_summary}")
    print(f"  unsupported_claims_details: {result_fabrication.unsupported_claims_details}")
    
    if result_fabrication.needs_revision:
        test_results.append(("强结论无引用检测", "PASS"))
        print("  [OK] 检测到无引用的强结论并触发重写")
    else:
        test_results.append(("强结论无引用检测", "FAIL"))
        hallucination_risks.append("强结论无引用未被检测到，存在编造风险")
    
    # ========================================
    # 测试 4: 区分事实、推断、未知
    # ========================================
    print("\n" + "=" * 70)
    print("测试 4: 区分事实、推断、未知")
    print("=" * 70)
    
    answer_correctly_marked = """
## 结论摘要
根据现有资料分析项目架构。

## 已确认信息
- 用户服务负责用户认证。
  引用：[user_service.md:10-20]

## 合理推断
- 订单服务可能与支付服务存在调用关系。
- 系统可能采用消息队列进行异步通信。

## 资料不足或不确定点
- 缺少支付服务的具体实现文档。
- 无法确认消息队列的具体技术选型。
"""
    
    result_marked, downgrade_marked = rewriter.process_answer(
        answer_content=answer_correctly_marked,
        citations=citations_valid,
        material_health_score=80,
        original_confidence="high",
    )
    
    print(f"  inference_marked: {result_marked.inference_marked}")
    print(f"  unknowns_declared: {result_marked.unknowns_declared}")
    print(f"  inferred_claims_count: {result_marked.inferred_claims_count}")
    print(f"  unknown_claims_count: {result_marked.unknown_claims_count}")
    print(f"  needs_revision: {result_marked.needs_revision}")
    
    if result_marked.inference_marked and result_marked.unknowns_declared:
        test_results.append(("区分事实/推断/未知", "PASS"))
        print("  [OK] 正确识别了推断和未知标记")
    else:
        test_results.append(("区分事实/推断/未知", "FAIL"))
        hallucination_risks.append("推断和未知标记未被正确识别")
    
    # ========================================
    # 测试 5: material_health_score 为 None 的情况
    # ========================================
    print("\n" + "=" * 70)
    print("测试 5: material_health_score 为 None（项目暂无健康度报告）")
    print("=" * 70)
    
    result_none_health, downgrade_none = rewriter.process_answer(
        answer_content=normal_answer,
        citations=citations_valid,
        material_health_score=None,
        original_confidence="high",
    )
    
    print(f"  material_health_score: None")
    print(f"  is_health_low: {result_none_health.is_health_low}")
    print(f"  material_health_warning_included: {result_none_health.material_health_warning_included}")
    print(f"  needs_revision: {result_none_health.needs_revision}")
    
    # 当 health_score 为 None 时，is_health_low 应为 False
    # 但回答中应包含警告提示资料健康度未评估
    if not result_none_health.is_health_low:
        test_results.append(("None 健康度不视为低健康度", "PASS"))
        print("  [OK] 健康度为 None 时不视为低健康度")
    else:
        test_results.append(("None 健康度不视为低健康度", "FAIL"))
        hallucination_risks.append("None 健康度被错误视为低健康度")
    
    # ========================================
    # 输出测试结果汇总
    # ========================================
    print("\n" + "=" * 70)
    print("QA 测试结果汇总")
    print("=" * 70)
    
    passed = 0
    failed = 0
    for name, status in test_results:
        if status == "PASS":
            print(f"  [PASS] {name}")
            passed += 1
        else:
            print(f"  [FAIL] {name}")
            failed += 1
    
    print(f"\n  总计: {passed} 通过, {failed} 失败")
    
    # ========================================
    # 输出发现的幻觉风险
    # ========================================
    print("\n" + "=" * 70)
    print("发现的幻觉风险")
    print("=" * 70)
    
    if hallucination_risks:
        for risk in hallucination_risks:
            print(f"  [RISK] {risk}")
    else:
        print("  未发现明显的幻觉风险")
    
    # ========================================
    # 已修复的问题
    # ========================================
    print("\n" + "=" * 70)
    print("已修复的问题")
    print("=" * 70)
    
    fixed = [
        "GuardrailChecker.material_health_threshold 属性缺失 Bug 已修复",
        "RAGGenerationService.generate_async 已支持传入 material_health_score",
        "chat.py 已集成 get_latest_report 获取项目健康度评分",
    ]
    
    for item in fixed:
        print(f"  [FIXED] {item}")
        fixed_issues.append(item)
    
    # ========================================
    # 未修复的问题
    # ========================================
    print("\n" + "=" * 70)
    print("未修复的问题（需注意）")
    print("=" * 70)
    
    unfixed = [
        "Guardrail 检查器依赖关键词匹配，语义检测能力有限",
        "LLM 生成时的幻觉预防依赖 Prompt，没有运行时强制验证",
    ]
    
    for item in unfixed:
        print(f"  [UNFIXED] {item}")
        unfixed_issues.append(item)
    
    # ========================================
    # 下一阶段建议
    # ========================================
    print("\n" + "=" * 70)
    print("下一阶段建议")
    print("=" * 70)
    
    recommendations = [
        "1. 本次已完成: material_health_score 集成到 RAG 问答流程",
        "2. 建议: 增强 Guardrail 检查器的语义匹配能力",
        "3. 建议: 添加 LLM 输出二次验证机制",
        "4. 建议: 完善测试用例覆盖更多边界情况",
    ]
    
    for rec in recommendations:
        print(f"  {rec}")
    
    return test_results, hallucination_risks, fixed_issues, unfixed_issues, recommendations


if __name__ == "__main__":
    run_tests()
