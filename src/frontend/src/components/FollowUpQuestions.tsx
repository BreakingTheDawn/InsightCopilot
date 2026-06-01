// ========================================
// Project Insight Copilot v0.2
// FollowUpQuestions 组件
// ========================================
// 推荐追问组件
// 功能：
// 1. 显示 AI 建议的追问问题
// 2. 点击问题自动填入输入框
// 3. 支持复制问题
// ========================================

"use client";

import { useState } from "react";

interface FollowUpQuestionsProps {
  questions: string[];
  onSelectQuestion: (question: string) => void;
}

export function FollowUpQuestions({
  questions,
  onSelectQuestion,
}: FollowUpQuestionsProps) {
  // 复制状态
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  if (!questions || questions.length === 0) {
    return null;
  }

  const handleCopy = async (question: string, index: number) => {
    try {
      await navigator.clipboard.writeText(question);
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    } catch {
      // 复制失败时不显示错误
    }
  };

  // 清理问题编号（如 "1. " 前缀）
  const cleanQuestion = (q: string): string => {
    return q.replace(/^\d+\.\s*/, "").trim();
  };

  return (
    <div className="mt-4">
      <p className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">
        建议追问
      </p>
      
      <div className="space-y-2">
        {questions.map((question, index) => {
          const cleanQ = cleanQuestion(question);
          const isCopied = copiedIndex === index;

          return (
            <div
              key={index}
              className="group flex items-start gap-2 p-2 bg-blue-50 rounded-lg border border-blue-100 hover:bg-blue-100 transition-colors"
            >
              {/* 序号 */}
              <span className="inline-flex items-center justify-center w-5 h-5 text-xs font-medium bg-blue-600 text-white rounded-full flex-shrink-0 mt-0.5">
                {index + 1}
              </span>

              {/* 问题文本 - 点击填入输入框 */}
              <button
                onClick={() => onSelectQuestion(cleanQ)}
                className="flex-1 text-left text-sm text-blue-700 hover:text-blue-900 transition-colors"
                title="点击将问题填入输入框"
              >
                {cleanQ}
              </button>

              {/* 复制按钮 */}
              <button
                onClick={() => handleCopy(cleanQ, index)}
                className={`
                  flex-shrink-0 p-1 rounded opacity-0 group-hover:opacity-100 transition-all
                  ${isCopied ? "opacity-100" : ""}
                `}
                title={isCopied ? "已复制" : "复制问题"}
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
                    className="w-4 h-4 text-gray-400 hover:text-gray-600"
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
          );
        })}
      </div>
    </div>
  );
}
