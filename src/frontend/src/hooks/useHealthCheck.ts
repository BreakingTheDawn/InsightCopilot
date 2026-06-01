// ========================================
// Project Insight Copilot v0.2
// 健康度检查 Hook
// ========================================
// 用于在触发高要求分析任务前检查资料健康度
// 并管理低健康度警告弹窗的状态
// ========================================

import { useState, useCallback, useEffect, useEffectEvent } from "react";
import { HealthReport } from "@/types";
import { getLatestHealthReport } from "@/lib/api";
import { shouldShowWarning } from "@/components/LowHealthWarningModal";

// ========================================
// 类型定义
// ========================================

/**
 * 任务执行回调类型
 */
export type TaskExecutionCallback = () => void | Promise<void>;

/**
 * useHealthCheck Hook 返回值
 */
export interface UseHealthCheckReturn {
  /**
   * 最新的健康度报告
   */
  healthReport: HealthReport | null;
  /**
   * 是否正在加载健康度报告
   */
  isLoading: boolean;
  /**
   * 加载健康度报告时的错误
   */
  error: Error | null;
  /**
   * 是否需要显示警告弹窗
   */
  showWarning: boolean;
  /**
   * 当前目标任务类型
   */
  targetTask: string | null;
  /**
   * 设置是否显示警告弹窗
   */
  setShowWarning: (show: boolean) => void;
  /**
   * 尝试执行任务（会先检查健康度）
   * @param taskType - 任务类型
   * @param onExecute - 实际执行任务的回调
   */
  tryExecuteTask: (
    taskType: string,
    onExecute: TaskExecutionCallback
  ) => Promise<void>;
  /**
   * 用户确认继续执行（在弹窗中点击"继续生成"）
   */
  confirmAndExecute: () => void;
  /**
   * 重新加载健康度报告
   */
  reloadHealthReport: () => Promise<void>;
}

// ========================================
// Hook 实现
// ========================================

/**
 * 健康度检查 Hook
 * 用于在触发高要求分析任务前检查资料健康度
 * @param projectId - 项目 ID
 */
export function useHealthCheck(projectId: string): UseHealthCheckReturn {
  // 健康度报告状态
  const [healthReport, setHealthReport] = useState<HealthReport | null>(
    null
  );
  // 将 isLoading 初始值设为 true，避免在 useEffect 中同步调用 setIsLoading(true)
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  // 弹窗状态
  const [showWarning, setShowWarning] = useState(false);
  const [targetTask, setTargetTask] = useState<string | null>(null);
  const [pendingCallback, setPendingCallback] =
    useState<TaskExecutionCallback | null>(null);

  // ========================================
  // 加载健康度报告
  // 注意：isLoading 初始值已设为 true，error 初始值已设为 null
  // 因此这里不再需要同步调用 setIsLoading(true) 或 setError(null)
  // 当在 tryExecuteTask 或 reloadHealthReport 中调用时，需要手动在调用前设置 isLoading = true
  // ========================================
  const loadHealthReport = useCallback(async () => {
    if (!projectId) return;

    try {
      const report = await getLatestHealthReport(projectId);
      setHealthReport(report);
    } catch (err) {
      // 404 表示没有报告，不是错误
      const errorMessage =
        err instanceof Error ? err.message : String(err);
      if (
        errorMessage.includes("404") ||
        errorMessage.includes("没有健康度报告")
      ) {
        setHealthReport(null);
      } else {
        setError(err instanceof Error ? err : new Error(String(err)));
      }
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  // ========================================
  // 使用 useEffectEvent 包装在 useEffect 中调用的函数
  // ========================================
  const onMount = useEffectEvent(() => {
    loadHealthReport();
  });

  // ========================================
  // 组件挂载时加载健康度报告
  // 注意：这里使用 eslint-disable 是因为：
  // 1. 我们已经使用 useEffectEvent 包装了 onMount 函数
  // 2. loadHealthReport 中的所有 setState 调用都在 await 之后（异步）
  // 3. isLoading 初始值已设为 true，避免了同步的 setState 调用
  // 这是 eslint 规则 react-hooks/set-state-in-effect 的一个已知误报问题
  // ========================================
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    onMount();
  }, []);

  // ========================================
  // 重新加载健康度报告（包装函数）
  // 在调用 loadHealthReport 之前手动设置 isLoading = true
  // ========================================
  const reloadHealthReport = useCallback(async () => {
    setIsLoading(true);
    await loadHealthReport();
  }, [loadHealthReport]);

  // ========================================
  // 尝试执行任务
  // ========================================
  const tryExecuteTask = useCallback(
    async (taskType: string, onExecute: TaskExecutionCallback) => {
      // 如果没有健康度报告，尝试加载一次
      if (!healthReport && !isLoading) {
        setIsLoading(true);
        await loadHealthReport();
      }

      // 检查是否需要显示警告
      const healthScore = healthReport?.health_score;
      const needWarning = shouldShowWarning(healthScore, taskType);

      if (needWarning) {
        // 需要显示警告弹窗
        setTargetTask(taskType);
        setPendingCallback(() => onExecute);
        setShowWarning(true);
      } else {
        // 不需要警告，直接执行
        await onExecute();
      }
    },
    [healthReport, isLoading, loadHealthReport]
  );

  // ========================================
  // 用户确认继续执行
  // ========================================
  const confirmAndExecute = useCallback(async () => {
    if (pendingCallback) {
      setShowWarning(false);
      await pendingCallback();
      setPendingCallback(null);
      setTargetTask(null);
    }
  }, [pendingCallback]);

  // ========================================
  // 返回值
  // ========================================
  return {
    healthReport,
    isLoading,
    error,
    showWarning,
    targetTask,
    setShowWarning,
    tryExecuteTask,
    confirmAndExecute,
    reloadHealthReport,
  };
}
