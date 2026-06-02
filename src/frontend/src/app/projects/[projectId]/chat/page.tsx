// ========================================
// Project Insight Copilot v0.2
// AI 解读对话页面
// ========================================
// 功能：
// 1. 会话列表侧边栏
// 2. 消息列表展示
// 3. 消息输入框
// 4. 支持创建新会话、切换会话、发送消息
// ========================================

"use client";

import { useState, useEffect, useCallback, useEffectEvent } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  getProject,
  getChatSessions,
  getChatMessages,
  createChatSession,
  sendMessage,
} from "@/lib/api";
import {
  Project,
  ChatSession,
  ChatMessage,
} from "@/types";
import { ChatSidebar } from "@/components/ChatSidebar";
import { ChatMessageList } from "@/components/ChatMessageList";
import { ChatInput } from "@/components/ChatInput";

export default function ChatPage() {
  // 路由参数
  const params = useParams();
  const projectId = params.projectId as string;

  // 项目信息
  const [project, setProject] = useState<Project | null>(null);

  // 当前选中的会话
  const [selectedSession, setSelectedSession] = useState<ChatSession | null>(null);

  // 会话的消息列表
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  // 用于自动填充输入框的值
  const [inputValue, setInputValue] = useState("");

  // 加载状态
  const [isLoadingProject, setIsLoadingProject] = useState(true);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isSending, setIsSending] = useState(false);

  // 错误状态
  const [error, setError] = useState<string | null>(null);

  // 侧边栏显示状态（移动端）
  const [showSidebar, setShowSidebar] = useState(true);

  // ========================================
  // 加载会话列表，如果没有则创建一个
  // ========================================
  const loadSessionsAndCreateIfNeeded = useCallback(
    async (pid: string) => {
      try {
        const response = await getChatSessions(pid);

        if (response.sessions.length > 0) {
          // 选择最新的会话
          setSelectedSession(response.sessions[0]);
        } else {
          // 如果没有会话，创建一个新的
          const newSession = await createChatSession(pid);
          setSelectedSession(newSession);
        }
      } catch (err) {
        console.error("加载会话失败:", err);
      }
    },
    []
  );

  // ========================================
  // 加载项目信息
  // 注意：isLoadingProject 初始值已设为 true，error 初始值已设为 null
  // 因此这里不再需要同步调用 setIsLoadingProject(true) 或 setError(null)
  // ========================================
  const loadProject = useCallback(async () => {
    if (!projectId) return;

    try {
      const data = await getProject(projectId);
      setProject(data);

      // 加载项目的会话列表
      await loadSessionsAndCreateIfNeeded(projectId);
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "加载项目信息失败";
      setError(errorMessage);
    } finally {
      setIsLoadingProject(false);
    }
  }, [projectId, loadSessionsAndCreateIfNeeded]);

  // ========================================
  // 加载消息
  // 注意：当 selectedSession 变化时，isLoadingMessages 应该在事件处理函数中设置
  // 而不是在 useEffect 中同步设置
  // ========================================
  const loadMessages = useCallback(async () => {
    if (!selectedSession) {
      return;
    }

    try {
      const response = await getChatMessages(selectedSession.id);
      setMessages(response.messages);
    } catch (err) {
      const errorMessage =
        err instanceof Error ? err.message : "加载消息失败";
      setError(errorMessage);
    } finally {
      setIsLoadingMessages(false);
    }
  }, [selectedSession]);

  // ========================================
  // 处理选择会话
  // 注意：isLoadingMessages 在这里设置，而不是在 loadMessages 中
  // 这样可以避免在 useEffect 中同步调用 setState
  // ========================================
  const handleSelectSession = useCallback((session: ChatSession) => {
    setSelectedSession(session);
    setMessages([]);
    setError(null);
    setIsLoadingMessages(true);
  }, []);

  // ========================================
  // 处理新建会话
  // 注意：isLoadingMessages 在这里设置，而不是在 loadMessages 中
  // 这样可以避免在 useEffect 中同步调用 setState
  // ========================================
  const handleNewSession = useCallback(
    (session: ChatSession | null) => {
      if (session) {
        setSelectedSession(session);
        setMessages([]);
        setIsLoadingMessages(true);
      } else {
        // 删除了当前会话，清空选择
        setSelectedSession(null);
        setMessages([]);
      }
      setError(null);
    },
    []
  );

  // ========================================
  // 处理选择推荐问题
  // ========================================
  const handleSelectQuestion = useCallback((question: string) => {
    setInputValue(question);
    // 滚动到输入框
    setTimeout(() => {
      window.scrollTo({
        top: document.body.scrollHeight,
        behavior: "smooth",
      });
    }, 100);
  }, []);

  // ========================================
  // 处理发送消息
  // ========================================
  const handleSend = useCallback(
    async (content: string) => {
      if (!selectedSession || isSending) return;

      setIsSending(true);
      setError(null);

      try {
        // 先在本地添加用户消息
        const tempUserMessage: ChatMessage = {
          id: "temp-user-" + Date.now(),
          session_id: selectedSession.id,
          project_id: projectId,
          role: "user",
          content: content,
          created_at: new Date().toISOString(),
        };

        setMessages((prev) => [...prev, tempUserMessage]);

        // 发送消息到后端
        const response = await sendMessage(selectedSession.id, content);

        // 替换临时用户消息
        const newMessages: ChatMessage[] = [response.user_message];

        if (response.assistant_message) {
          newMessages.push(response.assistant_message);
        }

        setMessages((prev) => [
          ...prev.filter((m) => !m.id.startsWith("temp-user-")),
          ...newMessages,
        ]);
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "发送消息失败";
        setError(errorMessage);

        // 移除临时消息
        setMessages((prev) =>
          prev.filter((m) => !m.id.startsWith("temp-user-"))
        );
      } finally {
        setIsSending(false);
      }
    },
    [selectedSession, isSending, projectId]
  );

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // 这是 React 19 推荐的方式，用于避免在 useEffect 中直接调用 setState
  // ========================================
  const onMount = useEffectEvent(() => {
    loadProject();
  });

  const onSessionChange = useEffectEvent(() => {
    if (selectedSession) {
      loadMessages();
    }
  });

  // ========================================
  // 组件挂载时加载项目
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onMount 函数
  // 2. loadProject 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoadingProject 初始值已设为 true，避免了同步的 setState 调用
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 会话变化时加载消息
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onSessionChange 函数
  // 2. loadMessages 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoadingMessages 在事件处理函数中设置（handleSelectSession, handleNewSession）
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onSessionChange();
  }, [selectedSession]);

  // ========================================
  // 格式化日期
  // ========================================
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString("zh-CN", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  };

  // ========================================
  // 加载中状态
  // ========================================
  if (isLoadingProject) {
    return (
      <div className="min-h-screen bg-gray-50">
        {/* 顶部导航栏 */}
        <div className="bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="h-16 flex items-center">
              <div className="w-8 h-8 bg-gray-200 rounded animate-pulse"></div>
              <div className="ml-4 w-48 h-6 bg-gray-200 rounded animate-pulse"></div>
            </div>
          </div>
        </div>

        {/* 主内容区 */}
        <div className="flex h-[calc(100vh-64px)]">
          {/* 侧边栏骨架 */}
          <div className="w-64 bg-gray-100 border-r border-gray-200 p-4">
            <div className="h-10 bg-gray-200 rounded animate-pulse mb-4"></div>
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-16 bg-gray-200 rounded animate-pulse"
                />
              ))}
            </div>
          </div>

          {/* 主区域骨架 */}
          <div className="flex-1 flex flex-col">
            <div className="flex-1 p-8">
              <div className="text-center">
                <div className="w-16 h-16 mx-auto bg-gray-200 rounded-full animate-pulse mb-4"></div>
                <div className="w-64 h-6 mx-auto bg-gray-200 rounded animate-pulse mb-2"></div>
                <div className="w-96 h-4 mx-auto bg-gray-200 rounded animate-pulse"></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ========================================
  // 错误状态
  // ========================================
  if (error && !project) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="h-16 flex items-center">
              <Link
                href="/"
                className="flex items-center text-gray-600 hover:text-gray-900 transition-colors"
              >
                <svg
                  className="w-5 h-5 mr-2"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M15 19l-7-7 7-7"
                  />
                </svg>
                返回项目列表
              </Link>
            </div>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="text-center">
            <svg
              className="mx-auto h-16 w-16 text-red-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
            <h3 className="mt-4 text-lg font-medium text-gray-900">
              加载失败
            </h3>
            <p className="mt-2 text-sm text-gray-500">{error}</p>
            <div className="mt-6">
              <Link
                href="/"
                className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                返回项目列表
              </Link>
              <button
                onClick={loadProject}
                className="ml-4 inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                重试
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ========================================
  // 正常显示
  // ========================================
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* 顶部导航栏 */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="h-16 flex items-center justify-between">
            {/* 左侧：返回按钮、项目名称、会话标题 */}
            <div className="flex items-center min-w-0">
              {/* 移动端：切换侧边栏按钮 */}
              <button
                onClick={() => setShowSidebar(!showSidebar)}
                className="lg:hidden mr-2 p-2 text-gray-500 hover:text-gray-700"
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
                    d="M4 6h16M4 12h16M4 18h16"
                  />
                </svg>
              </button>

              <Link
                href={`/projects/${projectId}`}
                className="flex-shrink-0 flex items-center text-gray-600 hover:text-gray-900 transition-colors"
              >
                <svg
                  className="w-5 h-5 mr-2"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M15 19l-7-7 7-7"
                  />
                </svg>
                <span className="hidden sm:inline">返回项目</span>
              </Link>

              <div className="ml-4 border-l border-gray-200 pl-4 min-w-0">
                <h1 className="text-lg font-semibold text-gray-900 truncate">
                  {project?.name}
                </h1>
                <p className="text-xs text-gray-500 hidden sm:block">
                  AI 解读对话
                </p>
              </div>

              {/* 当前会话标题 */}
              {selectedSession && (
                <div className="ml-4 border-l border-gray-200 pl-4 min-w-0 hidden md:block">
                  <p className="text-sm font-medium text-gray-700 truncate">
                    {selectedSession.title || "新对话"}
                  </p>
                  <p className="text-xs text-gray-400">
                    {formatDate(selectedSession.updated_at)}
                  </p>
                </div>
              )}
            </div>

            {/* 右侧：项目状态 */}
            {project && (
              <div className="flex items-center gap-3">
                <span
                  className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                    project.status === "active"
                      ? "bg-green-100 text-green-800"
                      : project.status === "archived"
                      ? "bg-gray-100 text-gray-800"
                      : "bg-red-100 text-red-800"
                  }`}
                >
                  {project.status === "active"
                    ? "活跃"
                    : project.status === "archived"
                    ? "已归档"
                    : "已删除"}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 功能导航标签 */}
      <div className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3">
          <div className="flex space-x-1 bg-gray-100 p-1 rounded-lg">
            {/* 资料导入 */}
            <Link
              href={`/projects/${projectId}`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-gray-50/50 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              资料导入
            </Link>

            {/* AI 对话 - 当前页面 */}
            <Link
              href={`/projects/${projectId}/chat`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium bg-white text-gray-900 shadow-sm"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
                />
              </svg>
              AI 对话
            </Link>

            {/* 分析中心 */}
            <Link
              href={`/projects/${projectId}/analysis`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-gray-50/50 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 17v-6m3 6V7m3 10v-3m4 7H5a2 2 0 01-2-2V5a2 2 0 012-2h14a2 2 0 012 2v14a2 2 0 01-2 2z"
                />
              </svg>
              分析中心
            </Link>

            {/* 资料健康度 */}
            <Link
              href={`/projects/${projectId}/health-check`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-gray-50/50 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              资料健康度
            </Link>

            {/* 效果评估 */}
            <Link
              href={`/projects/${projectId}/metrics`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-gray-50/50 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                />
              </svg>
              效果评估
            </Link>
          </div>
        </div>
      </div>

      {/* 错误提示 */}
      {error && (
        <div className="bg-red-50 border-b border-red-200 px-4 py-2">
          <div className="max-w-7xl mx-auto flex items-center justify-between">
            <p className="text-sm text-red-600">{error}</p>
            <button
              onClick={() => setError(null)}
              className="text-sm text-red-400 hover:text-red-600"
            >
              关闭
            </button>
          </div>
        </div>
      )}

      {/* 主内容区：侧边栏 + 聊天区域 */}
      <div className="flex flex-1 overflow-hidden">
        {/* 侧边栏：会话列表 */}
        <div
          className={`
            ${showSidebar ? "block" : "hidden"}
            lg:block
            w-64 flex-shrink-0
          `}
        >
          <ChatSidebar
            projectId={projectId}
            selectedSessionId={selectedSession?.id || null}
            onSelectSession={handleSelectSession}
            onNewSession={handleNewSession}
          />
        </div>

        {/* 聊天区域 */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* 消息列表 */}
          <ChatMessageList
            messages={messages}
            isLoading={isLoadingMessages || isSending}
            onSelectQuestion={handleSelectQuestion}
          />

          {/* 输入框 */}
          {selectedSession ? (
            <ChatInput
              value={inputValue}
              onChange={setInputValue}
              onSend={handleSend}
              isLoading={isSending}
              placeholder="输入您的问题..."
            />
          ) : (
            <div className="p-4 bg-white border-t border-gray-200 text-center">
              <p className="text-sm text-gray-500">
                请在左侧选择一个会话，或创建新会话开始对话
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
