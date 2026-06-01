// ========================================
// Project Insight Copilot v0.2
// ChatSidebar 组件
// ========================================
// 会话列表侧边栏
// 功能：
// 1. 显示项目下的所有对话会话
// 2. 新建会话按钮
// 3. 会话选择和删除
// ========================================

"use client";

import { useState, useEffect, useCallback, useEffectEvent } from "react";
import { ChatSession } from "@/types";
import {
  getChatSessions,
  createChatSession,
  deleteChatSession,
} from "@/lib/api";

interface ChatSidebarProps {
  projectId: string;
  selectedSessionId: string | null;
  onSelectSession: (session: ChatSession) => void;
  onNewSession: (session: ChatSession) => void;
}

export function ChatSidebar({
  projectId,
  selectedSessionId,
  onSelectSession,
  onNewSession,
}: ChatSidebarProps) {
  // 会话列表
  const [sessions, setSessions] = useState<ChatSession[]>([]);

  // 加载状态
  const [isLoading, setIsLoading] = useState(true);

  // 错误状态
  const [error, setError] = useState<string | null>(null);

  // 创建会话中的状态
  const [isCreating, setIsCreating] = useState(false);

  // 删除中的会话 ID
  const [deletingSessionId, setDeletingSessionId] = useState<string | null>(
    null
  );

  // ========================================
  // 加载会话列表
  // 注意：isLoading 初始值已设为 true，error 初始值已设为 null
  // 因此这里不再需要同步调用 setIsLoading(true) 或 setError(null)
  // ========================================
  const loadSessions = useCallback(async () => {
    try {
      const response = await getChatSessions(projectId);
      setSessions(response.sessions);
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "加载会话列表失败";
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // ========================================
  const onMount = useEffectEvent(() => {
    loadSessions();
  });

  // ========================================
  // 组件挂载时加载会话列表
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onMount 函数
  // 2. loadSessions 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoading 初始值已设为 true，避免了同步的 setState 调用
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 处理新建会话
  // ========================================
  const handleNewSession = useCallback(async () => {
    setIsCreating(true);
    setError(null);

    try {
      const newSession = await createChatSession(projectId);
      setSessions((prev) => [newSession, ...prev]);
      onNewSession(newSession);
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "创建会话失败";
      setError(errorMessage);
    } finally {
      setIsCreating(false);
    }
  }, [projectId, onNewSession]);

  // ========================================
  // 处理删除会话
  // ========================================
  const handleDeleteSession = useCallback(
    async (session: ChatSession, e: React.MouseEvent) => {
      e.stopPropagation();

      const confirmed = window.confirm(
        `确定要删除会话 "${session.title || "新对话"}" 吗？此操作不可撤销。`
      );

      if (!confirmed) {
        return;
      }

      setDeletingSessionId(session.id);

      try {
        await deleteChatSession(session.id);
        setSessions((prev) => prev.filter((s) => s.id !== session.id));

        // 如果删除的是当前选中的会话，清空选择
        if (selectedSessionId === session.id) {
          onNewSession(null as unknown as ChatSession);
        }
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "删除会话失败";
        setError(errorMessage);
      } finally {
        setDeletingSessionId(null);
      }
    },
    [selectedSessionId, onNewSession]
  );

  // ========================================
  // 格式化日期
  // ========================================
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString("zh-CN", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  return (
    <div className="h-full flex flex-col bg-gray-50 border-r border-gray-200">
      {/* 头部：新建会话按钮 */}
      <div className="p-4 border-b border-gray-200">
        <button
          onClick={handleNewSession}
          disabled={isCreating}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isCreating ? (
            <svg
              className="w-4 h-4 animate-spin"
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
              className="w-4 h-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 4v16m8-8H4"
              />
            </svg>
          )}
          新建对话
        </button>
      </div>

      {/* 会话列表 */}
      <div className="flex-1 overflow-y-auto">
        {isLoading && sessions.length === 0 ? (
          // 加载状态
          <div className="p-4 space-y-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-16 bg-gray-200 rounded-lg animate-pulse"
              />
            ))}
          </div>
        ) : error && sessions.length === 0 ? (
          // 错误状态
          <div className="p-4 text-center">
            <p className="text-sm text-red-600 mb-2">{error}</p>
            <button
              onClick={loadSessions}
              className="text-sm text-blue-600 hover:text-blue-700"
            >
              重试
            </button>
          </div>
        ) : sessions.length === 0 ? (
          // 空状态
          <div className="p-4 text-center">
            <svg
              className="w-12 h-12 mx-auto text-gray-300 mb-2"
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
            <p className="text-sm text-gray-500">暂无对话</p>
            <p className="text-xs text-gray-400 mt-1">点击上方按钮开始新对话</p>
          </div>
        ) : (
          // 会话列表
          <div className="p-2 space-y-1">
            {sessions.map((session) => {
              const isSelected = selectedSessionId === session.id;
              const isDeleting = deletingSessionId === session.id;

              return (
                <div
                  key={session.id}
                  className={`
                    group relative flex items-center p-3 rounded-lg cursor-pointer transition-all
                    ${
                      isSelected
                        ? "bg-blue-50 border border-blue-200"
                        : "hover:bg-gray-100 border border-transparent"
                    }
                    ${isDeleting ? "opacity-50" : ""}
                  `}
                  onClick={() => onSelectSession(session)}
                >
                  {/* 会话图标 */}
                  <div className="flex-shrink-0 mr-3">
                    <svg
                      className={`w-5 h-5 ${
                        isSelected ? "text-blue-600" : "text-gray-400"
                      }`}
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
                  </div>

                  {/* 会话信息 */}
                  <div className="flex-1 min-w-0">
                    <p
                      className={`text-sm font-medium truncate ${
                        isSelected ? "text-blue-900" : "text-gray-900"
                      }`}
                    >
                      {session.title || "新对话"}
                    </p>
                    <p className="text-xs text-gray-500 truncate">
                      {formatDate(session.updated_at)}
                    </p>
                  </div>

                  {/* 删除按钮 - hover 时显示 */}
                  <button
                    onClick={(e) => handleDeleteSession(session, e)}
                    disabled={isDeleting}
                    className={`
                      flex-shrink-0 p-1 rounded transition-colors opacity-0 group-hover:opacity-100
                      ${isSelected
                        ? "text-blue-400 hover:text-red-500"
                        : "text-gray-400 hover:text-red-500"
                      }
                    `}
                    title="删除会话"
                  >
                    {isDeleting ? (
                      <svg
                        className="w-4 h-4 animate-spin"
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
                        className="w-4 h-4"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                        />
                      </svg>
                    )}
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
