// ========================================
// Project Insight Copilot v0.2
// 分析任务页面
// ========================================
// 展示各种 AI 分析任务入口
// 使用 AgentRun Hook 进行异步任务轮询
// ========================================

"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { getProject } from "@/lib/api";
import { 
  Project, 
  ANALYSIS_TASKS, 
  validateProjectOverviewOutput,
  validateCitations,
  validateQuestionRoadmapOutput,
  validateRiskHandoverOutput,
  validateCallChainOutput,
} from "@/types";
import { useHealthCheck } from "@/hooks/useHealthCheck";
import { useAgentRun } from "@/hooks/useAgentRun";
import { LowHealthWarningModal } from "@/components/LowHealthWarningModal";
import { AgentRunStatus } from "@/components/AgentRunStatus";
import { ProjectOverviewResult } from "@/components/ProjectOverviewResult";
import { QuestionRoadmapResult } from "@/components/QuestionRoadmapResult";
import { RiskHandoverResult } from "@/components/RiskHandoverResult";
import { CallChainResult } from "@/components/CallChainResult";

// ========================================
// 任务卡片配置
// ========================================

interface TaskCardConfig {
  /** 任务类型 */
  taskType: string;
  /** 任务名称 */
  name: string;
  /** 任务描述 */
  description: string;
  /** 图标（SVG 路径） */
  icon: React.ReactNode;
  /** 任务颜色 */
  colorClass: string;
  /** 背景颜色 */
  bgColorClass: string;
  /** 是否需要健康度检查 */
  needsHealthCheck: boolean;
  /** 是否已开放执行 */
  isAvailable?: boolean;
}

/**
 * 任务卡片配置列表
 */
const TASK_CARDS: TaskCardConfig[] = [
  {
    taskType: ANALYSIS_TASKS.PROJECT_OVERVIEW,
    name: "项目全景地图",
    description: "生成项目整体概览，包括项目背景、核心模块、主流程、关键文件等",
    icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
      </svg>
    ),
    colorClass: "text-blue-600",
    bgColorClass: "bg-blue-50",
    needsHealthCheck: true,
  },
  {
    taskType: ANALYSIS_TASKS.BASIC_MODULE_SUMMARY,
    name: "模块梳理",
    description: "梳理项目的核心模块结构、职责边界和依赖关系",
    icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
      </svg>
    ),
    colorClass: "text-purple-600",
    bgColorClass: "bg-purple-50",
    needsHealthCheck: false,
    isAvailable: false,
  },
  {
    taskType: ANALYSIS_TASKS.RISK_HANDOVER_CHECK,
    name: "风险与交接检查",
    description: "识别项目中的潜在风险点，并生成交接检查清单",
    icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
      </svg>
    ),
    colorClass: "text-orange-600",
    bgColorClass: "bg-orange-50",
    needsHealthCheck: true,
  },
  {
    taskType: ANALYSIS_TASKS.CALL_CHAIN_ANALYSIS,
    name: "调用链分析",
    description: "分析指定业务流程的方法调用链，追踪数据流转路径",
    icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
      </svg>
    ),
    colorClass: "text-green-600",
    bgColorClass: "bg-green-50",
    needsHealthCheck: true,
  },
  {
    taskType: ANALYSIS_TASKS.QUESTION_ROADMAP,
    name: "追问路线",
    description: "生成 5 阶段化追问指南：项目背景、产品业务、系统架构、实现细节、风险交接",
    icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
    colorClass: "text-indigo-600",
    bgColorClass: "bg-indigo-50",
    needsHealthCheck: true,
  },
];

// ========================================
// 主页面组件
// ========================================

export default function AnalysisPage() {
  // 路由参数
  const params = useParams();
  const projectId = params.projectId as string;

  // 项目信息
  const [project, setProject] = useState<Project | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 使用健康度检查 Hook
  const {
    healthReport,
    isLoading: isHealthLoading,
    showWarning,
    targetTask,
    setShowWarning,
    tryExecuteTask,
    confirmAndExecute,
    reloadHealthReport,
  } = useHealthCheck(projectId);

  // 使用 AgentRun Hook 进行异步任务轮询
  const {
    agentRun,
    isLoading: isAgentLoading,
    isPolling,
    error: agentError,
    isTimeout,
    pollCount,
    startTask,
    stopPolling,
    retry,
    reset,
  } = useAgentRun({
    onComplete: (completedRun) => {
      console.log("[AnalysisPage] 任务完成:", completedRun);
      // 任务完成后可以在这里处理结果，比如跳转到结果页面或展示详情
    },
    onError: (err, run) => {
      console.error("[AnalysisPage] 任务失败:", err, run);
    },
  });

  // ========================================
  // 加载项目信息
  // ========================================
  useEffect(() => {
    const loadProject = async () => {
      if (!projectId) return;

      setIsLoading(true);
      setError(null);

      try {
        const data = await getProject(projectId);
        setProject(data);
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "加载项目信息失败";
        setError(errorMessage);
      } finally {
        setIsLoading(false);
      }
    };

    loadProject();
  }, [projectId]);

  // ========================================
  // 执行 Agent 任务
  // ========================================
  const executeAgentTask = useCallback(async (taskType: string) => {
    // 重置之前的任务状态
    reset();
    
    // 启动新任务（内部会自动开始轮询）
    await startTask(projectId, taskType);
  }, [projectId, reset, startTask]);

  // ========================================
  // 处理任务点击
  // ========================================
  const handleTaskClick = (taskConfig: TaskCardConfig) => {
    // 未开放任务只展示入口，不向后端发起请求。
    if (taskConfig.isAvailable === false) {
      return;
    }

    // 如果有任务正在执行，不允许再次点击
    if (isPolling || agentRun?.status === "running" || agentRun?.status === "pending") {
      return;
    }

    if (taskConfig.needsHealthCheck) {
      // 需要健康度检查的任务
      tryExecuteTask(taskConfig.taskType, () =>
        executeAgentTask(taskConfig.taskType)
      );
    } else {
      // 不需要健康度检查的任务，直接执行
      executeAgentTask(taskConfig.taskType);
    }
  };

  // ========================================
  // 处理弹窗关闭
  // ========================================
  const handleModalClose = () => {
    setShowWarning(false);
  };

  // ========================================
  // 检查任务是否正在执行
  // ========================================
  const isTaskActive = (taskType: string): boolean => {
    if (!agentRun) return false;
    return (
      agentRun.agent_type === taskType &&
      ["pending", "running", "retrieving", "generating", "checking"].includes(agentRun.status)
    );
  };

  // ========================================
  // 格式化输出结果（用于预览）
  // ========================================
  const formatOutput = (output: Record<string, unknown> | null): string => {
    if (!output) return "暂无输出";
    return JSON.stringify(output, null, 2);
  };

  // ========================================
  // 获取项目类型显示文本
  // ========================================
  const getTypeLabel = (type: string | null): string => {
    const typeMap: Record<string, string> = {
      web_app: "Web 应用",
      mobile_app: "移动应用",
      backend_service: "后端服务",
      microservice: "微服务",
      library: "类库/框架",
      other: "其他",
    };
    return type ? typeMap[type] || type : "未设置";
  };

  // ========================================
  // 加载中状态
  // ========================================
  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="animate-pulse space-y-6">
            <div className="h-8 bg-gray-200 rounded w-1/3"></div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="h-40 bg-gray-200 rounded-lg"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ========================================
  // 错误状态
  // ========================================
  if (error) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="text-center">
            <h3 className="mt-4 text-lg font-medium text-gray-900">
              加载失败
            </h3>
            <p className="mt-2 text-sm text-gray-500">{error}</p>
            <Link
              href="/"
              className="mt-6 inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700"
            >
              返回项目列表
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ======================================== */}
      {/* 顶部导航栏 */}
      {/* ======================================== */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="h-16 flex items-center justify-between">
            {/* 左侧：返回按钮和项目名称 */}
            <div className="flex items-center min-w-0">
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
                <span className="hidden sm:inline">返回资料导入页</span>
              </Link>

              {project && (
                <div className="ml-4 border-l border-gray-200 pl-4 min-w-0">
                  <h1 className="text-lg font-semibold text-gray-900 truncate">
                    {project.name}
                  </h1>
                  <p className="text-xs text-gray-500 hidden sm:block">
                    {getTypeLabel(project.type || null)}
                  </p>
                </div>
              )}
            </div>

            {/* 右侧：健康度信息 */}
            {healthReport && (
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-500">健康度：</span>
                <span
                  className={`text-sm font-bold ${
                    healthReport.health_score < 40
                      ? "text-red-600"
                      : healthReport.health_score < 60
                      ? "text-orange-600"
                      : healthReport.health_score < 80
                      ? "text-yellow-600"
                      : "text-green-600"
                  }`}
                >
                  {healthReport.health_score}/100
                </span>
                <button
                  onClick={reloadHealthReport}
                  disabled={isHealthLoading}
                  className="p-1.5 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded transition-colors disabled:opacity-50"
                  title="刷新健康度"
                >
                  <svg
                    className={`w-4 h-4 ${isHealthLoading ? "animate-spin" : ""}`}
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
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ======================================== */}
      {/* 主内容区 */}
      {/* ======================================== */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* 页面标题 */}
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-gray-900">AI 分析任务</h2>
          <p className="mt-1 text-sm text-gray-500">
            选择需要执行的 AI 分析任务，系统将基于项目资料生成结构化分析结果
          </p>
        </div>

        {/* 健康度提示条 */}
        {healthReport && healthReport.health_score < 60 && !agentRun && (
          <div className="mb-8 p-4 bg-orange-50 border border-orange-200 rounded-lg">
            <div className="flex items-start">
              <svg
                className="w-5 h-5 text-orange-500 mr-3 mt-0.5 flex-shrink-0"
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
              <div className="text-sm text-orange-800">
                <p className="font-medium">当前资料健康度较低</p>
                <p className="mt-1">
                  执行「项目全景地图」「风险与交接检查」「调用链分析」等高要求任务时，系统会弹出提示。
                  建议先
                  <Link
                    href={`/projects/${projectId}/health-check`}
                    className="text-orange-600 font-medium hover:underline"
                  >
                    查看健康度详情
                  </Link>
                  或
                  <Link
                    href={`/projects/${projectId}`}
                    className="text-orange-600 font-medium hover:underline"
                  >
                    补充更多资料
                  </Link>
                  。
                </p>
              </div>
            </div>
          </div>
        )}

        {/* ======================================== */}
        {/* AgentRun 任务状态组件 */}
        {/* 当有任务时显示 */}
        {/* ======================================== */}
        {agentRun && (
          <div className="mb-8">
            <AgentRunStatus
              agentRun={agentRun}
              isLoading={isAgentLoading}
              error={agentError}
              isTimeout={isTimeout}
              pollCount={pollCount}
              onRetry={retry}
              onCancel={stopPolling}
            />
          </div>
        )}

        {/* ======================================== */}
        {/* 任务完成结果展示 */}
        {/* ======================================== */}
        {agentRun?.status === "completed" && agentRun.output && (
          <div className="mb-8">
            {/* 项目全景地图结果 - 使用结构化展示组件 */}
            {agentRun.agent_type === "project_overview" ? (
              <ProjectOverviewAnalysisContent
                agentRun={agentRun}
                onClose={reset}
              />
            ) : agentRun.agent_type === "question_roadmap" ? (
              <QuestionRoadmapAnalysisContent
                agentRun={agentRun}
                onClose={reset}
              />
            ) : agentRun.agent_type === "risk_handover_check" ? (
              <RiskHandoverAnalysisContent
                agentRun={agentRun}
                onClose={reset}
              />
            ) : agentRun.agent_type === "call_chain_analysis" ? (
              <CallChainAnalysisContent
                agentRun={agentRun}
                onClose={reset}
              />
            ) : (
              /* 其他任务结果 - 使用通用展示 */
              <div className="bg-white rounded-xl border border-gray-200 p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">
                    分析结果
                  </h3>
                  <button
                    onClick={reset}
                    className="inline-flex items-center px-3 py-1.5 text-sm font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                  >
                    关闭
                  </button>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg overflow-auto max-h-96">
                  <pre className="text-sm text-gray-700 whitespace-pre-wrap font-mono">
                    {formatOutput(agentRun.output)}
                  </pre>
                </div>
                {agentRun.citations && agentRun.citations.length > 0 && (
                  <div className="mt-4">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">
                      引用来源 ({agentRun.citations.length})
                    </h4>
                    <div className="space-y-2">
                      {agentRun.citations.map((citation, index) => (
                        <div
                          key={index}
                          className="p-3 bg-blue-50 border border-blue-200 rounded text-sm text-blue-800"
                        >
                          <span className="font-medium">[{index + 1}]</span>{" "}
                          {citation["file_name"] as string || "未知文件"}
                          {citation["start_line"] !== undefined && ` (行 ${citation["start_line"]}-${citation["end_line"]})`}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* ======================================== */}
        {/* 任务卡片网格 */}
        {/* ======================================== */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          {TASK_CARDS.map((taskConfig) => {
            const isExecuting = isTaskActive(taskConfig.taskType);
            // 未开放卡片始终禁用，其余卡片沿用任务执行期间的禁用逻辑。
            const isUnavailable = taskConfig.isAvailable === false;
            const isDisabled = isUnavailable || isPolling || (agentRun !== null && ["pending", "running", "retrieving", "generating", "checking"].includes(agentRun.status));

            return (
              <div
                key={taskConfig.taskType}
                className={`bg-white rounded-xl border border-gray-200 p-6 transition-all ${
                  isDisabled && !isExecuting
                    ? "opacity-50 cursor-not-allowed"
                    : "hover:shadow-lg cursor-pointer group"
                }`}
                onClick={() => !isDisabled && handleTaskClick(taskConfig)}
              >
                <div className="flex items-start justify-between">
                  {/* 左侧：图标和内容 */}
                  <div className="flex items-start">
                    {/* 图标 */}
                    <div
                      className={`p-3 rounded-lg ${taskConfig.bgColorClass} ${taskConfig.colorClass} mr-4`}
                    >
                      {taskConfig.icon}
                    </div>

                    {/* 内容 */}
                    <div>
                      <h3 className={`text-lg font-semibold transition-colors ${
                        isDisabled && !isExecuting
                          ? "text-gray-400"
                          : "text-gray-900 group-hover:text-blue-600"
                      }`}>
                        {taskConfig.name}
                      </h3>
                      <p className="mt-1 text-sm text-gray-500">
                        {taskConfig.description}
                      </p>
                    </div>
                  </div>

                  {/* 右侧：状态标签 */}
                  <div className="flex flex-col items-end gap-2">
                    {/* 未开放任务标签 */}
                    {isUnavailable && (
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-gray-100 text-gray-600">
                        暂未开放
                      </span>
                    )}

                    {/* 需要健康度检查的标签 */}
                    {taskConfig.needsHealthCheck && !isExecuting && !isUnavailable && (
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-yellow-100 text-yellow-800">
                        <svg
                          className="w-3 h-3 mr-1"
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
                        需健康度检查
                      </span>
                    )}

                    {/* 执行状态 */}
                    {isExecuting && (
                      <span className="inline-flex items-center px-2 py-1 rounded text-xs font-medium bg-blue-100 text-blue-800">
                        <svg
                          className="animate-spin w-3 h-3 mr-1"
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
                        执行中...
                      </span>
                    )}
                  </div>
                </div>

                {/* 底部操作区域 */}
                <div className="mt-4 pt-4 border-t border-gray-100">
                  <button
                    disabled={isDisabled}
                    className={`inline-flex items-center text-sm font-medium transition-colors ${
                      isDisabled
                        ? "text-gray-400 cursor-not-allowed"
                        : "text-blue-600 hover:text-blue-700"
                    }`}
                  >
                    {isUnavailable ? (
                      <>
                        暂未开放
                      </>
                    ) : isExecuting ? (
                      <>
                        <svg
                          className="animate-spin w-4 h-4 mr-1.5"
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
                        执行中...
                      </>
                    ) : isDisabled ? (
                      <>
                        等待其他任务完成
                      </>
                    ) : (
                      <>
                        开始执行
                        <svg
                          className="w-4 h-4 ml-1.5 group-hover:translate-x-0.5 transition-transform"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M9 5l7 7-7 7"
                          />
                        </svg>
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {/* ======================================== */}
        {/* 使用说明 */}
        {/* ======================================== */}
        <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <h3 className="text-sm font-medium text-blue-800 mb-2">使用说明</h3>
          <ul className="text-sm text-blue-700 space-y-1">
            <li>
              • 点击任务卡片即可开始执行对应的 AI 分析任务
            </li>
            <li>
              • 标有「需健康度检查」的任务会在执行前检查资料健康度
            </li>
            <li>
              • 任务采用异步执行方式，系统会自动轮询任务状态（每 3-5 秒）
            </li>
            <li>
              • 任务超时时间为 120 秒，超时后可点击重试
            </li>
            <li>
              • 同一时间只能执行一个任务，请等待当前任务完成
            </li>
          </ul>
        </div>
      </div>

      {/* ======================================== */}
      {/* 低健康度警告弹窗 */}
      {/* ======================================== */}
      {targetTask && (
        <LowHealthWarningModal
          isOpen={showWarning}
          healthReport={healthReport}
          targetTask={targetTask}
          onClose={handleModalClose}
          onConfirm={confirmAndExecute}
          projectId={projectId}
        />
      )}
    </div>
  );
}

// ========================================
// 子组件：项目全景地图分析内容
// 负责数据验证和结果展示
// ========================================

interface ProjectOverviewAnalysisContentProps {
  agentRun: {
    output: unknown;
    citations?: unknown;
  };
  onClose?: () => void;
}

/**
 * 项目全景地图分析内容组件
 * 包含数据验证逻辑，确保后端返回的数据结构正确
 * 如果验证失败，显示错误提示和原始数据供调试
 */
function ProjectOverviewAnalysisContent({
  agentRun,
  onClose,
}: ProjectOverviewAnalysisContentProps) {
  // 验证输出数据
  const validatedOutput = validateProjectOverviewOutput(
    agentRun.output,
    "agentRun.output"
  );

  // 验证引用来源
  const validatedCitations = agentRun.citations
    ? validateCitations(agentRun.citations, "agentRun.citations")
    : null;

  // 验证失败时显示错误提示
  if (!validatedOutput) {
    return (
      <div className="bg-white rounded-xl border border-red-200 p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 bg-red-100 rounded-lg">
            <svg
              className="w-5 h-5 text-red-600"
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
          </div>
          <div>
            <h3 className="text-lg font-semibold text-red-900">
              数据格式错误
            </h3>
            <p className="text-sm text-red-700">
              返回的项目全景地图数据格式不符合预期，以下是原始数据供参考：
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="ml-auto p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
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
        <div className="p-4 bg-red-50 rounded-lg overflow-auto max-h-96">
          <pre className="text-sm text-red-800 whitespace-pre-wrap font-mono">
            {JSON.stringify(agentRun.output, null, 2)}
          </pre>
        </div>
      </div>
    );
  }

  // 验证成功，显示结构化结果
  return (
    <ProjectOverviewResult
      output={validatedOutput}
      citations={validatedCitations}
      onClose={onClose}
    />
  );
}

// ========================================
// 子组件：追问路线分析内容
// 负责数据验证和结果展示
// ========================================

interface QuestionRoadmapAnalysisContentProps {
  agentRun: {
    output: unknown;
    citations?: unknown;
  };
  onClose?: () => void;
}

/**
 * 追问路线分析内容组件
 * 包含数据验证逻辑，确保后端返回的数据结构正确
 * 如果验证失败，显示错误提示和原始数据供调试
 */
function QuestionRoadmapAnalysisContent({
  agentRun,
  onClose,
}: QuestionRoadmapAnalysisContentProps) {
  // 验证输出数据
  const validatedOutput = validateQuestionRoadmapOutput(
    agentRun.output,
    "agentRun.output"
  );

  // 验证引用来源
  const validatedCitations = agentRun.citations
    ? validateCitations(agentRun.citations, "agentRun.citations")
    : null;

  // 验证失败时显示错误提示
  if (!validatedOutput) {
    return (
      <div className="bg-white rounded-xl border border-red-200 p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 bg-red-100 rounded-lg">
            <svg
              className="w-5 h-5 text-red-600"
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
          </div>
          <div>
            <h3 className="text-lg font-semibold text-red-900">
              数据格式错误
            </h3>
            <p className="text-sm text-red-700">
              返回的追问路线数据格式不符合预期，以下是原始数据供参考：
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="ml-auto p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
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
        <div className="p-4 bg-red-50 rounded-lg overflow-auto max-h-96">
          <pre className="text-sm text-red-800 whitespace-pre-wrap font-mono">
            {JSON.stringify(agentRun.output, null, 2)}
          </pre>
        </div>
      </div>
    );
  }

  // 验证成功，显示结构化结果
  return (
    <QuestionRoadmapResult
      output={validatedOutput}
      citations={validatedCitations}
      onClose={onClose}
    />
  );
}

// ========================================
// 子组件：风险与交接检查内容
// 负责数据验证和结果展示
// ========================================

interface RiskHandoverAnalysisContentProps {
  agentRun: {
    output: unknown;
    citations?: unknown;
  };
  onClose?: () => void;
}

/**
 * 风险与交接检查内容组件
 * 包含数据验证逻辑，确保后端返回的数据结构正确
 * 如果验证失败，显示错误提示和原始数据供调试
 */
function RiskHandoverAnalysisContent({
  agentRun,
  onClose,
}: RiskHandoverAnalysisContentProps) {
  // 验证输出数据
  const validatedOutput = validateRiskHandoverOutput(
    agentRun.output,
    "agentRun.output"
  );

  // 验证引用来源
  const validatedCitations = agentRun.citations
    ? validateCitations(agentRun.citations, "agentRun.citations")
    : null;

  // 验证失败时显示错误提示
  if (!validatedOutput) {
    return (
      <div className="bg-white rounded-xl border border-red-200 p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 bg-red-100 rounded-lg">
            <svg
              className="w-5 h-5 text-red-600"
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
          </div>
          <div>
            <h3 className="text-lg font-semibold text-red-900">
              数据格式错误
            </h3>
            <p className="text-sm text-red-700">
              返回的风险与交接检查数据格式不符合预期，以下是原始数据供参考：
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="ml-auto p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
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
        <div className="p-4 bg-red-50 rounded-lg overflow-auto max-h-96">
          <pre className="text-sm text-red-800 whitespace-pre-wrap font-mono">
            {JSON.stringify(agentRun.output, null, 2)}
          </pre>
        </div>
      </div>
    );
  }

  // 验证成功，显示结构化结果
  return (
    <RiskHandoverResult
      output={validatedOutput}
      citations={validatedCitations}
      onClose={onClose}
    />
  );
}

// ========================================
// 子组件：调用链分析内容
// 负责数据验证和结果展示
// ========================================

interface CallChainAnalysisContentProps {
  agentRun: {
    output: unknown;
    citations?: unknown;
  };
  onClose?: () => void;
}

/**
 * 调用链分析内容组件
 * 包含数据验证逻辑，确保后端返回的数据结构正确
 * 如果验证失败，显示错误提示和原始数据供调试
 */
function CallChainAnalysisContent({
  agentRun,
  onClose,
}: CallChainAnalysisContentProps) {
  // 验证输出数据
  const validatedOutput = validateCallChainOutput(
    agentRun.output,
    "agentRun.output"
  );

  // 验证引用来源
  const validatedCitations = agentRun.citations
    ? validateCitations(agentRun.citations, "agentRun.citations")
    : null;

  // 验证失败时显示错误提示
  if (!validatedOutput) {
    return (
      <div className="bg-white rounded-xl border border-red-200 p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 bg-red-100 rounded-lg">
            <svg
              className="w-5 h-5 text-red-600"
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
          </div>
          <div>
            <h3 className="text-lg font-semibold text-red-900">
              数据格式错误
            </h3>
            <p className="text-sm text-red-700">
              返回的调用链分析数据格式不符合预期，以下是原始数据供参考：
            </p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="ml-auto p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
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
        <div className="p-4 bg-red-50 rounded-lg overflow-auto max-h-96">
          <pre className="text-sm text-red-800 whitespace-pre-wrap font-mono">
            {JSON.stringify(agentRun.output, null, 2)}
          </pre>
        </div>
      </div>
    );
  }

  // 验证成功，显示结构化结果
  return (
    <CallChainResult
      output={validatedOutput}
      citations={validatedCitations}
      onClose={onClose}
    />
  );
}
