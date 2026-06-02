// ========================================
// Project Insight Copilot v0.2
// 效果评估页面
// ========================================
// 展示项目的效果指标统计和低质量回答列表
// 包含：指标卡片、低质量回答列表、疑似幻觉回答列表、低引用评分回答列表
// ========================================

"use client";

import { useState, useEffect, useCallback, useEffectEvent } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { getProject } from "@/lib/api";
import { Project } from "@/types";
import { ProjectMetrics } from "@/components/ProjectMetrics";

export default function MetricsPage() {
  // 获取路由参数
  const params = useParams();
  const projectId = params.projectId as string;

  // 项目信息
  const [project, setProject] = useState<Project | null>(null);
  
  // 加载状态
  const [isLoading, setIsLoading] = useState(true);
  
  // 错误状态
  const [error, setError] = useState<string | null>(null);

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
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // ========================================
  const onMount = useEffectEvent(() => {
    loadProject();
  });

  // ========================================
  // 组件挂载时加载项目信息
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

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
        {/* 顶部导航栏 */}
        <div className="bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="h-16 flex items-center">
              {/* 骨架屏：返回按钮 */}
              <div className="w-8 h-8 bg-gray-200 rounded animate-pulse"></div>
              
              {/* 骨架屏：标题 */}
              <div className="ml-4 w-48 h-6 bg-gray-200 rounded animate-pulse"></div>
            </div>
          </div>
        </div>

        {/* 主内容区 */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* 骨架屏：页面标题 */}
          <div className="mb-8">
            <div className="w-40 h-8 bg-gray-200 rounded animate-pulse mb-2"></div>
            <div className="w-96 h-4 bg-gray-200 rounded animate-pulse"></div>
          </div>

          {/* 骨架屏：指标卡片网格 */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 mb-8">
            {Array.from({ length: 7 }).map((_, index) => (
              <div key={index} className="h-40 bg-gray-200 rounded-lg animate-pulse"></div>
            ))}
          </div>

          {/* 骨架屏：列表区域 */}
          <div className="space-y-6">
            {Array.from({ length: 3 }).map((_, index) => (
              <div key={index} className="h-64 bg-gray-200 rounded-lg animate-pulse"></div>
            ))}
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
        {/* 顶部导航栏 */}
        <div className="bg-white border-b border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="h-16 flex items-center">
              <Link
                href="/"
                className="flex items-center text-gray-600 hover:text-gray-900 transition-colors"
              >
                <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
                返回项目列表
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
            <h3 className="mt-4 text-lg font-medium text-gray-900">加载项目失败</h3>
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
    <div className="min-h-screen bg-gray-50">
      {/* 顶部导航栏 */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="h-16 flex items-center justify-between">
            {/* 左侧：返回按钮和项目名称 */}
            <div className="flex items-center min-w-0">
              <Link
                href="/"
                className="flex-shrink-0 flex items-center text-gray-600 hover:text-gray-900 transition-colors"
              >
                <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
                <span className="hidden sm:inline">返回项目列表</span>
              </Link>
              
              <div className="ml-4 border-l border-gray-200 pl-4 min-w-0">
                <h1 className="text-lg font-semibold text-gray-900 truncate">
                  {project?.name}
                </h1>
                <p className="text-xs text-gray-500 hidden sm:block">
                  {getTypeLabel(project?.type || null)}
                </p>
              </div>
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
                  {project.status === "active" ? "活跃" : project.status === "archived" ? "已归档" : "已删除"}
                </span>
              </div>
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

            {/* 效果评估 - 当前页面 */}
            <Link
              href={`/projects/${projectId}/metrics`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium bg-white text-gray-900 shadow-sm"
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
          <h2 className="text-2xl font-bold text-gray-900">效果评估</h2>
          <p className="mt-1 text-sm text-gray-500">
            查看项目的 AI 回答效果指标统计和低质量回答分析
          </p>
        </div>

        {/* 指标统计和列表内容 */}
        <ProjectMetrics projectId={projectId} />
      </div>
    </div>
  );
}
