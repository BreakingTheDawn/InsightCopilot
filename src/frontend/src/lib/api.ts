// ========================================
// Project Insight Copilot v0.2
// API 服务层
// ========================================

import {
  Project,
  ProjectCreate,
  ProjectUpdate,
  ProjectListResponse,
  FileAsset,
  FileAssetListResponse,
  FileUploadResponse,
  FileUploadPolicy,
  FileDeleteResponse,
  SearchResponse,
  ProjectIndexResponse,
  ApiError,
  HealthReport,
  ChatSession,
  ChatSessionCreate,
  ChatSessionListResponse,
  ChatMessage,
  ChatMessageListResponse,
  AgentRun,
  AgentRunCreateResponse,
  AgentRunType,
  FeedbackCreate,
  FeedbackResponse,
  ProjectMetricsResponse,
  LowQualityAnswerListResponse,
  HallucinationAnswerListResponse,
  LowCitationAnswerListResponse,
} from "@/types";

// API 基础 URL
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Agent 类型与后端路由的显式映射，未知值保持原样交由后端处理。
const AGENT_ROUTE_PATHS: Record<AgentRunType, string> = {
  call_chain_analysis: "call-chain",
  project_overview: "project-overview",
  question_roadmap: "question-roadmap",
  risk_handover_check: "risk-handover-check",
  material_health_check: "health-check",
};

// ----------------------------------------
// 通用请求处理
// ----------------------------------------

/**
 * Fetch 请求选项（支持 signal）
 */
export interface FetchOptions {
  /** 用于取消请求的 AbortSignal */
  signal?: AbortSignal;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorData: ApiError = await response.json().catch(() => ({
      detail: `HTTP Error: ${response.status}`,
    }));
    throw new Error(errorData.detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

// ----------------------------------------
// 项目 API
// ----------------------------------------

/**
 * 获取项目列表
 * @param skip - 跳过的数量（分页）
 * @param limit - 返回的最大数量（分页）
 * @param status - 按状态过滤
 */
export async function getProjects(
  skip: number = 0,
  limit: number = 100,
  status?: string
): Promise<ProjectListResponse> {
  const params = new URLSearchParams({
    skip: skip.toString(),
    limit: limit.toString(),
  });
  
  if (status) {
    params.append("status", status);
  }
  
  const response = await fetch(`${API_BASE_URL}/api/projects?${params.toString()}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<ProjectListResponse>(response);
}

/**
 * 获取单个项目详情
 * @param projectId - 项目 ID
 */
export async function getProject(projectId: string): Promise<Project> {
  const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<Project>(response);
}

/**
 * 创建新项目
 * @param data - 项目创建数据
 */
export async function createProject(data: ProjectCreate): Promise<Project> {
  const response = await fetch(`${API_BASE_URL}/api/projects`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });
  
  return handleResponse<Project>(response);
}

/**
 * 更新项目
 * @param projectId - 项目 ID
 * @param data - 项目更新数据
 */
export async function updateProject(
  projectId: string,
  data: ProjectUpdate
): Promise<Project> {
  const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });
  
  return handleResponse<Project>(response);
}

/**
 * 删除项目（软删除）
 * @param projectId - 项目 ID
 */
export async function deleteProject(projectId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}`, {
    method: "DELETE",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  if (!response.ok) {
    const errorData: ApiError = await response.json().catch(() => ({
      detail: `HTTP Error: ${response.status}`,
    }));
    throw new Error(errorData.detail || `Request failed: ${response.status}`);
  }
}

// ----------------------------------------
// 文件 API
// ----------------------------------------

/**
 * 获取后端维护的运行时上传策略
 */
export async function getFileUploadPolicy(): Promise<FileUploadPolicy> {
  const response = await fetch(`${API_BASE_URL}/api/files/upload-policy`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });

  return handleResponse<FileUploadPolicy>(response);
}

/**
 * 上传文件到项目
 * @param projectId - 项目 ID
 * @param file - 要上传的文件
 */
export async function uploadFile(
  projectId: string,
  file: File
): Promise<FileUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  
  const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}/files`, {
    method: "POST",
    body: formData,
  });
  
  return handleResponse<FileUploadResponse>(response);
}

/**
 * 批量上传文件到项目
 * @param projectId - 项目 ID
 * @param files - 要上传的文件列表
 */
export async function uploadFilesBatch(
  projectId: string,
  files: File[]
): Promise<FileUploadResponse[]> {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append("files", file);
  });
  
  const response = await fetch(`${API_BASE_URL}/api/projects/${projectId}/files/batch`, {
    method: "POST",
    body: formData,
  });
  
  return handleResponse<FileUploadResponse[]>(response);
}

/**
 * 获取项目文件列表
 * @param projectId - 项目 ID
 * @param skip - 跳过的数量（分页）
 * @param limit - 返回的最大数量（分页）
 * @param parseStatus - 按解析状态过滤
 * @param fileType - 按文件类型过滤
 */
export async function getFiles(
  projectId: string,
  skip: number = 0,
  limit: number = 100,
  parseStatus?: string,
  fileType?: string
): Promise<FileAssetListResponse> {
  const params = new URLSearchParams({
    skip: skip.toString(),
    limit: limit.toString(),
  });
  
  if (parseStatus) {
    params.append("parse_status", parseStatus);
  }
  
  if (fileType) {
    params.append("file_type", fileType);
  }
  
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/files?${params.toString()}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<FileAssetListResponse>(response);
}

/**
 * 获取单个文件详情
 * @param fileId - 文件 ID
 */
export async function getFile(fileId: string): Promise<FileAsset> {
  const response = await fetch(`${API_BASE_URL}/api/files/${fileId}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<FileAsset>(response);
}

/**
 * 删除文件
 * @param fileId - 文件 ID
 */
export async function deleteFile(fileId: string): Promise<FileDeleteResponse> {
  const response = await fetch(`${API_BASE_URL}/api/files/${fileId}`, {
    method: "DELETE",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<FileDeleteResponse>(response);
}

// ----------------------------------------
// 文档解析和索引 API
// ----------------------------------------

/**
 * 解析文件
 * @param fileId - 文件 ID
 */
export async function parseFile(fileId: string): Promise<FileAsset> {
  const response = await fetch(`${API_BASE_URL}/api/files/${fileId}/parse`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<FileAsset>(response);
}

/**
 * 索引文件（向量化并存入向量库）
 * @param fileId - 文件 ID
 */
export async function indexFile(fileId: string): Promise<FileAsset> {
  const response = await fetch(`${API_BASE_URL}/api/files/${fileId}/index`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });
  
  return handleResponse<FileAsset>(response);
}

/**
 * 批量索引项目下所有文件
 * @param projectId - 项目 ID
 */
export async function indexAllFiles(
  projectId: string
): Promise<{
  message: string;
  indexed_count: number;
  failed_count: number;
  failed_files?: Array<{ file_id: string; file_name: string; error: string }>;
}> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/index-all`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<{
    message: string;
    indexed_count: number;
    failed_count: number;
    failed_files?: Array<{ file_id: string; file_name: string; error: string }>;
  }>(response);
}

// ----------------------------------------
// 检索 API
// ----------------------------------------

/**
 * 语义检索
 * @param projectId - 项目 ID
 * @param query - 查询文本
 * @param topK - 返回结果数量
 * @param minSimilarityThreshold - 最低相似度阈值
 */
export async function search(
  projectId: string,
  query: string,
  topK: number = 5,
  minSimilarityThreshold: number = 0.6
): Promise<SearchResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/search`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        query,
        top_k: topK,
        min_similarity_threshold: minSimilarityThreshold,
      }),
    }
  );
  
  return handleResponse<SearchResponse>(response);
}

// ----------------------------------------
// 知识库索引 API
// ----------------------------------------

/**
 * 构建项目知识库索引
 * @param projectId - 项目 ID
 */
export async function indexProject(
  projectId: string
): Promise<ProjectIndexResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/index`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<ProjectIndexResponse>(response);
}

// ----------------------------------------
// 健康度检查 API
// ----------------------------------------

/**
 * 获取项目的最新健康度报告
 * @param projectId - 项目 ID
 */
export async function getLatestHealthReport(
  projectId: string
): Promise<HealthReport> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/health-report/latest`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<HealthReport>(response);
}

/**
 * 执行健康度检查
 * @param projectId - 项目 ID
 */
export async function performHealthCheck(
  projectId: string
): Promise<HealthReport> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/health-check`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<HealthReport>(response);
}

// ----------------------------------------
// 对话 API
// ----------------------------------------

/**
 * 创建新的对话会话
 * @param projectId - 项目 ID
 * @param data - 会话创建数据（可选，包含 title）
 */
export async function createChatSession(
  projectId: string,
  data?: ChatSessionCreate
): Promise<ChatSession> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/chat/sessions`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: data ? JSON.stringify(data) : undefined,
    }
  );
  
  return handleResponse<ChatSession>(response);
}

/**
 * 获取项目的对话会话列表
 * @param projectId - 项目 ID
 * @param skip - 跳过的数量（分页）
 * @param limit - 返回的最大数量（分页）
 */
export async function getChatSessions(
  projectId: string,
  skip: number = 0,
  limit: number = 100
): Promise<ChatSessionListResponse> {
  const params = new URLSearchParams({
    skip: skip.toString(),
    limit: limit.toString(),
  });
  
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/chat/sessions?${params.toString()}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<ChatSessionListResponse>(response);
}

/**
 * 获取会话详情
 * @param sessionId - 会话 ID
 */
export async function getChatSession(sessionId: string): Promise<ChatSession> {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<ChatSession>(response);
}

/**
 * 更新会话信息
 * @param sessionId - 会话 ID
 * @param data - 会话更新数据
 */
export async function updateChatSession(
  sessionId: string,
  data: ChatSessionCreate
): Promise<ChatSession> {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );
  
  return handleResponse<ChatSession>(response);
}

/**
 * 删除会话
 * @param sessionId - 会话 ID
 */
export async function deleteChatSession(sessionId: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}`,
    {
      method: "DELETE",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  if (!response.ok) {
    const errorData: ApiError = await response.json().catch(() => ({
      detail: `HTTP Error: ${response.status}`,
    }));
    throw new Error(errorData.detail || `Request failed: ${response.status}`);
  }
}

/**
 * 获取会话的消息列表
 * @param sessionId - 会话 ID
 * @param skip - 跳过的数量（分页）
 * @param limit - 返回的最大数量（分页）
 */
export async function getChatMessages(
  sessionId: string,
  skip: number = 0,
  limit: number = 100
): Promise<ChatMessageListResponse> {
  const params = new URLSearchParams({
    skip: skip.toString(),
    limit: limit.toString(),
  });
  
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}/messages?${params.toString()}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<ChatMessageListResponse>(response);
}

/**
 * 发送消息到会话并获取 AI 回答
 * @param sessionId - 会话 ID
 * @param content - 用户问题内容
 */
export async function sendMessage(
  sessionId: string,
  content: string
): Promise<{
  user_message: ChatMessage;
  routing_decision: {
    question_type: string;
    strategy: string;
    confidence: number;
    matched_keywords: string[];
    classification_reasons: string;
    strategy_reasons: string;
    boundary_flags: {
      is_ambiguous: boolean;
      is_low_confidence: boolean;
      needs_health_check: boolean;
      needs_guardrail: boolean;
      needs_candidate_retrieval: boolean;
    };
  };
  assistant_message: ChatMessage | null;
}> {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}/messages`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ content }),
    }
  );
  
  return handleResponse(response);
}

// ----------------------------------------
// Agent 异步任务 API
// ----------------------------------------

/**
 * 创建 Agent 异步任务
 * @param projectId - 项目 ID
 * @param agentType - Agent 类型
 * @param input - 任务输入参数
 * @param options - Fetch 选项（支持 signal 取消请求）
 */
export async function createAgentTask(
  projectId: string,
  agentType: AgentRunType | string,
  input?: Record<string, unknown>,
  options?: FetchOptions
): Promise<AgentRunCreateResponse> {
  // 仅转换已知 Agent 类型，避免把扩展任务机械改写成不存在的路由。
  const urlPath = AGENT_ROUTE_PATHS[agentType as AgentRunType] ?? agentType;
  
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/agents/${urlPath}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: input ? JSON.stringify({ input }) : undefined,
      signal: options?.signal,
    }
  );
  
  return handleResponse<AgentRunCreateResponse>(response);
}

/**
 * 查询 Agent 任务状态
 * @param runId - 任务 ID
 * @param options - Fetch 选项（支持 signal 取消请求）
 */
export async function getAgentRun(
  runId: string, 
  options?: FetchOptions
): Promise<AgentRun> {
  const response = await fetch(
    `${API_BASE_URL}/api/agent-runs/${runId}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
      signal: options?.signal,
    }
  );
  
  return handleResponse<AgentRun>(response);
}

/**
 * 创建项目全景地图任务
 * @param projectId - 项目 ID
 * @param input - 任务输入参数
 */
export async function createOverviewTask(
  projectId: string,
  input?: Record<string, unknown>
): Promise<AgentRunCreateResponse> {
  return createAgentTask(projectId, "project-overview", input);
}

/**
 * 创建追问路线任务
 * @param projectId - 项目 ID
 * @param input - 任务输入参数
 */
export async function createQuestionRoadmapTask(
  projectId: string,
  input?: Record<string, unknown>
): Promise<AgentRunCreateResponse> {
  return createAgentTask(projectId, "question-roadmap", input);
}

/**
 * 创建风险与交接检查任务
 * @param projectId - 项目 ID
 * @param input - 任务输入参数
 */
export async function createRiskHandoverCheckTask(
  projectId: string,
  input?: Record<string, unknown>
): Promise<AgentRunCreateResponse> {
  return createAgentTask(projectId, "risk-handover-check", input);
}

/**
 * 创建调用链分析任务
 * @param projectId - 项目 ID
 * @param input - 任务输入参数
 */
export async function createCallChainTask(
  projectId: string,
  input?: Record<string, unknown>
): Promise<AgentRunCreateResponse> {
  return createAgentTask(projectId, "call-chain", input);
}

/**
 * 创建资料健康度检查任务
 * @param projectId - 项目 ID
 * @param input - 任务输入参数
 */
export async function createHealthCheckTask(
  projectId: string,
  input?: Record<string, unknown>
): Promise<AgentRunCreateResponse> {
  return createAgentTask(projectId, "health-check", input);
}

// ----------------------------------------
// 用户反馈 API
// ----------------------------------------

/**
 * 提交用户反馈
 * @param messageId - AI 回答消息 ID
 * @param data - 反馈数据
 */
export async function submitFeedback(
  messageId: string,
  data: FeedbackCreate
): Promise<FeedbackResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/messages/${messageId}/feedback`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    }
  );
  
  return handleResponse<FeedbackResponse>(response);
}

// ----------------------------------------
// 效果评估 API
// ----------------------------------------

/**
 * 获取项目效果指标
 * @param projectId - 项目 ID
 */
export async function getProjectMetrics(
  projectId: string
): Promise<ProjectMetricsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/metrics`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<ProjectMetricsResponse>(response);
}

/**
 * 获取低质量回答列表
 * @param projectId - 项目 ID
 * @param offset - 分页偏移量
 * @param limit - 每页返回的最大数量
 */
export async function getLowQualityAnswers(
  projectId: string,
  offset: number = 0,
  limit: number = 10
): Promise<LowQualityAnswerListResponse> {
  const params = new URLSearchParams({
    offset: offset.toString(),
    limit: limit.toString(),
  });
  
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/metrics/low-quality-answers?${params.toString()}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<LowQualityAnswerListResponse>(response);
}

/**
 * 获取疑似幻觉回答列表
 * @param projectId - 项目 ID
 * @param offset - 分页偏移量
 * @param limit - 每页返回的最大数量
 */
export async function getHallucinationAnswers(
  projectId: string,
  offset: number = 0,
  limit: number = 10
): Promise<HallucinationAnswerListResponse> {
  const params = new URLSearchParams({
    offset: offset.toString(),
    limit: limit.toString(),
  });
  
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/metrics/hallucination-answers?${params.toString()}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<HallucinationAnswerListResponse>(response);
}

/**
 * 获取低引用评分回答列表
 * @param projectId - 项目 ID
 * @param offset - 分页偏移量
 * @param limit - 每页返回的最大数量
 */
export async function getLowCitationAnswers(
  projectId: string,
  offset: number = 0,
  limit: number = 10
): Promise<LowCitationAnswerListResponse> {
  const params = new URLSearchParams({
    offset: offset.toString(),
    limit: limit.toString(),
  });
  
  const response = await fetch(
    `${API_BASE_URL}/api/projects/${projectId}/metrics/low-citation-answers?${params.toString()}`,
    {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    }
  );
  
  return handleResponse<LowCitationAnswerListResponse>(response);
}
