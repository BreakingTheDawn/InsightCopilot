// ========================================
// Project Insight Copilot v0.2
// 项目卡片组件
// ========================================

import { Project } from "@/types";
import Link from "next/link";

interface ProjectCardProps {
  project: Project;
  onDelete?: (id: string) => void;
}

export function ProjectCard({ project, onDelete }: ProjectCardProps) {
  // 格式化日期
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString("zh-CN", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // 获取项目类型显示文本
  const getTypeLabel = (type: string | null) => {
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

  // 获取状态样式
  const getStatusStyle = (status: string) => {
    switch (status) {
      case "active":
        return "bg-green-100 text-green-800";
      case "archived":
        return "bg-gray-100 text-gray-800";
      case "deleted":
        return "bg-red-100 text-red-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case "active":
        return "活跃";
      case "archived":
        return "已归档";
      case "deleted":
        return "已删除";
      default:
        return status;
    }
  };

  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-shadow duration-200 overflow-hidden">
      {/* 卡片头部 */}
      <div className="p-5 border-b border-gray-100">
        <div className="flex items-start justify-between">
          <div className="flex-1 min-w-0">
            <Link
              href={`/projects/${project.id}`}
              className="text-lg font-semibold text-gray-900 hover:text-blue-600 transition-colors"
            >
              {project.name}
            </Link>
            <div className="mt-2 flex items-center gap-2">
              <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getStatusStyle(project.status)}`}>
                {getStatusLabel(project.status)}
              </span>
              <span className="text-xs text-gray-500">
                {getTypeLabel(project.type)}
              </span>
            </div>
          </div>
          {onDelete && (
            <button
              onClick={() => onDelete(project.id)}
              className="ml-2 p-1 text-gray-400 hover:text-red-500 transition-colors"
              title="删除项目"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
            </button>
          )}
        </div>
      </div>

      {/* 卡片内容 */}
      <div className="p-5">
        {project.description && (
          <p className="text-sm text-gray-600 line-clamp-2 mb-4">
            {project.description}
          </p>
        )}

        {/* 分析目标标签 */}
        {project.analysis_goals && project.analysis_goals.length > 0 && (
          <div className="mb-4">
            <p className="text-xs text-gray-500 mb-2">分析目标</p>
            <div className="flex flex-wrap gap-1">
              {project.analysis_goals.map((goal, index) => {
                const goalMap: Record<string, string> = {
                  code_understanding: "代码理解",
                  risk_analysis: "风险分析",
                  handover_check: "交接检查",
                  module_summary: "模块概览",
                  call_chain_analysis: "调用链分析",
                };
                return (
                  <span
                    key={index}
                    className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-50 text-blue-700"
                  >
                    {goalMap[goal] || goal}
                  </span>
                );
              })}
            </div>
          </div>
        )}

        {/* 元信息 */}
        <div className="flex items-center justify-between text-xs text-gray-500">
          <span>创建于 {formatDate(project.created_at)}</span>
          {project.user_role && (
            <span>角色: {project.user_role}</span>
          )}
        </div>
      </div>

      {/* 卡片底部操作 */}
      <div className="px-5 py-3 bg-gray-50 border-t border-gray-100">
        <Link
          href={`/projects/${project.id}`}
          className="inline-flex items-center text-sm font-medium text-blue-600 hover:text-blue-700 transition-colors"
        >
          进入项目
          <svg className="ml-1 w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
        </Link>
      </div>
    </div>
  );
}
