// ========================================
// Project Insight Copilot v0.2
// 调用链分析结果展示组件
// ========================================
// 展示调用链分析的结构化分析结果
// 包含：候选调用链摘要、Confirmed Call Steps、
// Inferred Call Steps、Unknown Steps、
// 涉及文件、缺失资料、建议下一步追问
// 遵循 Guardrail 规范，显式展示证据等级和可信度
// ========================================

"use client";

import { useState, useCallback } from "react";
import {
  CallChainOutput,
  CallChainStep,
  InvolvedFile,
  CALL_STEP_EVIDENCE_LABELS,
  HEALTH_LEVEL_LABELS,
  CitationItem,
} from "@/types";
import { CitationList } from "@/components/CitationList";
import {
  renderMarkdown,
  downloadTextFile,
  copyToClipboard,
} from "@/utils/markdown";

// ========================================
// 类型定义
// ========================================

interface CallChainResultProps {
  /**
   * 调用链分析输出数据
   */
  output: CallChainOutput;
  /**
   * 引用来源列表
   */
  citations?: CitationItem[] | null;
  /**
   * 关闭回调
   */
  onClose?: () => void;
}

// ========================================
// 证据等级标签组件
// ========================================

function EvidenceLevelBadge({ level }: { level: string }) {
  const labelConfig = CALL_STEP_EVIDENCE_LABELS[level as keyof typeof CALL_STEP_EVIDENCE_LABELS];
  
  if (!labelConfig) {
    return null;
  }

  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${labelConfig.bgColor} ${labelConfig.color}`}
    >
      <span>{labelConfig.icon}</span>
      <span>{labelConfig.label}</span>
    </span>
  );
}

// ========================================
// 内容区块标题组件
// ========================================

function SectionTitle({
  icon,
  title,
  count,
  colorClass = "text-blue-600",
  bgClass = "bg-blue-50",
}: {
  icon: React.ReactNode;
  title: string;
  count?: number;
  colorClass?: string;
  bgClass?: string;
}) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <div className={`p-1.5 ${bgClass} rounded-lg ${colorClass}`}>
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
// 调用步骤卡片组件
// ========================================

function CallStepCard({ step }: { step: CallChainStep }) {
  const labelConfig = CALL_STEP_EVIDENCE_LABELS[step.evidence_level];
  
  // 根据证据等级选择边框颜色
  const borderColorClass = 
    step.evidence_level === "confirmed"
      ? "border-green-200 bg-green-50"
      : step.evidence_level === "inferred"
      ? "border-yellow-200 bg-yellow-50"
      : "border-gray-200 bg-gray-50";

  return (
    <div className={`p-4 border rounded-lg ${borderColorClass}`}>
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex items-center gap-2">
          <span className="flex-shrink-0 w-8 h-8 bg-white border border-gray-200 rounded-full flex items-center justify-center text-sm font-bold text-gray-700 shadow-sm">
            {step.step_number}
          </span>
          <div>
            <p className="font-medium text-gray-800">
              {step.description}
            </p>
          </div>
        </div>
        <EvidenceLevelBadge level={step.evidence_level} />
      </div>

      {/* 方法名和类名 */}
      {(step.method_name || step.class_name) && (
        <div className="ml-10 mb-2">
          {step.class_name && (
        <span className="inline-block mr-2 px-2 py-0.5 bg-white text-xs font-mono text-purple-700 bg-purple-100 rounded">
          类: {step.class_name}
        </span>
      )}
          {step.method_name && (
        <span className="inline-block px-2 py-0.5 bg-white text-xs font-mono text-indigo-700 bg-indigo-100 rounded">
          方法: {step.method_name}
        </span>
      )}
        </div>
      )}

      {/* 文件路径和行号 - Confirmed Step 必须展示 */}
      {step.evidence_level === "confirmed" && step.file_path && (
        <div className="ml-10 text-sm">
          <div className="flex items-center gap-2 text-gray-600">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <code className="font-mono text-xs">{step.file_path}</code>
            {step.line_range && (
              <span className="text-gray-500">
                (行 {step.line_range})
              </span>
            )}
          </div>
        </div>
      )}

      {/* 推断原因 - Inferred Step 必须展示 */}
      {step.evidence_level === "inferred" && step.reason && (
        <div className="ml-10 mt-2">
          <div className="flex items-start gap-2 text-yellow-700 text-sm">
            <svg className="w-4 h-4 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>
              <span className="font-medium">推断原因：</span>
              {step.reason}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

// ========================================
// 涉及文件卡片组件
// ========================================

function InvolvedFileCard({ file }: { file: InvolvedFile }) {
  return (
    <div className="p-3 bg-indigo-50 border border-indigo-200 rounded-lg">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <svg
            className="w-4 h-4 text-indigo-500 flex-shrink-0"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <div className="min-w-0">
            <code className="text-sm font-mono text-indigo-800 truncate block">
              {file.file_path}
            </code>
            {file.file_size !== undefined && (
              <span className="text-xs text-indigo-600">
                {file.file_size} bytes
              </span>
            )}
          </div>
        </div>
        {file.relevance_score !== undefined && (
          <span className="flex-shrink-0 px-2 py-0.5 bg-white text-xs font-medium text-indigo-700 rounded">
            相关性: {file.relevance_score.toFixed(2)}
          </span>
        )}
      </div>
      {file.match_reasons && file.match_reasons.length > 0 && (
        <div className="mt-2 ml-6">
          <p className="text-xs text-indigo-600">
            匹配原因: {file.match_reasons.join(", ")}
          </p>
        </div>
      )}
      {file.slices && file.slices.length > 0 && (
        <div className="mt-1 ml-6">
          <p className="text-xs text-indigo-600">
            相关片段: {file.slices.length} 处
            {file.slices.map((s, i) => (
              <span key={i} className="ml-1">
                [L{s.start_line}-{s.end_line}]
              </span>
            ))}
          </p>
        </div>
      )}
    </div>
  );
}

// ========================================
// 主组件
// ========================================

export function CallChainResult({
  output,
  citations,
  onClose,
}: CallChainResultProps) {
  // 引用来源展开状态
  const [showCitations, setShowCitations] = useState(false);

  // 复制状态
  const [copiedState, setCopiedState] = useState<Record<string, boolean>>({});

  // 健康度配置
  const healthConfig = HEALTH_LEVEL_LABELS[output.health_level] || HEALTH_LEVEL_LABELS.unknown;

  // ========================================
  // 复制文本到剪贴板
  // ========================================
  const handleCopy = useCallback(
    async (text: string, key: string) => {
      const success = await copyToClipboard(text);
      setCopiedState((prev) => ({ ...prev, [key]: success }));

      setTimeout(() => {
        setCopiedState((prev) => ({ ...prev, [key]: false }));
      }, 2000);
    },
    []
  );

  // ========================================
  // 导出为 Markdown 文件
  // ========================================
  const handleExport = useCallback(() => {
    const markdown = exportCallChainToMarkdown(output, citations);
    const timestamp = new Date().toISOString().slice(0, 10);
    const filename = `调用链分析_${timestamp}.md`;
    downloadTextFile(markdown, filename);
  }, [output, citations]);

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      {/* ======================================== */}
      {/* 头部：标题和健康度提示 */}
      {/* ======================================== */}
      <div className="p-6 border-b border-gray-100 bg-gradient-to-r from-green-50 to-cyan-50">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-green-600 rounded-lg">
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
                    d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
                  />
                </svg>
              </div>
              <h2 className="text-xl font-bold text-gray-900">
                调用链分析结果
              </h2>
              <span
                className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${healthConfig.bgColor} ${healthConfig.color}`}
              >
                健康度: {healthConfig.label}
              </span>
              {output.mvp_version && (
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-700">
                  MVP 版本
                </span>
              )}
            </div>

            {/* 用户问题 */}
            {output.user_question && (
              <div className="mt-3 p-3 bg-white border border-gray-200 rounded-lg">
                <p className="text-sm text-gray-500 mb-1">分析问题：</p>
                <p className="text-gray-800 font-medium">{output.user_question}</p>
              </div>
            )}

            {/* 健康度警告 */}
            {output.health_warning && (
              <div className="mt-3 p-3 bg-orange-50 border border-orange-200 rounded-lg">
                <div className="flex items-start">
                  <svg
                    className="w-5 h-5 text-orange-500 mr-2 mt-0.5 flex-shrink-0"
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
                  <p className="text-sm text-orange-800">
                    {output.health_warning}
                  </p>
                </div>
              </div>
            )}

            {/* 非调用链问题提示 */}
            {output.is_non_call_chain_question && output.non_call_chain_hint && (
              <div className="mt-3 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                <div className="flex items-start">
                  <svg
                    className="w-5 h-5 text-blue-500 mr-2 mt-0.5 flex-shrink-0"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                  <div className="text-sm text-blue-800 whitespace-pre-line">
                    {output.non_call_chain_hint}
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2 ml-4">
            {/* 统计信息 */}
            <div className="flex items-center gap-4 text-sm text-gray-500">
              <span title="已确认步骤">
                ✅ {output.stats.confirmed_count}
              </span>
              <span title="推断步骤">
                🔍 {output.stats.inferred_count}
              </span>
              <span title="资料不足">
                ❓ {output.stats.unknown_count}
              </span>
            </div>

            {/* 导出按钮 */}
            <button
              onClick={handleExport}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-gray-600 bg-white hover:bg-gray-100 border border-gray-200 rounded-lg transition-colors"
              title="导出为 Markdown 文件"
            >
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
                  d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              导出
            </button>

            {onClose && (
              <button
                onClick={onClose}
                className="p-2 text-gray-400 hover:text-gray-600 hover:bg-white rounded-lg transition-colors"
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
      </div>

      {/* ======================================== */}
      {/* 内容区域 */}
      {/* ======================================== */}
      <div className="p-6 space-y-8">
        {/* ======================================== */}
        {/* 1. 候选调用链摘要 */}
        {/* ======================================== */}
        <section>
          <SectionTitle
            icon={
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            title="候选调用链摘要"
          />
          <div className="p-4 bg-gradient-to-r from-green-50 to-cyan-50 border border-green-200 rounded-lg">
            <div
              className="text-gray-800 leading-relaxed whitespace-pre-line"
              dangerouslySetInnerHTML={{
                __html: renderMarkdown(output.summary),
              }}
            />
          </div>
        </section>

        {/* ======================================== */}
        {/* 2. Confirmed Call Steps */}
        {/* ======================================== */}
        {output.confirmed_steps.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            title="Confirmed Call Steps（已确认）"
            count={output.confirmed_steps.length}
            colorClass="text-green-600"
            bgClass="bg-green-50"
          />
          <div className="space-y-3">
            {output.confirmed_steps.map((step, index) => (
              <CallStepCard key={`confirmed-${index}`} step={step} />
            ))}
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 3. Inferred Call Steps */}
        {/* ======================================== */}
        {output.inferred_steps.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.378A13.03 13.03 0 0012 20c-1.149 0-2.244-.253-3.24-.66l-.548-.378z" />
              </svg>
            }
            title="Inferred Call Steps（推断）"
            count={output.inferred_steps.length}
            colorClass="text-yellow-600"
            bgClass="bg-yellow-50"
          />
          <div className="space-y-3">
            {output.inferred_steps.map((step, index) => (
              <CallStepCard key={`inferred-${index}`} step={step} />
            ))}
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 4. Unknown Steps */}
        {/* ======================================== */}
        {output.unknown_steps.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            title="Unknown Steps（资料不足）"
            count={output.unknown_steps.length}
            colorClass="text-gray-600"
            bgClass="bg-gray-100"
          />
          <div className="p-4 bg-gray-50 border border-gray-200 rounded-lg">
            <p className="text-sm text-gray-600 mb-3">
              以下步骤当前资料无法确认，需要补充资料后才能分析：
            </p>
            <ul className="space-y-2">
              {output.unknown_steps.map((step, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2 text-gray-700"
                >
                  <svg
                    className="w-4 h-4 text-gray-400 mt-0.5 flex-shrink-0"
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
                  <span>{step}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 5. 涉及文件 */}
        {/* ======================================== */}
        {output.involved_files.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
              </svg>
            }
            title="涉及文件"
            count={output.involved_files.length}
            colorClass="text-indigo-600"
            bgClass="bg-indigo-50"
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {output.involved_files.map((file, index) => (
              <InvolvedFileCard key={index} file={file} />
            ))}
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 6. 缺失资料 */}
        {/* ======================================== */}
        {output.missing_information.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            }
            title="缺失资料"
            count={output.missing_information.length}
            colorClass="text-red-600"
            bgClass="bg-red-50"
          />
          <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-sm text-red-700 mb-3">
              为了更准确地分析调用链，建议补充以下资料：
            </p>
            <ul className="space-y-2">
              {output.missing_information.map((info, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2 text-red-800"
                >
                  <svg
                    className="w-4 h-4 text-red-400 mt-0.5 flex-shrink-0"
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
                  <span>{info}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 7. 建议下一步追问 */}
        {/* ======================================== */}
        {output.recommended_questions.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-cyan-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            title="建议下一步追问"
            count={output.recommended_questions.length}
            colorClass="text-cyan-600"
            bgClass="bg-cyan-50"
          />
          <div className="space-y-3">
            {output.recommended_questions.map((question, index) => {
              const copyKey = `question_${index}`;
              const isCopied = copiedState[copyKey];

              return (
                <div
                  key={index}
                  className="p-4 bg-cyan-50 border border-cyan-200 rounded-lg group"
                >
                  <div className="flex items-start gap-3">
                    <span className="flex-shrink-0 w-6 h-6 bg-cyan-600 text-white rounded-full flex items-center justify-center text-xs font-medium">
                      Q
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-cyan-900 font-medium">
                        {question}
                      </p>
                    </div>
                    <button
                      onClick={() => handleCopy(question, copyKey)}
                      className="flex-shrink-0 p-1.5 text-cyan-500 hover:text-cyan-700 hover:bg-cyan-100 rounded transition-colors opacity-0 group-hover:opacity-100"
                      title="复制问题"
                    >
                      {isCopied ? (
                        <svg
                          className="w-4 h-4 text-green-600"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M5 13l4 4L19 7"
                          />
                        </svg>
                      ) : (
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
                            d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                          />
                        </svg>
                      )}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 建议补充资料 */}
        {/* ======================================== */}
        {output.suggested_materials.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            }
            title="建议补充资料"
            count={output.suggested_materials.length}
            colorClass="text-purple-600"
            bgClass="bg-purple-50"
          />
          <div className="p-4 bg-purple-50 border border-purple-200 rounded-lg">
            <ul className="space-y-2">
              {output.suggested_materials.map((material, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2 text-purple-800"
                >
                  <svg
                    className="w-4 h-4 text-purple-400 mt-0.5 flex-shrink-0"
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
                  <span>{material}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
        )}

        {/* ======================================== */}
        {/* 引用来源 */}
        {/* ======================================== */}
        {citations && citations.length > 0 && (
          <section>
            <button
              onClick={() => setShowCitations(!showCitations)}
              className="w-full flex items-center justify-between p-4 bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors"
            >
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
                    d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                  />
                </svg>
                <span className="font-medium text-gray-700">
                  引用来源 ({citations.length})
                </span>
              </div>
              <svg
                className={`w-4 h-4 text-gray-400 transition-transform ${showCitations ? "rotate-180" : ""}`}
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
            </button>

            {showCitations && (
              <div className="mt-3">
                <CitationList citations={citations} showIndex={true} />
              </div>
            )}
          </section>
        )}

        {/* ======================================== */}
        {/* 可信度说明 */}
        {/* ======================================== */}
        <section>
          <div className="p-4 bg-gray-50 border border-gray-200 rounded-lg">
            <h4 className="text-sm font-medium text-gray-700 mb-3">
              证据等级说明
            </h4>
            <div className="space-y-2 text-xs text-gray-600">
              <p>
                • <span className="font-medium text-green-700">已确认 ✅</span>：有明确的文件路径和行号证据支持
              </p>
              <p>
                • <span className="font-medium text-yellow-700">推断 🔍</span>：基于项目结构和资料可合理推断，但无直接调用证据
              </p>
              <p>
                • <span className="font-medium text-gray-700">资料不足 ❓</span>：当前资料无法确认，需补充资料后分析
              </p>
              <p className="mt-3 pt-3 border-t border-gray-200 text-gray-500">
                本结果基于 AI 分析生成，仅供参考。所有结论请结合实际项目资料进行验证。
              </p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

// ========================================
// 导出为 Markdown
// ========================================

function exportCallChainToMarkdown(
  output: CallChainOutput,
  citations?: CitationItem[] | null
): string {
  let md = "# 调用链分析结果\n\n";

  // 基本信息
  md += `> 生成时间: ${new Date().toLocaleString()}\n\n`;
  if (output.user_question) {
    md += `**分析问题:** ${output.user_question}\n\n`;
  }
  md += `**健康度等级:** ${HEALTH_LEVEL_LABELS[output.health_level]?.label || output.health_level}\n\n`;

  // 摘要
  md += "## 1. 候选调用链摘要\n\n";
  md += `${output.summary}\n\n`;

  // Confirmed Steps
  if (output.confirmed_steps.length > 0) {
    md += "## 2. Confirmed Call Steps（已确认）\n\n";
    output.confirmed_steps.forEach((step) => {
      md += `### Step ${step.step_number}: ${step.description}\n\n`;
      if (step.class_name) md += `- **类名:** ${step.class_name}\n`;
      if (step.method_name) md += `- **方法名:** ${step.method_name}\n`;
      if (step.file_path) md += `- **文件:** ${step.file_path}\n`;
      if (step.line_range) md += `- **行号:** ${step.line_range}\n`;
      md += "\n";
    });
  }

  // Inferred Steps
  if (output.inferred_steps.length > 0) {
    md += "## 3. Inferred Call Steps（推断）\n\n";
    output.inferred_steps.forEach((step) => {
      md += `### Step ${step.step_number}: ${step.description}\n\n`;
      if (step.class_name) md += `- **类名:** ${step.class_name}\n`;
      if (step.method_name) md += `- **方法名:** ${step.method_name}\n`;
      if (step.reason) md += `- **推断原因:** ${step.reason}\n`;
      md += "\n";
    });
  }

  // Unknown Steps
  if (output.unknown_steps.length > 0) {
    md += "## 4. Unknown Steps（资料不足）\n\n";
    output.unknown_steps.forEach((step, i) => {
      md += `${i + 1}. ${step}\n`;
    });
    md += "\n";
  }

  // 涉及文件
  if (output.involved_files.length > 0) {
    md += "## 5. 涉及文件\n\n";
    output.involved_files.forEach((file) => {
      md += `- **${file.file_name}**\n`;
      md += `  - 路径: ${file.file_path}\n`;
      if (file.relevance_score !== undefined)
        md += `  - 相关性: ${file.relevance_score.toFixed(2)}\n`;
      if (file.match_reasons && file.match_reasons.length > 0)
        md += `  - 匹配原因: ${file.match_reasons.join(", ")}\n`;
      md += "\n";
    });
  }

  // 缺失资料
  if (output.missing_information.length > 0) {
    md += "## 6. 缺失资料\n\n";
    output.missing_information.forEach((info, i) => {
      md += `${i + 1}. ${info}\n`;
    });
    md += "\n";
  }

  // 建议追问
  if (output.recommended_questions.length > 0) {
    md += "## 7. 建议下一步追问\n\n";
    output.recommended_questions.forEach((q, i) => {
      md += `${i + 1}. ${q}\n`;
    });
    md += "\n";
  }

  // 建议补充资料
  if (output.suggested_materials.length > 0) {
    md += "## 建议补充资料\n\n";
    output.suggested_materials.forEach((m, i) => {
      md += `${i + 1}. ${m}\n`;
    });
    md += "\n";
  }

  // 引用来源
  if (citations && citations.length > 0) {
    md += "## 引用来源\n\n";
    citations.forEach((citation, i) => {
      md += `[${i + 1}] ${citation.file_name || "未知文件"}`;
      if (citation.start_line !== undefined && citation.end_line !== undefined) {
        md += ` (行 ${citation.start_line}-${citation.end_line})`;
      }
      md += "\n";
      if (citation.content) {
        md += `> ${citation.content.substring(0, 200)}${citation.content.length > 200 ? "..." : ""}\n\n`;
      }
    });
  }

  return md;
}
