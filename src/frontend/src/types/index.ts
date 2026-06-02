// ========================================
// Project Insight Copilot v0.2
// 类型定义
// ========================================

// ========================================
// AI 回答结构解析类型
// ========================================

/**
 * AI 回答解析后的结构化数据
 * 从 content (Markdown) 中解析出 5 个固定部分
 */
export interface ParsedAIResponse {
  /** 结论摘要 */
  conclusion_summary: string;
  /** 已确认信息列表 */
  confirmed_info: ParsedInfoItem[];
  /** 合理推断列表 */
  reasonable_inferences: ParsedInfoItem[];
  /** 资料不足或不确定点 */
  insufficient_info: string[];
  /** 建议追问列表 */
  suggested_questions: string[];
  /** 原始 Markdown 内容 */
  raw_content: string;
  /** 是否解析成功 */
  parse_success: boolean;
}

/**
 * 已确认信息/合理推断的条目
 * 包含内容和可选的引用标识
 */
export interface ParsedInfoItem {
  /** 内容文本 */
  content: string;
  /** 引用的文件索引（对应 citations 数组的索引） */
  citation_index?: number;
  /** 原始引用标识，如 [1]、[2] */
  citation_marker?: string;
}

// ========================================
// 标签类型定义
// ========================================

/** 可信度等级 */
export type ConfidenceLevel = "high" | "medium" | "low";

/** 证据等级 */
export type EvidenceLevel = "strong" | "weak" | "insufficient";

/** 可信度标签显示配置 */
export const CONFIDENCE_LABELS: Record<ConfidenceLevel, { label: string; color: string; bgColor: string }> = {
  high: { label: "高可信", color: "text-green-700", bgColor: "bg-green-100" },
  medium: { label: "中可信", color: "text-yellow-700", bgColor: "bg-yellow-100" },
  low: { label: "低可信", color: "text-red-700", bgColor: "bg-red-100" },
};

/** 证据等级标签显示配置 */
export const EVIDENCE_LABELS: Record<EvidenceLevel, { label: string; color: string; bgColor: string }> = {
  strong: { label: "强证据", color: "text-blue-700", bgColor: "bg-blue-100" },
  weak: { label: "弱证据", color: "text-orange-700", bgColor: "bg-orange-100" },
  insufficient: { label: "资料不足", color: "text-gray-700", bgColor: "bg-gray-100" },
};

// ----------------------------------------
// 项目类型
// ----------------------------------------

export interface Project {
  id: string;
  name: string;
  type: string | null;
  analysis_goals: string[] | null;
  user_role: string | null;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  name: string;
  type?: string;
  analysis_goals?: string[];
  user_role?: string;
  description?: string;
}

export interface ProjectUpdate {
  name?: string;
  type?: string;
  analysis_goals?: string[];
  user_role?: string;
  description?: string;
  status?: string;
}

export interface ProjectListResponse {
  projects: Project[];
  total: number;
}

// ----------------------------------------
// 文件类型
// ----------------------------------------

/**
 * 文件资产类型
 * 用于管理上传的项目文件
 */
export interface FileAsset {
  id: string;
  project_id: string;
  file_name: string;
  file_type: string | null;
  file_size: number;
  parse_status: string;
  error_message: string | null;
  chunk_count: number;
  created_at: string;
}

/**
 * 文件列表响应类型
 */
export interface FileAssetListResponse {
  files: FileAsset[];
  total: number;
}

/**
 * 文件上传响应类型
 */
export interface FileUploadResponse {
  id: string;
  project_id: string;
  file_name: string;
  file_type: string | null;
  file_size: number;
  parse_status: string;
  created_at: string;
}

/**
 * 后端返回的运行时上传策略
 */
export interface FileUploadPolicy {
  allowed_extensions: string[];
  max_file_size_mb: number;
}

/**
 * 文件删除响应类型
 */
export interface FileDeleteResponse {
  success: boolean;
  message: string;
  file_id: string;
}

/**
 * 文件类型枚举
 */
export type FileType = "md" | "txt" | "pdf" | "docx";

/**
 * 解析状态枚举
 */
export type ParseStatus = "uploaded" | "parsing" | "parsed" | "indexing" | "indexed" | "failed";

// ----------------------------------------
// 检索相关类型
// ----------------------------------------

/**
 * 检索请求
 * 与后端 SearchRequest 模型对应
 */
export interface SearchRequest {
  query: string;
  top_k?: number;
  min_similarity_threshold?: number;
}

/**
 * 检索结果项
 * 与后端 SearchResultItem 模型对应
 */
export interface SearchResultItem {
  chunk_id: string;
  content: string;
  snippet?: string;
  file_name?: string;
  file_path?: string;
  section_title?: string;
  chunk_index?: number;
  page_number?: string;
  start_line?: number;
  end_line?: number;
  similarity_score: number;
}

/**
 * 检索响应
 * 与后端 SearchResponse 模型对应
 */
export interface SearchResponse {
  query: string;
  results: SearchResultItem[];
  total: number;
  sufficient: boolean;
  message?: string;
  reason?: string;
}

// ----------------------------------------
// 知识库索引相关类型
// ----------------------------------------

/**
 * 失败文件信息
 */
export interface FailedFileInfo {
  file_id: string;
  file_name: string;
  error: string;
}

/**
 * 项目索引响应
 */
export interface ProjectIndexResponse {
  message: string;
  indexed_count: number;
  failed_count: number;
  failed_files: FailedFileInfo[];
}

// ----------------------------------------
// API 响应类型
// ----------------------------------------

export interface ApiError {
  detail: string;
}

// ----------------------------------------
// 分析目标选项
// ----------------------------------------

export const ANALYSIS_GOALS = [
  { value: "code_understanding", label: "代码理解" },
  { value: "risk_analysis", label: "风险分析" },
  { value: "handover_check", label: "交接检查" },
  { value: "module_summary", label: "模块概览" },
  { value: "call_chain_analysis", label: "调用链分析" },
] as const;

// ----------------------------------------
// 项目类型选项
// ----------------------------------------

export const PROJECT_TYPES = [
  { value: "web_app", label: "Web 应用" },
  { value: "mobile_app", label: "移动应用" },
  { value: "backend_service", label: "后端服务" },
  { value: "microservice", label: "微服务" },
  { value: "library", label: "类库/框架" },
  { value: "other", label: "其他" },
] as const;

// ----------------------------------------
// 用户角色选项
// ----------------------------------------

export const USER_ROLES = [
  { value: "developer", label: "开发人员" },
  { value: "tester", label: "测试人员" },
  { value: "manager", label: "项目经理" },
  { value: "architect", label: "架构师" },
  { value: "new_member", label: "新成员" },
] as const;

// ----------------------------------------
// 健康度报告相关类型
// ----------------------------------------

/**
 * 单个文件类型的覆盖情况
 */
export interface FileCoverageItem {
  exists: boolean;  // 该类型文件是否存在
  count: number;    // 该类型文件的数量
}

/**
 * 文件类型覆盖情况
 */
export interface FileCoverage {
  readme: FileCoverageItem;       // README 文件
  prd: FileCoverageItem;          // PRD/需求文档
  api_doc: FileCoverageItem;      // 接口文档
  database_doc: FileCoverageItem; // 数据库说明
  code_file: FileCoverageItem;    // 代码文件
}

/**
 * 健康度报告
 */
export interface HealthReport {
  report_id: string;                    // 报告唯一标识符
  project_id: string;                   // 所属项目 ID
  health_score: number;                 // 健康度评分（0-100）
  parse_success_rate: number;           // 解析成功率（0.0-1.0）
  file_coverage: FileCoverage;          // 文件类型覆盖情况
  missing_materials: string[];          // 缺失的关键文件类型列表
  supported_tasks: string[];            // 当前资料支持的分析任务列表
  risky_tasks: string[];                // 当前资料不适合的分析任务列表
  recommendation: string | null;        // 系统建议文本
  created_at: string;                    // 创建时间
}

// ----------------------------------------
// 分析任务类型常量
// ----------------------------------------

/**
 * 分析任务类型
 * 用于标识不同的 AI 分析任务
 */
export const ANALYSIS_TASKS = {
  /** 项目全景地图 */
  PROJECT_OVERVIEW: "project_overview",
  /** 基础模块梳理 */
  BASIC_MODULE_SUMMARY: "basic_module_summary",
  /** 风险与交接检查 */
  RISK_HANDOVER_CHECK: "risk_handover_check",
  /** 调用链分析 */
  CALL_CHAIN_ANALYSIS: "call_chain_analysis",
  /** 风险分析 */
  RISK_ANALYSIS: "risk_analysis",
  /** 数据库分析 */
  DATABASE_ANALYSIS: "database_analysis",
  /** 追问路线 */
  QUESTION_ROADMAP: "question_roadmap",
} as const;

/**
 * 需要健康度检查的任务类型（健康度 < 60 时触发警告弹窗）
 */
export const INTERCEPT_TASKS = [
  ANALYSIS_TASKS.PROJECT_OVERVIEW,
  ANALYSIS_TASKS.RISK_HANDOVER_CHECK,
  ANALYSIS_TASKS.CALL_CHAIN_ANALYSIS,
  ANALYSIS_TASKS.QUESTION_ROADMAP,
] as const;

/**
 * 任务类型名称映射
 */
export const TASK_LABELS: Record<string, string> = {
  [ANALYSIS_TASKS.PROJECT_OVERVIEW]: "项目全景地图",
  [ANALYSIS_TASKS.BASIC_MODULE_SUMMARY]: "模块梳理",
  [ANALYSIS_TASKS.RISK_HANDOVER_CHECK]: "风险与交接检查",
  [ANALYSIS_TASKS.CALL_CHAIN_ANALYSIS]: "调用链分析",
  [ANALYSIS_TASKS.RISK_ANALYSIS]: "风险分析",
  [ANALYSIS_TASKS.DATABASE_ANALYSIS]: "数据库分析",
  [ANALYSIS_TASKS.QUESTION_ROADMAP]: "追问路线",
};

/**
 * 任务类型定义
 */
export type AnalysisTaskType = typeof ANALYSIS_TASKS[keyof typeof ANALYSIS_TASKS];

// ----------------------------------------
// 对话相关类型
// ----------------------------------------

/**
 * 对话会话
 * 用于管理用户与 AI 的对话会话
 */
export interface ChatSession {
  id: string;
  project_id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
}

/**
 * 创建会话请求
 */
export interface ChatSessionCreate {
  title?: string;
}

/**
 * 会话列表响应
 */
export interface ChatSessionListResponse {
  sessions: ChatSession[];
  total: number;
}

/**
 * 引用来源项
 * 用于存储 AI 回答中引用的文档片段信息
 */
export interface CitationItem {
  file_name?: string;
  file_path?: string;
  start_line?: number;
  end_line?: number;
  content?: string;
  similarity_score?: number;
}

/**
 * 对话消息
 * 用于存储用户和 AI 的对话消息
 */
export interface ChatMessage {
  id: string;
  session_id: string;
  project_id: string;
  role: "user" | "assistant";
  content: string;
  citations?: CitationItem[] | null;
  confidence_level?: "high" | "medium" | "low" | null;
  evidence_level?: "strong" | "weak" | "insufficient" | null;
  strategy?: "rag" | "long_context" | "health_check" | null;
  token_usage?: number | null;
  latency_ms?: number | null;
  created_at: string;
  /** 是否已提交用户反馈 */
  has_feedback?: boolean;
}

// ----------------------------------------
// 用户反馈相关类型
// ----------------------------------------

/**
 * 疑似幻觉标记
 */
export type HallucinationFlag = "yes" | "no" | "unsure";

/**
 * 创建反馈的请求
 */
export interface FeedbackCreate {
  /** 是否有帮助 */
  helpful: boolean;
  /** 准确性评分 1-5 */
  accuracy_score?: number | null;
  /** 引用评分 1-5 */
  citation_score?: number | null;
  /** 疑似幻觉标记 */
  hallucination_flag?: HallucinationFlag | null;
  /** 用户备注 */
  comment?: string | null;
}

/**
 * 反馈响应
 */
export interface FeedbackResponse {
  id: string;
  message_id: string;
  helpful: boolean;
  accuracy_score?: number | null;
  citation_score?: number | null;
  hallucination_flag?: HallucinationFlag | null;
  comment?: string | null;
  created_at: string;
}

/**
 * 发送消息请求
 */
export interface ChatMessageCreate {
  content: string;
}

/**
 * 消息列表响应
 */
export interface ChatMessageListResponse {
  messages: ChatMessage[];
  total: number;
}

// ----------------------------------------
// AgentRun 任务相关类型
// ----------------------------------------

/**
 * Agent 任务状态
 * 与后端 AgentRunStatus 枚举对应
 */
export type AgentRunStatusType = 
  | "pending"      // 已创建，等待执行
  | "running"       // 正在运行
  | "retrieving"    // 正在检索资料
  | "generating"    // 正在生成结果
  | "checking"      // 正在执行 Guardrail 检查
  | "completed"     // 已完成
  | "failed";        // 失败

/**
 * Agent 任务类型
 * 与后端 AgentType 枚举对应
 */
export type AgentRunType =
  | "project_overview"       // 项目全景地图
  | "question_roadmap"     // 追问路线
  | "risk_handover_check"  // 风险与交接检查
  | "call_chain_analysis" // 调用链分析
  | "material_health_check"; // 资料健康度检查

/**
 * AgentRun 任务响应
 * 对应后端 AgentRun 模型的 API 响应格式
 */
export interface AgentRun {
  /** 任务唯一标识符 */
  run_id: string;
  /** 所属项目 ID */
  project_id: string;
  /** Agent 类型 */
  agent_type: AgentRunType;
  /** 任务状态 */
  status: AgentRunStatusType;
  /** 当前进度说明 */
  progress_message: string | null;
  /** 任务输入参数 */
  input: Record<string, unknown> | null;
  /** 任务输出结果 */
  output: Record<string, unknown> | null;
  /** 引用来源列表 */
  citations: Array<Record<string, unknown>> | null;
  /** 错误信息（当 status = failed 时） */
  error_message: string | null;
  /** Token 消耗数量 */
  token_usage: number | null;
  /** 总耗时（毫秒） */
  latency_ms: number | null;
  /** 创建时间 */
  created_at: string;
  /** 完成时间（成功或失败） */
  completed_at: string | null;
}

/**
 * 创建 AgentRun 任务的请求
 */
export interface AgentRunCreateRequest {
  /** 任务输入参数 */
  input?: Record<string, unknown>;
}

/**
 * 创建 AgentRun 任务的响应
 */
export interface AgentRunCreateResponse {
  /** 任务 ID */
  run_id: string;
  /** 初始状态 */
  status: AgentRunStatusType;
  /** 初始进度消息 */
  progress_message: string;
}

/**
 * 状态显示配置
 */
export const AGENT_RUN_STATUS_LABELS: Record<AgentRunStatusType, { 
  label: string; 
  color: string; 
  bgColor: string;
  icon: string;
}> = {
  pending: { 
    label: "等待执行", 
    color: "text-gray-600", 
    bgColor: "bg-gray-100",
    icon: "⏳"
  },
  running: { 
    label: "正在执行", 
    color: "text-blue-600", 
    bgColor: "bg-blue-100",
    icon: "🔄"
  },
  retrieving: { 
    label: "检索资料", 
    color: "text-cyan-600", 
    bgColor: "bg-cyan-100",
    icon: "🔍"
  },
  generating: { 
    label: "生成结果", 
    color: "text-purple-600", 
    bgColor: "bg-purple-100",
    icon: "✨"
  },
  checking: { 
    label: "检查验证", 
    color: "text-yellow-600", 
    bgColor: "bg-yellow-100",
    icon: "🔒"
  },
  completed: { 
    label: "已完成", 
    color: "text-green-600", 
    bgColor: "bg-green-100",
    icon: "✅"
  },
  failed: { 
    label: "执行失败", 
    color: "text-red-600", 
    bgColor: "bg-red-100",
    icon: "❌"
  },
};

/**
 * 终态状态（轮询结束）
 */
export const AGENT_RUN_TERMINAL_STATUSES: AgentRunStatusType[] = ["completed", "failed"];

/**
 * 活跃状态（需要继续轮询）
 */
export const AGENT_RUN_ACTIVE_STATUSES: AgentRunStatusType[] = [
  "pending", 
  "running", 
  "retrieving", 
  "generating", 
  "checking"
];

/**
 * Agent 任务类型名称映射
 */
export const AGENT_RUN_TYPE_LABELS: Record<AgentRunType, string> = {
  project_overview: "项目全景地图",
  question_roadmap: "追问路线",
  risk_handover_check: "风险与交接检查",
  call_chain_analysis: "调用链分析",
  material_health_check: "资料健康度检查",
};

// ----------------------------------------
// 项目全景地图输出结构类型
// ----------------------------------------

/**
 * 带有证据等级的内容项
 * 用于标记信息的可信度
 */
export interface EvidenceLevelItem {
  /** 内容文本 */
  content: string;
  /** 证据等级 */
  evidence_level: EvidenceLevel;
  /** 引用的文件索引（对应 citations 数组的索引） */
  citation_index?: number;
}

/**
 * 核心模块项
 */
export interface CoreModuleItem {
  /** 模块名称 */
  name: string;
  /** 模块职责描述 */
  responsibility: string;
  /** 证据等级 */
  evidence_level: EvidenceLevel;
  /** 引用的文件索引 */
  citation_index?: number;
}

/**
 * 关键文件项
 */
export interface KeyFileItem {
  /** 文件路径或名称 */
  file_path: string;
  /** 文件说明 */
  description: string;
  /** 证据等级 */
  evidence_level: EvidenceLevel;
  /** 引用的文件索引 */
  citation_index?: number;
}

/**
 * 推荐追问项
 */
export interface FollowUpQuestionItem {
  /** 问题文本 */
  question: string;
  /** 问题优先级/重要性说明 */
  reason?: string;
}

/**
 * 项目全景地图输出结构
 * 对应 Agent 输出的结构化数据
 */
export interface ProjectOverviewOutput {
  /** 一句话摘要 */
  one_sentence_summary: string;
  /** 项目目标列表 */
  project_goals: EvidenceLevelItem[];
  /** 目标用户或角色列表 */
  target_users: EvidenceLevelItem[];
  /** 核心模块列表 */
  core_modules: CoreModuleItem[];
  /** 主流程说明（Markdown 格式或纯文本） */
  main_workflow: string;
  /** 关键文件列表 */
  key_files: KeyFileItem[];
  /** 不确定信息列表 */
  uncertain_information: string[];
  /** 推荐追问列表 */
  recommended_questions: FollowUpQuestionItem[];
  /** 可信度等级（基于资料健康度） */
  confidence_level: ConfidenceLevel;
  /** 资料健康度警告（如果有） */
  health_warning?: string;
}

// ----------------------------------------
// 追问路线输出结构类型
// ----------------------------------------

/**
 * 阶段枚举
 */
export type RoadmapPhase = 
  | "project_background"      // 项目背景
  | "product_business_logic"  // 产品与业务逻辑
  | "system_architecture"     // 系统架构
  | "implementation_details"  // 实现细节
  | "risk_handover";         // 风险与交接

/**
 * 问题优先级
 */
export type QuestionPriority = "high" | "medium" | "low";

/**
 * 单个推荐问题
 */
export interface RoadmapQuestion {
  /** 问题文本 */
  question: string;
  /** 问题优先级 */
  priority: QuestionPriority;
  /** 为什么问这个问题的说明 */
  rationale?: string;
}

/**
 * 单个阶段的结果
 */
export interface RoadmapPhaseResult {
  /** 阶段标识 */
  phase: RoadmapPhase;
  /** 阶段显示名称 */
  phase_name: string;
  /** 阶段目标 */
  phase_goal: string;
  /** 推荐问题列表 */
  questions: RoadmapQuestion[];
  /** 预期产出 */
  expected_output: string;
  /** 该阶段的优先级（用于排序） */
  priority: QuestionPriority;
}

/**
 * 追问路线完整输出结构
 */
export interface QuestionRoadmapOutput {
  /** 生成时间 */
  generated_at: string;
  /** 阶段结果列表 */
  phases: RoadmapPhaseResult[];
  /** 整体可信度等级 */
  confidence_level: ConfidenceLevel;
  /** 资料健康度警告（如果有） */
  health_warning?: string;
}

// ----------------------------------------
// 轮询策略相关类型
// ----------------------------------------

/**
 * 轮询策略类型
 * - 'fixed': 固定间隔
 * - 'random': 随机间隔（3-5秒）
 * - 'exponential': 指数退避
 */
export type PollStrategy = 'fixed' | 'random' | 'exponential';

/**
 * 指数退避配置
 */
export interface ExponentialBackoffConfig {
  /** 初始延迟（毫秒），默认 3000ms */
  initialDelay?: number;
  /** 倍率，默认 1.5 */
  multiplier?: number;
  /** 最大延迟（毫秒），默认 30000ms */
  maxDelay?: number;
}

/**
 * Fetch 请求选项（用于 API 层）
 */
export interface FetchOptions {
  /** 用于取消请求的 AbortSignal */
  signal?: AbortSignal;
}

// ========================================
// 类型守卫与验证工具
// ========================================

/**
 * 类型守卫：检查是否为有效的证据等级
 */
export function isEvidenceLevel(value: unknown): value is EvidenceLevel {
  return typeof value === "string" && ["strong", "weak", "insufficient"].includes(value);
}

/**
 * 类型守卫：检查是否为有效的可信度等级
 */
export function isConfidenceLevel(value: unknown): value is ConfidenceLevel {
  return typeof value === "string" && ["high", "medium", "low"].includes(value);
}

/**
 * 类型守卫：检查是否为 EvidenceLevelItem
 */
export function isEvidenceLevelItem(value: unknown): value is EvidenceLevelItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.content === "string" &&
    isEvidenceLevel(item.evidence_level) &&
    (item.citation_index === undefined || typeof item.citation_index === "number")
  );
}

/**
 * 类型守卫：检查是否为 CoreModuleItem
 */
export function isCoreModuleItem(value: unknown): value is CoreModuleItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.name === "string" &&
    typeof item.responsibility === "string" &&
    isEvidenceLevel(item.evidence_level) &&
    (item.citation_index === undefined || typeof item.citation_index === "number")
  );
}

/**
 * 类型守卫：检查是否为 KeyFileItem
 */
export function isKeyFileItem(value: unknown): value is KeyFileItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.file_path === "string" &&
    typeof item.description === "string" &&
    isEvidenceLevel(item.evidence_level) &&
    (item.citation_index === undefined || typeof item.citation_index === "number")
  );
}

/**
 * 类型守卫：检查是否为 FollowUpQuestionItem
 */
export function isFollowUpQuestionItem(value: unknown): value is FollowUpQuestionItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.question === "string" &&
    (item.reason === undefined || typeof item.reason === "string")
  );
}

/**
 * 类型守卫：检查是否为 CitationItem
 */
export function isCitationItem(value: unknown): value is CitationItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    (item.file_name === undefined || typeof item.file_name === "string") &&
    (item.file_path === undefined || typeof item.file_path === "string") &&
    (item.start_line === undefined || typeof item.start_line === "number") &&
    (item.end_line === undefined || typeof item.end_line === "number") &&
    (item.content === undefined || typeof item.content === "string") &&
    (item.similarity_score === undefined || typeof item.similarity_score === "number")
  );
}

/**
 * 类型守卫：检查是否为有效的 ProjectOverviewOutput
 * 用于运行时验证后端返回的数据结构
 */
export function isProjectOverviewOutput(value: unknown): value is ProjectOverviewOutput {
  if (typeof value !== "object" || value === null) return false;

  const output = value as Record<string, unknown>;

  // 必选字段检查
  if (typeof output.one_sentence_summary !== "string") return false;
  if (!isConfidenceLevel(output.confidence_level)) return false;

  // 数组字段检查（可以为空数组，但必须是数组）
  if (!Array.isArray(output.project_goals)) return false;
  if (!output.project_goals.every(isEvidenceLevelItem)) return false;

  if (!Array.isArray(output.target_users)) return false;
  if (!output.target_users.every(isEvidenceLevelItem)) return false;

  if (!Array.isArray(output.core_modules)) return false;
  if (!output.core_modules.every(isCoreModuleItem)) return false;

  if (typeof output.main_workflow !== "string") return false;

  if (!Array.isArray(output.key_files)) return false;
  if (!output.key_files.every(isKeyFileItem)) return false;

  if (!Array.isArray(output.uncertain_information)) return false;
  if (!output.uncertain_information.every((item) => typeof item === "string")) return false;

  if (!Array.isArray(output.recommended_questions)) return false;
  if (!output.recommended_questions.every(isFollowUpQuestionItem)) return false;

  // 可选字段检查
  if (output.health_warning !== undefined && typeof output.health_warning !== "string") return false;

  return true;
}

/**
 * 验证并转换为 ProjectOverviewOutput
 * 如果验证失败，返回 null 并记录错误
 */
export function validateProjectOverviewOutput(
  value: unknown,
  context?: string
): ProjectOverviewOutput | null {
  if (isProjectOverviewOutput(value)) {
    return value;
  }

  console.error(
    "[ProjectOverviewOutput] 数据验证失败",
    context ? `(${context})` : "",
    value
  );
  return null;
}

/**
 * 验证引用来源数组
 */
export function validateCitations(
  value: unknown,
  context?: string
): CitationItem[] | null {
  if (!Array.isArray(value)) {
    console.error(
      "[Citations] 数据验证失败：不是数组",
      context ? `(${context})` : "",
      value
    );
    return null;
  }

  const validItems: CitationItem[] = [];
  for (let i = 0; i < value.length; i++) {
    const item = value[i];
    if (isCitationItem(item)) {
      validItems.push(item);
    } else {
      console.warn(
        `[Citations] 第 ${i} 项验证失败，已跳过`,
        context ? `(${context})` : "",
        item
      );
    }
  }

  return validItems;
}

// ----------------------------------------
// 追问路线相关类型守卫
// ----------------------------------------

/**
 * 类型守卫：检查是否为有效的 RoadmapPhase
 */
export function isRoadmapPhase(value: unknown): value is RoadmapPhase {
  return typeof value === "string" && [
    "project_background",
    "product_business_logic",
    "system_architecture",
    "implementation_details",
    "risk_handover"
  ].includes(value);
}

/**
 * 类型守卫：检查是否为有效的 QuestionPriority
 */
export function isQuestionPriority(value: unknown): value is QuestionPriority {
  return typeof value === "string" && ["high", "medium", "low"].includes(value);
}

/**
 * 类型守卫：检查是否为 RoadmapQuestion
 */
export function isRoadmapQuestion(value: unknown): value is RoadmapQuestion {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.question === "string" &&
    isQuestionPriority(item.priority) &&
    (item.rationale === undefined || typeof item.rationale === "string")
  );
}

/**
 * 类型守卫：检查是否为 RoadmapPhaseResult
 */
export function isRoadmapPhaseResult(value: unknown): value is RoadmapPhaseResult {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    isRoadmapPhase(item.phase) &&
    typeof item.phase_name === "string" &&
    typeof item.phase_goal === "string" &&
    Array.isArray(item.questions) &&
    item.questions.every(isRoadmapQuestion) &&
    typeof item.expected_output === "string" &&
    isQuestionPriority(item.priority)
  );
}

/**
 * 类型守卫：检查是否为有效的 QuestionRoadmapOutput
 */
export function isQuestionRoadmapOutput(value: unknown): value is QuestionRoadmapOutput {
  if (typeof value !== "object" || value === null) return false;

  const output = value as Record<string, unknown>;

  // 必选字段检查
  if (typeof output.generated_at !== "string") return false;
  if (!isConfidenceLevel(output.confidence_level)) return false;

  // 阶段数组检查
  if (!Array.isArray(output.phases)) return false;
  if (!output.phases.every(isRoadmapPhaseResult)) return false;

  // 可选字段检查
  if (output.health_warning !== undefined && typeof output.health_warning !== "string") return false;

  return true;
}

/**
 * 验证并转换为 QuestionRoadmapOutput
 * 如果验证失败，返回 null 并记录错误
 */
export function validateQuestionRoadmapOutput(
  value: unknown,
  context?: string
): QuestionRoadmapOutput | null {
  if (isQuestionRoadmapOutput(value)) {
    return value;
  }

  console.error(
    "[QuestionRoadmapOutput] 数据验证失败",
    context ? `(${context})` : "",
    value
  );
  return null;
}

// ----------------------------------------
// 风险与交接检查输出结构类型
// ----------------------------------------

/**
 * 风险类型
 */
export type RiskType = 
  | "requirement"      // 需求
  | "architecture"     // 架构
  | "data"             // 数据
  | "performance"      // 性能
  | "security"         // 权限/安全
  | "handover"         // 交接
  | "ai_credibility"   // AI 可信度
  | "other";           // 其他

/**
 * 严重程度
 */
export type SeverityLevel = "high" | "medium" | "low";

/**
 * 发生概率
 */
export type ProbabilityLevel = "high" | "medium" | "low";

/**
 * 风险证据等级
 */
export type RiskEvidenceLevel = "strong" | "weak" | "speculation";

/**
 * 检查清单状态
 */
export type ChecklistItemStatus = 
  | "pending"              // 待检查
  | "verified"             // 已确认
  | "needs_verification"   // 需要验证
  | "not_applicable";      // 不适用

/**
 * 单个风险项
 */
export interface RiskItem {
  /** 风险名称 */
  name: string;
  /** 风险类型 */
  risk_type: RiskType;
  /** 严重程度 */
  severity: SeverityLevel;
  /** 发生概率 */
  probability: ProbabilityLevel;
  /** 证据等级 */
  evidence_level: RiskEvidenceLevel;
  /** 依据来源（引用的文档片段） */
  evidence_sources: string[];
  /** 影响范围 */
  impact_scope: string;
  /** 验证方式 */
  verification_method: string;
  /** 建议方向 */
  suggestion: string;
  /** 引用索引（对应 citations 数组） */
  citation_refs: number[];
  /** 是否需要验证（高风险无证据时自动标记） */
  needs_verification: boolean;
}

/**
 * 待验证问题
 */
export interface VerificationQuestion {
  /** 问题内容 */
  question: string;
  /** 为什么需要验证 */
  reason: string;
  /** 优先级 */
  priority: QuestionPriority;
  /** 相关风险名称 */
  related_risk?: string | null;
  /** 引用索引 */
  citation_refs: number[];
}

/**
 * 交接检查清单项
 */
export interface HandoverChecklistItem {
  /** 检查项名称 */
  item_name: string;
  /** 检查项说明 */
  description: string;
  /** 检查分类 */
  category: string;
  /** 状态 */
  status: ChecklistItemStatus;
  /** 验证方法 */
  verification_method: string;
  /** 引用索引 */
  citation_refs: number[];
}

/**
 * 风险与交接检查完整输出结构
 */
export interface RiskHandoverOutput {
  /** 风险提示列表 */
  risks: RiskItem[];
  /** 待验证问题列表 */
  verification_questions: VerificationQuestion[];
  /** 交接检查清单 */
  handover_checklist: HandoverChecklistItem[];
  /** 缺失资料提示 */
  missing_materials: string[];
  /** 建议下一步行动 */
  suggested_next_actions: string[];
  /** 可信度等级 */
  confidence_level: ConfidenceLevel;
  /** 资料健康度评分 */
  material_health_score?: number | null;
  /** 是否有健康度警告 */
  has_health_warning: boolean;
  /** 健康度警告消息 */
  health_warning_message?: string | null;
  /** 总 Token 消耗 */
  total_tokens?: number | null;
  /** 检索到的片段数 */
  retrieval_chunk_count?: number | null;
  /** 证据等级 */
  evidence_level?: string | null;
}

/**
 * 风险类型标签配置
 */
export const RISK_TYPE_LABELS: Record<RiskType, { label: string; color: string; bgColor: string }> = {
  requirement: { label: "需求", color: "text-blue-700", bgColor: "bg-blue-100" },
  architecture: { label: "架构", color: "text-purple-700", bgColor: "bg-purple-100" },
  data: { label: "数据", color: "text-indigo-700", bgColor: "bg-indigo-100" },
  performance: { label: "性能", color: "text-orange-700", bgColor: "bg-orange-100" },
  security: { label: "安全", color: "text-red-700", bgColor: "bg-red-100" },
  handover: { label: "交接", color: "text-teal-700", bgColor: "bg-teal-100" },
  ai_credibility: { label: "AI可信度", color: "text-pink-700", bgColor: "bg-pink-100" },
  other: { label: "其他", color: "text-gray-700", bgColor: "bg-gray-100" },
};

/**
 * 严重程度标签配置
 */
export const SEVERITY_LABELS: Record<SeverityLevel, { label: string; color: string; bgColor: string }> = {
  high: { label: "高", color: "text-red-700", bgColor: "bg-red-100" },
  medium: { label: "中", color: "text-orange-700", bgColor: "bg-orange-100" },
  low: { label: "低", color: "text-green-700", bgColor: "bg-green-100" },
};

/**
 * 概率标签配置
 */
export const PROBABILITY_LABELS: Record<ProbabilityLevel, { label: string; color: string; bgColor: string }> = {
  high: { label: "高", color: "text-red-700", bgColor: "bg-red-100" },
  medium: { label: "中", color: "text-yellow-700", bgColor: "bg-yellow-100" },
  low: { label: "低", color: "text-green-700", bgColor: "bg-green-100" },
};

/**
 * 风险证据等级标签配置
 */
export const RISK_EVIDENCE_LABELS: Record<RiskEvidenceLevel, { label: string; color: string; bgColor: string }> = {
  strong: { label: "强证据", color: "text-blue-700", bgColor: "bg-blue-100" },
  weak: { label: "弱证据", color: "text-orange-700", bgColor: "bg-orange-100" },
  speculation: { label: "推测", color: "text-gray-700", bgColor: "bg-gray-100" },
};

/**
 * 检查清单状态标签配置
 */
export const CHECKLIST_STATUS_LABELS: Record<ChecklistItemStatus, { label: string; color: string; bgColor: string }> = {
  pending: { label: "待检查", color: "text-gray-700", bgColor: "bg-gray-100" },
  verified: { label: "已确认", color: "text-green-700", bgColor: "bg-green-100" },
  needs_verification: { label: "需验证", color: "text-orange-700", bgColor: "bg-orange-100" },
  not_applicable: { label: "不适用", color: "text-gray-500", bgColor: "bg-gray-50" },
};

/**
 * 检查清单分类配置
 */
export const CHECKLIST_CATEGORY_LABELS: Record<string, { label: string; icon: string }> = {
  "文档": { label: "文档", icon: "📄" },
  "代码": { label: "代码", icon: "💻" },
  "环境": { label: "环境", icon: "🌐" },
  "权限": { label: "权限", icon: "🔐" },
  "运维": { label: "运维", icon: "🔧" },
  "其他": { label: "其他", icon: "📋" },
};

// ----------------------------------------
// 风险与交接检查类型守卫
// ----------------------------------------

/**
 * 类型守卫：检查是否为有效的风险类型
 */
export function isRiskType(value: unknown): value is RiskType {
  return typeof value === "string" && [
    "requirement", "architecture", "data", "performance", 
    "security", "handover", "ai_credibility", "other"
  ].includes(value);
}

/**
 * 类型守卫：检查是否为有效的严重程度
 */
export function isSeverityLevel(value: unknown): value is SeverityLevel {
  return typeof value === "string" && ["high", "medium", "low"].includes(value);
}

/**
 * 类型守卫：检查是否为有效的概率等级
 */
export function isProbabilityLevel(value: unknown): value is ProbabilityLevel {
  return typeof value === "string" && ["high", "medium", "low"].includes(value);
}

/**
 * 类型守卫：检查是否为有效的风险证据等级
 */
export function isRiskEvidenceLevel(value: unknown): value is RiskEvidenceLevel {
  return typeof value === "string" && ["strong", "weak", "speculation"].includes(value);
}

/**
 * 类型守卫：检查是否为有效的检查清单状态
 */
export function isChecklistItemStatus(value: unknown): value is ChecklistItemStatus {
  return typeof value === "string" && [
    "pending", "verified", "needs_verification", "not_applicable"
  ].includes(value);
}

/**
 * 类型守卫：检查是否为 RiskItem
 */
export function isRiskItem(value: unknown): value is RiskItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.name === "string" &&
    isRiskType(item.risk_type) &&
    isSeverityLevel(item.severity) &&
    isProbabilityLevel(item.probability) &&
    isRiskEvidenceLevel(item.evidence_level) &&
    Array.isArray(item.evidence_sources) &&
    typeof item.impact_scope === "string" &&
    typeof item.verification_method === "string" &&
    typeof item.suggestion === "string" &&
    Array.isArray(item.citation_refs) &&
    typeof item.needs_verification === "boolean"
  );
}

/**
 * 类型守卫：检查是否为 VerificationQuestion
 */
export function isVerificationQuestion(value: unknown): value is VerificationQuestion {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.question === "string" &&
    typeof item.reason === "string" &&
    isQuestionPriority(item.priority) &&
    Array.isArray(item.citation_refs)
  );
}

/**
 * 类型守卫：检查是否为 HandoverChecklistItem
 */
export function isHandoverChecklistItem(value: unknown): value is HandoverChecklistItem {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.item_name === "string" &&
    typeof item.description === "string" &&
    typeof item.category === "string" &&
    isChecklistItemStatus(item.status) &&
    typeof item.verification_method === "string" &&
    Array.isArray(item.citation_refs)
  );
}

/**
 * 类型守卫：检查是否为有效的 RiskHandoverOutput
 */
export function isRiskHandoverOutput(value: unknown): value is RiskHandoverOutput {
  if (typeof value !== "object" || value === null) return false;

  const output = value as Record<string, unknown>;

  // 必选字段检查
  if (!Array.isArray(output.risks)) return false;
  if (!output.risks.every(isRiskItem)) return false;

  if (!Array.isArray(output.verification_questions)) return false;
  if (!output.verification_questions.every(isVerificationQuestion)) return false;

  if (!Array.isArray(output.handover_checklist)) return false;
  if (!output.handover_checklist.every(isHandoverChecklistItem)) return false;

  if (!Array.isArray(output.missing_materials)) return false;
  if (!output.missing_materials.every((item) => typeof item === "string")) return false;

  if (!Array.isArray(output.suggested_next_actions)) return false;
  if (!output.suggested_next_actions.every((item) => typeof item === "string")) return false;

  if (!isConfidenceLevel(output.confidence_level)) return false;
  if (typeof output.has_health_warning !== "boolean") return false;

  // 可选字段检查
  if (output.material_health_score !== undefined && 
      output.material_health_score !== null && 
      typeof output.material_health_score !== "number") return false;
  
  if (output.health_warning_message !== undefined && 
      output.health_warning_message !== null && 
      typeof output.health_warning_message !== "string") return false;

  return true;
}

/**
 * 验证并转换为 RiskHandoverOutput
 * 如果验证失败，返回 null 并记录错误
 */
export function validateRiskHandoverOutput(
  value: unknown,
  context?: string
): RiskHandoverOutput | null {
  if (isRiskHandoverOutput(value)) {
    return value;
  }

  console.error(
    "[RiskHandoverOutput] 数据验证失败",
    context ? `(${context})` : "",
    value
  );
  return null;
}

// ----------------------------------------
// 调用链分析输出结构类型
// ----------------------------------------

/**
 * 调用链步骤证据等级
 */
export type CallStepEvidenceLevel = "confirmed" | "inferred" | "unknown";

/**
 * 调用链步骤
 */
export interface CallChainStep {
  /** 步骤编号 */
  step_number: number;
  /** 步骤描述 */
  description: string;
  /** 证据等级 */
  evidence_level: CallStepEvidenceLevel;
  /** Confirmed Step 必须字段：文件路径 */
  file_path?: string | null;
  /** Confirmed Step 必须字段：行号范围（如 "10-25"） */
  line_range?: string | null;
  /** Inferred Step 必须字段：推断原因 */
  reason?: string | null;
  /** 方法名（如果有） */
  method_name?: string | null;
  /** 类名（如果有） */
  class_name?: string | null;
}

/**
 * 涉及文件信息
 */
export interface InvolvedFile {
  /** 文件名称 */
  file_name: string;
  /** 文件路径 */
  file_path: string;
  /** 文件大小 */
  file_size?: number;
  /** 相关性评分 */
  relevance_score?: number;
  /** 匹配原因 */
  match_reasons?: string[];
  /** 切片数量 */
  slices_count?: number;
  /** 切片信息 */
  slices?: Array<{
    start_line: number;
    end_line: number;
    is_complete_file?: boolean;
  }>;
}

/**
 * 调用链分析统计信息
 */
export interface CallChainStats {
  /** 总步骤数 */
  total_steps: number;
  /** 已确认步骤数 */
  confirmed_count: number;
  /** 推断步骤数 */
  inferred_count: number;
  /** 未知步骤数 */
  unknown_count: number;
  /** 涉及文件数 */
  involved_files_count: number;
}

/**
 * 调用链分析完整输出结构
 * 
 * 遵循 03_Agent_Guardrail_AI实现版.md 第 5.6 节
 * 调用链输出必须包含：
 * 1. 候选调用链摘要 (summary)
 * 2. Confirmed Call Steps (confirmed_steps)
 * 3. Inferred Call Steps (inferred_steps)
 * 4. Unknown Steps (unknown_steps)
 * 5. 涉及文件 (involved_files)
 * 6. 缺失资料 (missing_information)
 * 7. 建议下一步追问 (recommended_questions)
 */
export interface CallChainOutput {
  /** 1. 候选调用链摘要 */
  summary: string;
  
  /** 2. 已确认的调用步骤（有 file_path + line_range 证据） */
  confirmed_steps: CallChainStep[];
  
  /** 3. 推断的调用步骤（有推断原因） */
  inferred_steps: CallChainStep[];
  
  /** 4. 未知步骤（说明缺失资料） */
  unknown_steps: string[];
  
  /** 5. 涉及文件 */
  involved_files: InvolvedFile[];
  
  /** 6. 缺失资料 */
  missing_information: string[];
  
  /** 7. 建议下一步追问 */
  recommended_questions: string[];
  
  /** 健康度警告 */
  health_warning?: string | null;
  
  /** 健康度等级 */
  health_level: string;
  
  /** 是否为非调用链问题 */
  is_non_call_chain_question: boolean;
  
  /** 非调用链问题提示 */
  non_call_chain_hint?: string | null;
  
  /** 是否为 MVP 版本 */
  mvp_version: boolean;
  
  /** 能力说明 */
  capabilities: {
    ast_parsing: boolean;
    graph_rag: boolean;
    precise_analysis: boolean;
  };
  
  /** 召回的候选文件 */
  recalled_files: InvolvedFile[];
  
  /** 资料是否充足 */
  is_material_sufficient?: boolean | null;
  
  /** 资料不足原因 */
  insufficient_reason?: string | null;
  
  /** 建议补充的资料 */
  suggested_materials: string[];
  
  /** 用户原始问题 */
  user_question?: string | null;
  
  /** 分析时间戳 */
  analyzed_at?: string | null;
  
  /** 统计信息 */
  stats: CallChainStats;
}

/**
 * 调用链证据等级标签配置
 */
export const CALL_STEP_EVIDENCE_LABELS: Record<CallStepEvidenceLevel, { 
  label: string; 
  color: string; 
  bgColor: string;
  icon: string;
}> = {
  confirmed: { 
    label: "已确认", 
    color: "text-green-700", 
    bgColor: "bg-green-100",
    icon: "✅"
  },
  inferred: { 
    label: "推断", 
    color: "text-yellow-700", 
    bgColor: "bg-yellow-100",
    icon: "🔍"
  },
  unknown: { 
    label: "资料不足", 
    color: "text-gray-700", 
    bgColor: "bg-gray-100",
    icon: "❓"
  },
};

/**
 * 健康度等级标签配置
 */
export const HEALTH_LEVEL_LABELS: Record<string, { label: string; color: string; bgColor: string }> = {
  excellent: { label: "优秀", color: "text-green-700", bgColor: "bg-green-100" },
  good: { label: "良好", color: "text-blue-700", bgColor: "bg-blue-100" },
  fair: { label: "一般", color: "text-yellow-700", bgColor: "bg-yellow-100" },
  poor: { label: "较差", color: "text-orange-700", bgColor: "bg-orange-100" },
  critical: { label: "严重不足", color: "text-red-700", bgColor: "bg-red-100" },
  unknown: { label: "未知", color: "text-gray-700", bgColor: "bg-gray-100" },
};

// ----------------------------------------
// 调用链分析类型守卫
// ----------------------------------------

/**
 * 类型守卫：检查是否为有效的调用步骤证据等级
 */
export function isCallStepEvidenceLevel(value: unknown): value is CallStepEvidenceLevel {
  return typeof value === "string" && ["confirmed", "inferred", "unknown"].includes(value);
}

/**
 * 类型守卫：检查是否为 CallChainStep
 */
export function isCallChainStep(value: unknown): value is CallChainStep {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.step_number === "number" &&
    typeof item.description === "string" &&
    isCallStepEvidenceLevel(item.evidence_level)
  );
}

/**
 * 类型守卫：检查是否为 InvolvedFile
 */
export function isInvolvedFile(value: unknown): value is InvolvedFile {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.file_name === "string" &&
    typeof item.file_path === "string"
  );
}

/**
 * 类型守卫：检查是否为 CallChainStats
 */
export function isCallChainStats(value: unknown): value is CallChainStats {
  if (typeof value !== "object" || value === null) return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.total_steps === "number" &&
    typeof item.confirmed_count === "number" &&
    typeof item.inferred_count === "number" &&
    typeof item.unknown_count === "number" &&
    typeof item.involved_files_count === "number"
  );
}

/**
 * 类型守卫：检查是否为有效的 CallChainOutput
 */
export function isCallChainOutput(value: unknown): value is CallChainOutput {
  if (typeof value !== "object" || value === null) return false;

  const output = value as Record<string, unknown>;

  // 必选字段检查
  if (typeof output.summary !== "string") return false;
  if (!Array.isArray(output.confirmed_steps)) return false;
  if (!output.confirmed_steps.every(isCallChainStep)) return false;
  if (!Array.isArray(output.inferred_steps)) return false;
  if (!output.inferred_steps.every(isCallChainStep)) return false;
  if (!Array.isArray(output.unknown_steps)) return false;
  if (!output.unknown_steps.every((item) => typeof item === "string")) return false;
  if (!Array.isArray(output.involved_files)) return false;
  if (!output.involved_files.every(isInvolvedFile)) return false;
  if (!Array.isArray(output.missing_information)) return false;
  if (!output.missing_information.every((item) => typeof item === "string")) return false;
  if (!Array.isArray(output.recommended_questions)) return false;
  if (!output.recommended_questions.every((item) => typeof item === "string")) return false;
  if (typeof output.is_non_call_chain_question !== "boolean") return false;
  if (typeof output.mvp_version !== "boolean") return false;
  if (typeof output.health_level !== "string") return false;
  if (!Array.isArray(output.recalled_files)) return false;
  if (!output.recalled_files.every(isInvolvedFile)) return false;
  if (!Array.isArray(output.suggested_materials)) return false;
  if (!output.suggested_materials.every((item) => typeof item === "string")) return false;
  if (!isCallChainStats(output.stats)) return false;

  // capabilities 检查
  if (typeof output.capabilities !== "object" || output.capabilities === null) return false;
  const caps = output.capabilities as Record<string, unknown>;
  if (typeof caps.ast_parsing !== "boolean") return false;
  if (typeof caps.graph_rag !== "boolean") return false;
  if (typeof caps.precise_analysis !== "boolean") return false;

  return true;
}

/**
 * 验证并转换为 CallChainOutput
 * 如果验证失败，返回 null 并记录错误
 */
export function validateCallChainOutput(
  value: unknown,
  context?: string
): CallChainOutput | null {
  if (isCallChainOutput(value)) {
    return value;
  }

  console.error(
    "[CallChainOutput] 数据验证失败",
    context ? `(${context})` : "",
    value
  );
  return null;
}

// ========================================
// 效果评估相关类型
// ========================================

/**
 * 单个指标项
 * 包含指标值、说明和数据点数量
 */
export interface MetricItem {
  /** 指标值，无数据时为 null */
  value: number | null;
  /** 指标含义说明 */
  description: string;
  /** 用于计算该指标的数据点数量 */
  data_points: number;
}

/**
 * 项目指标统计响应
 * 包含所有基础指标的计算结果
 */
export interface ProjectMetricsResponse {
  /** 项目 ID */
  project_id: string;
  /** 回答准确率：准确性评分 ≥ 4 的回答数 / 总评分回答数 */
  answer_accuracy: MetricItem;
  /** 引用命中率：引用评分 ≥ 4 的回答数 / 总评分回答数 */
  citation_hit_rate: MetricItem;
  /** 幻觉标记率：被标记为疑似幻觉的回答数 / 总评分回答数 */
  hallucination_rate: MetricItem;
  /** 用户采纳率：点击有帮助的回答数 / 总反馈回答数 */
  user_adoption_rate: MetricItem;
  /** 平均响应时延：所有 AI 回答耗时总和 / 回答数量（单位：毫秒） */
  avg_response_latency: MetricItem;
  /** 平均 Agent 耗时：所有 AgentRun 耗时总和 / AgentRun 数量（单位：毫秒） */
  avg_agent_latency: MetricItem;
  /** 平均资料健康度：项目资料健康度评分均值（0-100） */
  avg_material_health: MetricItem;
  /** 统计概览信息，包含各维度的数据总量 */
  summary: {
    total_feedback: number;
    total_answers: number;
    total_agent_runs: number;
    total_health_reports: number;
  };
}

/**
 * 低质量回答列表项
 * 准确性评分 < 4 的回答
 */
export interface LowQualityAnswerItem {
  /** 消息 ID */
  message_id: string;
  /** 会话 ID */
  session_id: string;
  /** 用户问题 */
  question: string;
  /** 回答内容摘要 */
  answer_summary: string;
  /** 准确性评分 */
  accuracy_score: number;
  /** 创建时间 */
  created_at: string;
}

/**
 * 低质量回答列表响应
 */
export interface LowQualityAnswerListResponse {
  /** 低质量回答列表 */
  items: LowQualityAnswerItem[];
  /** 总数 */
  total: number;
}

/**
 * 疑似幻觉回答列表项
 * 被标记为 hallucination_flag = "yes" 的回答
 */
export interface HallucinationAnswerItem {
  /** 消息 ID */
  message_id: string;
  /** 会话 ID */
  session_id: string;
  /** 用户问题 */
  question: string;
  /** 回答内容摘要 */
  answer_summary: string;
  /** 用户备注 */
  comment: string | null;
  /** 创建时间 */
  created_at: string;
}

/**
 * 疑似幻觉回答列表响应
 */
export interface HallucinationAnswerListResponse {
  /** 疑似幻觉回答列表 */
  items: HallucinationAnswerItem[];
  /** 总数 */
  total: number;
}

/**
 * 低引用评分回答列表项
 * 引用评分 < 4 的回答
 */
export interface LowCitationAnswerItem {
  /** 消息 ID */
  message_id: string;
  /** 会话 ID */
  session_id: string;
  /** 用户问题 */
  question: string;
  /** 回答内容摘要 */
  answer_summary: string;
  /** 引用评分 */
  citation_score: number;
  /** 创建时间 */
  created_at: string;
}

/**
 * 低引用评分回答列表响应
 */
export interface LowCitationAnswerListResponse {
  /** 低引用评分回答列表 */
  items: LowCitationAnswerItem[];
  /** 总数 */
  total: number;
}
