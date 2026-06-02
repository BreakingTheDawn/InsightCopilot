// ========================================
// Project Insight Copilot v0.2
// 风险与交接检查结果展示组件
// ========================================
// 展示风险与交接检查的结构化分析结果
// 包含：风险提示卡片、待验证问题、交接检查清单
// 遵循 Guardrail 规范，高风险必须有证据，否则标记为待验证
// ========================================

"use client";

import { useState, useCallback, useMemo } from "react";
import {
  RiskHandoverOutput,
  RiskItem,
  VerificationQuestion,
  HandoverChecklistItem,
  RiskType,
  SeverityLevel,
  RiskEvidenceLevel,
  RISK_TYPE_LABELS,
  SEVERITY_LABELS,
  PROBABILITY_LABELS,
  RISK_EVIDENCE_LABELS,
  CHECKLIST_STATUS_LABELS,
  CHECKLIST_CATEGORY_LABELS,
  CONFIDENCE_LABELS,
  CitationItem,
} from "@/types";
import { CitationList } from "@/components/CitationList";
import {
  downloadTextFile,
} from "@/utils/markdown";

// ========================================
// 类型定义
// ========================================

interface RiskHandoverResultProps {
  /**
   * 风险与交接检查输出数据
   */
  output: RiskHandoverOutput;
  /**
   * 引用来源列表
   */
  citations?: CitationItem[] | null;
  /**
   * 关闭回调
   */
  onClose?: () => void;
}

// 筛选条件类型
interface RiskFilters {
  riskType: RiskType | "all";
  severity: SeverityLevel | "all";
  evidenceLevel: RiskEvidenceLevel | "all";
  onlyNeedsVerification: boolean;
}

// ========================================
// 内容区块标题组件
// ========================================

function SectionTitle({
  icon,
  title,
  count,
  iconBgColor = "bg-red-50",
  iconColor = "text-red-600",
}: {
  icon: React.ReactNode;
  title: string;
  count?: number;
  iconBgColor?: string;
  iconColor?: string;
}) {
  return (
    <div className="flex items-center gap-2 mb-4">
      <div className={`p-1.5 ${iconBgColor} rounded-lg ${iconColor}`}>
        {icon}
      </div>
      <h3 className="text-base font-semibold text-gray-900">
        {title}
      </h3>
      {count !== undefined && (
        <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded-full">
          {count} 项
        </span>
      )}
    </div>
  );
}

// ========================================
// 引用指示器组件
// ========================================

function CitationIndicator({ index }: { index?: number }) {
  if (index === undefined || index === null) {
    return null;
  }

  return (
    <sup className="inline-flex items-center justify-center w-4 h-4 text-[10px] font-medium bg-blue-100 text-blue-700 rounded-full ml-0.5">
      {index + 1}
    </sup>
  );
}

// ========================================
// 标签组件
// ========================================

function Badge({
  label,
  color,
  bgColor,
  className = "",
}: {
  label: string;
  color: string;
  bgColor: string;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium ${bgColor} ${color} ${className}`}
    >
      {label}
    </span>
  );
}

// ========================================
// 筛选器组件
// ========================================

function RiskFiltersBar({
  filters,
  onFiltersChange,
  totalCount,
  filteredCount,
}: {
  filters: RiskFilters;
  onFiltersChange: (filters: RiskFilters) => void;
  totalCount: number;
  filteredCount: number;
}) {
  const handleFilterChange = (key: keyof RiskFilters, value: string | boolean) => {
    onFiltersChange({
      ...filters,
      [key]: value,
    });
  };

  const handleReset = () => {
    onFiltersChange({
      riskType: "all",
      severity: "all",
      evidenceLevel: "all",
      onlyNeedsVerification: false,
    });
  };

  const hasActiveFilters =
    filters.riskType !== "all" ||
    filters.severity !== "all" ||
    filters.evidenceLevel !== "all" ||
    filters.onlyNeedsVerification;

  return (
    <div className="mb-4 p-4 bg-gray-50 rounded-lg border border-gray-200">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <svg
            className="w-4 h-4 text-gray-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
            />
          </svg>
          <span className="text-sm font-medium text-gray-700">筛选风险</span>
          {hasActiveFilters && (
            <span className="text-xs text-blue-600">
              显示 {filteredCount}/{totalCount} 项
            </span>
          )}
        </div>
        {hasActiveFilters && (
          <button
            onClick={handleReset}
            className="text-xs text-gray-500 hover:text-gray-700 hover:bg-gray-200 px-2 py-1 rounded transition-colors"
          >
            重置筛选
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-3">
        {/* 风险类型筛选 */}
        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-600 whitespace-nowrap">类型：</label>
          <select
            value={filters.riskType}
            onChange={(e) => handleFilterChange("riskType", e.target.value)}
            className="text-xs border border-gray-300 rounded px-2 py-1 bg-white focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="all">全部</option>
            {Object.entries(RISK_TYPE_LABELS).map(([value, config]) => (
              <option key={value} value={value}>
                {config.label}
              </option>
            ))}
          </select>
        </div>

        {/* 严重程度筛选 */}
        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-600 whitespace-nowrap">严重程度：</label>
          <select
            value={filters.severity}
            onChange={(e) => handleFilterChange("severity", e.target.value)}
            className="text-xs border border-gray-300 rounded px-2 py-1 bg-white focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="all">全部</option>
            {Object.entries(SEVERITY_LABELS).map(([value, config]) => (
              <option key={value} value={value}>
                {config.label}
              </option>
            ))}
          </select>
        </div>

        {/* 证据等级筛选 */}
        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-600 whitespace-nowrap">证据等级：</label>
          <select
            value={filters.evidenceLevel}
            onChange={(e) => handleFilterChange("evidenceLevel", e.target.value)}
            className="text-xs border border-gray-300 rounded px-2 py-1 bg-white focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="all">全部</option>
            {Object.entries(RISK_EVIDENCE_LABELS).map(([value, config]) => (
              <option key={value} value={value}>
                {config.label}
              </option>
            ))}
          </select>
        </div>

        {/* 仅显示待验证 */}
        <label className="flex items-center gap-1.5 cursor-pointer">
          <input
            type="checkbox"
            checked={filters.onlyNeedsVerification}
            onChange={(e) => handleFilterChange("onlyNeedsVerification", e.target.checked)}
            className="w-3.5 h-3.5 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
          />
          <span className="text-xs text-gray-600 whitespace-nowrap">仅显示待验证</span>
        </label>
      </div>
    </div>
  );
}

// ========================================
// 风险卡片组件（支持展开/收起）
// ========================================

function RiskCard({
  risk,
  citations,
  isExpanded,
  onToggleExpand,
}: {
  risk: RiskItem;
  citations?: CitationItem[] | null;
  isExpanded: boolean;
  onToggleExpand: () => void;
}) {
  const riskTypeConfig = RISK_TYPE_LABELS[risk.risk_type];
  const severityConfig = SEVERITY_LABELS[risk.severity];
  const probabilityConfig = PROBABILITY_LABELS[risk.probability];
  const evidenceConfig = RISK_EVIDENCE_LABELS[risk.evidence_level];

  // 高风险且需要验证的边框样式
  const cardBorderClass = risk.needs_verification
    ? "border-orange-300 bg-orange-50/30"
    : "border-gray-200";

  return (
    <div className={`rounded-lg border ${cardBorderClass} hover:shadow-md transition-shadow overflow-hidden`}>
      {/* 卡片头部 - 始终可见 */}
      <div
        className="p-4 cursor-pointer"
        onClick={onToggleExpand}
      >
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <h4 className="text-sm font-semibold text-gray-900 flex items-center gap-2">
              {risk.name}
              {risk.needs_verification && (
                <span className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-orange-100 text-orange-700">
                  ⚠️ 待验证
                </span>
              )}
            </h4>
            <div className="flex flex-wrap gap-1.5 mt-2">
              <Badge
                label={riskTypeConfig.label}
                color={riskTypeConfig.color}
                bgColor={riskTypeConfig.bgColor}
              />
              <Badge
                label={`严重: ${severityConfig.label}`}
                color={severityConfig.color}
                bgColor={severityConfig.bgColor}
              />
              <Badge
                label={`概率: ${probabilityConfig.label}`}
                color={probabilityConfig.color}
                bgColor={probabilityConfig.bgColor}
              />
              <Badge
                label={evidenceConfig.label}
                color={evidenceConfig.color}
                bgColor={evidenceConfig.bgColor}
              />
            </div>
          </div>

          {/* 展开/收起箭头 */}
          <div className="ml-2 flex-shrink-0">
            <svg
              className={`w-5 h-5 text-gray-400 transition-transform duration-200 ${isExpanded ? 'rotate-180' : ''}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 9l-7 7-7-7"
              />
            </svg>
          </div>
        </div>
      </div>

      {/* 卡片详情 - 展开时显示 */}
      {isExpanded && (
        <div className="px-4 pb-4 border-t border-gray-100 pt-3">
          <div className="space-y-3">
            {/* 影响范围 */}
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">影响范围</p>
              <p className="text-sm text-gray-700">{risk.impact_scope}</p>
            </div>

            {/* 依据来源 */}
            {risk.evidence_sources.length > 0 && (
              <div>
                <p className="text-xs font-medium text-gray-500 mb-1">依据来源</p>
                <ul className="text-sm text-gray-600 space-y-1">
                  {risk.evidence_sources.slice(0, 3).map((source, idx) => (
                    <li key={idx} className="flex items-start gap-1.5">
                      <span className="text-gray-400 mt-0.5">•</span>
                      <span className="line-clamp-2">{source}</span>
                    </li>
                  ))}
                  {risk.evidence_sources.length > 3 && (
                    <li className="text-xs text-gray-400">
                      还有 {risk.evidence_sources.length - 3} 条依据...
                    </li>
                  )}
                </ul>
              </div>
            )}

            {/* 验证方式 */}
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">验证方式</p>
              <p className="text-sm text-gray-700">{risk.verification_method}</p>
            </div>

            {/* 建议方向 */}
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">建议方向</p>
              <p className="text-sm text-gray-700">{risk.suggestion}</p>
            </div>

            {/* 引用 */}
            {risk.citation_refs.length > 0 && citations && (
              <div className="flex flex-wrap gap-1 pt-2 border-t border-gray-100">
                {risk.citation_refs.map((refIdx) => (
                  <CitationIndicator key={refIdx} index={refIdx} />
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ========================================
// 待验证问题卡片组件
// ========================================

function VerificationQuestionCard({
  question,
  priorityConfig,
  citations,
}: {
  question: VerificationQuestion;
  priorityConfig: { label: string; color: string; bgColor: string };
  citations?: CitationItem[] | null;
}) {
  return (
    <div className="p-4 rounded-lg border border-gray-200 hover:shadow-md transition-shadow">
      <div className="flex items-start gap-3">
        <div className="text-xl text-yellow-500">❓</div>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <h4 className="text-sm font-semibold text-gray-900 flex-1">
              {question.question}
            </h4>
            <Badge
              label={priorityConfig.label}
              color={priorityConfig.color}
              bgColor={priorityConfig.bgColor}
            />
          </div>
          
          <p className="text-sm text-gray-600 mb-2">{question.reason}</p>
          
          {question.related_risk && (
            <p className="text-xs text-gray-500">
              相关风险：{question.related_risk}
            </p>
          )}

          {/* 引用 */}
          {question.citation_refs.length > 0 && citations && (
            <div className="flex flex-wrap gap-1 pt-2 mt-2 border-t border-gray-100">
              {question.citation_refs.map((refIdx) => (
                <CitationIndicator key={refIdx} index={refIdx} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ========================================
// 检查清单项组件（支持勾选）
// ========================================

function ChecklistItemRow({
  item,
  isChecked,
  onToggleCheck,
  citations,
}: {
  item: HandoverChecklistItem;
  isChecked: boolean;
  onToggleCheck: () => void;
  citations?: CitationItem[] | null;
}) {
  const statusConfig = CHECKLIST_STATUS_LABELS[item.status];
  const categoryConfig = CHECKLIST_CATEGORY_LABELS[item.category] || {
    label: item.category,
    icon: "📋",
  };

  return (
    <div className={`p-3 rounded-lg border transition-colors ${
      isChecked
        ? "border-green-300 bg-green-50/50"
        : "border-gray-200 hover:bg-gray-50"
    }`}>
      <div className="flex items-start gap-3">
        {/* 勾选框 */}
        <div className="pt-0.5">
          <input
            type="checkbox"
            checked={isChecked}
            onChange={onToggleCheck}
            className="w-4 h-4 text-green-600 border-gray-300 rounded focus:ring-green-500 cursor-pointer"
          />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <h4 className={`text-sm font-medium truncate ${
              isChecked ? "text-gray-500 line-through" : "text-gray-900"
            }`}>
              {item.item_name}
            </h4>
            <Badge
              label={statusConfig.label}
              color={statusConfig.color}
              bgColor={statusConfig.bgColor}
            />
            <span className="text-xs text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded">
              {categoryConfig.label}
            </span>
          </div>
          
          <p className={`text-xs ${
            isChecked ? "text-gray-400" : "text-gray-600"
          } mb-1`}>
            {item.description}
          </p>
          
          <p className={`text-xs ${
            isChecked ? "text-gray-400" : "text-gray-500"
          }`}>
            <span className="font-medium">验证：</span>
            {item.verification_method}
          </p>

          {/* 引用 */}
          {item.citation_refs.length > 0 && citations && (
            <div className="flex flex-wrap gap-1 pt-1 mt-1">
              {item.citation_refs.map((refIdx) => (
                <CitationIndicator key={refIdx} index={refIdx} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ========================================
// 主组件
// ========================================

export function RiskHandoverResult({
  output,
  citations,
  onClose,
}: RiskHandoverResultProps) {
  // 状态管理
  const [showCitations, setShowCitations] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [activeTab, setActiveTab] = useState<"risks" | "questions" | "checklist">("risks");

  // 风险筛选状态
  const [riskFilters, setRiskFilters] = useState<RiskFilters>({
    riskType: "all",
    severity: "all",
    evidenceLevel: "all",
    onlyNeedsVerification: false,
  });

  // 风险卡片展开状态
  const [expandedRisks, setExpandedRisks] = useState<Set<number>>(() => {
    // 默认展开所有高风险
    const highRiskIndices = new Set<number>();
    output.risks.forEach((risk, idx) => {
      if (risk.severity === "high") {
        highRiskIndices.add(idx);
      }
    });
    return highRiskIndices;
  });

  // 检查清单勾选状态（本地状态，不持久化）
  const [checkedItems, setCheckedItems] = useState<Set<string>>(new Set());

  // 配置
  const confidenceConfig = CONFIDENCE_LABELS[output.confidence_level];

  // 筛选后的风险列表
  const filteredRisks = useMemo(() => {
    return output.risks.filter((risk) => {
      if (riskFilters.riskType !== "all" && risk.risk_type !== riskFilters.riskType) {
        return false;
      }
      if (riskFilters.severity !== "all" && risk.severity !== riskFilters.severity) {
        return false;
      }
      if (riskFilters.evidenceLevel !== "all" && risk.evidence_level !== riskFilters.evidenceLevel) {
        return false;
      }
      if (riskFilters.onlyNeedsVerification && !risk.needs_verification) {
        return false;
      }
      return true;
    });
  }, [output.risks, riskFilters]);

  // 按严重程度排序风险
  const sortedRisks = useMemo(() => {
    return [...filteredRisks].sort((a, b) => {
      const severityOrder = { high: 0, medium: 1, low: 2 };
      return severityOrder[a.severity] - severityOrder[b.severity];
    });
  }, [filteredRisks]);

  // 按优先级排序待验证问题
  const sortedQuestions = useMemo(() => {
    return [...output.verification_questions].sort((a, b) => {
      const priorityOrder = { high: 0, medium: 1, low: 2 };
      return priorityOrder[a.priority] - priorityOrder[b.priority];
    });
  }, [output.verification_questions]);

  // 按分类分组检查清单
  const groupedChecklist = useMemo(() => {
    return output.handover_checklist.reduce((acc, item) => {
      if (!acc[item.category]) {
        acc[item.category] = [];
      }
      acc[item.category].push(item);
      return acc;
    }, {} as Record<string, HandoverChecklistItem[]>);
  }, [output.handover_checklist]);

  // 检查清单完成进度
  const checklistProgress = useMemo(() => {
    const total = output.handover_checklist.length;
    const completed = checkedItems.size;
    return {
      total,
      completed,
      percentage: total > 0 ? Math.round((completed / total) * 100) : 0,
    };
  }, [output.handover_checklist, checkedItems]);

  // ========================================
  // 导出为 Markdown 文件
  // ========================================
  const handleExport = useCallback(() => {
    setIsExporting(true);
    try {
      const markdown = exportRiskHandoverToMarkdown(output, citations);
      const timestamp = new Date().toISOString().slice(0, 10);
      const filename = `风险与交接检查_${timestamp}.md`;
      downloadTextFile(markdown, filename);
    } catch (err) {
      console.error("导出失败:", err);
    } finally {
      setTimeout(() => setIsExporting(false), 1000);
    }
  }, [output, citations]);

  // ========================================
  // 切换风险卡片展开状态
  // ========================================
  const toggleRiskExpand = useCallback((index: number) => {
    setExpandedRisks((prev) => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  }, []);

  // ========================================
  // 展开/收起所有风险卡片
  // ========================================
  const expandAllRisks = useCallback(() => {
    setExpandedRisks(new Set(sortedRisks.map((_, idx) => idx)));
  }, [sortedRisks]);

  const collapseAllRisks = useCallback(() => {
    setExpandedRisks(new Set());
  }, []);

  // ========================================
  // 切换检查清单项勾选状态
  // ========================================
  const toggleCheckItem = useCallback((itemName: string) => {
    setCheckedItems((prev) => {
      const next = new Set(prev);
      if (next.has(itemName)) {
        next.delete(itemName);
      } else {
        next.add(itemName);
      }
      return next;
    });
  }, []);

  // ========================================
  // Tab 配置
  // ========================================
  const tabs = [
    {
      key: "risks" as const,
      label: "风险提示",
      icon: "⚠️",
      count: output.risks.length,
    },
    {
      key: "questions" as const,
      label: "待验证问题",
      icon: "❓",
      count: output.verification_questions.length,
    },
    {
      key: "checklist" as const,
      label: "交接检查清单",
      icon: "✅",
      count: output.handover_checklist.length,
    },
  ];

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      {/* ======================================== */}
      {/* 头部：标题和可信度提示 */}
      {/* ======================================== */}
      <div className="p-6 border-b border-gray-100 bg-gradient-to-r from-red-50 to-orange-50">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-red-600 rounded-lg">
                <svg
                  className="w-5 h-5 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                  />
                </svg>
              </div>
              <h2 className="text-xl font-bold text-gray-900">
                风险与交接检查
              </h2>
              {confidenceConfig && (
                <span
                  className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${confidenceConfig.bgColor} ${confidenceConfig.color}`}
                >
                  {confidenceConfig.label}
                </span>
              )}
            </div>

            {/* 统计信息 */}
            <div className="flex flex-wrap gap-4 text-sm text-gray-600">
              <span className="flex items-center gap-1.5">
                <span className="text-red-600 font-semibold">
                  {output.risks.filter((r) => r.severity === "high").length}
                </span>
                高风险
              </span>
              <span className="flex items-center gap-1.5">
                <span className="text-orange-600 font-semibold">
                  {output.risks.filter((r) => r.severity === "medium").length}
                </span>
                中风险
              </span>
              <span className="flex items-center gap-1.5">
                <span className="text-green-600 font-semibold">
                  {output.risks.filter((r) => r.severity === "low").length}
                </span>
                低风险
              </span>
              <span className="flex items-center gap-1.5">
                <span className="text-blue-600 font-semibold">
                  {output.verification_questions.length}
                </span>
                待验证问题
              </span>
              {output.material_health_score !== null &&
                output.material_health_score !== undefined && (
                  <span className="flex items-center gap-1.5">
                    资料健康度：
                    <span
                      className={`font-semibold ${
                        output.material_health_score >= 80
                          ? "text-green-600"
                          : output.material_health_score >= 50
                          ? "text-yellow-600"
                          : "text-red-600"
                      }`}
                    >
                      {output.material_health_score}
                    </span>
                  </span>
                )}
            </div>
          </div>

          {/* 操作按钮 */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowCitations(!showCitations)}
              className="px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
            >
              📚 引用 ({citations?.length || 0})
            </button>
            <button
              onClick={handleExport}
              disabled={isExporting}
              className="px-3 py-1.5 text-sm text-blue-600 hover:text-blue-700 hover:bg-blue-50 rounded-lg transition-colors disabled:opacity-50"
            >
              {isExporting ? "导出中..." : "📥 导出"}
            </button>
            {onClose && (
              <button
                onClick={onClose}
                className="p-1.5 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <svg
                  className="w-5 h-5"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            )}
          </div>
        </div>

        {/* 健康度警告 */}
        {output.has_health_warning && output.health_warning_message && (
          <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
            <div className="flex items-start gap-2">
              <span className="text-yellow-500">⚠️</span>
              <p className="text-sm text-yellow-800">
                {output.health_warning_message}
              </p>
            </div>
          </div>
        )}
      </div>

      {/* ======================================== */}
      {/* Tab 导航 */}
      {/* ======================================== */}
      <div className="border-b border-gray-200">
        <div className="flex">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === tab.key
                  ? "text-red-600 border-red-600 bg-red-50/50"
                  : "text-gray-500 border-transparent hover:text-gray-700 hover:bg-gray-50"
              }`}
            >
              <span>{tab.icon}</span>
              <span>{tab.label}</span>
              <span
                className={`text-xs px-1.5 py-0.5 rounded-full ${
                  activeTab === tab.key
                    ? "bg-red-100 text-red-700"
                    : "bg-gray-100 text-gray-600"
                }`}
              >
                {tab.count}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* ======================================== */}
      {/* Tab 内容 */}
      {/* ======================================== */}
      <div className="p-6">
        {/* 风险提示 */}
        {activeTab === "risks" && (
          <div>
            <SectionTitle
              icon={
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                  />
                </svg>
              }
              title="风险提示"
              count={sortedRisks.length}
              iconBgColor="bg-red-50"
              iconColor="text-red-600"
            />

            {/* 筛选器 */}
            {output.risks.length > 0 && (
              <RiskFiltersBar
                filters={riskFilters}
                onFiltersChange={setRiskFilters}
                totalCount={output.risks.length}
                filteredCount={sortedRisks.length}
              />
            )}

            {/* 展开/收起所有按钮 */}
            {sortedRisks.length > 0 && (
              <div className="flex justify-end gap-2 mb-4">
                <button
                  onClick={expandAllRisks}
                  className="text-xs text-gray-500 hover:text-gray-700 hover:bg-gray-100 px-2 py-1 rounded transition-colors"
                >
                  展开全部
                </button>
                <button
                  onClick={collapseAllRisks}
                  className="text-xs text-gray-500 hover:text-gray-700 hover:bg-gray-100 px-2 py-1 rounded transition-colors"
                >
                  收起全部
                </button>
              </div>
            )}

            {sortedRisks.length === 0 ? (
              <div className="text-center py-12 text-gray-500">
                <div className="text-4xl mb-3">
                  {output.risks.length === 0 ? "✅" : "🔍"}
                </div>
                <p className="text-sm">
                  {output.risks.length === 0
                    ? "未发现显著风险"
                    : "没有符合筛选条件的风险"}
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {sortedRisks.map((risk, idx) => (
                  <RiskCard
                    key={idx}
                    risk={risk}
                    citations={citations}
                    isExpanded={expandedRisks.has(idx)}
                    onToggleExpand={() => toggleRiskExpand(idx)}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {/* 待验证问题 */}
        {activeTab === "questions" && (
          <div>
            <SectionTitle
              icon={
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                </svg>
              }
              title="待验证问题"
              count={sortedQuestions.length}
              iconBgColor="bg-yellow-50"
              iconColor="text-yellow-600"
            />

            {sortedQuestions.length === 0 ? (
              <div className="text-center py-12 text-gray-500">
                <div className="text-4xl mb-3">✅</div>
                <p className="text-sm">没有需要验证的问题</p>
              </div>
            ) : (
              <div className="space-y-4">
                {sortedQuestions.map((question, idx) => {
                  const priorityConfig =
                    SEVERITY_LABELS[question.priority as keyof typeof SEVERITY_LABELS];
                  return (
                    <VerificationQuestionCard
                      key={idx}
                      question={question}
                      priorityConfig={priorityConfig}
                      citations={citations}
                    />
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* 交接检查清单 */}
        {activeTab === "checklist" && (
          <div>
            <SectionTitle
              icon={
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                </svg>
              }
              title="交接检查清单"
              count={output.handover_checklist.length}
              iconBgColor="bg-green-50"
              iconColor="text-green-600"
            />

            {/* 完成进度条 */}
            {output.handover_checklist.length > 0 && (
              <div className="mb-4 p-3 bg-gray-50 rounded-lg border border-gray-200">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">
                    检查进度
                  </span>
                  <span className="text-sm text-gray-600">
                    {checklistProgress.completed}/{checklistProgress.total} 项已完成
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-green-500 h-2 rounded-full transition-all duration-300"
                    style={{ width: `${checklistProgress.percentage}%` }}
                  />
                </div>
              </div>
            )}

            {output.handover_checklist.length === 0 ? (
              <div className="text-center py-12 text-gray-500">
                <div className="text-4xl mb-3">📋</div>
                <p className="text-sm">暂无检查清单</p>
              </div>
            ) : (
              <div className="space-y-6">
                {Object.entries(groupedChecklist).map(
                  ([category, items]) => {
                    const categoryConfig =
                      CHECKLIST_CATEGORY_LABELS[category] || {
                        label: category,
                        icon: "📋",
                      };
                    return (
                      <div key={category}>
                        <h4 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                          <span>{categoryConfig.icon}</span>
                          {categoryConfig.label}
                          <span className="text-xs font-normal text-gray-500">
                            ({items.length} 项)
                          </span>
                        </h4>
                        <div className="space-y-2">
                          {items.map((item, idx) => (
                            <ChecklistItemRow
                              key={idx}
                              item={item}
                              isChecked={checkedItems.has(item.item_name)}
                              onToggleCheck={() => toggleCheckItem(item.item_name)}
                              citations={citations}
                            />
                          ))}
                        </div>
                      </div>
                    );
                  }
                )}
              </div>
            )}
          </div>
        )}

        {/* ======================================== */}
        {/* 缺失资料和建议行动 */}
        {/* ======================================== */}
        <div className="mt-8 pt-6 border-t border-gray-200 space-y-6">
          {/* 缺失资料 */}
          {output.missing_materials.length > 0 && (
            <div>
              <SectionTitle
                icon={
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"
                    />
                  </svg>
                }
                title="缺失资料"
                count={output.missing_materials.length}
                iconBgColor="bg-orange-50"
                iconColor="text-orange-600"
              />
              <ul className="space-y-2">
                {output.missing_materials.map((material, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2 text-sm text-gray-600"
                  >
                    <span className="text-orange-500 mt-0.5">•</span>
                    <span>{material}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* 建议下一步行动 */}
          {output.suggested_next_actions.length > 0 && (
            <div>
              <SectionTitle
                icon={
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M13 10V3L4 14h7v7l9-11h-7z"
                    />
                  </svg>
                }
                title="建议下一步行动"
                count={output.suggested_next_actions.length}
                iconBgColor="bg-blue-50"
                iconColor="text-blue-600"
              />
              <ol className="space-y-2 list-decimal list-inside">
                {output.suggested_next_actions.map((action, idx) => (
                  <li key={idx} className="text-sm text-gray-600">
                    {action}
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>
      </div>

      {/* ======================================== */}
      {/* 引用来源列表 */}
      {/* ======================================== */}
      {showCitations && citations && citations.length > 0 && (
        <div className="border-t border-gray-200">
          <CitationList citations={citations} />
        </div>
      )}
    </div>
  );
}

// ========================================
// 导出为 Markdown
// ========================================

function exportRiskHandoverToMarkdown(
  output: RiskHandoverOutput,
  citations?: CitationItem[] | null
): string {
  const lines: string[] = [];

  lines.push("# 风险与交接检查报告");
  lines.push("");

  // 基本信息
  const confidenceConfig = CONFIDENCE_LABELS[output.confidence_level];
  lines.push(`- **生成时间**：${new Date().toLocaleString("zh-CN")}`);
  lines.push(`- **可信度**：${confidenceConfig?.label || output.confidence_level}`);
  if (output.material_health_score !== null && output.material_health_score !== undefined) {
    lines.push(`- **资料健康度**：${output.material_health_score}/100`);
  }
  lines.push(
    `- **风险统计**：${output.risks.filter((r) => r.severity === "high").length} 高风险 / ${output.risks.filter((r) => r.severity === "medium").length} 中风险 / ${output.risks.filter((r) => r.severity === "low").length} 低风险`
  );
  lines.push(`- **待验证问题**：${output.verification_questions.length} 个`);
  lines.push(`- **检查清单项**：${output.handover_checklist.length} 项`);
  lines.push("");

  // 健康度警告
  if (output.has_health_warning && output.health_warning_message) {
    lines.push(`> ⚠️ **健康度警告**：${output.health_warning_message}`);
    lines.push("");
  }

  // 风险提示
  lines.push("## 1. 风险提示");
  lines.push("");

  if (output.risks.length === 0) {
    lines.push("✅ 未发现显著风险");
    lines.push("");
  } else {
    output.risks.forEach((risk, idx) => {
      const severityConfig = SEVERITY_LABELS[risk.severity];
      const typeConfig = RISK_TYPE_LABELS[risk.risk_type];
      const evidenceConfig = RISK_EVIDENCE_LABELS[risk.evidence_level];
      const probabilityConfig = PROBABILITY_LABELS[risk.probability];

      lines.push(`### ${idx + 1}. ${risk.name}${risk.needs_verification ? " ⚠️ 待验证" : ""}`);
      lines.push("");
      lines.push(
        `- **类型**：${typeConfig.label} | **严重程度**：${severityConfig.label} | **发生概率**：${probabilityConfig.label} | **证据等级**：${evidenceConfig.label}`
      );
      lines.push("");
      lines.push(`**影响范围**：${risk.impact_scope}`);
      lines.push("");

      if (risk.evidence_sources.length > 0) {
        lines.push("**依据来源**：");
        risk.evidence_sources.forEach((source) => {
          lines.push(`- ${source}`);
        });
        lines.push("");
      }

      lines.push(`**验证方式**：${risk.verification_method}`);
      lines.push("");
      lines.push(`**建议方向**：${risk.suggestion}`);
      lines.push("");

      if (risk.citation_refs.length > 0 && citations) {
        lines.push("**引用**：");
        risk.citation_refs.forEach((refIdx) => {
          const citation = citations[refIdx];
          if (citation) {
            const preview = citation.content?.substring(0, 100);
            lines.push(`- [${refIdx + 1}] ${citation.file_name || "Unknown file"}${preview ? `: ${preview}...` : ""}`);
          }
        });
        lines.push("");
      }
    });
  }

  // 待验证问题
  lines.push("## 2. 待验证问题");
  lines.push("");

  if (output.verification_questions.length === 0) {
    lines.push("✅ 没有需要验证的问题");
    lines.push("");
  } else {
    output.verification_questions.forEach((q, idx) => {
      const priorityConfig = SEVERITY_LABELS[q.priority as keyof typeof SEVERITY_LABELS];
      lines.push(`### ${idx + 1}. ${q.question}`);
      lines.push("");
      lines.push(`- **优先级**：${priorityConfig?.label || q.priority}`);
      if (q.related_risk) {
        lines.push(`- **相关风险**：${q.related_risk}`);
      }
      lines.push("");
      lines.push(`**原因**：${q.reason}`);
      lines.push("");
    });
  }

  // 交接检查清单
  lines.push("## 3. 交接检查清单");
  lines.push("");

  if (output.handover_checklist.length === 0) {
    lines.push("📋 暂无检查清单");
    lines.push("");
  } else {
    const grouped = output.handover_checklist.reduce((acc, item) => {
      if (!acc[item.category]) {
        acc[item.category] = [];
      }
      acc[item.category].push(item);
      return acc;
    }, {} as Record<string, HandoverChecklistItem[]>);

    Object.entries(grouped).forEach(([category, items]) => {
      lines.push(`### ${category}`);
      lines.push("");
      items.forEach((item, idx) => {
        const statusConfig = CHECKLIST_STATUS_LABELS[item.status];
        lines.push(
          `${idx + 1}. **${item.item_name}** (${statusConfig.label})`
        );
        lines.push(`   - 说明：${item.description}`);
        lines.push(`   - 验证：${item.verification_method}`);
        lines.push("");
      });
    });
  }

  // 缺失资料
  if (output.missing_materials.length > 0) {
    lines.push("## 4. 缺失资料");
    lines.push("");
    output.missing_materials.forEach((material, idx) => {
      lines.push(`${idx + 1}. ${material}`);
    });
    lines.push("");
  }

  // 建议下一步行动
  if (output.suggested_next_actions.length > 0) {
    lines.push("## 5. 建议下一步行动");
    lines.push("");
    output.suggested_next_actions.forEach((action, idx) => {
      lines.push(`${idx + 1}. ${action}`);
    });
    lines.push("");
  }

  // 引用来源
  if (citations && citations.length > 0) {
    lines.push("## 6. 引用来源");
    lines.push("");
    citations.forEach((citation, idx) => {
      const lineRange = citation.start_line !== undefined
        ? ` (${citation.start_line}-${citation.end_line ?? citation.start_line})`
        : "";
      lines.push(`[${idx + 1}] **${citation.file_name || "Unknown file"}**${lineRange}`);
      if (citation.content) {
        lines.push(`> ${citation.content}`);
      }
      lines.push("");
    });
  }

  return lines.join("\n");
}
