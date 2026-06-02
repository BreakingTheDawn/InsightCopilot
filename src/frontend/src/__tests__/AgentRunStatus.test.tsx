// ========================================
// AgentRunStatus 组件单元测试
// ========================================
// 注意：运行测试前需要安装测试依赖：
// npm install -D jest @testing-library/react @testing-library/jest-dom @types/jest ts-jest
// ========================================

import { render, screen, fireEvent } from "@testing-library/react";
import { AgentRunStatus, AgentRunSkeleton, StatusIcon } from "@/components/AgentRunStatus";
import { AgentRun, AgentRunStatusType } from "@/types";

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
// StatusIcon 组件测试
// ========================================

describe("StatusIcon", () => {
  it("renders check icon for completed status", () => {
    const { container } = render(<StatusIcon status="completed" />);
    expect(container.querySelector("svg")).toHaveClass("text-green-500");
  });

  it("renders cross icon for failed status", () => {
    const { container } = render(<StatusIcon status="failed" />);
    expect(container.querySelector("svg")).toHaveClass("text-red-500");
  });

  it("renders spinner icon for active statuses", () => {
    const activeStatuses: AgentRunStatusType[] = [
      "pending",
      "running",
      "retrieving",
      "generating",
      "checking",
    ];

    activeStatuses.forEach((status) => {
      const { container } = render(<StatusIcon status={status} />);
      expect(container.querySelector(".animate-spin")).toBeInTheDocument();
    });
  });

  it("supports different sizes", () => {
    const { container, rerender } = render(<StatusIcon status="running" size="sm" />);
    expect(container.querySelector(".w-4")).toBeInTheDocument();

    rerender(<StatusIcon status="running" size="lg" />);
    expect(container.querySelector(".w-8")).toBeInTheDocument();
  });
});

// ========================================
// AgentRunSkeleton 组件测试
// ========================================

describe("AgentRunSkeleton", () => {
  it("renders skeleton with correct structure", () => {
    const { container } = render(<AgentRunSkeleton />);
    
    // 检查是否有多个动画脉冲元素
    expect(container.querySelectorAll(".animate-pulse").length).toBeGreaterThan(0);
  });

  it("supports compact mode", () => {
    const { container } = render(<AgentRunSkeleton compact />);
    // 紧凑模式应该有不同的样式
    expect(container.querySelector(".h-4")).toBeInTheDocument();
  });
});

// ========================================
// AgentRunStatus 组件测试
// ========================================

describe("AgentRunStatus", () => {
  // ========================================
  // 加载状态测试
  // ========================================

  it("shows skeleton when loading without data", () => {
    const { container } = render(
      <AgentRunStatus agentRun={null} isLoading={true} />
    );
    
    expect(container.querySelectorAll(".animate-pulse").length).toBeGreaterThan(0);
  });

  it("shows progress message when available", () => {
    const agentRun = createMockAgentRun("running", {
      progress_message: "正在检索项目文档...",
    });

    render(<AgentRunStatus agentRun={agentRun} />);
    
    expect(screen.getByText("当前进度：")).toBeInTheDocument();
    expect(screen.getByText("正在检索项目文档...")).toBeInTheDocument();
  });

  // ========================================
  // 各状态渲染测试
  // ========================================

  it("shows pending status correctly", () => {
    const agentRun = createMockAgentRun("pending");
    render(<AgentRunStatus agentRun={agentRun} />);
    
    expect(screen.getByText(/等待执行/, { selector: "span" })).toBeInTheDocument();
  });

  it("shows running status with progress message", () => {
    const agentRun = createMockAgentRun("running", {
      progress_message: "正在分析项目结构...",
    });
    render(<AgentRunStatus agentRun={agentRun} />);
    
    expect(screen.getByText(/正在执行/, { selector: "span" })).toBeInTheDocument();
    expect(screen.getByText("正在分析项目结构...")).toBeInTheDocument();
  });

  it("shows completed status with success styling", () => {
    const agentRun = createMockAgentRun("completed");
    render(<AgentRunStatus agentRun={agentRun} />);
    
    expect(screen.getByText(/已完成/, { selector: "span" })).toBeInTheDocument();
    expect(screen.getByText("任务执行完成")).toBeInTheDocument();
  });

  it("shows completed status with statistics", () => {
    const agentRun = createMockAgentRun("completed", {
      token_usage: 2500,
      latency_ms: 52000,
    });
    render(<AgentRunStatus agentRun={agentRun} />);
    
    expect(screen.getByText("Token 消耗：2500")).toBeInTheDocument();
    expect(screen.getByText("执行耗时：52.0 秒")).toBeInTheDocument();
  });

  it("shows failed status with error message", () => {
    const agentRun = createMockAgentRun("failed", {
      error_message: "AI 服务响应超时，请稍后重试",
    });
    render(<AgentRunStatus agentRun={agentRun} />);
    
    expect(screen.getByText(/执行失败/, { selector: "span" })).toBeInTheDocument();
    expect(screen.getByText("任务执行失败")).toBeInTheDocument();
    expect(screen.getByText("AI 服务响应超时，请稍后重试")).toBeInTheDocument();
  });

  // ========================================
  // 超时状态测试
  // ========================================

  it("shows timeout status with retry button", () => {
    const agentRun = createMockAgentRun("running");
    const onRetry = jest.fn();
    
    render(
      <AgentRunStatus 
        agentRun={agentRun} 
        isTimeout={true} 
        onRetry={onRetry} 
      />
    );
    
    expect(screen.getByText("任务执行超时")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "重试" })).toBeInTheDocument();
  });

  // ========================================
  // 按钮交互测试
  // ========================================

  it("calls onRetry when retry button is clicked", () => {
    const agentRun = createMockAgentRun("failed");
    const onRetry = jest.fn();
    
    render(
      <AgentRunStatus 
        agentRun={agentRun} 
        onRetry={onRetry} 
      />
    );
    
    const retryButton = screen.getByRole("button", { name: "重试" });
    fireEvent.click(retryButton);
    
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("calls onCancel when cancel button is clicked", () => {
    const agentRun = createMockAgentRun("running");
    const onCancel = jest.fn();
    
    render(
      <AgentRunStatus 
        agentRun={agentRun} 
        onCancel={onCancel} 
      />
    );
    
    const cancelButton = screen.getByRole("button", { name: "取消" });
    fireEvent.click(cancelButton);
    
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it("does not show cancel button for terminal status", () => {
    const completedRun = createMockAgentRun("completed");
    const onCancel = jest.fn();
    
    const { rerender } = render(
      <AgentRunStatus 
        agentRun={completedRun} 
        onCancel={onCancel} 
      />
    );
    
    expect(screen.queryByRole("button", { name: "取消" })).not.toBeInTheDocument();
    
    const failedRun = createMockAgentRun("failed");
    rerender(
      <AgentRunStatus 
        agentRun={failedRun} 
        onCancel={onCancel} 
      />
    );
    
    expect(screen.queryByRole("button", { name: "取消" })).not.toBeInTheDocument();
  });

  // ========================================
  // 紧凑模式测试
  // ========================================

  it("renders in compact mode", () => {
    const agentRun = createMockAgentRun("running");
    const { container } = render(
      <AgentRunStatus agentRun={agentRun} compact />
    );
    
    // 紧凑模式应该有不同的容器样式
    expect(container.querySelector(".inline-flex")).toBeInTheDocument();
  });

  // ========================================
  // 自定义 className 测试
  // ========================================

  it("applies custom className", () => {
    const agentRun = createMockAgentRun("running");
    const { container } = render(
      <AgentRunStatus 
        agentRun={agentRun} 
        className="custom-class" 
      />
    );
    
    expect(container.firstChild).toHaveClass("custom-class");
  });
});
