// ========================================
// Project Insight Copilot v0.2
// 追问路线结果展示组件
// ========================================
// 展示追问路线的 5 个阶段化分析结果
// 包含：项目背景、产品与业务逻辑、系统架构、
// 实现细节、风险与交接
// 每个阶段展示阶段目标、推荐问题、预期产出、优先级
// 支持复制问题、发送到 AI 对话
// 遵循 Guardrail 规范，低健康度时显示警告
// ========================================

"use client";

import { useState, useCallback } from "react";
import {
  QuestionRoadmapOutput,
  RoadmapPhaseResult,
  RoadmapQuestion,
  CONFIDENCE_LABELS,
  CitationItem,
} from "@/types";
import { CitationList } from "@/components/CitationList";
import { copyToClipboard } from "@/utils/markdown";

// ========================================
// 类型定义
// ========================================

interface QuestionRoadmapResultProps {
  /**
   * 追问路线输出数据
   */
  output: QuestionRoadmapOutput;
  /**
   * 引用来源列表
   */
  citations?: CitationItem[] | null;
  /**
   * 关闭回调
   */
  onClose?: () => void;
  /**
   * 发送问题到 AI 对话的回调
   */
  onSendToChat?: (question: string) => void;
}

// ========================================
// 优先级配置
// ========================================

const PRIORITY_CONFIG: Record<string, { label: string; color: string; bgColor: string }> = {
  high: { label: "高", color: "text-red-700", bgColor: "bg-red-100" },
  medium: { label: "中", color: "text-amber-700", bgColor: "bg-amber-100" },
  low: { label: "低", color: "text-gray-600", bgColor: "bg-gray-100" },
};

// ========================================
// 阶段图标配置
// ========================================

const PHASE_ICONS: Record<string, string> = {
  project_background: "📋",
  product_business_logic: "💼",
  system_architecture: "🏗️",
  implementation_details: "🔧",
  risk_handover: "⚠️",
};

// ========================================
// 优先级标签组件
// ========================================

function PriorityBadge({ priority }: { priority: string }) {
  const config = PRIORITY_CONFIG[priority];
  
  if (!config) {
    return null;
  }

  return (
    <span
      className={`inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium ${config.bgColor} ${config.color}`}
    >
      {config.label}优先级
    </span>
  );
}

// ========================================
// 问题卡片组件
// ========================================

function QuestionCard({
  question,
  onCopy,
  onSendToChat,
  isCopied,
}: {
  question: RoadmapQuestion;
  onCopy: () => void;
  onSendToChat?: () => void;
  isCopied: boolean;
}) {
  return (
    <div className="bg-gray-50 rounded-lg p-3 border border-gray-200 hover:border-blue-300 transition-colors">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1">
          <p className="text-sm text-gray-800 leading-relaxed">{question.question}</p>
          {question.rationale && (
            <p className="text-xs text-gray-500 mt-1 italic">{question.rationale}</p>
          )}
        </div>
        <div className="flex items-center gap-1 flex-shrink-0">
          <PriorityBadge priority={question.priority} />
        </div>
      </div>
      <div className="flex items-center gap-2 mt-2 pt-2 border-t border-gray-200">
        <button
          onClick={onCopy}
          className="text-xs text-gray-500 hover:text-blue-600 flex items-center gap-1 px-2 py-1 rounded hover:bg-blue-50 transition-colors"
        >
          {isCopied ? "✓ 已复制" : "📋 复制"}
        </button>
        {onSendToChat && (
          <button
            onClick={onSendToChat}
            className="text-xs text-gray-500 hover:text-green-600 flex items-center gap-1 px-2 py-1 rounded hover:bg-green-50 transition-colors"
          >
            💬 发送到对话
          </button>
        )}
      </div>
    </div>
  );
}

// ========================================
// 阶段结果卡片组件
// ========================================

function PhaseCard({
  phase,
  onCopyQuestion,
  onSendToChat,
  copiedQuestions,
}: {
  phase: RoadmapPhaseResult;
  onCopyQuestion: (question: string, key: string) => void;
  onSendToChat?: (question: string) => void;
  copiedQuestions: Record<string, boolean>;
}) {
  const icon = PHASE_ICONS[phase.phase] || "📌";

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm">
      {/* 阶段标题 */}
      <div className="bg-gradient-to-r from-blue-50 to-indigo-50 px-4 py-3 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-xl">{icon}</span>
            <h3 className="font-semibold text-gray-900">{phase.phase_name}</h3>
            <PriorityBadge priority={phase.priority} />
          </div>
          <span className="text-xs text-gray-500">
            {phase.questions.length} 个问题
          </span>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* 阶段目标 */}
        <div>
          <h4 className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-1">
            阶段目标
          </h4>
          <p className="text-sm text-gray-700">{phase.phase_goal}</p>
        </div>

        {/* 推荐问题 */}
        <div>
          <h4 className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-2">
            推荐问题
          </h4>
          <div className="space-y-2">
            {phase.questions.map((q, idx) => (
              <QuestionCard
                key={`${phase.phase}-${idx}`}
                question={q}
                isCopied={copiedQuestions[`${phase.phase}-${idx}`] || false}
                onCopy={() => onCopyQuestion(q.question, `${phase.phase}-${idx}`)}
                onSendToChat={onSendToChat ? () => onSendToChat(q.question) : undefined}
              />
            ))}
          </div>
        </div>

        {/* 预期产出 */}
        <div className="bg-blue-50 rounded-lg p-3">
          <h4 className="text-xs font-medium text-blue-700 uppercase tracking-wide mb-1">
            预期产出
          </h4>
          <p className="text-sm text-blue-800">{phase.expected_output}</p>
        </div>
      </div>
    </div>
  );
}

// ========================================
// 主组件
// ========================================

export function QuestionRoadmapResult({
  output,
  citations,
  onClose,
  onSendToChat,
}: QuestionRoadmapResultProps) {
  // 引用来源展开状态
  const [showCitations, setShowCitations] = useState(false);

  // 复制状态：key 是被复制内容的标识，value 是是否复制成功
  const [copiedQuestions, setCopiedQuestions] = useState<Record<string, boolean>>({});

  // 可信度配置
  const confidenceConfig = CONFIDENCE_LABELS[output.confidence_level];

  // ========================================
  // 复制问题到剪贴板
  // ========================================
  const handleCopyQuestion = useCallback(
    async (text: string, key: string) => {
      const success = await copyToClipboard(text);
      setCopiedQuestions((prev) => ({ ...prev, [key]: success }));

      // 2秒后重置状态
      setTimeout(() => {
        setCopiedQuestions((prev) => ({ ...prev, [key]: false }));
      }, 2000);
    },
    []
  );

  // ========================================
  // 复制所有问题
  // ========================================
  const handleCopyAllQuestions = useCallback(async () => {
    const allQuestions = output.phases
      .map((phase) => {
        const questions = phase.questions.map((q) => `• ${q.question}`).join("\n");
        return `## ${phase.phase_name}\n\n${questions}`;
      })
      .join("\n\n");

    await handleCopyQuestion(allQuestions, "all");
  }, [output.phases, handleCopyQuestion]);

  // ========================================
  // 发送问题到对话
  // ========================================
  const handleSendToChat = useCallback(
    (question: string) => {
      if (onSendToChat) {
        onSendToChat(question);
      }
    },
    [onSendToChat]
  );

  return (
    <div className="w-full max-w-5xl mx-auto bg-white rounded-2xl shadow-lg border border-gray-200 overflow-hidden">
      {/* ======================================== */}
      {/* 头部 */}
      {/* ======================================== */}
      <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-5 text-white">
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-2xl">🗺️</span>
              <h2 className="text-xl font-bold">追问路线</h2>
            </div>
            <p className="text-blue-100 text-sm">
              基于项目资料生成的 5 阶段化追问指南，帮助您全面了解项目
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="text-white/70 hover:text-white p-1 rounded-lg hover:bg-white/10 transition-colors"
            >
              ✕
            </button>
          )}
        </div>

        {/* 可信度指示 */}
        <div className="mt-4 flex items-center gap-4 text-sm">
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5">
            <span>可信度：</span>
            <span
              className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${confidenceConfig.bgColor} ${confidenceConfig.color}`}
            >
              {confidenceConfig.label}
            </span>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5">
            <span>阶段数：{output.phases.length}</span>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5">
            <span>问题总数：{output.phases.reduce((acc, p) => acc + p.questions.length, 0)}</span>
          </div>
        </div>
      </div>

      {/* ======================================== */}
      {/* 低健康度警告 */}
      {/* ======================================== */}
      {output.health_warning && (
        <div className="bg-amber-50 border-b border-amber-200 px-6 py-4">
          <div className="flex items-start gap-3">
            <span className="text-amber-500 text-xl flex-shrink-0">⚠️</span>
            <div>
              <h4 className="font-medium text-amber-800 mb-1">资料健康度警告</h4>
              <p className="text-sm text-amber-700">{output.health_warning}</p>
              <p className="text-xs text-amber-600 mt-1 italic">
                本结果仅供初步参考，建议结合实际情况进行调整
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ======================================== */}
      {/* 操作工具栏 */}
      {/* ======================================== */}
      <div className="bg-gray-50 border-b border-gray-200 px-6 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button
              onClick={handleCopyAllQuestions}
              className="text-sm text-gray-600 hover:text-blue-600 flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-white border border-gray-200 hover:border-blue-300 transition-colors"
            >
              {copiedQuestions["all"] ? "✓ 已复制全部" : "📋 复制全部问题"}
            </button>
            {citations && citations.length > 0 && (
              <button
                onClick={() => setShowCitations(!showCitations)}
                className="text-sm text-gray-600 hover:text-purple-600 flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-white border border-gray-200 hover:border-purple-300 transition-colors"
              >
                📚 引用来源 ({citations.length})
              </button>
            )}
          </div>
          <div className="text-xs text-gray-500">
            生成时间：{new Date(output.generated_at).toLocaleString("zh-CN")}
          </div>
        </div>
      </div>

      {/* ======================================== */}
      {/* 引用来源列表（可折叠） */}
      {/* ======================================== */}
      {showCitations && citations && citations.length > 0 && (
        <div className="border-b border-gray-200">
          <CitationList citations={citations} />
        </div>
      )}

      {/* ======================================== */}
      {/* 阶段卡片列表 */}
      {/* ======================================== */}
      <div className="p-6">
        <div className="space-y-6">
          {output.phases.map((phase, idx) => (
            <PhaseCard
              key={phase.phase}
              phase={phase}
              copiedQuestions={copiedQuestions}
              onCopyQuestion={handleCopyQuestion}
              onSendToChat={handleSendToChat}
            />
          ))}
        </div>
      </div>

      {/* ======================================== */}
      {/* 底部说明 */}
      {/* ======================================== */}
      <div className="bg-gray-50 border-t border-gray-200 px-6 py-4">
        <div className="flex items-start gap-2 text-xs text-gray-500">
          <span>💡</span>
          <div>
            <p>提示：点击「复制」按钮可复制单个问题，点击「发送到对话」可将问题发送至 AI 进行进一步询问。</p>
            <p className="mt-1">
              追问路线基于项目资料自动生成，如发现问题与实际情况不符，请根据项目实际情况调整。
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
