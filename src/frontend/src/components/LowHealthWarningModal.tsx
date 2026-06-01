// ========================================
// Project Insight Copilot v0.2
// 低资料健康度警告弹窗组件
// ========================================
// 当用户尝试生成高要求分析任务时，
// 如果资料健康度评分 < 60，弹出此警告
// ========================================

"use client";

import { HealthReport } from "@/types";
import { useRouter } from "next/navigation";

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

// 需要拦截的任务类型
const INTERCEPT_TASKS = [
  "project_overview",
  "basic_module_summary",
  "risk_handover_check",
  "call_chain_analysis",
];

// ========================================
// 类型定义
// ========================================

interface LowHealthWarningModalProps {
  /**
   * 弹窗是否打开
   */
  isOpen: boolean;
  /**
   * 健康度报告数据
   */
  healthReport: HealthReport | null;
  /**
   * 用户尝试触发的任务类型
   */
  targetTask: string;
  /**
   * 关闭弹窗回调
   */
  onClose: () => void;
  /**
   * 用户确认继续回调
   */
  onConfirm: () => void;
  /**
   * 项目 ID（用于跳转资料导入页）
   */
  projectId: string;
}

// ========================================
// 辅助函数
// ========================================

/**
 * 获取任务显示名称
 */
function getTaskLabel(task: string): string {
  return TASK_LABELS[task] || task;
}

/**
 * 判断任务是否在需要拦截的列表中
 */
export function isInterceptTask(task: string): boolean {
  return INTERCEPT_TASKS.includes(task);
}

/**
 * 判断是否需要显示警告弹窗
 * @param healthScore - 健康度评分
 * @param targetTask - 目标任务类型
 */
export function shouldShowWarning(
  healthScore: number | null | undefined,
  targetTask: string
): boolean {
  // 如果没有健康度数据，默认不拦截（让后端处理）
  if (healthScore === null || healthScore === undefined) {
    return false;
  }
  // 健康度 < 60 且是需要拦截的任务
  return healthScore < 60 && isInterceptTask(targetTask);
}

// ========================================
// 主组件
// ========================================

export function LowHealthWarningModal({
  isOpen,
  healthReport,
  targetTask,
  onClose,
  onConfirm,
  projectId,
}: LowHealthWarningModalProps) {
  const router = useRouter();

  // 如果弹窗未打开，不渲染
  if (!isOpen) {
    return null;
  }

  // 获取目标任务名称
  const targetTaskName = getTaskLabel(targetTask);

  // 获取高风险任务列表（需要显示给用户）
  const riskyTaskNames = healthReport?.risky_tasks
    ?.filter((task) => isInterceptTask(task))
    .map((task) => getTaskLabel(task));

  // 健康度评分
  const healthScore = healthReport?.health_score ?? 0;

  // ========================================
  // 跳转到资料导入页
  // ========================================
  const handleGoToMaterials = () => {
    onClose();
    router.push(`/projects/${projectId}`);
  };

  // ========================================
  // 用户确认继续
  // ========================================
  const handleConfirm = () => {
    onClose();
    onConfirm();
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* 背景遮罩 */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={onClose}
      />

      {/* 弹窗内容 */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative w-full max-w-lg bg-white rounded-xl shadow-2xl transform transition-all">
          {/* 头部：警告图标和标题 */}
          <div className="p-6 border-b border-gray-200">
            <div className="flex items-start">
              {/* 警告图标 */}
              <div className="flex-shrink-0">
                <div className="w-12 h-12 rounded-full bg-orange-100 flex items-center justify-center">
                  <svg
                    className="w-6 h-6 text-orange-600"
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
              </div>

              {/* 标题和分数 */}
              <div className="ml-4 flex-1">
                <h3 className="text-lg font-semibold text-gray-900">
                  资料健康度提示
                </h3>
                <div className="mt-1 flex items-center">
                  <span className="text-sm text-gray-500">当前健康度：</span>
                  <span
                    className={`ml-1 text-sm font-bold ${
                      healthScore < 40
                        ? "text-red-600"
                        : healthScore < 60
                        ? "text-orange-600"
                        : "text-yellow-600"
                    }`}
                  >
                    {healthScore}/100
                  </span>
                </div>
              </div>

              {/* 关闭按钮 */}
              <button
                onClick={onClose}
                className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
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
            </div>
          </div>

          {/* 主体内容 */}
          <div className="p-6 space-y-4">
            {/* 说明 1：当前资料不足 */}
            <div className="p-4 bg-orange-50 border border-orange-200 rounded-lg">
              <p className="text-sm text-orange-800">
                <span className="font-medium">提示：</span>
                当前项目资料不足，可能影响
                <span className="font-bold">「{targetTaskName}」</span>
                的分析质量。
              </p>
            </div>

            {/* 说明 2：哪些任务可能低可信 */}
            {riskyTaskNames && riskyTaskNames.length > 0 && (
              <div className="p-4 bg-gray-50 border border-gray-200 rounded-lg">
                <p className="text-sm font-medium text-gray-700 mb-2">
                  以下分析任务可能输出低可信结果：
                </p>
                <div className="flex flex-wrap gap-2">
                  {riskyTaskNames.map((name, index) => (
                    <span
                      key={index}
                      className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800"
                    >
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
                      {name}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* 说明 3：可以继续生成，但结果会降低置信度 */}
            <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <div className="flex">
                <svg
                  className="w-5 h-5 text-blue-500 mr-2 mt-0.5 flex-shrink-0"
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
                <div className="text-sm text-blue-800">
                  <p className="font-medium mb-1">继续生成说明</p>
                  <p>
                    您可以选择继续生成
                    <span className="font-medium">「{targetTaskName}」</span>
                    ，但系统会降低结果的置信度标记，并在输出中明确标注哪些结论是基于有限资料推断的。
                  </p>
                </div>
              </div>
            </div>

            {/* 说明 4：可以返回资料导入页补充资料 */}
            <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
              <div className="flex">
                <svg
                  className="w-5 h-5 text-green-500 mr-2 mt-0.5 flex-shrink-0"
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
                <div className="text-sm text-green-800">
                  <p className="font-medium mb-1">建议补充资料</p>
                  <p>
                    如果希望获得更准确、更高置信度的分析结果，建议先返回资料导入页补充更多项目资料（如接口文档、代码文件、数据库说明等）。
                  </p>
                  {healthReport?.missing_materials &&
                    healthReport.missing_materials.length > 0 && (
                      <div className="mt-2">
                        <p className="text-xs text-green-600 mb-1">
                          建议补充的文档类型：
                        </p>
                        <div className="flex flex-wrap gap-1">
                          {healthReport.missing_materials.map(
                            (material, index) => {
                              const materialLabels: Record<string, string> = {
                                readme: "README 说明",
                                prd: "PRD/需求文档",
                                api_doc: "接口文档",
                                database_doc: "数据库说明",
                                code_file: "代码文件",
                              };
                              return (
                                <span
                                  key={index}
                                  className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-700"
                                >
                                  {materialLabels[material] || material}
                                </span>
                              );
                            }
                          )}
                        </div>
                      </div>
                    )}
                </div>
              </div>
            </div>
          </div>

          {/* 底部按钮区域 */}
          <div className="flex flex-col sm:flex-row items-center justify-end gap-3 p-6 border-t border-gray-200 bg-gray-50 rounded-b-xl">
            {/* 按钮 1：返回补充资料 */}
            <button
              onClick={handleGoToMaterials}
              className="w-full sm:w-auto inline-flex items-center justify-center px-4 py-2.5 border border-gray-300 text-sm font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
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
              返回补充资料
            </button>

            {/* 按钮 2：取消 */}
            <button
              onClick={onClose}
              className="w-full sm:w-auto inline-flex items-center justify-center px-4 py-2.5 border border-gray-300 text-sm font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
            >
              取消
            </button>

            {/* 按钮 3：确认继续 */}
            <button
              onClick={handleConfirm}
              className="w-full sm:w-auto inline-flex items-center justify-center px-6 py-2.5 border border-transparent text-sm font-medium rounded-lg shadow-sm text-white bg-orange-600 hover:bg-orange-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-orange-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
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
                  d="M5 13l4 4L19 7"
                />
              </svg>
              继续生成（低可信）
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
