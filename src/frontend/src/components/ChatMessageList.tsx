// ========================================
// Project Insight Copilot v0.2
// ChatMessageList 组件
// ========================================
// 消息列表组件
// 功能：
// 1. 显示用户消息
// 2. 显示 AI 回答（结构化）
// 3. 支持滚动到底部
// ========================================

"use client";

import { useEffect, useRef } from "react";
import { ChatMessage } from "@/types";
import { AIResponse } from "./AIResponse";

interface ChatMessageListProps {
  messages: ChatMessage[];
  isLoading: boolean;
  onSelectQuestion: (question: string) => void;
}

export function ChatMessageList({
  messages,
  isLoading,
  onSelectQuestion,
}: ChatMessageListProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // 当消息更新时滚动到底部
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  // 格式化时间
  const formatTime = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleTimeString("zh-CN", {
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // 空状态
  if (messages.length === 0 && !isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="text-center">
          <svg
            className="w-16 h-16 mx-auto text-gray-300 mb-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
            />
          </svg>
          <h3 className="text-lg font-medium text-gray-700 mb-2">
            开始新对话
          </h3>
          <p className="text-sm text-gray-500 max-w-md">
            输入您的问题，AI 将基于项目资料为您提供结构化回答。
            回答将包含：结论摘要、已确认信息、合理推断、不确定点和建议追问。
          </p>
          
          {/* 示例问题 */}
          <div className="mt-6 space-y-2">
            <p className="text-xs font-medium text-gray-400 uppercase tracking-wider mb-3">
              您可以问
            </p>
            <button
              onClick={() => onSelectQuestion("这个项目的主要模块有哪些？")}
              className="block w-full text-left px-4 py-2 text-sm text-blue-600 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
            >
              这个项目的主要模块有哪些？
            </button>
            <button
              onClick={() => onSelectQuestion("项目的核心业务流程是什么？")}
              className="block w-full text-left px-4 py-2 text-sm text-blue-600 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
            >
              项目的核心业务流程是什么？
            </button>
            <button
              onClick={() => onSelectQuestion("有哪些潜在的风险点？")}
              className="block w-full text-left px-4 py-2 text-sm text-blue-600 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
            >
              有哪些潜在的风险点？
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      ref={scrollRef}
      className="flex-1 overflow-y-auto"
    >
      <div className="max-w-4xl mx-auto py-6 px-4 space-y-6">
        {/* 消息列表 */}
        {messages.map((message, index) => (
          <div
            key={message.id || index}
            className={`flex gap-4 ${
              message.role === "user" ? "justify-end" : "justify-start"
            }`}
          >
            {/* AI 头像 */}
            {message.role === "assistant" && (
              <div className="flex-shrink-0 w-10 h-10 rounded-full bg-blue-600 flex items-center justify-center">
                <svg
                  className="w-6 h-6 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                  />
                </svg>
              </div>
            )}

            {/* 消息气泡 */}
            <div
              className={`
                max-w-3xl
                ${
                  message.role === "user"
                    ? "bg-blue-600 text-white rounded-2xl rounded-tr-md px-4 py-3"
                    : "bg-white border border-gray-200 rounded-2xl rounded-tl-md px-4 py-4 shadow-sm"
                }
              `}
            >
              {/* 时间戳（AI 消息显示） */}
              {message.role === "assistant" && (
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-medium text-gray-500">
                    AI 助手
                  </span>
                  <span className="text-xs text-gray-400">
                    {formatTime(message.created_at)}
                  </span>
                </div>
              )}

              {/* 用户消息 - 简单显示 */}
              {message.role === "user" && (
                <div>
                  <p className="text-sm leading-relaxed">{message.content}</p>
                  <p className="text-xs text-blue-200 mt-2">
                    {formatTime(message.created_at)}
                  </p>
                </div>
              )}

              {/* AI 消息 - 结构化显示 */}
              {message.role === "assistant" && (
                <AIResponse
                  message={message}
                  onSelectQuestion={onSelectQuestion}
                />
              )}
            </div>

            {/* 用户头像 */}
            {message.role === "user" && (
              <div className="flex-shrink-0 w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center">
                <svg
                  className="w-6 h-6 text-gray-500"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                  />
                </svg>
              </div>
            )}
          </div>
        ))}

        {/* 加载中状态 */}
        {isLoading && (
          <div className="flex gap-4 justify-start">
            {/* AI 头像 */}
            <div className="flex-shrink-0 w-10 h-10 rounded-full bg-blue-600 flex items-center justify-center">
              <svg
                className="w-6 h-6 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                />
              </svg>
            </div>

            {/* 加载动画 */}
            <div className="bg-white border border-gray-200 rounded-2xl rounded-tl-md px-4 py-4 shadow-sm">
              <div className="flex items-center gap-2">
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                  <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
                </div>
                <span className="text-sm text-gray-500">AI 正在思考中...</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
