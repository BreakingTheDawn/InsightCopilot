// ========================================
// Project Insight Copilot v0.2
// 创建项目弹窗组件
// ========================================

"use client";

import { useState } from "react";
import { ProjectCreate, PROJECT_TYPES, USER_ROLES, ANALYSIS_GOALS } from "@/types";
import { createProject } from "@/lib/api";

interface CreateProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (projectId: string) => void;
}

export function CreateProjectModal({ isOpen, onClose, onSuccess }: CreateProjectModalProps) {
  // 表单状态
  const [formData, setFormData] = useState<ProjectCreate>({
    name: "",
    type: undefined,
    analysis_goals: undefined,
    user_role: undefined,
    description: "",
  });

  // UI 状态
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 重置表单
  const resetForm = () => {
    setFormData({
      name: "",
      type: undefined,
      analysis_goals: undefined,
      user_role: undefined,
      description: "",
    });
    setError(null);
  };

  // 处理关闭
  const handleClose = () => {
    resetForm();
    onClose();
  };

  // 处理输入变化
  const handleInputChange = (
    field: keyof ProjectCreate,
    value: string | string[] | undefined
  ) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value,
    }));
    setError(null);
  };

  // 处理分析目标选择
  const toggleAnalysisGoal = (goal: string) => {
    const currentGoals = formData.analysis_goals || [];
    const newGoals = currentGoals.includes(goal)
      ? currentGoals.filter((g) => g !== goal)
      : [...currentGoals, goal];
    
    handleInputChange(
      "analysis_goals",
      newGoals.length > 0 ? newGoals : undefined
    );
  };

  // 处理提交
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // 验证
    if (!formData.name.trim()) {
      setError("请输入项目名称");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const project = await createProject({
        ...formData,
        name: formData.name.trim(),
      });
      
      // 成功回调
      if (onSuccess) {
        onSuccess(project.id);
      }
      
      handleClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建项目失败，请重试");
    } finally {
      setIsSubmitting(false);
    }
  };

  // 如果弹窗未打开，不渲染
  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* 背景遮罩 */}
      <div 
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={handleClose}
      />
      
      {/* 弹窗内容 */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative w-full max-w-2xl bg-white rounded-xl shadow-2xl transform transition-all">
          {/* 头部 */}
          <div className="flex items-center justify-between p-6 border-b border-gray-200">
            <h2 className="text-xl font-semibold text-gray-900">
              创建新项目
            </h2>
            <button
              onClick={handleClose}
              className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* 表单 */}
          <form onSubmit={handleSubmit} className="p-6 space-y-6">
            {/* 错误提示 */}
            {error && (
              <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
                <p className="text-sm text-red-700">{error}</p>
              </div>
            )}

            {/* 项目名称 */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                项目名称 <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => handleInputChange("name", e.target.value)}
                placeholder="请输入项目名称"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-colors"
                maxLength={255}
              />
            </div>

            {/* 项目类型 */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                项目类型
              </label>
              <select
                value={formData.type || ""}
                onChange={(e) => handleInputChange("type", e.target.value || undefined)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-colors bg-white"
              >
                <option value="">请选择项目类型</option>
                {PROJECT_TYPES.map((type) => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
            </div>

            {/* 用户角色 */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                您的角色
              </label>
              <select
                value={formData.user_role || ""}
                onChange={(e) => handleInputChange("user_role", e.target.value || undefined)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-colors bg-white"
              >
                <option value="">请选择您的角色</option>
                {USER_ROLES.map((role) => (
                  <option key={role.value} value={role.value}>
                    {role.label}
                  </option>
                ))}
              </select>
            </div>

            {/* 分析目标 */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                分析目标
              </label>
              <div className="flex flex-wrap gap-2">
                {ANALYSIS_GOALS.map((goal) => {
                  const isSelected = formData.analysis_goals?.includes(goal.value);
                  return (
                    <button
                      key={goal.value}
                      type="button"
                      onClick={() => toggleAnalysisGoal(goal.value)}
                      className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${isSelected ? "bg-blue-600 text-white" : "bg-gray-100 text-gray-700 hover:bg-gray-200"}`}
                    >
                      {goal.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* 项目描述 */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                项目描述
              </label>
              <textarea
                value={formData.description || ""}
                onChange={(e) => handleInputChange("description", e.target.value)}
                placeholder="请输入项目背景描述..."
                rows={4}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-colors resize-none"
              />
            </div>
          </form>

          {/* 底部按钮 */}
          <div className="flex items-center justify-end gap-3 p-6 border-t border-gray-200 bg-gray-50 rounded-b-xl">
            <button
              type="button"
              onClick={handleClose}
              disabled={isSubmitting}
              className="px-6 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors font-medium disabled:opacity-50"
            >
              取消
            </button>
            <button
              type="submit"
              onClick={handleSubmit}
              disabled={isSubmitting}
              className="px-6 py-2 text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              {isSubmitting ? (
                <>
                  <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  创建中...
                </>
              ) : (
                "创建项目"
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
