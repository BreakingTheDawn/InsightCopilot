// ========================================
// Project Insight Copilot v0.2
// AgentRun 任务状态组件
// ========================================
// 展示异步 Agent 任务的执行状态
// 包含：加载动画、进度消息、错误显示、重试入口
// ========================================

"use client";

import {
  AgentRun,
  AgentRunStatusType,
  AGENT_RUN_STATUS_LABELS,
  AGENT_RUN_ACTIVE_STATUSES,
  AGENT_RUN_TYPE_LABELS,
} from "@/types";

// ========================================
// 类型定义
// ========================================

/**
 * AgentRunStatus 组件属性
 */
export interface AgentRunStatusProps {
  /**
   * AgentRun 数据
   */
  agentRun: AgentRun | null;
  
  /**
   * 是否正在加载/轮询中
   */
  isLoading?: boolean;
  
  /**
   * 错误信息
   */
  error?: Error | null;
  
  /**
   * 是否超时
   */
  isTimeout?: boolean;
  
  /**
   * 轮询次数（可选）
   */
  pollCount?: number;
  
  /**
   * 重试回调
   */
  onRetry?: () => void;
  
  /**
   * 取消/关闭回调
   */
  onCancel?: () => void;
  
  /**
   * 是否显示为紧凑模式（用于行内显示）
   */
  compact?: boolean;
  
  /**
   * 自定义样式类名
   */
  className?: string;
}

// ========================================
// 骨架屏组件
// ========================================

/**
 * AgentRun 骨架屏
 * 用于任务执行中显示加载状态
 */
function AgentRunSkeleton({ compact = false }: { compact?: boolean }) {
  if (compact) {
    return (
      <div className="flex items-center space-x-3 animate-pulse">
        <div className="w-8 h-8 bg-gray-200 rounded-full"></div>
        <div className="flex-1 space-y-2">
          <div className="h-4 bg-gray-200 rounded w-3/4"></div>
          <div className="h-3 bg-gray-200 rounded w-1/2"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6">
      <div className="animate-pulse space-y-6">
        {/* 头部状态行 */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 bg-gray-200 rounded-full"></div>
            <div className="space-y-2">
              <div className="h-5 bg-gray-200 rounded w-32"></div>
              <div className="h-4 bg-gray-200 rounded w-24"></div>
            </div>
          </div>
          <div className="h-6 bg-gray-200 rounded w-20"></div>
        </div>

        {/* 进度条 */}
        <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
          <div className="h-full bg-blue-400 rounded-full animate-pulse" style={{ width: "40%" }}></div>
        </div>

        {/* 内容区域骨架 */}
        <div className="space-y-3">
          <div className="h-4 bg-gray-200 rounded w-full"></div>
          <div className="h-4 bg-gray-200 rounded w-5/6"></div>
          <div className="h-4 bg-gray-200 rounded w-4/6"></div>
        </div>
      </div>
    </div>
  );
}

// ========================================
// 状态图标组件
// ========================================

/**
 * 状态图标
 */
function StatusIcon({ status, size = "md" }: { status: AgentRunStatusType; size?: "sm" | "md" | "lg" }) {
  const sizeClasses = {
    sm: "w-4 h-4",
    md: "w-6 h-6",
    lg: "w-8 h-8",
  };

  const spinClasses = AGENT_RUN_ACTIVE_STATUSES.includes(status) ? "animate-spin" : "";

  const icons: Record<AgentRunStatusType, React.ReactNode> = {
    pending: (
      <svg className={`${sizeClasses[size]} text-gray-400 ${spinClasses}`} fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
      </svg>
    ),
    running: (
      <svg className={`${sizeClasses[size]} text-blue-500 ${spinClasses}`} fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
      </svg>
    ),
    retrieving: (
      <svg className={`${sizeClasses[size]} text-cyan-500 ${spinClasses}`} fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
      </svg>
    ),
    generating: (
      <svg className={`${sizeClasses[size]} text-purple-500 ${spinClasses}`} fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
      </svg>
    ),
    checking: (
      <svg className={`${sizeClasses[size]} text-yellow-500 ${spinClasses}`} fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
      </svg>
    ),
    completed: (
      <svg className={`${sizeClasses[size]} text-green-500`} fill="none" viewBox="0 0 24 24">
        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
      </svg>
    ),
    failed: (
      <svg className={`${sizeClasses[size]} text-red-500`} fill="none" viewBox="0 0 24 24">
        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
      </svg>
    ),
  };

  return <>{icons[status]}</>;
}

// ========================================
// 主组件
// ========================================

export function AgentRunStatus({
  agentRun,
  isLoading = false,
  error = null,
  isTimeout = false,
  pollCount = 0,
  onRetry,
  onCancel,
  compact = false,
  className = "",
}: AgentRunStatusProps) {
  // ========================================
  // 状态判断
  // ========================================
  const status = agentRun?.status;
  const statusConfig = status ? AGENT_RUN_STATUS_LABELS[status] : null;
  const taskName = agentRun?.agent_type ? AGENT_RUN_TYPE_LABELS[agentRun.agent_type] || agentRun.agent_type : "任务";

  // ========================================
  // 显示骨架屏的情况
  // ========================================
  const showSkeleton = !agentRun && isLoading;

  if (showSkeleton) {
    return <AgentRunSkeleton compact={compact} />;
  }

  if (!agentRun && !isLoading && !error) {
    return null;
  }

  // ========================================
  // 紧凑模式
  // ========================================
  if (compact) {
    return (
      <div className={`inline-flex items-center space-x-2 ${className}`}>
        {/* 状态图标 */}
        {status && <StatusIcon status={status} size="sm" />}
        
        {/* 状态标签 */}
        {statusConfig && (
          <span className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium ${statusConfig.bgColor} ${statusConfig.color}`}>
            {statusConfig.icon} {statusConfig.label}
          </span>
        )}

        {/* 进度消息 */}
        {agentRun?.progress_message && (
          <span className="text-sm text-gray-600">{agentRun.progress_message}</span>
        )}

        {/* 错误指示器 */}
        {(error || isTimeout) && (
          <span className="text-sm text-red-600">
            {isTimeout ? "执行超时" : error?.message}
          </span>
        )}
      </div>
    );
  }

  // ========================================
  // 完整模式
  // ========================================
  return (
    <div className={`bg-white rounded-xl border border-gray-200 overflow-hidden ${className}`}>
      {/* ======================================== */}
      {/* 头部：任务名称和状态 */}
      {/* ======================================== */}
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-center justify-between">
          {/* 左侧：任务信息 */}
          <div className="flex items-center space-x-4">
            {/* 状态图标 */}
            {status && (
              <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                statusConfig?.bgColor || "bg-gray-100"
              }`}>
                <StatusIcon status={status} size="lg" />
              </div>
            )}

            {/* 任务信息 */}
            <div>
              <h3 className="text-lg font-semibold text-gray-900">
                {taskName}
              </h3>
              <div className="flex items-center space-x-3 mt-1">
                {/* 状态标签 */}
                {statusConfig && (
                  <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${statusConfig.bgColor} ${statusConfig.color}`}>
                    {statusConfig.icon} {statusConfig.label}
                  </span>
                )}

                {/* 轮询次数（调试用） */}
                {pollCount > 0 && (
                  <span className="text-xs text-gray-400">
                    已轮询 {pollCount} 次
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* 右侧：操作按钮 */}
          <div className="flex items-center space-x-2">
            {/* 取消按钮（仅活跃状态显示） */}
            {status && AGENT_RUN_ACTIVE_STATUSES.includes(status) && onCancel && (
              <button
                onClick={onCancel}
                className="inline-flex items-center px-3 py-1.5 text-sm font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
              >
                取消
              </button>
            )}

            {/* 重试按钮（失败或超时显示） */}
            {(status === "failed" || isTimeout) && onRetry && (
              <button
                onClick={onRetry}
                className="inline-flex items-center px-4 py-1.5 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors"
              >
                <svg className="w-4 h-4 mr-1.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                重试
              </button>
            )}
          </div>
        </div>
      </div>

      {/* ======================================== */}
      {/* 进度条（活跃状态显示） */}
      {/* 使用无限滚动动画，更符合"未知时长"任务的 UX */}
      {/* ======================================== */}
      {status && AGENT_RUN_ACTIVE_STATUSES.includes(status) && (
        <div className="px-6 py-3 bg-gray-50">
          <div className="h-2 bg-gray-200 rounded-full overflow-hidden relative">
            {/* 无限滚动动画 - 蓝紫色渐变条从左到右移动 */}
            <div 
              className="absolute inset-y-0 left-0 w-full"
              style={{
                background: 'linear-gradient(90deg, transparent 0%, rgba(59, 130, 246, 0.8) 20%, rgba(168, 85, 247, 0.8) 50%, rgba(59, 130, 246, 0.8) 80%, transparent 100%)',
                animation: 'indeterminate 1.5s linear infinite',
                transform: 'translateX(-100%)',
              }}
            />
          </div>
          {/* 内联样式定义动画 */}
          <style jsx>{`
            @keyframes indeterminate {
              0% {
                transform: translateX(-100%);
              }
              100% {
                transform: translateX(100%);
              }
            }
          `}</style>
        </div>
      )}

      {/* ======================================== */}
      {/* 内容区域 */}
      {/* ======================================== */}
      <div className="p-6">
        {/* 进度消息 */}
        {agentRun?.progress_message && (
          <div className="mb-4">
            <p className="text-sm text-gray-700">
              <span className="font-medium">当前进度：</span>
              {agentRun.progress_message}
            </p>
          </div>
        )}

        {/* 超时提示 */}
        {isTimeout && (
          <div className="mb-4 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
            <div className="flex items-start">
              <svg className="w-5 h-5 text-yellow-500 mr-3 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <div className="text-sm text-yellow-800">
                <p className="font-medium">任务执行超时</p>
                <p className="mt-1">
                  任务执行时间已超过预设阈值。您可以：
                </p>
                <ul className="mt-2 space-y-1 text-yellow-700">
                  <li>• 点击「重试」重新执行任务</li>
                  <li>• 稍后在任务记录中查看结果</li>
                  <li>• 检查项目资料是否过大或网络连接是否正常</li>
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* 错误信息（失败状态） */}
        {(status === "failed" || error) && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
            <div className="flex items-start">
              <svg className="w-5 h-5 text-red-500 mr-3 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div className="text-sm text-red-800">
                <p className="font-medium">任务执行失败</p>
                <div className="mt-2 p-3 bg-white rounded border border-red-200">
                  <p className="font-mono text-xs text-red-600 whitespace-pre-wrap">
                    {agentRun?.error_message || error?.message || "未知错误"}
                  </p>
                </div>
                <p className="mt-3 text-red-700">
                  可能的原因：
                </p>
                <ul className="mt-1 space-y-1 text-red-700">
                  <li>• AI 服务暂时不可用</li>
                  <li>• 项目资料格式不兼容</li>
                  <li>• 网络连接问题</li>
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* 完成状态提示 */}
        {status === "completed" && (
          <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
            <div className="flex items-start">
              <svg className="w-5 h-5 text-green-500 mr-3 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div className="text-sm text-green-800">
                <p className="font-medium">任务执行完成</p>
                <p className="mt-1">
                  分析结果已就绪，可以在下方查看。
                </p>
                {/* 统计信息 */}
                {agentRun && (agentRun.token_usage !== null || agentRun.latency_ms !== null) && (
                  <div className="mt-3 flex flex-wrap gap-4 text-xs text-green-700">
                    {agentRun.token_usage !== null && (
                      <span>Token 消耗：{agentRun.token_usage}</span>
                    )}
                    {agentRun.latency_ms !== null && (
                      <span>执行耗时：{(agentRun.latency_ms / 1000).toFixed(1)} 秒</span>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ========================================
// 便捷导出
// ========================================

export { AgentRunSkeleton, StatusIcon };