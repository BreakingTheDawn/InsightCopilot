// ========================================
// Project Insight Copilot v0.2
// Badges 标签组件
// ========================================
// 可信度标签和证据等级标签
// 功能：
// 1. ConfidenceBadge - 可信度标签（高/中/低可信）
// 2. EvidenceBadge - 证据等级标签（强证据/弱证据/资料不足）
// ========================================

import { ConfidenceLevel, EvidenceLevel, CONFIDENCE_LABELS, EVIDENCE_LABELS } from "@/types";

interface ConfidenceBadgeProps {
  level: ConfidenceLevel | null | undefined;
}

export function ConfidenceBadge({ level }: ConfidenceBadgeProps) {
  if (!level) {
    return (
      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-500">
        可信度：未知
      </span>
    );
  }

  const config = CONFIDENCE_LABELS[level];

  return (
    <span
      className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium ${config.bgColor} ${config.color}`}
      title={`可信度：${config.label}`}
    >
      {/* 图标 */}
      {level === "high" && (
        <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
            clipRule="evenodd"
          />
        </svg>
      )}
      {level === "medium" && (
        <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
            clipRule="evenodd"
          />
        </svg>
      )}
      {level === "low" && (
        <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
            clipRule="evenodd"
          />
        </svg>
      )}
      {config.label}
    </span>
  );
}

interface EvidenceBadgeProps {
  level: EvidenceLevel | null | undefined;
}

export function EvidenceBadge({ level }: EvidenceBadgeProps) {
  if (!level) {
    return (
      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-500">
        证据：未知
      </span>
    );
  }

  const config = EVIDENCE_LABELS[level];

  return (
    <span
      className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium ${config.bgColor} ${config.color}`}
      title={`证据等级：${config.label}`}
    >
      {/* 图标 */}
      {level === "strong" && (
        <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
          <path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
          <path
            fillRule="evenodd"
            d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z"
            clipRule="evenodd"
          />
        </svg>
      )}
      {level === "weak" && (
        <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z"
            clipRule="evenodd"
          />
        </svg>
      )}
      {level === "insufficient" && (
        <svg className="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
            clipRule="evenodd"
          />
        </svg>
      )}
      {config.label}
    </span>
  );
}

// 组合标签：同时显示可信度和证据等级
interface StatusBadgesProps {
  confidenceLevel: ConfidenceLevel | null | undefined;
  evidenceLevel: EvidenceLevel | null | undefined;
}

export function StatusBadges({ confidenceLevel, evidenceLevel }: StatusBadgesProps) {
  return (
    <div className="flex items-center gap-2">
      <ConfidenceBadge level={confidenceLevel} />
      <EvidenceBadge level={evidenceLevel} />
    </div>
  );
}
