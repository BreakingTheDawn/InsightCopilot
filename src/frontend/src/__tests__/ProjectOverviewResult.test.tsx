// ========================================
// ProjectOverviewResult 组件单元测试
// ========================================
// 测试项目全景地图结果展示组件的各种场景
// ========================================

import { render, screen, fireEvent, within } from "@testing-library/react";
import { ProjectOverviewResult } from "@/components/ProjectOverviewResult";
import { ProjectOverviewOutput, CitationItem } from "@/types";

// ========================================
// 测试数据
// ========================================

const createMockOutput = (
  overrides: Partial<ProjectOverviewOutput> = {}
): ProjectOverviewOutput => ({
  one_sentence_summary: "这是一个测试项目的全景地图摘要",
  project_goals: [
    {
      content: "实现用户认证功能",
      evidence_level: "strong",
      citation_index: 0,
    },
    {
      content: "提供数据可视化界面",
      evidence_level: "weak",
    },
  ],
  target_users: [
    {
      content: "产品经理",
      evidence_level: "strong",
      citation_index: 1,
    },
    {
      content: "开发人员",
      evidence_level: "strong",
    },
  ],
  core_modules: [
    {
      name: "认证模块",
      responsibility: "处理用户登录和权限验证",
      evidence_level: "strong",
      citation_index: 0,
    },
  ],
  main_workflow: "1. 用户登录 → 2. 选择功能 → 3. 查看结果",
  key_files: [
    {
      file_path: "src/auth.ts",
      description: "认证逻辑入口文件",
      evidence_level: "strong",
      citation_index: 0,
    },
  ],
  uncertain_information: ["第三方服务的具体接口规范"],
  recommended_questions: [
    {
      question: "认证模块的具体实现方式是什么？",
      reason: "了解技术选型以便后续开发",
    },
  ],
  confidence_level: "high",
  health_warning: undefined,
  ...overrides,
});

const createMockCitations = (): CitationItem[] => [
  {
    file_name: "README.md",
    file_path: "README.md",
    start_line: 1,
    end_line: 10,
    content: "项目使用 JWT 进行用户认证...",
    similarity_score: 0.92,
  },
  {
    file_name: "PRD.md",
    file_path: "docs/PRD.md",
    start_line: 5,
    end_line: 8,
    content: "目标用户包括产品经理和开发人员...",
    similarity_score: 0.85,
  },
];

// ========================================
// 组件基础渲染测试
// ========================================

describe("ProjectOverviewResult - 基础渲染", () => {
  it("renders component with all sections", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    // 标题
    expect(screen.getByText("项目全景地图")).toBeInTheDocument();

    // 所有区块
    expect(screen.getByText("一句话摘要")).toBeInTheDocument();
    expect(screen.getByText("项目目标")).toBeInTheDocument();
    expect(screen.getByText("目标用户")).toBeInTheDocument();
    expect(screen.getByText("核心模块")).toBeInTheDocument();
    expect(screen.getByText("主流程")).toBeInTheDocument();
    expect(screen.getByText("关键文件")).toBeInTheDocument();
    expect(screen.getByText("不确定信息")).toBeInTheDocument();
    expect(screen.getByText("推荐追问")).toBeInTheDocument();
    expect(screen.getByText("可信度说明")).toBeInTheDocument();
  });

  it("renders one sentence summary", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(
      screen.getByText("这是一个测试项目的全景地图摘要")
    ).toBeInTheDocument();
  });

  it("renders project goals with evidence levels", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("实现用户认证功能")).toBeInTheDocument();
    expect(screen.getByText("提供数据可视化界面")).toBeInTheDocument();
    expect(screen.getAllByText("强证据").length).toBeGreaterThan(0);
    expect(screen.getAllByText("弱证据").length).toBeGreaterThan(0);
  });

  it("renders target users", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("产品经理")).toBeInTheDocument();
    expect(screen.getByText("开发人员")).toBeInTheDocument();
  });

  it("renders core modules", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("认证模块")).toBeInTheDocument();
    expect(
      screen.getByText("处理用户登录和权限验证")
    ).toBeInTheDocument();
  });

  it("renders main workflow", () => {
    const output = createMockOutput();
    const { container } = render(<ProjectOverviewResult output={output} />);

    // Markdown 渲染可能拆分文本节点，按容器文本验证完整流程。
    expect(container).toHaveTextContent("用户登录 → 2. 选择功能 → 3. 查看结果");
  });

  it("renders key files", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("src/auth.ts")).toBeInTheDocument();
    expect(screen.getByText("认证逻辑入口文件")).toBeInTheDocument();
  });

  it("renders uncertain information", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(
      screen.getByText("第三方服务的具体接口规范")
    ).toBeInTheDocument();
  });

  it("renders recommended questions", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(
      screen.getByText("认证模块的具体实现方式是什么？")
    ).toBeInTheDocument();
    expect(
      screen.getByText("了解技术选型以便后续开发")
    ).toBeInTheDocument();
  });
});

// ========================================
// 空数据/部分数据渲染测试
// ========================================

describe("ProjectOverviewResult - 空数据处理", () => {
  it("hides project goals section when empty", () => {
    const output = createMockOutput({ project_goals: [] });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("项目目标")).not.toBeInTheDocument();
  });

  it("hides target users section when empty", () => {
    const output = createMockOutput({ target_users: [] });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("目标用户")).not.toBeInTheDocument();
  });

  it("hides core modules section when empty", () => {
    const output = createMockOutput({ core_modules: [] });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("核心模块")).not.toBeInTheDocument();
  });

  it("hides main workflow section when empty string", () => {
    const output = createMockOutput({ main_workflow: "" });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("主流程")).not.toBeInTheDocument();
  });

  it("hides key files section when empty", () => {
    const output = createMockOutput({ key_files: [] });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("关键文件")).not.toBeInTheDocument();
  });

  it("hides uncertain information section when empty", () => {
    const output = createMockOutput({ uncertain_information: [] });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("不确定信息")).not.toBeInTheDocument();
  });

  it("hides recommended questions section when empty", () => {
    const output = createMockOutput({ recommended_questions: [] });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText("推荐追问")).not.toBeInTheDocument();
  });

  it("hides citations section when no citations provided", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    expect(screen.queryByText(/引用来源/)).not.toBeInTheDocument();
  });
});

// ========================================
// 可信度和健康度测试
// ========================================

describe("ProjectOverviewResult - 可信度和健康度", () => {
  it("shows high confidence badge", () => {
    const output = createMockOutput({ confidence_level: "high" });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("高可信")).toBeInTheDocument();
  });

  it("shows medium confidence badge", () => {
    const output = createMockOutput({ confidence_level: "medium" });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("中可信")).toBeInTheDocument();
  });

  it("shows low confidence badge", () => {
    const output = createMockOutput({ confidence_level: "low" });
    render(<ProjectOverviewResult output={output} />);

    expect(screen.getByText("低可信")).toBeInTheDocument();
  });

  it("shows health warning when provided", () => {
    const output = createMockOutput({
      health_warning: "当前资料健康度较低，请谨慎参考",
    });
    render(<ProjectOverviewResult output={output} />);

    expect(
      screen.getByText("当前资料健康度较低，请谨慎参考")
    ).toBeInTheDocument();
  });

  it("does not show health warning when undefined", () => {
    const output = createMockOutput({ health_warning: undefined });
    render(<ProjectOverviewResult output={output} />);

    // 检查是否有健康度警告相关的图标或文本
    const warningElements = screen.queryAllByText(/健康/);
    expect(warningElements.length).toBe(0);
  });
});

// ========================================
// 引用来源测试
// ========================================

describe("ProjectOverviewResult - 引用来源", () => {
  it("shows citations toggle button", () => {
    const output = createMockOutput();
    const citations = createMockCitations();
    render(<ProjectOverviewResult output={output} citations={citations} />);

    expect(screen.getByText("引用来源 (2)")).toBeInTheDocument();
  });

  it("toggles citations visibility on click", () => {
    const output = createMockOutput();
    const citations = createMockCitations();
    render(<ProjectOverviewResult output={output} citations={citations} />);

    // 初始状态：引用内容不可见
    expect(screen.queryByText("README.md")).not.toBeInTheDocument();

    // 点击展开
    fireEvent.click(screen.getByRole("button", { name: "引用来源 (2)" }));

    // 展开后：引用内容可见
    expect(screen.getByText("README.md")).toBeInTheDocument();
    expect(screen.getByText("PRD.md")).toBeInTheDocument();

    // 点击收起
    fireEvent.click(screen.getByRole("button", { name: "引用来源 (2)" }));

    // 收起后：引用内容不可见
    expect(screen.queryByText("README.md")).not.toBeInTheDocument();
  });

  it("shows citation indices in content", () => {
    const output = createMockOutput();
    const citations = createMockCitations();
    render(<ProjectOverviewResult output={output} citations={citations} />);

    // 检查是否有上标引用标记
    const citationSupers = screen.getAllByText("1");
    expect(citationSupers.length).toBeGreaterThan(0);
  });
});

// ========================================
// 关闭按钮测试
// ========================================

describe("ProjectOverviewResult - 关闭按钮", () => {
  it("calls onClose when close button is clicked", () => {
    const mockOnClose = jest.fn();
    const output = createMockOutput();

    render(<ProjectOverviewResult output={output} onClose={mockOnClose} />);

    // 点击关闭按钮
    const closeButton = screen.getByRole("button", { name: "关闭" });
    fireEvent.click(closeButton);

    // 验证回调被调用
    expect(mockOnClose).toHaveBeenCalledTimes(1);
  });

  it("does not show close button when onClose is not provided", () => {
    const output = createMockOutput();
    render(<ProjectOverviewResult output={output} />);

    // 不应该有关闭按钮
    const closeButton = screen.queryByRole("button", { name: "关闭" });
    expect(closeButton).not.toBeInTheDocument();
  });
});

// ========================================
// 证据等级标签测试
// ========================================

describe("ProjectOverviewResult - 证据等级标签", () => {
  it("renders strong evidence badge with correct color", () => {
    const output = createMockOutput({
      project_goals: [
        {
          content: "强证据测试",
          evidence_level: "strong",
        },
      ],
    });
    render(<ProjectOverviewResult output={output} />);

    const goal = screen.getByText("强证据测试").closest("li");
    expect(goal).not.toBeNull();
    const badge = within(goal!).getByText("强证据");
    expect(badge).toHaveClass("bg-blue-100");
    expect(badge).toHaveClass("text-blue-700");
  });

  it("renders weak evidence badge with correct color", () => {
    const output = createMockOutput({
      project_goals: [
        {
          content: "弱证据测试",
          evidence_level: "weak",
        },
      ],
    });
    render(<ProjectOverviewResult output={output} />);

    const goal = screen.getByText("弱证据测试").closest("li");
    expect(goal).not.toBeNull();
    const badge = within(goal!).getByText("弱证据");
    expect(badge).toHaveClass("bg-orange-100");
    expect(badge).toHaveClass("text-orange-700");
  });

  it("renders insufficient evidence badge with correct color", () => {
    const output = createMockOutput({
      project_goals: [
        {
          content: "资料不足测试",
          evidence_level: "insufficient",
        },
      ],
    });
    render(<ProjectOverviewResult output={output} />);

    const goal = screen.getByText("资料不足测试").closest("li");
    expect(goal).not.toBeNull();
    const badge = within(goal!).getByText("资料不足");
    expect(badge).toHaveClass("bg-gray-100");
    expect(badge).toHaveClass("text-gray-700");
  });
});
