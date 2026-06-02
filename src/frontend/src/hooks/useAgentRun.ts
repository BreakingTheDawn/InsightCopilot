// ========================================
// Project Insight Copilot v0.2
// AgentRun 轮询 Hook
// ========================================
// 用于异步 Agent 任务的前端轮询
// 实现 3-5 秒轮询间隔、超时处理、状态自动停止
// 优化：添加 AbortController 支持、增强轮询策略
// ========================================

import { useState, useCallback, useEffect, useRef } from "react";
import {
  AgentRun,
  AgentRunStatusType,
  AGENT_RUN_TERMINAL_STATUSES,
  AgentRunType,
  PollStrategy,
  ExponentialBackoffConfig,
} from "@/types";
import { getAgentRun, createAgentTask } from "@/lib/api";

// ========================================
// 轮询配置常量
// ========================================

/** 最小轮询间隔（毫秒） */
const MIN_POLL_INTERVAL = 3000;

/** 最大轮询间隔（毫秒） */
const MAX_POLL_INTERVAL = 5000;

/** 默认固定轮询间隔（毫秒） */
const DEFAULT_POLL_INTERVAL = 4000;

/** 最大轮询时长（毫秒）- 120 秒 */
const MAX_POLL_DURATION = 120000;

/** 重试次数 */
const MAX_RETRY_COUNT = 3;

// ========================================
// 类型定义
// ========================================

/**
 * useAgentRun Hook 返回值
 */
export interface UseAgentRunReturn {
  /** 当前任务 ID */
  runId: string | null;
  
  /** 当前任务数据 */
  agentRun: AgentRun | null;
  
  /** 是否正在加载/轮询中 */
  isLoading: boolean;
  
  /** 是否处于活跃状态（轮询中） */
  isPolling: boolean;
  
  /** 错误信息 */
  error: Error | null;
  
  /** 轮询是否超时 */
  isTimeout: boolean;
  
  /** 当前轮询次数 */
  pollCount: number;
  
  /**
   * 启动新的 Agent 任务
   * @param projectId - 项目 ID
   * @param agentType - Agent 类型
   * @param input - 任务输入参数
   */
  startTask: (
    projectId: string,
    agentType: AgentRunType | string,
    input?: Record<string, unknown>
  ) => Promise<void>;
  
  /**
   * 手动触发一次轮询
   */
  poll: () => Promise<void>;
  
  /**
   * 停止轮询
   */
  stopPolling: () => void;
  
  /**
   * 重试失败的任务
   */
  retry: () => void;
  
  /**
   * 重置 Hook 状态
   */
  reset: () => void;
}

/**
 * 任务完成回调函数
 */
export type AgentRunCompleteCallback = (agentRun: AgentRun) => void;

/**
 * 任务失败回调函数
 */
export type AgentRunErrorCallback = (error: Error, agentRun?: AgentRun) => void;

/**
 * useAgentRun Hook 选项
 */
export interface UseAgentRunOptions {
  /** 是否自动轮询（默认 true） */
  autoPoll?: boolean;
  
  /** 初始任务 ID（可选） */
  initialRunId?: string;
  
  /** 任务完成回调 */
  onComplete?: AgentRunCompleteCallback;
  
  /** 任务失败回调 */
  onError?: AgentRunErrorCallback;
  
  /** 自定义轮询间隔（毫秒），仅在 pollStrategy = 'fixed' 或 'random' 时生效 */
  pollInterval?: number;
  
  /** 自定义最大轮询时长（毫秒） */
  maxPollDuration?: number;
  
  /**
   * 轮询策略
   * - 'fixed': 固定间隔（使用 pollInterval 或默认 4000ms）
   * - 'random': 随机间隔（3-5秒，或 pollInterval 附近波动）
   * - 'exponential': 指数退避（使用 exponentialBackoff 配置）
   */
  pollStrategy?: PollStrategy;
  
  /**
   * 指数退避配置（仅在 pollStrategy = 'exponential' 时生效）
   */
  exponentialBackoff?: ExponentialBackoffConfig;
}

// ========================================
// 选项引用类型（内部使用）
// ========================================

interface UseAgentRunOptionsRef {
  autoPoll: boolean;
  pollInterval?: number;
  maxPollDuration: number;
  pollStrategy: PollStrategy;
  exponentialBackoff?: ExponentialBackoffConfig;
}

// ========================================
// 辅助函数
// ========================================

/**
 * 生成随机轮询间隔（3-5 秒之间）
 */
function getRandomPollInterval(): number {
  return MIN_POLL_INTERVAL + Math.random() * (MAX_POLL_INTERVAL - MIN_POLL_INTERVAL);
}

/**
 * 检查状态是否为终态
 */
function isTerminalStatus(status: AgentRunStatusType): boolean {
  return AGENT_RUN_TERMINAL_STATUSES.includes(status);
}

/**
 * 根据轮询策略计算下一次轮询间隔
 * @param currentPollCount - 当前轮询次数（从 0 开始）
 * @param options - 轮询选项
 */
function getPollInterval(
  currentPollCount: number,
  options: UseAgentRunOptionsRef
): number {
  const { pollStrategy, pollInterval, exponentialBackoff } = options;
  
  switch (pollStrategy) {
    case 'fixed':
      // 固定间隔
      return pollInterval || DEFAULT_POLL_INTERVAL;
      
    case 'exponential':
      // 指数退避
      const {
        initialDelay = 3000,
        multiplier = 1.5,
        maxDelay = 30000,
      } = exponentialBackoff || {};
      
      // 计算指数退避间隔：initialDelay * (multiplier ^ pollCount)
      // 不超过 maxDelay
      return Math.min(
        initialDelay * Math.pow(multiplier, currentPollCount),
        maxDelay
      );
      
    case 'random':
    default:
      // 随机间隔（3-5秒）
      return pollInterval || getRandomPollInterval();
  }
}

// ========================================
// Hook 实现
// ========================================

/**
 * AgentRun 轮询 Hook
 * 用于异步 Agent 任务的前端轮询
 * 
 * 优化点：
 * 1. AbortController 支持 - 防止内存泄漏，可取消进行中的请求
 * 2. 多种轮询策略 - fixed/random/exponential
 * 3. 指数退避配置 - 可自定义初始延迟、倍率、最大延迟
 * 
 * @param options - Hook 选项
 */
export function useAgentRun(options: UseAgentRunOptions = {}): UseAgentRunReturn {
  const {
    autoPoll = true,
    initialRunId,
    onComplete,
    onError,
    pollInterval,
    maxPollDuration = MAX_POLL_DURATION,
    pollStrategy = 'random',
    exponentialBackoff,
  } = options;

  // 任务状态
  const [runId, setRunId] = useState<string | null>(initialRunId || null);
  const [agentRun, setAgentRun] = useState<AgentRun | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [isTimeout, setIsTimeout] = useState(false);
  const [pollCount, setPollCount] = useState(0);
  const [isPolling, setIsPolling] = useState(false);

  // 引用变量（用于轮询控制）
  const isPollingRef = useRef(false);
  const timeoutIdRef = useRef<NodeJS.Timeout | null>(null);
  const startTimeRef = useRef<number>(0);
  const retryCountRef = useRef(0);
  const lastProjectIdRef = useRef<string | null>(null);
  const lastAgentTypeRef = useRef<AgentRunType | string | null>(null);
  const lastInputRef = useRef<Record<string, unknown> | undefined>(undefined);
  const runIdRef = useRef<string | null>(initialRunId || null);
  const agentRunRef = useRef<AgentRun | null>(null);
  
  // 轮询计数（用于指数退避，独立于 pollCount state）
  const pollCountRef = useRef(0);
  
  // 选项引用
  const optionsRef = useRef<UseAgentRunOptionsRef>({
    autoPoll,
    pollInterval,
    maxPollDuration,
    pollStrategy,
    exponentialBackoff,
  });
  
  // 使用 ref 存储函数引用，打破循环依赖
  const pollRef = useRef<(() => Promise<void>) | null>(null);
  const stopPollingRef = useRef<(() => void) | null>(null);
  
  // AbortController 用于取消进行中的 fetch 请求
  const abortControllerRef = useRef<AbortController | null>(null);
  const signalRef = useRef<AbortSignal | null>(null);

  // 同步 ref 以避免依赖问题
  useEffect(() => {
    agentRunRef.current = agentRun;
  }, [agentRun]);

  useEffect(() => {
    optionsRef.current = {
      autoPoll,
      pollInterval,
      maxPollDuration,
      pollStrategy,
      exponentialBackoff,
    };
  }, [autoPoll, pollInterval, maxPollDuration, pollStrategy, exponentialBackoff]);

  // ========================================
  // 停止轮询（同时取消进行中的请求）
  // ========================================
  const stopPolling = useCallback(() => {
    isPollingRef.current = false;
    setIsPolling(false);
    
    // 清除定时器
    if (timeoutIdRef.current) {
      clearTimeout(timeoutIdRef.current);
      timeoutIdRef.current = null;
    }
    
    // 取消进行中的 fetch 请求
    if (abortControllerRef.current && !abortControllerRef.current.signal.aborted) {
      abortControllerRef.current.abort();
    }
  }, []);

  // 同步 stopPolling ref
  useEffect(() => {
    stopPollingRef.current = stopPolling;
  }, [stopPolling]);

  // ========================================
  // 重置状态
  // ========================================
  const reset = useCallback(() => {
    stopPolling();
    setRunId(null);
    runIdRef.current = null;
    setAgentRun(null);
    setIsLoading(false);
    setError(null);
    setIsTimeout(false);
    setPollCount(0);
    retryCountRef.current = 0;
    pollCountRef.current = 0;
  }, [stopPolling]);

  // ========================================
  // 调度下一次轮询（内部函数，不使用 useCallback）
  // ========================================
  const scheduleNextPoll = useCallback(function scheduleNextPoll(
    currentAgentRun: AgentRun | null,
    currentOnError: AgentRunErrorCallback | undefined
  ) {
    // 检查是否已超时
    const elapsed = Date.now() - startTimeRef.current;
    if (elapsed >= optionsRef.current.maxPollDuration) {
      setIsTimeout(true);
      stopPollingRef.current?.();
      
      const timeoutError = new Error(`任务执行超时（${optionsRef.current.maxPollDuration / 1000}秒），请稍后重试`);
      setError(timeoutError);
      currentOnError?.(timeoutError, currentAgentRun || undefined);
      return;
    }

    // 成功轮询后计数已经递增。退避从第一个配置间隔开始，
    // 因此调度时使用从 0 开始的已完成轮询索引。
    const interval = getPollInterval(
      Math.max(pollCountRef.current - 1, 0),
      optionsRef.current
    );
    
    // 清除之前的定时器
    if (timeoutIdRef.current) {
      clearTimeout(timeoutIdRef.current);
    }

    // 设置新的定时器
    timeoutIdRef.current = setTimeout(async () => {
      if (!isPollingRef.current) return;
      
      await pollRef.current?.();
      
      // 如果还在轮询中，继续调度下一次
      const latestRun = agentRunRef.current;
      if (isPollingRef.current && latestRun && !isTerminalStatus(latestRun.status)) {
        scheduleNextPoll(latestRun, currentOnError);
      }
    }, interval);
  }, []);

  // ========================================
  // 执行单次轮询
  // ========================================
  const poll = useCallback(async () => {
    // React state updates are asynchronous. The ref exposes a newly created
    // task ID to the immediate first poll without waiting for another render.
    const currentRunId = runIdRef.current;
    if (!currentRunId) {
      return;
    }

    setIsLoading(true);
    setError(null);

    // 取消之前的请求（如果有）
    if (abortControllerRef.current && !abortControllerRef.current.signal.aborted) {
      abortControllerRef.current.abort();
    }
    
    // 创建新的 AbortController
    abortControllerRef.current = new AbortController();
    signalRef.current = abortControllerRef.current.signal;

    try {
      const result = await getAgentRun(currentRunId, {
        signal: signalRef.current,
      });
      
      setAgentRun(result);
      setPollCount((prev) => prev + 1);
      pollCountRef.current++;

      // 检查是否为终态
      if (isTerminalStatus(result.status)) {
        stopPolling();
        
        if (result.status === "completed") {
          // 任务完成
          onComplete?.(result);
        } else if (result.status === "failed") {
          // 任务失败
          const taskError = new Error(result.error_message || "任务执行失败");
          setError(taskError);
          onError?.(taskError, result);
        }
      } else {
        // 不是终态，调度下一次轮询
        scheduleNextPoll(result, onError);
      }

    } catch (err) {
      // 处理 AbortError（被取消的请求）
      if (err instanceof DOMException && err.name === 'AbortError') {
        console.log('[useAgentRun] 请求被取消');
        setIsLoading(false);
        return;
      }
      
      const errorMessage =
        err instanceof Error ? err.message : "轮询失败";
      const pollError = new Error(errorMessage);
      setError(pollError);
      
      // 重试逻辑
      if (retryCountRef.current < MAX_RETRY_COUNT) {
        retryCountRef.current++;
        console.warn(`[useAgentRun] 轮询失败，重试 ${retryCountRef.current}/${MAX_RETRY_COUNT}`);
        // 继续轮询
        const latestRun = agentRunRef.current;
        if (latestRun && !isTerminalStatus(latestRun.status)) {
          scheduleNextPoll(latestRun, onError);
        }
      } else {
        console.error(`[useAgentRun] 轮询失败，已达最大重试次数`);
        stopPolling();
        onError?.(pollError);
      }
    } finally {
      setIsLoading(false);
    }
  }, [onComplete, onError, scheduleNextPoll, stopPolling]);

  // 同步 poll ref
  useEffect(() => {
    pollRef.current = poll;
  }, [poll]);

  // ========================================
  // 启动轮询
  // ========================================
  const startPolling = useCallback(() => {
    if (isPollingRef.current) return;
    
    isPollingRef.current = true;
    setIsPolling(true);
    startTimeRef.current = Date.now();
    retryCountRef.current = 0;
    pollCountRef.current = 0;
    
    // 立即执行一次轮询
    poll();
  }, [poll]);

  // ========================================
  // 启动新任务
  // ========================================
  const startTask = useCallback(
    async (
      projectId: string,
      agentType: AgentRunType | string,
      input?: Record<string, unknown>
    ) => {
      // 重置状态
      reset();
      
      // 保存参数用于重试
      lastProjectIdRef.current = projectId;
      lastAgentTypeRef.current = agentType;
      lastInputRef.current = input;

      setIsLoading(true);
      setError(null);

      // 创建 AbortController 用于创建任务的请求
      const createAbortController = new AbortController();

      try {
        // 创建任务
        const result = await createAgentTask(projectId, agentType, input, {
          signal: createAbortController.signal,
        });
        
        setRunId(result.run_id);
        runIdRef.current = result.run_id;
        const initialRun: AgentRun = {
          run_id: result.run_id,
          project_id: projectId,
          agent_type: agentType as AgentRunType,
          status: result.status,
          progress_message: result.progress_message,
          input: input || null,
          output: null,
          citations: null,
          error_message: null,
          token_usage: null,
          latency_ms: null,
          created_at: new Date().toISOString(),
          completed_at: null,
        };
        setAgentRun(initialRun);
        agentRunRef.current = initialRun;

        // 启动轮询
        if (optionsRef.current.autoPoll) {
          startPolling();
        }

      } catch (err) {
        // 处理 AbortError
        if (err instanceof DOMException && err.name === 'AbortError') {
          console.log('[useAgentRun] 创建任务请求被取消');
          setIsLoading(false);
          return;
        }
        
        const errorMessage =
          err instanceof Error ? err.message : "创建任务失败";
        const taskError = new Error(errorMessage);
        setError(taskError);
        onError?.(taskError);
      } finally {
        setIsLoading(false);
      }
    },
    [reset, startPolling, onError]
  );

  // ========================================
  // 重试任务
  // ========================================
  const retry = useCallback(() => {
    const projectId = lastProjectIdRef.current;
    const agentType = lastAgentTypeRef.current;
    const input = lastInputRef.current;

    if (!projectId || !agentType) {
      setError(new Error("无法重试：缺少任务参数"));
      return;
    }

    // 使用保存的参数重新启动任务
    startTask(projectId, agentType, input);
  }, [startTask]);

  // ========================================
  // 当 runId 变化时的处理
  // ========================================
  useEffect(() => {
    if (runId && autoPoll && !isPollingRef.current) {
      // 如果有初始 runId，启动轮询
      runIdRef.current = runId;
      startPolling();
    }
  }, [runId, autoPoll, startPolling]);

  // ========================================
  // 组件卸载时清理
  // ========================================
  useEffect(() => {
    return () => {
      stopPolling();
    };
  }, [stopPolling]);

  // ========================================
  // 返回值
  // ========================================
  return {
    runId,
    agentRun,
    isLoading,
    isPolling,
    error,
    isTimeout,
    pollCount,
    startTask,
    poll,
    stopPolling,
    retry,
    reset,
  };
}

// ========================================
// 便捷导出
// ========================================

export {
  MIN_POLL_INTERVAL,
  MAX_POLL_INTERVAL,
  DEFAULT_POLL_INTERVAL,
  MAX_POLL_DURATION,
  MAX_RETRY_COUNT,
  getPollInterval,
  getRandomPollInterval,
};
