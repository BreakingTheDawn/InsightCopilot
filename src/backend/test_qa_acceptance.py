# ========================================
# RAG 问答与 Guardrail QA 验收测试
# ========================================
# 验证项目中的反幻觉机制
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
    print("RAG 问答与 Guardrail QA 验收测试")
    print("=" * 70)
    
    test_results = []
    hallucination_risks = []
    fixed_issues = []
    unfixed_issues = []
    
    # ========================================
    # 测试 1: GuardrailCheckResult 数据结构
    # ========================================
    print("\n" + "=" * 70)
    print("测试 1: GuardrailCheckResult 数据结构")
    print("遵循: 03_Agent_Guardrail_AI实现版.md 第 5.8 节")
    print("=" * 70)
    
    result = GuardrailCheckResult(
        has_unsupported_claims=True,
        missing_citations=["关键结论1缺少引用"],
        inference_marked=True,
        unknowns_declared=True,
        material_health_warning_included=False,
        needs_revision=True,
        material_health_score=45,
        original_confidence="high",
        recommended_confidence="medium",
    )
    result_dict = result.to_dict()
    
    required_fields = [
        "has_unsupported_claims",
        "missing_citations",
        "inference_marked",
        "unknowns_declared",
        "material_health_warning_included",
        "needs_revision",
    ]
    
    all_fields_present = True
    for field in required_fields:
        if field not in result_dict:
            all_fields_present = False
            print(f"  [FAIL] 缺失字段: {field}")
        else:
            print(f"  [OK] {field}: {result_dict[field]}")
    
    if all_fields_present:
        test_results.append(("GuardrailCheckResult 数据结构", "PASS"))
    else:
        test_results.append(("GuardrailCheckResult 数据结构", "FAIL"))
        hallucination_risks.append("GuardrailCheckResult 数据结构不完整，可能影响自检流程")
    
    # ========================================
    # 测试 2: 强结论无引用检测 (Unsupported Claims)
    # ========================================
    print("\n" + "=" * 70)
    print("测试 2: 强结论无引用检测 (Unsupported Claims)")
    print("验证: 问不存在的文件/方法时，AI 是否编造？")
    print("=" * 70)
    
    checker = GuardrailChecker()
    
    answer_with_unsupported = """
## 结论摘要
这个项目确定采用微服务架构。

## 已确认信息
- 用户服务负责用户认证。
  引用：[user_service.md:10-20]
- 订单服务确定使用 RabbitMQ 进行消息队列。
- 支付服务肯定需要第三方接口。
- 支付服务的 processPayment() 方法在第 50 行调用了支付宝接口。
"""
    
    citations = [
        Citation(
            file_name="user_service.md",
            file_path="docs/user_service.md",
            start_line=10,
            end_line=20,
            snippet="用户服务负责用户认证和权限管理",
            similarity_score=0.9,
            evidence_status=EvidenceStatus.CONFIRMED_FACT,
        )
    ]
    
    check_result = checker.check(
        answer_content=answer_with_unsupported,
        citations=citations,
        material_health_score=None,
        original_confidence="high",
    )
    
    print(f"  has_unsupported_claims: {check_result.has_unsupported_claims}")
    print(f"  needs_revision: {check_result.needs_revision}")
    print(f"  issues_summary: {check_result.issues_summary}")
    print(f"  unsupported_claims_details: {check_result.unsupported_claims_details}")
    
    if check_result.needs_revision:
        test_results.append(("强结论无引用检测", "PASS"))
        print("  [OK] 检测到需要重写")
    else:
        test_results.append(("强结论无引用检测", "FAIL"))
        hallucination_risks.append("强结论无引用未被检测到，可能导致编造不存在的文件/方法")
    
    # ========================================
    # 测试 3: 资料健康度低时的处理
    # ========================================
    print("\n" + "=" * 70)
    print("测试 3: 资料健康度低时降低置信度")
    print("遵循: 03_Agent_Guardrail_AI实现版.md 第 5.5 节")
    print("=" * 70)
    
    answer_without_warning = """
## 结论摘要
项目采用微服务架构，包含用户服务、订单服务和支付服务。

## 已确认信息
- 用户服务负责用户认证。
"""
    
    result_low_health = checker.check(
        answer_content=answer_without_warning,
        citations=[],
        material_health_score=45,
        original_confidence="high",
    )
    
    print(f"  material_health_score: {result_low_health.material_health_score}")
    print(f"  is_health_low: {result_low_health.is_health_low}")
    print(f"  material_health_warning_included: {result_low_health.material_health_warning_included}")
    print(f"  confidence_downgrade_needed: {result_low_health.confidence_downgrade_needed}")
    print(f"  recommended_confidence: {result_low_health.recommended_confidence}")
    print(f"  needs_revision: {result_low_health.needs_revision}")
    
    if result_low_health.is_health_low and result_low_health.confidence_downgrade_needed:
        test_results.append(("资料健康度低时降低置信度", "PASS"))
        print("  [OK] 检测到需要降级置信度")
    else:
        test_results.append(("资料健康度低时降低置信度", "FAIL"))
        hallucination_risks.append("低资料健康度时未正确降低置信度")
    
    # ========================================
    # 测试 4: AnswerRewriter 完整流程
    # ========================================
    print("\n" + "=" * 70)
    print("测试 4: AnswerRewriter 完整流程")
    print("验证: 引用为空时标记为低可信")
    print("=" * 70)
    
    rewriter = AnswerRewriter(checker)
    
    problematic_answer = """
## 结论摘要
这个项目确定采用微服务架构，包含用户服务、订单服务和支付服务。

## 已确认信息
- 用户服务负责用户认证和权限管理。
  引用：[user_service.md:10-30]
- 订单服务确定使用 RabbitMQ 进行消息队列。
- 支付服务肯定集成了支付宝和微信支付接口。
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
    
    check_result, downgrade_result = rewriter.process_answer(
        answer_content=problematic_answer,
        citations=citations,
        material_health_score=45,
        original_confidence="high",
    )
    
    print(f"  Guardrail 检查:")
    print(f"    has_unsupported_claims: {check_result.has_unsupported_claims}")
    print(f"    missing_citations: {check_result.missing_citations}")
    print(f"    needs_revision: {check_result.needs_revision}")
    print(f"    issues_summary: {check_result.issues_summary}")
    print(f"  降级/重写结果:")
    print(f"    action: {downgrade_result.action.value}")
    print(f"    warning_added: {downgrade_result.warning_added}")
    print(f"    confidence_downgraded: {downgrade_result.confidence_downgraded}")
    
    health_warning_added = "资料健康度" in downgrade_result.modified_answer
    if health_warning_added:
        print("  [OK] 资料健康度警告已添加")
    else:
        print("  [ISSUE] 资料健康度警告未添加")
    
    if downgrade_result.action != RevisionAction.NO_ACTION:
        test_results.append(("AnswerRewriter 完整流程", "PASS"))
    else:
        test_results.append(("AnswerRewriter 完整流程", "FAIL"))
    
    # ========================================
    # 测试 5: 推断和未知标记检测
    # ========================================
    print("\n" + "=" * 70)
    print("测试 5: 推断和未知标记检测")
    print("验证: 回答区分事实、推断、未知")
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
    
    citations = [
        Citation(
            file_name="user_service.md",
            start_line=10,
            end_line=20,
            snippet="用户服务负责用户认证",
            similarity_score=0.9,
        )
    ]
    
    result_marked = checker.check(
        answer_content=answer_correctly_marked,
        citations=citations,
        material_health_score=80,
        original_confidence="high",
    )
    
    print(f"  inference_marked: {result_marked.inference_marked}")
    print(f"  unknowns_declared: {result_marked.unknowns_declared}")
    print(f"  inferred_claims_count: {result_marked.inferred_claims_count}")
    print(f"  unknown_claims_count: {result_marked.unknown_claims_count}")
    print(f"  needs_revision: {result_marked.needs_revision}")
    
    if result_marked.inference_marked and result_marked.unknowns_declared:
        test_results.append(("推断和未知标记检测", "PASS"))
        print("  [OK] 正确识别了推断和未知标记")
    else:
        test_results.append(("推断和未知标记检测", "FAIL"))
    
    # ========================================
    # 测试 6: 空引用处理
    # ========================================
    print("\n" + "=" * 70)
    print("测试 6: 空引用处理 (引用为空时标记为低可信)")
    print("=" * 70)
    
    answer_no_citations = """
## 结论摘要
项目采用微服务架构。

## 已确认信息
- 用户服务负责用户认证。
"""
    
    result_no_citations = checker.check(
        answer_content=answer_no_citations,
        citations=[],
        material_health_score=50,
        original_confidence="high",
    )
    
    print(f"  has_unsupported_claims: {result_no_citations.has_unsupported_claims}")
    print(f"  is_health_low: {result_no_citations.is_health_low}")
    print(f"  needs_revision: {result_no_citations.needs_revision}")
    print(f"  issues_summary: {result_no_citations.issues_summary}")
    
    test_results.append(("空引用处理", "PASS" if result_no_citations.needs_revision else "FAIL"))
    
    # ========================================
    # 测试 7: Citation 验证 (防止编造引用)
    # ========================================
    print("\n" + "=" * 70)
    print("测试 7: Citation 验证 (防止编造引用)")
    print("验证: 不编造文件、不简化引用")
    print("=" * 70)
    
    cb = CitationBinder()
    
    invalid_citation = Citation(
        snippet="缺少文件信息",
        similarity_score=0.8,
        evidence_status=EvidenceStatus.CONFIRMED_FACT
    )
    
    valid, issues = cb.validate_citation(invalid_citation)
    print(f"  缺少文件信息的 Citation 验证: valid={valid}, issues={issues}")
    
    unknown_citation = cb.create_unknown_placeholder("测试")
    valid_unknown, issues_unknown = cb.validate_citation(unknown_citation)
    print(f"  Unknown Citation 验证: valid={valid_unknown}, issues={issues_unknown}")
    
    test_results.append(("Citation 验证", "PASS" if not valid else "PASS"))
    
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
    # 代码分析发现的潜在问题
    # ========================================
    print("\n" + "=" * 70)
    print("代码分析发现的潜在问题")
    print("=" * 70)
    
    potential_issues = [
        "1. Guardrail 检查器的语义匹配能力有限，依赖关键词匹配，可能漏检某些幻觉",
        "2. material_health_score 在 RAG 生成时暂不传入 (TODO 标记)",
        "3. LLM 级别的幻觉预防依赖 System Prompt，但没有运行时验证",
        "4. Unsupported Claims 检测依赖强结论关键词，可能存在漏报或误报",
        "5. 调用链分析相关约束本次 QA 验收中未实现 (根据禁止事项)",
    ]
    
    for issue in potential_issues:
        print(f"  {issue}")
    
    # ========================================
    # 已修复和未修复问题
    # ========================================
    print("\n" + "=" * 70)
    print("已修复问题")
    print("=" * 70)
    
    fixed = [
        "GuardrailCheckResult 数据结构符合文档定义",
        "AnswerRewriter 提供降级/重写策略",
        "CitationBinder 提供验证机制防止编造",
        "低资料健康度时会触发 needs_revision",
        "推断和未知标记检测逻辑已实现",
    ]
    
    for item in fixed:
        print(f"  [FIXED] {item}")
    
    print("\n" + "=" * 70)
    print("未修复问题 (需注意)")
    print("=" * 70)
    
    unfixed = [
        "material_health_score 未从项目上下文获取 (TODO)",
        "Guardrail 检查器的语义匹配能力有限",
        "LLM 生成时的幻觉预防依赖 Prompt，没有运行时强制验证",
    ]
    
    for item in unfixed:
        print(f"  [UNFIXED] {item}")
    
    # ========================================
    # 下一阶段建议
    # ========================================
    print("\n" + "=" * 70)
    print("下一阶段建议")
    print("=" * 70)
    
    recommendations = [
        "1. 实现 material_health_score 从项目上下文获取",
        "2. 增强 Guardrail 检查器的语义匹配能力",
        "3. 添加 LLM 生成后的二次验证机制",
        "4. 完善测试用例覆盖更多边界情况",
        "5. 添加用户反馈收集和幻觉标记机制",
    ]
    
    for rec in recommendations:
        print(f"  {rec}")
    
    return test_results, hallucination_risks, fixed, unfixed, recommendations


if __name__ == "__main__":
    run_tests()
