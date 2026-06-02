// ========================================
// Project Insight Copilot v0.2
// 资料健康度页面
// ========================================
// 展示资料健康度评分、文件覆盖度、任务适配度等
// ========================================

"use client";

import { useState, useEffect, useCallback, useEffectEvent } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  getProject,
  getLatestHealthReport,
  performHealthCheck,
} from "@/lib/api";
import { Project, HealthReport } from "@/types";

// ========================================
// 常量定义
// ========================================

// 任务类型映射（英文键 → 中文显示）
const TASK_LABELS: Record<string, string> = {
  project_overview: "项目全景地图",
  basic_module_summary: "模块梳理",
  risk_handover_check: "风险与交接检查",
  call_chain_analysis: "调用链分析",
  risk_analysis: "风险分析",
  database_analysis: "数据库分析",
};

// 缺失资料类型映射（英文键 → 中文显示）
const MATERIAL_LABELS: Record<string, string> = {
  readme: "README 说明",
  prd: "PRD/需求文档",
  api_doc: "接口文档",
  database_doc: "数据库说明",
  code_file: "代码文件",
};

// 文件类型显示名称
const FILE_TYPE_LABELS: Record<string, string> = {
  readme: "README",
  prd: "PRD/需求文档",
  api_doc: "接口文档",
  database_doc: "数据库说明",
  code_file: "代码文件",
};

// 分数区间配置
interface ScoreLevel {
  min: number;
  max: number;
  label: string;
  productHint: string;
  colorClass: string;
  bgColorClass: string;
  borderColorClass: string;
  progressColor: string;
}

const SCORE_LEVELS: ScoreLevel[] = [
  {
    min: 80,
    max: 100,
    label: "资料较完整",
    productHint: "可以进行高可信分析",
    colorClass: "text-green-600",
    bgColorClass: "bg-green-50",
    borderColorClass: "border-green-200",
    progressColor: "#10b981",
  },
  {
    min: 60,
    max: 79,
    label: "资料基本可用",
    productHint: "可以继续，但部分结论可能需要验证",
    colorClass: "text-yellow-600",
    bgColorClass: "bg-yellow-50",
    borderColorClass: "border-yellow-200",
    progressColor: "#eab308",
  },
  {
    min: 40,
    max: 59,
    label: "资料不足",
    productHint: "建议补充关键资料后再生成",
    colorClass: "text-orange-600",
    bgColorClass: "bg-orange-50",
    borderColorClass: "border-orange-200",
    progressColor: "#f97316",
  },
  {
    min: 0,
    max: 39,
    label: "资料严重不足",
    productHint: "不建议生成结构化分析",
    colorClass: "text-red-600",
    bgColorClass: "bg-red-50",
    borderColorClass: "border-red-200",
    progressColor: "#ef4444",
  },
];

// ========================================
// 辅助函数
// ========================================

/**
 * 根据分数获取等级信息
 */
function getScoreLevel(score: number): ScoreLevel {
  for (const level of SCORE_LEVELS) {
    if (score >= level.min && score <= level.max) {
      return level;
    }
  }
  return SCORE_LEVELS[SCORE_LEVELS.length - 1];
}

/**
 * 获取项目类型显示文本
 */
function getTypeLabel(type: string | null): string {
  const typeMap: Record<string, string> = {
    web_app: "Web 应用",
    mobile_app: "移动应用",
    backend_service: "后端服务",
    microservice: "微服务",
    library: "类库/框架",
    other: "其他",
  };
  return type ? typeMap[type] || type : "未设置";
}

// ========================================
// 子组件：环形进度条
// ========================================

interface ScoreRingProps {
  score: number;
  color: string;
  size?: number;
}

function ScoreRing({ score, color, size = 160 }: ScoreRingProps) {
  const strokeWidth = 12;
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width={size} height={size} className="transform -rotate-90">
        {/* 背景圆环 */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#e5e7eb"
          strokeWidth={strokeWidth}
        />
        {/* 进度圆环 */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-1000 ease-out"
        />
      </svg>
      {/* 中心数字 */}
      <div className="absolute flex flex-col items-center">
        <span className="text-4xl font-bold" style={{ color }}>
          {score}
        </span>
        <span className="text-sm text-gray-500">/100</span>
      </div>
    </div>
  );
}

// ========================================
// 主页面组件
// ========================================

export default function HealthCheckPage() {
  // 路由参数
  const params = useParams();
  const router = useRouter();
  const projectId = params.projectId as string;

  // 状态管理
  const [project, setProject] = useState<Project | null>(null);
  const [report, setReport] = useState<HealthReport | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isChecking, setIsChecking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasReport, setHasReport] = useState(true);

  // ========================================
  // 加载项目信息
  // ========================================
  const loadProject = useCallback(async () => {
    if (!projectId) return;

    try {
      const data = await getProject(projectId);
      setProject(data);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "加载项目信息失败";
      setError(errorMessage);
    }
  }, [projectId]);

  // ========================================
  // 加载健康度报告
  // 注意：isLoading 初始值已设为 true，error 初始值已设为 null
  // 因此这里不再需要同步调用 setIsLoading(true) 或 setError(null)
  // ========================================
  const loadHealthReport = useCallback(async () => {
    if (!projectId) return;

    try {
      const data = await getLatestHealthReport(projectId);
      setReport(data);
      setHasReport(true);
    } catch (err) {
      // 404 表示没有报告，不是错误
      const errorMessage = err instanceof Error ? err.message : "";
      if (errorMessage.includes("404") || errorMessage.includes("没有健康度报告")) {
        setHasReport(false);
        setReport(null);
      } else {
        setError(errorMessage);
      }
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  // ========================================
  // 执行重新检测
  // ========================================
  const handleReCheck = useCallback(async () => {
    if (!projectId || isChecking) return;

    setIsChecking(true);
    setError(null);

    try {
      const data = await performHealthCheck(projectId);
      setReport(data);
      setHasReport(true);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "健康度检查失败";
      setError(errorMessage);
    } finally {
      setIsChecking(false);
    }
  }, [projectId, isChecking]);

  // ========================================
  // 返回资料导入页
  // ========================================
  const handleGoBack = useCallback(() => {
    router.push(`/projects/${projectId}`);
  }, [projectId, router]);

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // ========================================
  const onMount = useEffectEvent(() => {
    loadProject();
    loadHealthReport();
  });

  // ========================================
  // 组件挂载时加载数据
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onMount 函数
  // 2. loadProject 和 loadHealthReport 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoading 初始值已设为 true，避免了同步的 setState 调用
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 加载中状态（骨架屏）
  // ========================================
  if (isLoading && !report && hasReport) {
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
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* 左侧栏骨架屏 */}
            <div className="lg:col-span-1">
              <div className="bg-white rounded-lg border border-gray-200 p-6 sticky top-24">
                <div className="flex justify-center mb-6">
                  <div className="w-40 h-40 bg-gray-200 rounded-full animate-pulse"></div>
                </div>
                <div className="w-full h-10 bg-gray-200 rounded animate-pulse"></div>
                <div className="mt-4 w-full h-10 bg-gray-200 rounded animate-pulse"></div>
              </div>
            </div>

            {/* 右侧栏骨架屏 */}
            <div className="lg:col-span-2 space-y-6">
              {[1, 2, 3, 4, 5].map((i) => (
                <div
                  key={i}
                  className="bg-white rounded-lg border border-gray-200 p-6"
                >
                  <div className="w-32 h-5 bg-gray-200 rounded animate-pulse mb-4"></div>
                  <div className="space-y-2">
                    <div className="w-full h-4 bg-gray-200 rounded animate-pulse"></div>
                    <div className="w-3/4 h-4 bg-gray-200 rounded animate-pulse"></div>
                  </div>
                </div>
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
  if (error && !report) {
    return (
      <div className="min-h-screen bg-gray-50">
        {/* 顶部导航栏 */}
        <div className="bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="h-16 flex items-center">
              <Link
                href={`/projects/${projectId}`}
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
                <span className="hidden sm:inline">返回资料导入页</span>
              </Link>
            </div>
          </div>
        </div>

        {/* 错误提示 */}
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
            <h3 className="mt-4 text-lg font-medium text-gray-900">加载失败</h3>
            <p className="mt-2 text-sm text-gray-500">{error}</p>
            <div className="mt-6 space-x-4">
              <button
                onClick={loadHealthReport}
                className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                重试
              </button>
              <Link
                href={`/projects/${projectId}`}
                className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
              >
                返回资料导入页
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ========================================
  // 空状态（没有报告）
  // ========================================
  if (!hasReport && !isLoading) {
    return (
      <div className="min-h-screen bg-gray-50">
        {/* 顶部导航栏 */}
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

              {/* 右侧：项目状态 */}
              {project && (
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
              )}
            </div>
          </div>
        </div>

        {/* 空状态内容 */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
          <div className="text-center">
            {/* 图标 */}
            <div className="mx-auto w-24 h-24 bg-gray-100 rounded-full flex items-center justify-center mb-6">
              <svg
                className="w-12 h-12 text-gray-400"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
            </div>

            {/* 标题和说明 */}
            <h2 className="text-2xl font-bold text-gray-900 mb-2">
              暂无健康度报告
            </h2>
            <p className="text-gray-500 mb-8 max-w-md mx-auto">
              点击下方按钮开始检测项目资料的健康度，系统将分析文件覆盖度、解析成功率等指标。
            </p>

            {/* 操作按钮 */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <button
                onClick={handleReCheck}
                disabled={isChecking}
                className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-lg shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {isChecking ? (
                  <>
                    <svg
                      className="animate-spin -ml-1 mr-3 h-5 w-5 text-white"
                      xmlns="http://www.w3.org/2000/svg"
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
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                    检测中...
                  </>
                ) : (
                  <>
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
                        d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                    开始检测
                  </>
                )}
              </button>

              <Link
                href={`/projects/${projectId}`}
                className="inline-flex items-center px-6 py-3 border border-gray-300 text-base font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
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
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                  />
                </svg>
                返回资料导入页
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ========================================
  // 正常显示（有报告）
  // ========================================
  const scoreLevel = report ? getScoreLevel(report.health_score) : null;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 顶部导航栏 */}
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

            {/* 右侧：项目状态 */}
            {project && (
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
            )}
          </div>
        </div>
      </div>

      {/* 主内容区 */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* 功能导航标签 */}
        <div className="mb-6">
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

            {/* AI 对话 */}
            <Link
              href={`/projects/${projectId}/chat`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-gray-50/50 transition-colors"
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

            {/* 资料健康度 - 当前页面 */}
            <Link
              href={`/projects/${projectId}/health-check`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium bg-white text-gray-900 shadow-sm"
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

        {/* 页面标题 */}
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-gray-900">资料健康度</h2>
          <p className="mt-1 text-sm text-gray-500">
            检测项目资料的完整性和可用性，为 AI 分析提供参考
          </p>
        </div>

        {/* 错误提示（如果有） */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
            <div className="flex items-center">
              <svg
                className="w-5 h-5 text-red-400 mr-2"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              <p className="text-sm text-red-700">{error}</p>
            </div>
          </div>
        )}

        {/* 主内容区：两栏布局 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* ======================================== */}
          {/* 左侧栏：总评分和操作按钮 */}
          {/* ======================================== */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-lg border border-gray-200 p-6 sticky top-24">
              {/* 总评分展示 */}
              {report && scoreLevel && (
                <div className="text-center mb-8">
                  {/* 环形进度条 */}
                  <div className="mb-4">
                    <ScoreRing
                      score={report.health_score}
                      color={scoreLevel.progressColor}
                    />
                  </div>

                  {/* 分数区间标签 */}
                  <div
                    className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${scoreLevel.bgColorClass} ${scoreLevel.colorClass}`}
                  >
                    {scoreLevel.label}
                  </div>

                  {/* 产品提示文本 */}
                  <p className="mt-3 text-sm text-gray-600">
                    {scoreLevel.productHint}
                  </p>
                </div>
              )}

              {/* 重新检测按钮 */}
              <button
                onClick={handleReCheck}
                disabled={isChecking}
                className="w-full inline-flex items-center justify-center px-4 py-3 border border-transparent text-sm font-medium rounded-lg shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors mb-3"
              >
                {isChecking ? (
                  <>
                    <svg
                      className="animate-spin -ml-1 mr-2 h-4 w-4 text-white"
                      xmlns="http://www.w3.org/2000/svg"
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
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                    检测中...
                  </>
                ) : (
                  <>
                    <svg
                      className="w-4 h-4 mr-2"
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
                    重新检测
                  </>
                )}
              </button>

              {/* 返回资料导入页按钮 */}
              <button
                onClick={handleGoBack}
                className="w-full inline-flex items-center justify-center px-4 py-3 border border-gray-300 text-sm font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
              >
                <svg
                  className="w-4 h-4 mr-2"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                  />
                </svg>
                返回资料导入页补充资料
              </button>
            </div>
          </div>

          {/* ======================================== */}
          {/* 右侧栏：详细分析结果 */}
          {/* ======================================== */}
          <div className="lg:col-span-2 space-y-6">
            {report && (
              <>
                {/* ---------------------------------------- */}
                {/* 文件覆盖度展示 */}
                {/* ---------------------------------------- */}
                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">
                    文件覆盖度
                  </h3>
                  <p className="text-sm text-gray-500 mb-4">
                    检测项目是否包含关键类型的文档
                  </p>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {Object.entries(report.file_coverage).map(
                      ([key, value]) => {
                        const label =
                          FILE_TYPE_LABELS[key] || key;
                        const item = value as { exists: boolean; count: number };

                        return (
                          <div
                            key={key}
                            className={`flex items-center justify-between p-4 rounded-lg border ${
                              item.exists
                                ? "bg-green-50 border-green-200"
                                : "bg-gray-50 border-gray-200"
                            }`}
                          >
                            <div className="flex items-center">
                              {/* 图标 */}
                              {item.exists ? (
                                <svg
                                  className="w-5 h-5 text-green-500 mr-3"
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
                                  className="w-5 h-5 text-gray-400 mr-3"
                                  fill="none"
                                  stroke="currentColor"
                                  viewBox="0 0 24 24"
                                >
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"
                                  />
                                </svg>
                              )}
                              {/* 标签 */}
                              <span
                                className={`text-sm font-medium ${
                                  item.exists
                                    ? "text-green-700"
                                    : "text-gray-500"
                                }`}
                              >
                                {label}
                              </span>
                            </div>
                            {/* 数量 */}
                            <span
                              className={`text-sm ${
                                item.exists
                                  ? "text-green-600"
                                  : "text-gray-400"
                              }`}
                            >
                              {item.exists ? `${item.count} 个` : "缺失"}
                            </span>
                          </div>
                        );
                      }
                    )}
                  </div>
                </div>

                {/* ---------------------------------------- */}
                {/* 解析成功率展示 */}
                {/* ---------------------------------------- */}
                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">
                    解析成功率
                  </h3>
                  <p className="text-sm text-gray-500 mb-4">
                    上传的文件中有多少成功被系统解析
                  </p>

                  <div className="flex items-center">
                    {/* 进度条 */}
                    <div className="flex-1 mr-6">
                      <div className="w-full bg-gray-200 rounded-full h-4">
                        <div
                          className={`h-4 rounded-full transition-all duration-1000 ${
                            report.parse_success_rate >= 0.8
                              ? "bg-green-500"
                              : report.parse_success_rate >= 0.5
                              ? "bg-yellow-500"
                              : "bg-red-500"
                          }`}
                          style={{
                            width: `${report.parse_success_rate * 100}%`,
                          }}
                        ></div>
                      </div>
                    </div>
                    {/* 百分比 */}
                    <span
                      className={`text-2xl font-bold ${
                        report.parse_success_rate >= 0.8
                          ? "text-green-600"
                          : report.parse_success_rate >= 0.5
                          ? "text-yellow-600"
                          : "text-red-600"
                      }`}
                    >
                      {(report.parse_success_rate * 100).toFixed(0)}%
                    </span>
                  </div>

                  {/* 解析成功率说明 */}
                  <p className="mt-3 text-sm text-gray-600">
                    {report.parse_success_rate === 1
                      ? "所有文件都已成功解析"
                      : `部分文件解析失败，可能影响分析结果的完整性`}
                  </p>
                </div>

                {/* ---------------------------------------- */}
                {/* 支持的分析任务 */}
                {/* ---------------------------------------- */}
                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">
                    支持的分析任务
                  </h3>
                  <p className="text-sm text-gray-500 mb-4">
                    当前资料可以支撑的 AI 分析任务
                  </p>

                  {report.supported_tasks &&
                  report.supported_tasks.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {report.supported_tasks.map((task) => (
                        <span
                          key={task}
                          className="inline-flex items-center px-3 py-1.5 rounded-full text-sm font-medium bg-green-100 text-green-800"
                        >
                          <svg
                            className="w-4 h-4 mr-1.5"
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
                          {TASK_LABELS[task] || task}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-gray-500 italic">
                      当前资料不足以支撑任何分析任务
                    </p>
                  )}
                </div>

                {/* ---------------------------------------- */}
                {/* 高风险/不适合的分析任务 */}
                {/* ---------------------------------------- */}
                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">
                    高风险/不适合的分析任务
                  </h3>
                  <p className="text-sm text-gray-500 mb-4">
                    当前资料不足，进行这些分析可能导致不准确的结论
                  </p>

                  {report.risky_tasks && report.risky_tasks.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {report.risky_tasks.map((task) => (
                        <span
                          key={task}
                          className="inline-flex items-center px-3 py-1.5 rounded-full text-sm font-medium bg-red-100 text-red-800"
                        >
                          <svg
                            className="w-4 h-4 mr-1.5"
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
                          {TASK_LABELS[task] || task}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-gray-500 italic">
                      所有分析任务都可以进行
                    </p>
                  )}
                </div>

                {/* ---------------------------------------- */}
                {/* 缺失资料列表 */}
                {/* ---------------------------------------- */}
                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <h3 className="text-lg font-medium text-gray-900 mb-4">
                    缺失资料列表
                  </h3>
                  <p className="text-sm text-gray-500 mb-4">
                    建议补充以下类型的文档以提高分析质量
                  </p>

                  {report.missing_materials &&
                  report.missing_materials.length > 0 ? (
                    <div className="space-y-3">
                      {report.missing_materials.map((material) => (
                        <div
                          key={material}
                          className="flex items-center p-4 bg-orange-50 border border-orange-200 rounded-lg"
                        >
                          {/* 警告图标 */}
                          <svg
                            className="w-5 h-5 text-orange-500 mr-3 flex-shrink-0"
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
                          {/* 资料名称 */}
                          <div>
                            <span className="text-sm font-medium text-orange-800">
                              {MATERIAL_LABELS[material] || material}
                            </span>
                            <p className="text-xs text-orange-600 mt-0.5">
                              补充此类型文档可以提高分析结果的可靠性
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="flex items-center p-4 bg-green-50 border border-green-200 rounded-lg">
                      <svg
                        className="w-5 h-5 text-green-500 mr-3"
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
                      <span className="text-sm font-medium text-green-800">
                        资料覆盖完整，没有缺失的关键文档类型
                      </span>
                    </div>
                  )}
                </div>

                {/* ---------------------------------------- */}
                {/* 系统建议 */}
                {/* ---------------------------------------- */}
                {report.recommendation && (
                  <div className="bg-white rounded-lg border border-gray-200 p-6">
                    <h3 className="text-lg font-medium text-gray-900 mb-4">
                      系统建议
                    </h3>

                    <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                      <div className="flex">
                        {/* 信息图标 */}
                        <svg
                          className="w-5 h-5 text-blue-500 mr-3 mt-0.5 flex-shrink-0"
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
                        {/* 建议文本 */}
                        <p className="text-sm text-blue-800 whitespace-pre-line">
                          {report.recommendation}
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>

        {/* 底部说明 */}
        <div className="mt-8 text-center text-sm text-gray-500">
          <p>
            <span className="font-medium">提示：</span>
            健康度评分基于客观统计计算，仅供参考。AI 分析结果的准确性还受文档内容质量影响。
          </p>
        </div>
      </div>
    </div>
  );
}
