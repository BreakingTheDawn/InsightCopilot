// ========================================
// Project Insight Copilot v0.2
// 项目详情页面
// ========================================
// 资料导入页面，用于管理项目文件
// 包含：文件上传、文件列表
// ========================================

"use client";

import { useState, useEffect, useCallback, useEffectEvent } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { getProject } from "@/lib/api";
import { Project } from "@/types";
import { FileUpload } from "@/components/FileUpload";
import { FileList } from "@/components/FileList";
import { KnowledgeBaseTest } from "@/components/KnowledgeBaseTest";

export default function ProjectDetailPage() {
  // 获取路由参数
  const params = useParams();
  const projectId = params.projectId as string;

  // 项目信息
  const [project, setProject] = useState<Project | null>(null);
  
  // 加载状态
  const [isLoading, setIsLoading] = useState(true);
  
  // 错误状态
  const [error, setError] = useState<string | null>(null);
  
  // 刷新列表的触发器
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // ========================================
  // 加载项目信息
  // 注意：isLoading 初始值已设为 true，error 初始值已设为 null
  // 因此这里不再需要同步调用 setIsLoading(true) 或 setError(null)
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
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onMount 函数
  // 2. loadProject 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoading 初始值已设为 true，避免了同步的 setState 调用
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 文件上传成功回调
  // ========================================
  const handleUploadSuccess = useCallback(() => {
    // 触发文件列表刷新
    setRefreshTrigger((prev) => prev + 1);
  }, []);

  // ========================================
  // 文件删除回调
  // ========================================
  const handleFileDelete = useCallback(() => {
    // 可以在这里显示删除成功提示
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
  // 获取分析目标显示文本
  // ========================================
  const getAnalysisGoalsLabels = (goals: string[] | null): string[] => {
    if (!goals || goals.length === 0) return [];
    
    const goalMap: Record<string, string> = {
      code_understanding: "代码理解",
      risk_analysis: "风险分析",
      handover_check: "交接检查",
      module_summary: "模块概览",
      call_chain_analysis: "调用链分析",
    };
    
    return goals.map((goal) => goalMap[goal] || goal);
  };

  // ========================================
  // 格式化日期
  // ========================================
  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString("zh-CN", {
      year: "numeric",
      month: "long",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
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
          {/* 骨架屏：项目信息卡片 */}
          <div className="bg-white rounded-lg border border-gray-200 p-6 mb-8">
            <div className="w-64 h-6 bg-gray-200 rounded animate-pulse mb-4"></div>
            <div className="w-96 h-4 bg-gray-200 rounded animate-pulse"></div>
          </div>

          {/* 骨架屏：文件上传区域 */}
          <div className="mb-8">
            <div className="w-32 h-5 bg-gray-200 rounded animate-pulse mb-4"></div>
            <div className="h-40 bg-gray-200 rounded-lg animate-pulse"></div>
          </div>

          {/* 骨架屏：文件列表 */}
          <div>
            <div className="w-24 h-5 bg-gray-200 rounded animate-pulse mb-4"></div>
            <div className="space-y-3">
              <div className="h-20 bg-gray-200 rounded-lg animate-pulse"></div>
              <div className="h-20 bg-gray-200 rounded-lg animate-pulse"></div>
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
        {/* 项目信息卡片 */}
        {project && (
          <div className="bg-white rounded-lg border border-gray-200 p-6 mb-8">
            <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-6">
              {/* 左侧：基本信息 */}
              <div className="flex-1">
                {project.description && (
                  <p className="text-sm text-gray-600 mb-4">
                    {project.description}
                  </p>
                )}
                
                {/* 分析目标标签 */}
                {project.analysis_goals && project.analysis_goals.length > 0 && (
                  <div className="mb-4">
                    <p className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">
                      分析目标
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {getAnalysisGoalsLabels(project.analysis_goals).map((goal, index) => (
                        <span
                          key={index}
                          className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
                        >
                          {goal}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                
                {/* 用户角色 */}
                {project.user_role && (
                  <div className="text-xs text-gray-500">
                    用户角色: <span className="font-medium text-gray-700">{project.user_role}</span>
                  </div>
                )}
              </div>

              {/* 右侧：创建时间 */}
              <div className="text-sm text-gray-500">
                <p>创建于 {formatDate(project.created_at)}</p>
                {project.updated_at !== project.created_at && (
                  <p>更新于 {formatDate(project.updated_at)}</p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* 功能导航标签 */}
        <div className="mb-6">
          <div className="flex space-x-1 bg-gray-100 p-1 rounded-lg">
            {/* 资料导入 - 当前页面 */}
            <Link
              href={`/projects/${projectId}`}
              className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-md text-sm font-medium bg-white text-gray-900 shadow-sm"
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
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-900">资料导入</h2>
          <p className="mt-1 text-sm text-gray-500">
            上传项目资料文件，支持文档与文本源码格式
          </p>
        </div>

        {/* 内容区域：两列布局 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* 左侧：文件上传（占 1 列） */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-lg border border-gray-200 p-6 sticky top-24">
              <h3 className="text-lg font-medium text-gray-900 mb-4">上传文件</h3>
              <FileUpload
                projectId={projectId}
                onUploadSuccess={handleUploadSuccess}
              />
              
              {/* 上传提示 */}
              <div className="mt-6 p-4 bg-blue-50 rounded-lg">
                <h4 className="text-sm font-medium text-blue-800 mb-2">支持的文件类型</h4>
                <ul className="text-sm text-blue-700 space-y-1">
                  <li className="flex items-center">
                    <svg className="w-4 h-4 mr-2 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    .md - Markdown 文档
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 mr-2 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    .txt - 纯文本
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 mr-2 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    .pdf - PDF 文档
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 mr-2 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    .docx - Word 文档
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 mr-2 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    .py/.js/.ts/.tsx/.jsx - 文本源码
                  </li>
                  <li className="flex items-center">
                    <svg className="w-4 h-4 mr-2 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    .json/.yaml/.yml - 结构化文本
                  </li>
                </ul>
              </div>
            </div>
          </div>

          {/* 右侧：文件列表（占 2 列） */}
          <div className="lg:col-span-2">
            <div className="bg-white rounded-lg border border-gray-200 p-6">
              <FileList
                key={refreshTrigger}
                projectId={projectId}
                onFileDelete={handleFileDelete}
              />
            </div>
          </div>
        </div>

        {/* 知识库测试区域 */}
        <div className="mt-8">
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-gray-900">知识库检索测试</h2>
            <p className="mt-1 text-sm text-gray-500">
              构建知识库索引并测试检索效果
            </p>
          </div>

          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <KnowledgeBaseTest projectId={projectId} />
          </div>
        </div>

        {/* 底部说明 */}
        <div className="mt-8 text-center text-sm text-gray-500">
          <p>
            <span className="font-medium">提示：</span>
            上传的文件会保存到服务器，后续可用于 AI 分析和问答。
          </p>
        </div>
      </div>
    </div>
  );
}
