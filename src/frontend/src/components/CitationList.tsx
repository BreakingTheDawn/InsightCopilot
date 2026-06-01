// ========================================
// Project Insight Copilot v0.2
// CitationList 组件
// ========================================
// 引用来源展示组件
// 功能：
// 1. 显示 AI 回答引用的文档片段
// 2. 显示文件名、行号、内容摘要
// 3. 支持展开/折叠查看详细内容
// ========================================

"use client";

import { useState } from "react";
import { CitationItem } from "@/types";

interface CitationListProps {
  citations: CitationItem[] | null | undefined;
  showIndex?: boolean;
}

export function CitationList({ citations, showIndex = true }: CitationListProps) {
  // 展开状态
  const [expandedIndex, setExpandedIndex] = useState<number | null>(null);

  if (!citations || citations.length === 0) {
    return (
      <div className="p-3 bg-gray-50 rounded-lg border border-gray-200">
        <p className="text-sm text-gray-500 flex items-center">
          <svg
            className="w-4 h-4 mr-2 text-gray-400"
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
          无引用来源
        </p>
      </div>
    );
  }

  const toggleExpand = (index: number) => {
    setExpandedIndex(expandedIndex === index ? null : index);
  };

  return (
    <div className="space-y-2">
      <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">
        引用来源 ({citations.length})
      </p>
      
      {citations.map((citation, index) => {
        const isExpanded = expandedIndex === index;
        
        return (
          <div
            key={index}
            className={`
              border rounded-lg overflow-hidden transition-all
              ${isExpanded ? "border-blue-300" : "border-gray-200"}
            `}
          >
            {/* 引用头部 */}
            <button
              onClick={() => toggleExpand(index)}
              className={`
                w-full flex items-center justify-between p-3 text-left transition-colors
                ${isExpanded ? "bg-blue-50" : "bg-gray-50 hover:bg-gray-100"}
              `}
            >
              <div className="flex items-center gap-2">
                {/* 引用序号 */}
                {showIndex && (
                  <span className="inline-flex items-center justify-center w-5 h-5 text-xs font-medium bg-blue-600 text-white rounded-full">
                    {index + 1}
                  </span>
                )}
                
                {/* 文件名 */}
                <div className="flex items-center gap-1.5">
                  <svg
                    className="w-4 h-4 text-gray-400"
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
                  <span className="text-sm font-medium text-gray-700">
                    {citation.file_name || "未知文件"}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-2">
                {/* 行号 */}
                {citation.start_line !== undefined && citation.start_line !== null && (
                  <span className="text-xs text-gray-500">
                    行 {citation.start_line}
                    {citation.end_line !== undefined &&
                      citation.end_line !== null &&
                      citation.end_line > citation.start_line &&
                      `-${citation.end_line}`}
                  </span>
                )}

                {/* 相似度分数 */}
                {citation.similarity_score !== undefined &&
                  citation.similarity_score !== null && (
                    <span
                      className={`
                      text-xs font-medium px-1.5 py-0.5 rounded
                      ${
                        citation.similarity_score >= 0.8
                          ? "bg-green-100 text-green-700"
                          : citation.similarity_score >= 0.6
                          ? "bg-yellow-100 text-yellow-700"
                          : "bg-gray-100 text-gray-600"
                      }
                    `}
                    >
                      {Math.round(citation.similarity_score * 100)}%
                    </span>
                  )}

                {/* 展开/折叠图标 */}
                <svg
                  className={`w-4 h-4 text-gray-400 transition-transform ${
                    isExpanded ? "rotate-180" : ""
                  }`}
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
            </button>

            {/* 引用内容（展开时显示） */}
            {isExpanded && citation.content && (
              <div className="p-3 bg-white border-t border-gray-200">
                <pre className="text-xs text-gray-600 bg-gray-50 p-2 rounded overflow-x-auto whitespace-pre-wrap">
                  {citation.content}
                </pre>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
