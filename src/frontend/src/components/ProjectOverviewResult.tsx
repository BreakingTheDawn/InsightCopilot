// ========================================
// Project Insight Copilot v0.2
// 项目全景地图结果展示组件
// ========================================
// 展示项目全景地图的结构化分析结果
// 包含：一句话摘要、项目目标、目标用户、核心模块、
// 主流程、关键文件、不确定信息、推荐追问
// 遵循 Guardrail 规范，显式展示证据等级和可信度
// ========================================

"use client";

import { useState, useCallback } from "react";
import {
  ProjectOverviewOutput,
  EVIDENCE_LABELS,
  CONFIDENCE_LABELS,
  CitationItem,
} from "@/types";
import { CitationList } from "@/components/CitationList";
import {
  renderMarkdown,
  exportToMarkdown,
  downloadTextFile,
  copyToClipboard,
} from "@/utils/markdown";

// ========================================
// 类型定义
// ========================================

interface ProjectOverviewResultProps {
  /**
   * 项目全景地图输出数据
   */
  output: ProjectOverviewOutput;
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
  const labelConfig = EVIDENCE_LABELS[level as keyof typeof EVIDENCE_LABELS];
  
  if (!labelConfig) {
    return null;
  }

  return (
    <span
      className={`inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium ${labelConfig.bgColor} ${labelConfig.color}`}
    >
      {labelConfig.label}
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
}: {
  icon: React.ReactNode;
  title: string;
  count?: number;
}) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <div className="p-1.5 bg-blue-50 rounded-lg text-blue-600">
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
// 主组件
// ========================================

export function ProjectOverviewResult({
  output,
  citations,
  onClose,
}: ProjectOverviewResultProps) {
  // 引用来源展开状态
  const [showCitations, setShowCitations] = useState(false);

  // 复制状态：key 是被复制内容的标识，value 是是否复制成功
  const [copiedState, setCopiedState] = useState<Record<string, boolean>>({});

  // 导出状态
  const [isExporting, setIsExporting] = useState(false);

  // 可信度配置
  const confidenceConfig = CONFIDENCE_LABELS[output.confidence_level];

  // ========================================
  // 复制文本到剪贴板
  // ========================================
  const handleCopy = useCallback(
    async (text: string, key: string) => {
      const success = await copyToClipboard(text);
      setCopiedState((prev) => ({ ...prev, [key]: success }));

      // 2秒后重置状态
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
    setIsExporting(true);
    try {
      const markdown = exportToMarkdown(output, citations);
      const timestamp = new Date().toISOString().slice(0, 10);
      const filename = `项目全景地图_${timestamp}.md`;
      downloadTextFile(markdown, filename);
    } catch (err) {
      console.error("导出失败:", err);
    } finally {
      setTimeout(() => setIsExporting(false), 1000);
    }
  }, [output, citations]);

  return (
    <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
      {/* ======================================== */}
      {/* 头部：标题和可信度提示 */}
      {/* ======================================== */}
      <div className="p-6 border-b border-gray-100 bg-gradient-to-r from-blue-50 to-purple-50">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-blue-600 rounded-lg">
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
                    d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7"
                  />
                </svg>
              </div>
              <h2 className="text-xl font-bold text-gray-900">
                项目全景地图
              </h2>
              {confidenceConfig && (
                <span
                  className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${confidenceConfig.bgColor} ${confidenceConfig.color}`}
                >
                  {confidenceConfig.label}
                </span>
              )}
            </div>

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
          </div>

          <div className="flex items-center gap-2 ml-4">
            {/* 导出按钮 */}
            <button
              onClick={handleExport}
              disabled={isExporting}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-gray-600 bg-white hover:bg-gray-100 border border-gray-200 rounded-lg transition-colors disabled:opacity-50"
              title="导出为 Markdown 文件"
            >
              {isExporting ? (
                <svg
                  className="w-4 h-4 animate-spin"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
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
                    d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                  />
                </svg>
              )}
              导出
            </button>

            {onClose && (
              <button
                onClick={onClose}
                aria-label="关闭"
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
        {/* 1. 一句话摘要 */}
        {/* ======================================== */}
        <section>
          <SectionTitle
            icon={
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
            title="一句话摘要"
          />
          <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
            <div
              className="text-gray-800 leading-relaxed prose prose-sm max-w-none"
              dangerouslySetInnerHTML={{
                __html: renderMarkdown(output.one_sentence_summary),
              }}
            />
          </div>
        </section>

        {/* ======================================== */}
        {/* 2. 项目目标 */}
        {/* ======================================== */}
        {output.project_goals && output.project_goals.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              }
              title="项目目标"
              count={output.project_goals.length}
            />
            <ul className="space-y-2">
              {output.project_goals.map((goal, index) => (
                <li
                  key={index}
                  className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg"
                >
                  <span className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-700 rounded-full flex items-center justify-center text-xs font-medium">
                    {index + 1}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-gray-800">
                      {goal.content}
                      <CitationIndicator index={goal.citation_index} />
                    </p>
                    <div className="mt-1">
                      <EvidenceLevelBadge level={goal.evidence_level} />
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* ======================================== */}
        {/* 3. 目标用户 */}
        {/* ======================================== */}
        {output.target_users && output.target_users.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              }
              title="目标用户"
              count={output.target_users.length}
            />
            <div className="flex flex-wrap gap-2">
              {output.target_users.map((user, index) => (
                <div
                  key={index}
                  className="inline-flex items-center gap-2 px-3 py-2 bg-purple-50 border border-purple-200 rounded-lg"
                >
                  <span className="text-purple-800">
                    {user.content}
                    <CitationIndicator index={user.citation_index} />
                  </span>
                  <EvidenceLevelBadge level={user.evidence_level} />
                </div>
              ))}
            </div>
          </section>
        )}

        {/* ======================================== */}
        {/* 4. 核心模块 */}
        {/* ======================================== */}
        {output.core_modules && output.core_modules.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
                </svg>
              }
              title="核心模块"
              count={output.core_modules.length}
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {output.core_modules.map((module, index) => (
                <div
                  key={index}
                  className="p-4 bg-green-50 border border-green-200 rounded-lg"
                >
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <h4 className="font-medium text-green-900">
                      {module.name}
                      <CitationIndicator index={module.citation_index} />
                    </h4>
                    <EvidenceLevelBadge level={module.evidence_level} />
                  </div>
                  <p className="text-sm text-green-800">
                    {module.responsibility}
                  </p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* ======================================== */}
        {/* 5. 主流程 */}
        {/* ======================================== */}
        {output.main_workflow && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              }
              title="主流程"
            />
            <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
              <div
                className="text-gray-800 leading-relaxed prose prose-sm max-w-none"
                dangerouslySetInnerHTML={{
                  __html: renderMarkdown(output.main_workflow),
                }}
              />
            </div>
          </section>
        )}

        {/* ======================================== */}
        {/* 6. 关键文件 */}
        {/* ======================================== */}
        {output.key_files && output.key_files.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              }
              title="关键文件"
              count={output.key_files.length}
            />
            <ul className="space-y-3">
              {output.key_files.map((file, index) => (
                <li
                  key={index}
                  className="p-4 bg-indigo-50 border border-indigo-200 rounded-lg"
                >
                  <div className="flex items-start justify-between gap-2 mb-2">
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
                      <code className="text-sm font-mono text-indigo-800 truncate">
                        {file.file_path}
                      </code>
                      <CitationIndicator index={file.citation_index} />
                    </div>
                    <EvidenceLevelBadge level={file.evidence_level} />
                  </div>
                  <p className="text-sm text-indigo-700 pl-6">
                    {file.description}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* ======================================== */}
        {/* 7. 不确定信息 */}
        {/* ======================================== */}
        {output.uncertain_information && output.uncertain_information.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              }
              title="不确定信息"
              count={output.uncertain_information.length}
            />
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-700 mb-3">
                以下信息当前资料无法确认，需要进一步验证或补充资料：
              </p>
              <ul className="space-y-2">
                {output.uncertain_information.map((info, index) => (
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
        {/* 8. 推荐追问 */}
        {/* ======================================== */}
        {output.recommended_questions && output.recommended_questions.length > 0 && (
          <section>
            <SectionTitle
              icon={
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              }
              title="推荐追问"
              count={output.recommended_questions.length}
            />
            <div className="space-y-3">
              {output.recommended_questions.map((item, index) => {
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
                          {item.question}
                        </p>
                        {item.reason && (
                          <p className="mt-1 text-sm text-cyan-700">
                            {item.reason}
                          </p>
                        )}
                      </div>
                      {/* 复制按钮 */}
                      <button
                        onClick={() => handleCopy(item.question, copyKey)}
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
            <h4 className="text-sm font-medium text-gray-700 mb-2">
              可信度说明
            </h4>
            <div className="space-y-2 text-xs text-gray-600">
              <p>
                • <span className="font-medium text-green-700">强证据</span>：被引用资料直接支持的结论
              </p>
              <p>
                • <span className="font-medium text-orange-700">弱证据</span>：基于资料可合理推断，但无直接证据
              </p>
              <p>
                • <span className="font-medium text-gray-700">资料不足</span>：当前资料无法确认，需进一步验证
              </p>
              <p className="mt-2 pt-2 border-t border-gray-200 text-gray-500">
                本结果基于 AI 分析生成，仅供参考。所有结论请结合实际项目资料进行验证。
              </p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
