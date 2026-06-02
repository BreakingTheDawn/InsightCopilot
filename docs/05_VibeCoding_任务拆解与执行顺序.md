# Project Insight Copilot v0.2｜VibeCoding 任务拆解与执行顺序

> 说明：本文档从 v0.2 总文档拆分而来，目标是让不同职能或不同 vibecoding agent 只阅读与当前任务相关的内容，降低上下文长度和职责混乱。

## 0. 本文档给谁看

本文档主要给以下角色使用：

- vibecoding 总控 agent
- 分阶段实现 agent
- 任务拆解 agent
- 代码实现前的规划 agent

目标是避免 agent 一次性读完整总文档后失焦，而是按阶段读取相关文档并完成可验证闭环。

---

## 1. 总体执行原则

1. 每次只做一个阶段，不要跨阶段大改。
2. 每个阶段必须有可运行或可验证交付物。
3. 每个阶段完成后使用 `04_QA_测试验收版.md` 做检查。
4. 涉及页面和流程时读取 `01_PRD_产品经理版.md`。
5. 涉及后端、数据模型、API 时读取 `02_TDD_开发实现版.md`。
6. 涉及 RAG、Agent、Prompt、调用链时读取 `03_Agent_Guardrail_AI实现版.md`。
7. 不要为了“看起来完整”提前实现 Phase 2 能力。

---

## 2. 推荐分批实现方式

### 批次 1：项目基础与资料导入

读取文档：

```text
00_文档导航_给vibecoding_agent.md
01_PRD_产品经理版.md
02_TDD_开发实现版.md
05_VibeCoding_任务拆解与执行顺序.md
```

覆盖阶段：

- 第一阶段：基础框架与项目管理
- 第二阶段：文件导入与知识库

目标：先让用户能创建项目、上传资料、解析并索引资料。

### 批次 2：资料健康度 + RAG 问答

读取文档：

```text
01_PRD_产品经理版.md
02_TDD_开发实现版.md
03_Agent_Guardrail_AI实现版.md
04_QA_测试验收版.md
```

覆盖阶段：

- 第三阶段：资料健康度自检
- 第四阶段：RAG 问答与 Guardrail

目标：完成 AI 产品最关键的可信问答闭环。

### 批次 3：异步 Agent + 结构化结果页

读取文档：

```text
01_PRD_产品经理版.md
02_TDD_开发实现版.md
03_Agent_Guardrail_AI实现版.md
04_QA_测试验收版.md
```

覆盖阶段：

- 第五阶段：异步 Agent 工作流

目标：实现全景地图、追问路线、风险与交接检查三个异步 AgentRun。

### 批次 4：调用链分析 MVP + 反馈评估

读取文档：

```text
02_TDD_开发实现版.md
03_Agent_Guardrail_AI实现版.md
04_QA_测试验收版.md
```

覆盖阶段：

- 第六阶段：调用链分析 MVP
- 第七阶段：反馈与效果评估

目标：补齐代码理解亮点和 AI 产品指标闭环。

---

## 3. 每次给 agent 的推荐开场 Prompt 模板

```text
You are implementing Project Insight Copilot v0.2.

Before coding, read only the following documents:
1. [填入本阶段相关文档]

Your task is limited to: [填入本阶段目标]

Constraints:
- Do not implement features outside the current stage.
- Do not change unrelated files.
- Keep the MVP scope conservative.
- If the requirement is ambiguous, choose the smallest verifiable implementation and explain the assumption.
- All AI-generated answers must preserve citation, evidence level, uncertainty, and feedback mechanisms.
- Long-running Agent tasks must use the AgentRun async workflow.

Now inspect the current codebase and propose a minimal implementation plan before editing files.
```

---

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
- 运行时上传规则接口
- 文件保存逻辑
- 文件名路径隔离和分块大小限制
- 同名目标路径原子占用和请求级异常清理
- 前端按运行时规则过滤超限文件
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

> 当前 v0.2 实现状态：候选文件召回和长上下文组装已经完成；逐步调用链生成仍是后续任务。验收时不得把候选文件列表等同于已确认调用链。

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
