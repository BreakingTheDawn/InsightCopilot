// ========================================
// Project Insight Copilot v0.2
// ChatInput 组件
// ========================================
// 对话输入框组件
// 功能：
// 1. 用户输入问题
// 2. 支持 Enter 发送，Shift+Enter 换行
// 3. 显示发送状态
// 4. 支持自动调整高度
// 注意：这是一个完全受控组件，value 和 onChange 由父组件控制
// ========================================

"use client";

import { useRef, useEffect } from "react";

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: (message: string) => void;
  isLoading: boolean;
  placeholder?: string;
}

export function ChatInput({
  value,
  onChange,
  onSend,
  isLoading,
  placeholder = "输入您的问题...",
}: ChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // 自动调整文本域高度
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(
        textareaRef.current.scrollHeight,
        200
      )}px`;
    }
  }, [value]);

  // 处理键盘事件
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Enter 发送，Shift+Enter 换行
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // 处理发送
  const handleSend = () => {
    const trimmedValue = value.trim();
    if (trimmedValue && !isLoading) {
      onSend(trimmedValue);
      onChange("");
    }
  };

  return (
    <div className="p-4 bg-white border-t border-gray-200">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-end gap-2">
          {/* 文本输入框 */}
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={value}
              onChange={(e) => onChange(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={isLoading}
              rows={1}
              className={`
                w-full px-4 py-3 rounded-xl border resize-none
                focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent
                transition-colors
                ${
                  isLoading
                    ? "bg-gray-50 text-gray-400 cursor-not-allowed border-gray-200"
                    : "bg-white text-gray-900 border-gray-300 placeholder-gray-400"
                }
              `}
              style={{ minHeight: "48px", maxHeight: "200px" }}
            />
          </div>

          {/* 发送按钮 */}
          <button
            onClick={handleSend}
            disabled={isLoading || !value.trim()}
            className={`
              flex-shrink-0 flex items-center justify-center
              w-12 h-12 rounded-xl
              transition-all duration-200
              ${
                isLoading || !value.trim()
                  ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                  : "bg-blue-600 text-white hover:bg-blue-700 shadow-md hover:shadow-lg"
              }
            `}
            title={isLoading ? "正在发送..." : "发送消息"}
          >
            {isLoading ? (
              <svg
                className="w-5 h-5 animate-spin"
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
            ) : (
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
                  d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
                />
              </svg>
            )}
          </button>
        </div>

        {/* 提示文本 */}
        <div className="mt-2 flex items-center justify-between text-xs text-gray-400">
          <span>按 Enter 发送，Shift+Enter 换行</span>
          <span>AI 回答仅供参考，请验证关键信息</span>
        </div>
      </div>
    </div>
  );
}
