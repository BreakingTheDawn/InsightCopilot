# Project Insight Copilot v0.2｜TDD 开发实现版

> 说明：本文档从 v0.2 总文档拆分而来，目标是让不同职能或不同 vibecoding agent 只阅读与当前任务相关的内容，降低上下文长度和职责混乱。

## 0. 本文档给谁看

本文档主要给以下角色使用：

- 全栈开发 agent
- 后端开发 agent
- 架构设计 agent
- API 实现 agent
- 数据模型实现 agent

本文档只回答：系统如何分层、服务怎么拆、数据如何存储、API 怎么设计、异步任务如何执行、错误如何处理。

本文档不负责：重新定义用户价值、修改 PRD 范围、替代产品验收标准。

---

## 1. v0.2 与开发实现相关的核心决策

### 1.1 长任务必须异步化

全景地图、风险分析、追问路线、调用链分析都可能是长耗时任务。MVP 使用：

```text
POST 创建 AgentRun
→ 后端异步执行
→ 前端轮询 run_id
→ completed 后获取结果
```

### 1.2 代码切片不做 AST 级解析

MVP 不做函数 / 类级 AST 切片，先使用：

- 文档：标题层级 + 固定长度切片
- 代码：文件级 / 行级切片
- 元数据保留 file_path、file_name、language、start_line、end_line

### 1.3 调用链分析不使用纯向量检索

MVP 调用链采用：

```text
候选文件召回 + 长上下文模型 + 每一步证据等级
```

Phase 2 再考虑 AST / GraphRAG / 代码实体图。

---

# 4. TDD：技术设计文档

## 4.1 技术目标

MVP 技术目标：

- 支持项目与文件管理
- 支持文档解析、切片、向量化、检索
- 支持资料健康度自检
- 支持 RAG 可追溯问答
- 支持 Agent 异步任务
- 支持候选文件召回 + 长上下文调用链分析
- 支持用户反馈与基础指标统计

---

## 4.2 推荐技术栈

| 层级 | MVP 推荐 |
|---|---|
| 前端 | Next.js / React / Tailwind CSS |
| 后端 | Python FastAPI |
| 数据库 | SQLite，后续可升级 PostgreSQL |
| 向量数据库 | Chroma，后续可升级 Qdrant |
| 文档解析 | pypdf、python-docx、Markdown parser |
| 异步任务 | FastAPI BackgroundTasks，后续升级 Celery / RQ |
| 大模型 | OpenAI / Claude / DeepSeek / 通义千问，任选其一 |
| Embedding | 与所选模型服务配套的 Embedding API |

---

## 4.3 系统总体架构

```text
前端应用
  ├── 项目工作台
  ├── 资料导入页
  ├── 资料健康度页
  ├── 全景地图页
  ├── AI 对话页
  ├── 追问路线页
  ├── 风险与交接检查页
  └── 效果评估页

后端 API 服务
  ├── Project Service
  ├── File Service
  ├── Document Parser Service
  ├── Knowledge Base Service
  ├── Health Check Service
  ├── Chat Service
  ├── Agent Service
  ├── Feedback Service
  └── Metrics Service

AI 能力层
  ├── Embedding Service
  ├── Retrieval Service
  ├── RAG Generation Service
  ├── Long Context Analysis Service
  ├── Agent Orchestration Service
  ├── Citation Binder
  └── Guardrail Checker

数据层
  ├── SQLite / PostgreSQL
  ├── Local File Storage
  └── Chroma Vector Store
```

---

## 4.4 后端服务职责

## 4.4.1 Project Service

职责：

- 创建项目
- 查询项目列表
- 更新项目基础信息
- 删除项目
- 维护项目状态

不负责：

- 不解析文件
- 不执行 AI 任务
- 不直接操作向量库

---

## 4.4.2 File Service

职责：

- 接收上传文件
- 保存原始文件
- 记录文件元数据
- 管理文件状态

不负责：

- 不生成 AI 回答
- 不执行资料健康度评分

---

## 4.4.3 Document Parser Service

职责：

- 提取文本
- 清洗文本
- 生成切片
- 保留元数据

MVP 切片策略：

- Markdown：按标题层级 + 字符长度
- TXT / PDF / DOCX：按段落 + 字符长度
- 代码文件：文件级 / 行级切片，不做 AST 解析

---

## 4.4.4 Knowledge Base Service

职责：

- 生成 Embedding
- 写入向量数据库
- 执行向量检索
- 返回相关文档片段

不负责：

- 不判断业务正确性
- 不生成最终回答

---

## 4.4.5 Health Check Service

职责：

- 统计文件类型覆盖度
- 统计解析成功率
- 判断资料结构完整度
- 判断分析任务适配度
- 输出资料健康度评分
- 给出缺失资料建议

输入：

- Project
- FileAsset 列表
- DocumentChunk 统计
- 用户选择的 analysis_goals

输出：

- health_score
- coverage_report
- missing_materials
- supported_tasks
- risky_tasks
- recommendation

---

## 4.4.6 Chat Service

职责：

- 接收用户问题
- 判断问题类型
- 选择 RAG 或长上下文策略
- 保存对话记录
- 返回回答和引用

问题类型策略：

| 问题类型 | 推荐策略 |
|---|---|
| 项目背景 / 模块说明 | RAG |
| 文档解释 / 需求解释 | RAG |
| 风险提示 | RAG + Guardrail |
| 调用链 / 代码路径 | 候选文件召回 + 长上下文 |
| 资料缺失判断 | Health Check + RAG |

---

## 4.4.7 Agent Service

职责：

- 创建 AgentRun
- 异步执行 Agent
- 更新任务状态
- 保存任务输出
- 提供轮询查询接口

Agent 类型：

- overview
- question_roadmap
- risk_handover_check
- call_chain
- material_health_check

---

## 4.4.8 Feedback Service

职责：

- 保存用户反馈
- 记录准确性评分
- 记录引用评分
- 记录幻觉标记
- 提供指标计算数据

---

## 4.4.9 Metrics Service

职责：

- 计算回答准确率
- 计算引用命中率
- 计算幻觉标记率
- 计算平均响应时延
- 计算平均 Token 成本

---

## 4.5 数据模型设计

## 4.5.1 Project

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 项目 ID |
| name | string | 项目名称 |
| type | string | 项目类型 |
| analysis_goals | json | 分析目标 |
| user_role | string | 用户角色 |
| description | text | 项目背景 |
| status | string | 项目状态 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

---

## 4.5.2 FileAsset

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 文件 ID |
| project_id | string | 所属项目 ID |
| file_name | string | 文件名 |
| file_type | string | 文件类型 |
| file_size | integer | 文件大小 |
| storage_path | string | 存储路径 |
| parse_status | string | uploaded / parsing / parsed / indexing / indexed / failed |
| error_message | text | 失败原因 |
| chunk_count | integer | 切片数量 |
| created_at | datetime | 上传时间 |

---

## 4.5.3 DocumentChunk

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 切片 ID |
| project_id | string | 项目 ID |
| file_id | string | 文件 ID |
| chunk_index | integer | 切片序号 |
| content | text | 切片内容 |
| section_title | string | 标题，可为空 |
| file_path | string | 文件路径 |
| file_name | string | 文件名 |
| language | string | 代码语言，可为空 |
| start_line | integer | 起始行，可为空 |
| end_line | integer | 结束行，可为空 |
| vector_id | string | 向量库 ID |
| created_at | datetime | 创建时间 |

---

## 4.5.4 MaterialHealthReport

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 报告 ID |
| project_id | string | 项目 ID |
| health_score | integer | 0-100 |
| parse_success_rate | float | 解析成功率 |
| file_coverage | json | 文件类型覆盖情况 |
| missing_materials | json | 缺失资料 |
| supported_tasks | json | 当前资料支持的任务 |
| risky_tasks | json | 当前资料不适合的任务 |
| recommendation | text | 系统建议 |
| created_at | datetime | 创建时间 |

---

## 4.5.5 ChatSession

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 会话 ID |
| project_id | string | 项目 ID |
| title | string | 会话标题 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

---

## 4.5.6 ChatMessage

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 消息 ID |
| session_id | string | 会话 ID |
| project_id | string | 项目 ID |
| role | string | user / assistant |
| content | text | 消息内容 |
| citations | json | 引用来源 |
| confidence_level | string | high / medium / low |
| evidence_level | string | strong / weak / insufficient |
| strategy | string | rag / long_context / health_check |
| token_usage | integer | Token 消耗 |
| latency_ms | integer | 耗时 |
| created_at | datetime | 创建时间 |

---

## 4.5.7 AgentRun

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 任务 ID |
| project_id | string | 项目 ID |
| agent_type | string | project_overview / question_roadmap / risk_handover_check / call_chain_analysis / material_health_check |
| status | string | pending / running / retrieving / generating / checking / completed / failed |
| progress_message | string | 当前进度说明 |
| input | json | 输入 |
| output | json | 输出 |
| citations | json | 引用来源 |
| error_message | text | 错误信息 |
| token_usage | integer | Token 消耗 |
| latency_ms | integer | 耗时 |
| created_at | datetime | 创建时间 |
| completed_at | datetime | 完成时间 |

---

## 4.5.8 Feedback

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 反馈 ID |
| message_id | string | AI 回答 ID |
| helpful | boolean | 是否有帮助 |
| accuracy_score | integer | 准确性评分 1-5 |
| citation_score | integer | 引用评分 1-5 |
| hallucination_flag | string | yes / no / unsure |
| comment | text | 用户备注 |
| created_at | datetime | 创建时间 |

---

## 4.6 API 设计

## 4.6.1 Project API

```text
POST /api/projects
创建项目

GET /api/projects
获取项目列表

GET /api/projects/{project_id}
获取项目详情

PATCH /api/projects/{project_id}
更新项目

DELETE /api/projects/{project_id}
删除项目
```

---

## 4.6.2 File API

```text
GET /api/files/upload-policy
获取后端运行时上传规则

POST /api/projects/{project_id}/files
上传文件

GET /api/projects/{project_id}/files
获取文件列表

POST /api/files/{file_id}/parse
解析文件

POST /api/files/{file_id}/index
构建文件索引

DELETE /api/files/{file_id}
删除文件
```

上传规则由后端统一维护。前端加载规则成功前保持文件选择禁用，并在选择阶段过滤超限文件；后端拒绝含路径片段的文件名，使用有上限的分块写入避免超限文件完整进入内存，原子占用同名文件目标路径，并在请求级存储或数据库异常时清理已落盘文件。

---

## 4.6.3 Health Check API

```text
POST /api/projects/{project_id}/health-check
创建资料健康度检测任务

GET /api/projects/{project_id}/health-report/latest
获取最新资料健康度报告
```

返回示例：

```json
{
  "health_score": 62,
  "parse_success_rate": 0.86,
  "supported_tasks": ["project_overview", "basic_module_summary"],
  "risky_tasks": ["call_chain_analysis", "database_analysis"],
  "missing_materials": ["database dictionary", "core API documentation", "core service files"],
  "recommendation": "Current materials support basic project understanding, but are insufficient for high-confidence call chain analysis."
}
```

---

## 4.6.4 Knowledge Base API

```text
POST /api/projects/{project_id}/index
构建项目知识库

POST /api/projects/{project_id}/search
检索相关片段

GET /api/projects/{project_id}/chunks
获取切片列表
```

---

## 4.6.5 Chat API

```text
POST /api/projects/{project_id}/chat/sessions
创建会话

GET /api/projects/{project_id}/chat/sessions
获取会话列表

POST /api/chat/sessions/{session_id}/messages
发送问题并获取 AI 回答

GET /api/chat/sessions/{session_id}/messages
获取会话消息
```

---

## 4.6.6 Agent API：异步任务模式

所有耗时 Agent 均采用异步任务模式。

```text
POST /api/projects/{project_id}/agents/overview
创建项目全景地图任务

POST /api/projects/{project_id}/agents/question-roadmap
创建追问路线任务

POST /api/projects/{project_id}/agents/risk-handover-check
创建风险与交接检查任务

POST /api/projects/{project_id}/agents/call-chain
创建调用链分析任务

GET /api/agent-runs/{run_id}
查询 Agent 任务状态和结果
```

创建任务返回：

```json
{
  "run_id": "run_xxx",
  "status": "running",
  "progress_message": "Agent task has started."
}
```

轮询任务返回：

```json
{
  "run_id": "run_xxx",
  "status": "generating",
  "progress_message": "Generating project overview map...",
  "output": null
}
```

完成后返回：

```json
{
  "run_id": "run_xxx",
  "status": "completed",
  "progress_message": "Completed.",
  "output": {},
  "citations": []
}
```

---

## 4.6.7 Feedback & Metrics API

```text
POST /api/messages/{message_id}/feedback
提交反馈

GET /api/projects/{project_id}/metrics
获取项目效果指标
```

---

## 4.7 RAG 技术流程

## 4.7.1 文件进入知识库流程

```text
上传文件
→ 保存原始文件
→ 创建 FileAsset
→ 解析文本
→ 文本清洗
→ 文档切片
→ 创建 DocumentChunk
→ 生成 Embedding
→ 写入向量数据库
→ 更新文件状态 indexed
```

## 4.7.2 RAG 问答流程

```text
接收用户问题
→ 判断问题类型
→ 如果是文档理解类问题，执行向量检索
→ 获取 TopK 片段
→ 判断证据是否充足
→ 组装 Prompt
→ 调用大模型
→ Guardrail 自检
→ 绑定引用来源
→ 保存 ChatMessage
→ 返回前端
```

---

## 4.8 文档与代码切片策略

## 4.8.1 文档切片

MVP：

- Markdown 按标题层级切片
- 普通文档按段落 + 固定字符长度切片
- 每个 chunk 500-800 中文字符
- overlap 50-100 字符
- 保留 file_name、section_title、page_number

---

## 4.8.2 代码切片

MVP 不做 AST 解析。

MVP 策略：

- 小文件：整文件作为候选上下文
- 大文件：按固定行数切片，例如 150-300 行
- 每个切片保留：
  - file_path
  - file_name
  - language
  - start_line
  - end_line
  - chunk_index

Phase 2：

- 引入 tree-sitter
- 支持函数级切片
- 支持类方法提取
- 支持 import / export 关系提取
- 支持调用关系图谱

---

## 4.9 调用链分析技术方案

## 4.9.1 为什么不使用纯向量检索

调用链分析是结构关系问题，不是单纯语义相似度问题。

纯向量检索容易出现：

- 找到语义相似但不在同一链路的文件
- 漏掉关键中间调用
- 无法识别真实 import / function call 关系
- 把通用框架流程误当成当前项目事实

---

## 4.9.2 MVP 调用链方案

MVP 采用“候选文件召回 + 长上下文模型”策略。

> 当前 v0.2 实现状态：候选文件召回和长上下文组装已经落地；可靠的逐步调用链生成尚未完成。现阶段输出必须保留不确定信息，不得将候选上下文描述为已确认调用链。

流程：

```text
用户提出调用链问题
→ 系统识别为 call_chain 类型
→ 根据关键词、文件名、路径、RAG 结果找候选文件
→ 判断候选文件数量和上下文长度
→ 将 2-3 个核心文件完整内容或大块内容输入长上下文模型
→ 模型输出候选调用链
→ 每一步绑定文件名和行号范围
→ 没有证据的步骤标记为推断或未知
```

输出步骤证据等级：

| 等级 | 含义 |
|---|---|
| Confirmed Call Step | 有文件与行号证据支持 |
| Inferred Call Step | 基于上下文推断，但缺少直接调用证据 |
| Unknown Step | 当前资料不足，无法确认 |

---

## 4.9.3 Phase 2 调用链方案

Phase 2 引入 GraphRAG / Code Graph。

流程：

```text
代码解析
→ 提取文件、类、函数、方法、import、调用关系
→ 构建代码实体图
→ 用户问题解析成图查询
→ 图检索 + 文档检索
→ 输出更可靠调用链
```

---

## 4.10 Agent 异步执行流程

## 4.10.1 通用流程

```text
前端 POST 创建 Agent 任务
→ 后端创建 AgentRun，状态 pending
→ 后端启动 BackgroundTask
→ 立即返回 run_id
→ BackgroundTask 更新状态 running / retrieving / generating / checking
→ 任务完成后写入 output
→ 前端轮询 GET /api/agent-runs/{run_id}
→ completed 后渲染结果
```

---

## 4.10.2 前端轮询策略

MVP 建议：

- 每 3-5 秒轮询一次
- 最长轮询 120 秒
- 超过时间提示用户任务耗时较长，可稍后重试
- 页面展示骨架屏和进度文案
- failed 时展示错误原因和重试按钮

---

## 4.10.3 任务状态

| 状态 | 含义 |
|---|---|
| pending | 已创建，等待执行 |
| running | 正在运行 |
| retrieving | 正在检索资料 |
| generating | 正在生成结果 |
| checking | 正在执行 Guardrail 检查 |
| completed | 已完成 |
| failed | 失败 |

---

## 4.11 错误处理

| 场景 | 处理方式 |
|---|---|
| 文件上传失败 | 提示上传失败并允许重试 |
| 文件解析失败 | 状态 failed，展示失败原因 |
| 知识库为空 | 禁止 AI 分析，提示先上传资料 |
| 健康度低于阈值 | 弹窗提示风险，允许继续或补充资料 |
| 检索无结果 | 回答资料不足 |
| 模型调用失败 | 提示 AI 服务异常，允许重试 |
| Agent 执行超时 | AgentRun 标记 failed 或 timeout |
| 引用为空 | 回答必须标记为低可信 |
| 调用链证据不足 | 输出 Unknown Step，不输出确定链路 |

---

---

# 附录：开发阶段任务拆解

# 7. 开发任务拆解

## 7.1 第一阶段：基础框架与项目管理

目标：搭建项目基础结构。

任务：

- 前端项目初始化
- 后端项目初始化
- 数据库初始化
- Project 数据模型
- 创建项目接口
- 项目列表页面
- 创建项目弹窗

交付物：

- 可以创建项目
- 可以进入项目详情

---

## 7.2 第二阶段：文件导入与知识库

目标：让项目资料进入系统。

任务：

- 文件上传接口
- 文件保存逻辑
- FileAsset 数据模型
- Markdown / TXT / PDF / DOCX 解析
- 文档切片
- Embedding 调用
- 向量库写入
- 文件状态展示

交付物：

- 可以上传文件
- 可以解析并索引文件

---

## 7.3 第三阶段：资料健康度自检

目标：建立 AI 分析前的预检机制。

任务：

- MaterialHealthReport 数据模型
- 文件覆盖度统计
- 解析成功率统计
- 任务适配度判断
- 健康度评分接口
- 健康度展示页面
- 低分弹窗提示

交付物：

- 用户可以看到资料健康度评分
- 系统可以提示缺失资料

---

## 7.4 第四阶段：RAG 问答与 Guardrail

目标：完成可追溯问答。

任务：

- 检索接口
- RAG Prompt 组装
- ChatSession / ChatMessage 数据模型
- AI 回答生成
- 引用绑定
- Guardrail 自检
- 回答结构化展示

交付物：

- 用户可以基于资料提问
- 回答有引用和不确定点

---

## 7.5 第五阶段：异步 Agent 工作流

目标：完成核心 Agent 能力。

任务：

- AgentRun 数据模型
- AgentRun 创建接口
- BackgroundTasks 执行逻辑
- Agent 状态轮询接口
- Overview Agent
- Roadmap Agent
- Risk Handover Agent
- Agent 结果页面

交付物：

- 可以异步生成全景地图
- 可以异步生成追问路线
- 可以异步生成风险与交接检查

---

## 7.6 第六阶段：调用链分析 MVP

目标：实现候选调用链分析。

任务：

- 问题类型识别
- 候选文件召回
- 文件大小与上下文长度判断
- 长上下文 Prompt
- 调用链证据等级输出
- Unknown Step 展示

交付物：

- 可以在资料充分时生成候选调用链
- 资料不足时不会编造调用链

---

## 7.7 第七阶段：反馈与效果评估

目标：形成 AI 产品闭环。

任务：

- 反馈组件
- Feedback API
- 指标计算接口
- 效果评估页面
- 低质量回答列表

交付物：

- 用户可以评价回答
- 系统可以展示基础指标

---
