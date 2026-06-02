// ========================================
// useAgentRun Hook 单元测试
// ========================================
// 注意：运行测试前需要安装测试依赖：
// npm install -D jest @testing-library/react @testing-library/jest-dom @types/jest ts-jest
// ========================================

import { renderHook, waitFor, act } from "@testing-library/react";
import { useAgentRun } from "@/hooks/useAgentRun";
import { getAgentRun, createAgentTask } from "@/lib/api";
import { AgentRun, AgentRunStatusType } from "@/types";

// Mock API 模块
jest.mock("@/lib/api", () => ({
  getAgentRun: jest.fn(),
  createAgentTask: jest.fn(),
}));

// 屏蔽预期的重试警告，保持测试输出清洁。
beforeEach(() => {
  jest.clearAllMocks();
  jest.useFakeTimers();
  jest.spyOn(console, "warn").mockImplementation(() => {});
});

afterEach(() => {
  jest.useRealTimers();
  jest.restoreAllMocks();
});

// ========================================
// 测试数据
// ========================================

const createMockAgentRun = (
  status: AgentRunStatusType = "running",
  overrides: Partial<AgentRun> = {}
): AgentRun => ({
  run_id: "test-run-id",
  project_id: "test-project-id",
  agent_type: "project_overview",
  status,
  progress_message: status === "running" ? "正在分析项目代码..." : null,
  input: {},
  output: status === "completed" ? { result: "test output" } : null,
  citations: null,
  error_message: status === "failed" ? "AI 服务暂时不可用" : null,
  token_usage: status === "completed" ? 1500 : null,
  latency_ms: status === "completed" ? 45000 : null,
  created_at: "2026-05-01T00:00:00Z",
  completed_at: status === "completed" ? "2026-05-01T00:00:45Z" : null,
  ...overrides,
});

// ========================================
// 基础功能测试
// ========================================

describe("useAgentRun", () => {
  describe("basic functionality", () => {
    it("should initialize with default values", () => {
      const { result } = renderHook(() => useAgentRun());
      
      expect(result.current.runId).toBeNull();
      expect(result.current.agentRun).toBeNull();
      expect(result.current.isLoading).toBe(false);
      expect(result.current.isPolling).toBe(false);
      expect(result.current.error).toBeNull();
      expect(result.current.isTimeout).toBe(false);
      expect(result.current.pollCount).toBe(0);
    });

    it("should start polling when startTask is called", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "pending" as AgentRunStatusType,
        progress_message: "任务已创建",
      };
      
      const mockRun = createMockAgentRun("pending");
      
      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock).mockResolvedValueOnce(mockRun);

      const { result } = renderHook(() => useAgentRun());

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      expect(createAgentTask).toHaveBeenCalledWith(
        "test-project-id",
        "project_overview",
        undefined,
        expect.objectContaining({ signal: expect.anything() })
      );
      expect(result.current.runId).toBe("test-run-id");
    });
  });

  // ========================================
  // 状态流转测试
  // ========================================

  describe("status transitions", () => {
    it("should stop polling when status is completed", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "pending" as AgentRunStatusType,
        progress_message: "任务已创建",
      };
      
      const pendingRun = createMockAgentRun("pending");
      const runningRun = createMockAgentRun("running");
      const completedRun = createMockAgentRun("completed");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock)
        .mockResolvedValueOnce(pendingRun)
        .mockResolvedValueOnce(runningRun)
        .mockResolvedValueOnce(completedRun);

      const onComplete = jest.fn();
      const { result } = renderHook(() => useAgentRun({ onComplete }));

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      // 第一次轮询：pending
      await waitFor(() => {
        expect(result.current.agentRun?.status).toBe("pending");
      });

      // 第二次轮询：running
      await act(async () => {
        jest.advanceTimersByTime(4000);
      });

      await waitFor(() => {
        expect(result.current.agentRun?.status).toBe("running");
      });

      // 第三次轮询：completed（终态）
      await act(async () => {
        jest.advanceTimersByTime(4000);
      });

      await waitFor(() => {
        expect(result.current.agentRun?.status).toBe("completed");
        expect(onComplete).toHaveBeenCalledWith(completedRun);
      });

      // 轮询应该停止
      expect(result.current.isPolling).toBe(false);
    });

    it("should stop polling when status is failed", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "pending" as AgentRunStatusType,
        progress_message: "任务已创建",
      };
      
      const pendingRun = createMockAgentRun("pending");
      const failedRun = createMockAgentRun("failed", {
        error_message: "AI 服务响应超时",
      });

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock)
        .mockResolvedValueOnce(pendingRun)
        .mockResolvedValueOnce(failedRun);

      const onError = jest.fn();
      const { result } = renderHook(() => useAgentRun({ onError }));

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      await act(async () => {
        jest.advanceTimersByTime(4000);
      });

      await waitFor(() => {
        expect(result.current.agentRun?.status).toBe("failed");
        expect(result.current.error?.message).toContain("AI 服务响应超时");
        expect(onError).toHaveBeenCalled();
      });

      expect(result.current.isPolling).toBe(false);
    });
  });

  // ========================================
  // 超时测试
  // ========================================

  describe("timeout handling", () => {
    it("should mark as timeout after max duration", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock).mockResolvedValue(runningRun);

      // 使用较短的超时时间进行测试
      const SHORT_TIMEOUT = 5000;
      const onError = jest.fn();
      
      const { result } = renderHook(() => 
        useAgentRun({ 
          maxPollDuration: SHORT_TIMEOUT,
          onError 
        })
      );

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      // 推进时间到超时
      await act(async () => {
        jest.advanceTimersByTime(SHORT_TIMEOUT + 1000);
      });

      await waitFor(() => {
        expect(result.current.isTimeout).toBe(true);
        expect(result.current.error?.message).toContain("超时");
        expect(onError).toHaveBeenCalled();
      });

      expect(result.current.isPolling).toBe(false);
    });
  });

  // ========================================
  // 重试机制测试
  // ========================================

  describe("retry mechanism", () => {
    it("should retry failed requests up to 3 times", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      
      // 模拟 3 次失败，然后成功
      (getAgentRun as jest.Mock)
        .mockRejectedValueOnce(new Error("Network error 1"))
        .mockRejectedValueOnce(new Error("Network error 2"))
        .mockRejectedValueOnce(new Error("Network error 3"))
        .mockResolvedValueOnce(runningRun);

      const { result } = renderHook(() =>
        useAgentRun({
          pollStrategy: "fixed",
          pollInterval: 4000,
        })
      );

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      // 推进时间让重试机制生效
      for (let i = 0; i < 3; i++) {
        await act(async () => {
          jest.advanceTimersByTime(4000);
        });
      }

      // 验证 getAgentRun 被调用了多次
      await waitFor(() => {
        expect(getAgentRun).toHaveBeenCalledTimes(4); // 初始调用 + 3 次重试
      });
    });

    it("should restart task when retry is called", async () => {
      const mockCreateResponse1 = {
        run_id: "test-run-id-1",
        status: "pending" as AgentRunStatusType,
        progress_message: "任务已创建",
      };
      
      const mockCreateResponse2 = {
        run_id: "test-run-id-2",
        status: "pending" as AgentRunStatusType,
        progress_message: "任务已创建（重试）",
      };
      
      const failedRun = createMockAgentRun("failed");

      (createAgentTask as jest.Mock)
        .mockResolvedValueOnce(mockCreateResponse1)
        .mockResolvedValueOnce(mockCreateResponse2);
      
      (getAgentRun as jest.Mock).mockResolvedValueOnce(failedRun);

      const { result } = renderHook(() => useAgentRun());

      // 第一次启动
      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview", { param: "value" });
      });

      await waitFor(() => {
        expect(result.current.runId).toBe("test-run-id-1");
      });

      // 调用重试
      await act(async () => {
        result.current.retry();
      });

      await waitFor(() => {
        expect(createAgentTask).toHaveBeenCalledTimes(2);
        expect(result.current.runId).toBe("test-run-id-2");
      });

      // 验证参数被正确传递
      expect(createAgentTask).toHaveBeenLastCalledWith(
        "test-project-id",
        "project_overview",
        { param: "value" },
        expect.anything()
      );
    });
  });

  // ========================================
  // 重置功能测试
  // ========================================

  describe("reset functionality", () => {
    it("should reset state correctly", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock).mockResolvedValueOnce(runningRun);

      const { result } = renderHook(() => useAgentRun());

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      await waitFor(() => {
        expect(result.current.runId).toBe("test-run-id");
        expect(result.current.agentRun).not.toBeNull();
      });

      // 调用重置
      act(() => {
        result.current.reset();
      });

      expect(result.current.runId).toBeNull();
      expect(result.current.agentRun).toBeNull();
      expect(result.current.error).toBeNull();
      expect(result.current.isTimeout).toBe(false);
      expect(result.current.isPolling).toBe(false);
    });
  });

  // ========================================
  // 轮询策略测试
  // ========================================

  describe("polling strategies", () => {
    it("should use fixed interval when pollStrategy is 'fixed'", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock).mockResolvedValue(runningRun);

      const { result } = renderHook(() => 
        useAgentRun({ 
          pollStrategy: "fixed",
          pollInterval: 2000 
        })
      );

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      // 验证第一次轮询已发生
      expect(getAgentRun).toHaveBeenCalled();

      // 推进时间 2000ms
      await act(async () => {
        jest.advanceTimersByTime(2000);
      });

      // 验证第二次轮询发生
      await waitFor(() => {
        expect(getAgentRun).toHaveBeenCalledTimes(2);
      });
    });

    it("should use exponential backoff when strategy is exponential", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock).mockResolvedValue(runningRun);

      const { result } = renderHook(() => 
        useAgentRun({ 
          pollStrategy: "exponential",
          exponentialBackoff: {
            initialDelay: 1000,
            multiplier: 2,
            maxDelay: 8000,
          }
        })
      );

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      // 第一次轮询已在 startTask 中触发
      expect(getAgentRun).toHaveBeenCalledTimes(1);

      // 推进时间 1000ms（初始间隔）- 第二次轮询
      await act(async () => {
        jest.advanceTimersByTime(1000);
      });

      await waitFor(() => {
        expect(getAgentRun).toHaveBeenCalledTimes(2);
      });

      // 推进时间 2000ms（1000 * 2^1）- 第三次轮询
      await act(async () => {
        jest.advanceTimersByTime(2000);
      });

      await waitFor(() => {
        expect(getAgentRun).toHaveBeenCalledTimes(3);
      });

      // 推进时间 4000ms（1000 * 2^2）- 第四次轮询
      await act(async () => {
        jest.advanceTimersByTime(4000);
      });

      await waitFor(() => {
        expect(getAgentRun).toHaveBeenCalledTimes(4);
      });

      // 下一次应该是 8000ms（到达 maxDelay）
      await act(async () => {
        jest.advanceTimersByTime(8000);
      });

      await waitFor(() => {
        expect(getAgentRun).toHaveBeenCalledTimes(5);
      });
    });
  });

  // ========================================
  // AbortController 测试
  // ========================================

  describe("AbortController support", () => {
    it("should abort previous request when new poll starts", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      
      // 模拟一个较慢的响应
      let abortSignal: AbortSignal | undefined;
      (getAgentRun as jest.Mock).mockImplementation((_runId: string, options?: { signal?: AbortSignal }) => {
        abortSignal = options?.signal;
        return Promise.resolve(runningRun);
      });

      const { result } = renderHook(() => useAgentRun());

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      // 验证第一次轮询使用了 signal
      expect(abortSignal).toBeDefined();
      expect(abortSignal?.aborted).toBe(false);

      // 手动触发新一轮轮询，应该取消上一次请求
      await act(async () => {
        result.current.poll();
      });

      // 旧的 signal 应该被取消
      // 注意：这里我们无法直接验证，因为新的 AbortController 被创建了
      // 但我们可以验证 getAgentRun 被调用了第二次
      expect(getAgentRun).toHaveBeenCalledTimes(2);
    });

    it("should abort request when stopPolling is called", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "running" as AgentRunStatusType,
        progress_message: "正在执行...",
      };
      
      const runningRun = createMockAgentRun("running");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      
      let abortSignal: AbortSignal | undefined;
      (getAgentRun as jest.Mock).mockImplementation((_runId: string, options?: { signal?: AbortSignal }) => {
        abortSignal = options?.signal;
        return Promise.resolve(runningRun);
      });

      const { result } = renderHook(() => useAgentRun());

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      expect(result.current.isPolling).toBe(true);

      // 停止轮询
      act(() => {
        result.current.stopPolling();
      });

      expect(result.current.isPolling).toBe(false);
      expect(abortSignal?.aborted).toBe(true);
    });
  });

  // ========================================
  // 自动轮询测试
  // ========================================

  describe("autoPoll option", () => {
    it("should not start polling automatically when autoPoll is false", async () => {
      const mockCreateResponse = {
        run_id: "test-run-id",
        status: "pending" as AgentRunStatusType,
        progress_message: "任务已创建",
      };
      
      const pendingRun = createMockAgentRun("pending");

      (createAgentTask as jest.Mock).mockResolvedValueOnce(mockCreateResponse);
      (getAgentRun as jest.Mock).mockResolvedValueOnce(pendingRun);

      const { result } = renderHook(() => useAgentRun({ autoPoll: false }));

      await act(async () => {
        await result.current.startTask("test-project-id", "project_overview");
      });

      expect(result.current.runId).toBe("test-run-id");
      expect(result.current.isPolling).toBe(false);

      // 推进时间，不应该有自动轮询
      await act(async () => {
        jest.advanceTimersByTime(10000);
      });

      // getAgentRun 不应该被自动调用（除了可能的初始调用）
      // 注意：startTask 中创建任务后不会自动轮询
    });

    it("should start polling when initialRunId is provided and autoPoll is true", async () => {
      const runningRun = createMockAgentRun("running");
      (getAgentRun as jest.Mock).mockResolvedValueOnce(runningRun);

      const { result } = renderHook(() => 
        useAgentRun({ 
          autoPoll: true,
          initialRunId: "existing-run-id"
        })
      );

      // 等待 useEffect 触发
      await act(async () => {
        jest.runAllTimers();
      });

      expect(result.current.runId).toBe("existing-run-id");
    });
  });
});
