// ========================================
// Project Insight Copilot v0.2
// FeedbackForm 组件
// ========================================
// 用户反馈表单组件
// 功能：
// 1. 有帮助 / 无帮助 选择
// 2. 准确性评分 1-5
// 3. 引用评分 1-5
// 4. 疑似幻觉：是 / 否 / 不确定
// 5. 备注输入框
// 6. 提交成功提示
// ========================================

"use client";

import { useState } from "react";
import { FeedbackCreate, HallucinationFlag } from "@/types";
import { submitFeedback } from "@/lib/api";

interface FeedbackFormProps {
  messageId: string;
  /** 是否已提交反馈（从后端获取） */
  hasFeedback?: boolean;
  onSuccess?: () => void;
}

// ========================================
// 星级评分组件
// ========================================
function StarRating({
  value,
  onChange,
  label,
}: {
  value: number | null;
  onChange: (value: number) => void;
  label: string;
}) {
  return (
    <div className="space-y-1">
      <label className="text-sm font-medium text-gray-700">{label}</label>
      <div className="flex gap-1">
        {[1, 2, 3, 4, 5].map((star) => (
          <button
            key={star}
            type="button"
            onClick={() => onChange(star)}
            className="focus:outline-none transition-transform hover:scale-110"
            title={`${star} 星`}
          >
            <svg
              className={`w-6 h-6 ${
                value && star <= value
                  ? "text-yellow-400 fill-yellow-400"
                  : "text-gray-300"
              }`}
              fill={value && star <= value ? "currentColor" : "none"}
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"
              />
            </svg>
          </button>
        ))}
      </div>
    </div>
  );
}

// ========================================
// 主组件
// ========================================
export function FeedbackForm({ messageId, hasFeedback = false, onSuccess }: FeedbackFormProps) {
  // 表单状态
  const [helpful, setHelpful] = useState<boolean | null>(null);
  const [accuracyScore, setAccuracyScore] = useState<number | null>(null);
  const [citationScore, setCitationScore] = useState<number | null>(null);
  const [hallucinationFlag, setHallucinationFlag] = useState<HallucinationFlag | null>(null);
  const [comment, setComment] = useState("");

  // UI 状态
  const [isExpanded, setIsExpanded] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSubmitted, setIsSubmitted] = useState(hasFeedback);
  const [error, setError] = useState<string | null>(null);

  // 提交反馈
  const handleSubmit = async () => {
    if (helpful === null) {
      setError("请选择是否有帮助");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const feedbackData: FeedbackCreate = {
        helpful,
        accuracy_score: accuracyScore,
        citation_score: citationScore,
        hallucination_flag: hallucinationFlag,
        comment: comment.trim() || null,
      };

      await submitFeedback(messageId, feedbackData);
      setIsSubmitted(true);
      onSuccess?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "提交失败，请稍后重试");
    } finally {
      setIsSubmitting(false);
    }
  };

  // 重置表单
  const handleReset = () => {
    setHelpful(null);
    setAccuracyScore(null);
    setCitationScore(null);
    setHallucinationFlag(null);
    setComment("");
    setIsExpanded(false);
    setIsSubmitted(false);
    setError(null);
  };

  // 已提交状态
  if (isSubmitted) {
    return (
      <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg">
        <div className="flex items-center gap-3">
          <div className="flex-shrink-0 w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
            <svg
              className="w-5 h-5 text-green-600"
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
          </div>
          <div className="flex-1">
            <p className="text-sm font-medium text-green-800">
              感谢您的反馈！
            </p>
            <p className="text-xs text-green-600 mt-1">
              您的反馈将帮助我们持续改进 AI 回答质量。
            </p>
          </div>
        </div>
      </div>
    );
  }

  // 折叠状态 - 只显示触发按钮
  if (!isExpanded) {
    return (
      <div className="mt-4">
        <button
          onClick={() => setIsExpanded(true)}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 text-sm text-gray-600 bg-gray-50 hover:bg-gray-100 rounded-lg border border-gray-200 transition-colors"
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
              d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"
            />
          </svg>
          <span>对此回答进行反馈</span>
        </button>
      </div>
    );
  }

  // 展开状态 - 显示完整表单
  return (
    <div className="mt-4 p-4 bg-gray-50 border border-gray-200 rounded-lg">
      {/* 标题 */}
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-sm font-semibold text-gray-700 flex items-center gap-2">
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
              d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
            />
          </svg>
          回答反馈
        </h4>
        <button
          onClick={handleReset}
          className="text-xs text-gray-400 hover:text-gray-600 transition-colors"
        >
          取消
        </button>
      </div>

      {/* 是否有帮助 */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          这个回答对您有帮助吗？<span className="text-red-500">*</span>
        </label>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setHelpful(true)}
            className={`flex-1 flex items-center justify-center gap-2 px-4 py-2 rounded-lg border transition-all ${
              helpful === true
                ? "bg-green-100 border-green-500 text-green-700"
                : "bg-white border-gray-300 text-gray-600 hover:bg-gray-50"
            }`}
          >
            <svg
              className="w-5 h-5"
              fill={helpful === true ? "currentColor" : "none"}
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5"
              />
            </svg>
            <span className="text-sm font-medium">有帮助</span>
          </button>
          <button
            type="button"
            onClick={() => setHelpful(false)}
            className={`flex-1 flex items-center justify-center gap-2 px-4 py-2 rounded-lg border transition-all ${
              helpful === false
                ? "bg-red-100 border-red-500 text-red-700"
                : "bg-white border-gray-300 text-gray-600 hover:bg-gray-50"
            }`}
          >
            <svg
              className="w-5 h-5"
              fill={helpful === false ? "currentColor" : "none"}
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018a2 2 0 01.485.06l3.76.94m-7 10v5a2 2 0 002 2h.096c.5 0 .905-.405.905-.904 0-.715.211-1.413.608-2.008L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5"
              />
            </svg>
            <span className="text-sm font-medium">无帮助</span>
          </button>
        </div>
      </div>

      {/* 评分区域 */}
      <div className="grid grid-cols-2 gap-4 mb-4">
        <StarRating
          value={accuracyScore}
          onChange={setAccuracyScore}
          label="准确性评分"
        />
        <StarRating
          value={citationScore}
          onChange={setCitationScore}
          label="引用评分"
        />
      </div>

      {/* 疑似幻觉 */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          疑似幻觉？
        </label>
        <div className="flex gap-2">
          {[
            { value: "yes" as HallucinationFlag, label: "是", color: "red" },
            { value: "no" as HallucinationFlag, label: "否", color: "green" },
            { value: "unsure" as HallucinationFlag, label: "不确定", color: "gray" },
          ].map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => setHallucinationFlag(option.value)}
              className={`flex-1 px-3 py-2 text-sm rounded-lg border transition-all ${
                hallucinationFlag === option.value
                  ? option.color === "red"
                    ? "bg-red-100 border-red-500 text-red-700"
                    : option.color === "green"
                    ? "bg-green-100 border-green-500 text-green-700"
                    : "bg-gray-200 border-gray-500 text-gray-700"
                  : "bg-white border-gray-300 text-gray-600 hover:bg-gray-50"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>

      {/* 备注 */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          备注（可选）
        </label>
        <textarea
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          placeholder="请告诉我们您的想法..."
          rows={3}
          maxLength={1000}
          className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
        />
        <p className="text-xs text-gray-400 mt-1 text-right">
          {comment.length}/1000
        </p>
      </div>

      {/* 错误提示 */}
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-600">{error}</p>
        </div>
      )}

      {/* 提交按钮 */}
      <div className="flex gap-2">
        <button
          onClick={handleReset}
          className="flex-1 px-4 py-2 text-sm text-gray-600 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
        >
          取消
        </button>
        <button
          onClick={handleSubmit}
          disabled={isSubmitting || helpful === null}
          className="flex-1 px-4 py-2 text-sm text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
        >
          {isSubmitting ? (
            <>
              <svg
                className="animate-spin w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              提交中...
            </>
          ) : (
            "提交反馈"
          )}
        </button>
      </div>
    </div>
  );
}
