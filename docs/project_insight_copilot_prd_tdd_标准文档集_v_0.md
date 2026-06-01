# Project Insight Copilot PRD / TDD 标准文档集 v0.2

## 0. 文档说明

本文档基于《Project Insight Copilot 产品实现文档 v0.1》和《PRD / TDD 标准文档集 v0.1》升级而来。

v0.2 的核心目标是：

1. 让项目从“概念完整”升级为“真实可实现的 MVP”。
2. 明确产品职责、技术职责、Agent 约束职责，避免文档混乱。
3. 补充 AI 产品落地中必须考虑的资料质量、反幻觉、长任务、代码切片、调用链分析等关键问题。
4. 让该项目更适合作为 AI 产品经理求职作品集。

---

# 1. v0.2 核心升级点

相比 v0.1，本版本做了 5 个关键升级。

## 1.1 新增资料健康度自检 Pre-flight Check

解决问题：

> GIGO，即 Garbage In, Garbage Out。项目资料质量差时，AI 分析结果容易翻车。

产品策略：

在用户生成项目全景地图、风险分析、调用链分析之前，系统先执行一个轻量级资料健康度自检，判断当前资料是否足够支持用户选择的分析任务。

新增能力：

- 资料完备度评分
- 资料缺失项识别
- 分析任务适配度判断
- 低可信风险提示
- 补充资料建议
- 用户继续生成 / 补充上传的选择

---

## 1.2 MVP 用户场景收敛

解决问题：

> v0.1 同时覆盖新接手产品经理、技术负责人、外包验收人员，MVP 场景过宽。

调整策略：

MVP 阶段聚焦：

- User A：新接手项目的产品经理
- User B：研发负责人 / 技术负责人

Phase 2 再扩展：

- User C：外包项目验收人员

功能命名调整：

- v0.1：风险与验收
- v0.2：风险与交接检查

MVP 不承诺“可执行外包验收结论”，只提供“风险提示、待验证问题、交接检查清单”。

---

## 1.3 Agent 长任务改为异步任务机制

解决问题：

> 全景地图、风险分析、调用链分析等 Agent 任务耗时较长，前端同步等待容易 HTTP 超时或页面假死。

技术策略：

MVP 采用：

```text
POST 创建 AgentRun
→ 后端异步执行
→ 前端轮询 run_id
→ completed 后获取结果
```

MVP 可使用 FastAPI BackgroundTasks。生产级方案可升级为 Celery / RQ / Redis Queue。

---

## 1.4 代码切片策略降级

解决问题：

> 函数 / 类级代码切片需要 AST 或 tree-sitter 支持，MVP 开发成本较高。

调整策略：

MVP 阶段不承诺 AST 级代码切片。

MVP 采用：

- 文档：标题层级 + 固定长度切片
- 代码：文件级 / 行级切片
- 元数据保留完整 file_path、file_name、language、start_line、end_line

Phase 2 再引入：

- AST 解析
- tree-sitter
- 函数级切片
- 类方法关系提取

---

## 1.5 调用链分析方案重构

解决问题：

> 纯向量检索不适合解决强逻辑关系的代码调用链分析。

调整策略：

MVP 阶段：

- 对项目理解、文档解读、模块说明使用 RAG
- 对调用链分析使用“候选文件召回 + 长上下文模型”
- 对每一步调用链标注证据等级

Phase 2：

- 引入 AST / GraphRAG
- 构建代码实体和依赖关系图
- 支持更可靠的拓扑溯源

---

# 2. 文档职责边界

为避免职责混乱，本文档继续按四类文档职责拆分。

## 2.1 PRD 职责

PRD 负责说明：

- 用户是谁
- 用户痛点是什么
- 产品目标是什么
- MVP 做什么，不做什么
- 页面如何设计
- 用户如何操作
- 什么情况算功能完成

PRD 不负责：

- 不指定底层代码实现
- 不决定模型厂商
- 不写数据库表结构细节
- 不写任务队列实现细节

---

## 2.2 TDD 职责

TDD 负责说明：

- 系统如何分层
- 前端、后端、AI 服务如何交互
- 数据如何存储
- RAG 如何实现
- Agent 如何异步执行
- API 如何设计
- 错误如何处理

TDD 不负责：

- 不重新定义用户价值
- 不修改 PRD 的功能边界
- 不替代产品验收标准

---

## 2.3 Agent Guardrail 职责

Agent Guardrail 负责说明：

- Agent 能做什么
- Agent 不能做什么
- 如何避免幻觉
- 如何处理资料不足
- 如何区分事实、推断、未知
- 如何输出引用证据
- 如何处理低资料健康度场景

Agent Guardrail 不负责：

- 不决定页面布局
- 不决定数据库结构
- 不替代人工判断

---

## 2.4 测试与验收职责

测试与验收负责说明：

- 功能是否可用
- AI 是否可信
- 引用是否准确
- 资料健康度是否有效
- Agent 长任务是否稳定
- 项目是否达到求职展示标准

---

# 3. PRD：产品需求文档

## 3.1 产品基本信息

| 项目 | 内容 |
|---|---|
| 产品名称 | Project Insight Copilot |
| 产品类型 | B 端 AI 项目解读工具 / AI Copilot / RAG + Agent 产品 |
| MVP 目标用户 | 新接手项目的产品经理、研发负责人 / 技术负责人 |
| Phase 2 目标用户 | 外包验收人员、甲方项目负责人 |
| MVP 核心目标 | 帮助用户基于项目资料快速完成项目理解、结构化梳理、风险提示和交接检查 |
| 核心能力 | 资料导入、资料健康度自检、知识库构建、RAG 问答、Agent 分析、引用溯源、反馈评估 |

---

## 3.2 产品背景

在项目接手、项目交接、老系统梳理、技术负责人带新人等场景中，项目资料往往分散在 README、PRD、接口文档、会议纪要、代码文件和临时说明中。新接手人员需要花费大量时间理解项目背景、业务流程、模块边界、关键文件和潜在风险。

传统方式高度依赖人工阅读和老员工口头讲解，存在效率低、遗漏多、结论不可追溯的问题。

Project Insight Copilot 希望通过 RAG + Agent 工作流，把分散资料转化为可追问、可引用、可评估的项目知识库，帮助用户更快完成项目理解与交接准备。

---

## 3.3 产品定位

### 3.3.1 一句话定位

Project Insight Copilot 是一个面向项目接手与交接场景的 AI 项目解读平台，支持用户上传项目资料，系统通过资料健康度自检、RAG 问答和 Agent 工作流生成项目全景地图、结构化追问路线、风险提示和交接检查清单。

### 3.3.2 产品不做什么

MVP 阶段不做：

- 不做自动代码修改
- 不做代码执行
- 不做外包交付合格性判定
- 不做企业级权限系统
- 不做完整 Git 仓库自动扫描
- 不做精准 AST 级调用链分析
- 不承诺 AI 回答 100% 正确

---

## 3.4 MVP 用户范围

## 3.4.1 User A：新接手项目的产品经理

### 用户痛点

- 项目背景不清楚
- 历史文档分散
- 不知道从哪里开始阅读
- 不知道核心模块和主流程
- 不知道如何继续追问
- 难以判断当前资料是否足够支撑分析

### 核心需求

- 快速获得项目全景地图
- 获得推荐阅读路径
- 获得结构化追问路线
- 看到 AI 回答依据
- 知道当前资料缺什么

---

## 3.4.2 User B：研发负责人 / 技术负责人

### 用户痛点

- 新人上手项目慢
- 项目交接依赖口头讲解
- 模块边界和风险点缺少沉淀
- 调用链分析成本高
- 代码资料不完整时容易误判

### 核心需求

- 自动生成项目结构说明
- 辅助梳理候选调用链
- 生成风险提示
- 生成交接检查问题
- 明确哪些结论是事实，哪些只是推断

---

## 3.4.3 Phase 2 User C：外包验收人员

User C 暂不纳入 MVP 核心闭环。

原因：

外包验收属于高责任、低容错场景，用户可能希望 AI 给出“是否验收通过”“是否可以付款”等结论。MVP 阶段仅依赖文档 RAG 和大模型生成，难以支撑强结论。

Phase 2 可以扩展：

- 验收清单生成
- 交付物完整性检查
- 需求覆盖率检查
- 供应商追问清单
- 人工确认流程

---

## 3.5 MVP 产品目标

MVP 核心闭环：

```text
创建项目
→ 上传资料
→ 资料健康度自检
→ 构建知识库
→ 生成项目全景地图
→ AI 可追溯问答
→ 生成追问路线
→ 生成风险与交接检查
→ 用户反馈
→ 基础指标统计
```

### 成功标准

- 用户可以完成项目资料导入
- 系统可以提示当前资料是否足够
- 用户可以基于资料进行可追溯问答
- 系统可以生成项目全景地图
- 系统可以生成结构化追问路线
- 系统可以生成风险提示与交接检查问题
- AI 不编造不存在的文件、类、方法、接口、业务规则
- 用户可以对 AI 回答进行反馈

---

## 3.6 信息架构

```text
Project Insight Copilot
├── 项目工作台
│   ├── 项目列表
│   └── 创建项目
├── 资料导入
│   ├── 文件上传
│   ├── 文件解析状态
│   └── 知识库构建状态
├── 资料健康度
│   ├── 完备度评分
│   ├── 缺失资料提示
│   ├── 分析任务适配度
│   └── 补充上传建议
├── 项目全景地图
│   ├── 项目摘要
│   ├── 核心模块
│   ├── 主流程
│   ├── 关键文件
│   ├── 不确定点
│   └── 推荐追问
├── AI 解读对话
│   ├── 可追溯问答
│   ├── 引用来源
│   ├── 可信度提示
│   └── 用户反馈
├── 追问路线
│   ├── 阶段划分
│   ├── 推荐问题
│   └── 问题状态
├── 风险与交接检查
│   ├── 风险提示
│   ├── 待验证问题
│   └── 交接检查清单
└── 效果评估
    ├── 回答准确率
    ├── 引用命中率
    ├── 幻觉标记率
    ├── 平均响应时延
    └── Token 成本
```

---

## 3.7 核心用户流程

## 3.7.1 项目创建流程

```text
用户进入项目工作台
→ 点击创建项目
→ 填写项目名称、项目类型、分析目标、用户角色、项目背景
→ 系统创建项目空间
→ 进入资料导入页
```

### 验收标准

- 项目名称、项目类型、分析目标必填
- 创建成功后进入资料导入页
- 项目工作台展示新项目

---

## 3.7.2 资料导入流程

```text
用户上传资料
→ 系统保存文件
→ 系统解析文本
→ 系统生成切片
→ 系统建立向量索引
→ 文件状态变为 indexed
```

### 验收标准

- 支持 .md / .txt / .pdf / .docx
- 文件上传后展示状态
- 解析失败时展示失败原因
- 解析成功后展示切片数量
- 文件进入知识库后可被检索

---

## 3.7.3 资料健康度自检流程

```text
用户完成资料上传
→ 点击资料健康度自检
→ 系统扫描文件类型、解析状态、文档摘要、切片情况
→ 输出资料健康度评分
→ 输出缺失资料与适配任务
→ 用户选择继续生成或补充资料
```

### 资料健康度输出内容

| 输出项 | 说明 |
|---|---|
| 总评分 | 0-100 分 |
| 文件覆盖度 | 是否包含 README、PRD、接口文档、数据库说明、代码文件等 |
| 解析成功率 | 成功解析文件数 / 上传文件数 |
| 内容结构完整度 | 是否存在标题、模块说明、流程说明 |
| 任务适配度 | 当前资料是否适合全景地图、风险分析、调用链分析 |
| 缺失资料 | 系统建议补充的文件类型 |
| 风险提示 | 当前资料不足可能导致的分析偏差 |

### 评分建议

| 分数区间 | 含义 | 产品提示 |
|---|---|---|
| 80-100 | 资料较完整 | 可以进行高可信分析 |
| 60-79 | 资料基本可用 | 可以继续，但部分结论可能需要验证 |
| 40-59 | 资料不足 | 建议补充关键资料后再生成 |
| 0-39 | 资料严重不足 | 不建议生成结构化分析 |

### 交互提示示例

```text
资料健康度评分：62/100

当前资料可以支持：
- 项目背景理解
- 基础模块梳理
- 初步追问路线生成

当前资料不足以可靠支持：
- 方法级调用链分析
- 数据库结构分析
- 高可信风险判断

建议补充：
- 数据库字典
- 核心接口文档
- 代码目录结构
- 核心服务文件

你可以继续生成，但结果会被标记为“中低可信”。
```

### 验收标准

- 系统可以输出资料健康度评分
- 系统可以指出缺失资料
- 系统可以判断当前资料是否适合用户选择的分析目标
- 分数低于阈值时必须提示风险
- 用户可以选择继续生成或补充上传资料

---

## 3.7.4 项目全景地图生成流程

```text
用户点击生成全景地图
→ 系统检查资料健康度
→ 若资料不足，弹出风险提示
→ 用户确认继续或补充资料
→ 系统创建 Overview AgentRun
→ 后端异步执行
→ 前端轮询任务状态
→ 完成后展示结构化结果
```

### 输出结构

1. 项目一句话摘要
2. 项目目标与业务价值
3. 目标用户或角色
4. 核心模块列表
5. 主流程说明
6. 关键文件或文档
7. 不确定信息
8. 推荐追问

### 验收标准

- 有知识库时可以生成全景地图
- 无知识库时提示先上传资料
- 低资料健康度时必须提示风险
- 输出必须包含不确定信息区域
- 关键结论应尽量绑定引用来源

---

## 3.7.5 AI 解读对话流程

```text
用户输入问题
→ 系统识别问题类型
→ 系统选择 RAG 或长上下文策略
→ 系统检索或组装上下文
→ 大模型生成回答
→ Guardrail 自检
→ 返回回答、引用、可信度、不确定点、推荐追问
→ 用户反馈
```

### 回答结构

每条 AI 回答必须包含：

1. 结论摘要
2. 已确认信息
3. 合理推断
4. 资料不足或不确定点
5. 建议追问

### 验收标准

- AI 回答必须展示引用来源，或明确说明资料不足
- AI 不得编造不存在的项目细节
- AI 必须区分事实、推断和未知
- 用户可以反馈准确性、引用质量和疑似幻觉

---

## 3.7.6 追问路线生成流程

```text
用户点击生成追问路线
→ 系统读取项目目标、资料健康度、已有分析结果
→ 创建 Roadmap AgentRun
→ 异步生成阶段化追问路线
→ 用户复制问题或发送到 AI 对话
```

### 阶段设计

| 阶段 | 目标 |
|---|---|
| 阶段 1：项目背景 | 理解项目目标、用户、价值 |
| 阶段 2：产品与业务逻辑 | 理解业务流程和需求边界 |
| 阶段 3：系统架构 | 理解模块、依赖、数据流 |
| 阶段 4：实现细节 | 深入核心文件、候选调用链、不确定点 |
| 阶段 5：风险与交接 | 识别风险并形成交接检查问题 |

### 验收标准

- 至少包含 5 个阶段
- 每阶段包含目标、问题、预期产出、优先级
- 问题应结合当前项目资料
- 用户可以复制问题或发送到 AI 对话

---

## 3.7.7 风险与交接检查流程

```text
用户点击生成风险与交接检查
→ 系统读取资料健康度和项目分析结果
→ 创建 Risk AgentRun
→ 异步生成风险提示、待验证问题、交接检查清单
→ 用户查看并标记处理状态
```

### 输出内容

MVP 输出三类内容：

1. 风险提示
2. 待验证问题
3. 交接检查清单

### 风险字段

| 字段 | 说明 |
|---|---|
| 风险名称 | 简短描述 |
| 风险类型 | 需求 / 架构 / 数据 / 性能 / 权限 / 交接 / AI 可信度 |
| 严重程度 | 高 / 中 / 低 |
| 发生概率 | 高 / 中 / 低 |
| 证据等级 | 强证据 / 弱证据 / 推测 |
| 依据来源 | 引用文件或片段 |
| 影响范围 | 影响哪些模块或流程 |
| 验证方式 | 如何确认风险是否存在 |
| 建议方向 | 产品或技术上的处理建议 |

### 验收标准

- 风险必须区分已确认风险和待验证风险
- 高风险必须有证据支持，否则只能标记为待验证
- 不输出“验收通过 / 不通过”结论
- 不替代人工验收或法律责任判断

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
| agent_type | string | overview / roadmap / risk_handover / call_chain / health_check |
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

# 5. Agent Guardrail：约束与反幻觉规范

## 5.1 设计原则

本项目中，幻觉不能被产品经理容忍。Agent 必须遵守：

1. 证据优先：没有资料依据，不输出确定结论。
2. 引用优先：关键结论必须尽量绑定引用来源。
3. 不确定性显式表达：资料不足、推断、猜测必须标记。
4. 不编造项目细节：不得编造文件、类、方法、接口、数据库表、业务规则。
5. 资料健康度影响可信度：低健康度时必须降低回答置信度。
6. 宁可回答不足，也不能自信胡说。
7. 不自动修改用户代码。

---

## 5.2 全局 System Prompt

```text
You are Project Insight Copilot, an AI assistant for project understanding, handover analysis, and risk discovery.

You must follow these rules strictly:

1. Use only the provided project materials and retrieved context as evidence.
2. Do not invent files, classes, methods, APIs, database tables, business rules, metrics, stakeholders, or implementation details.
3. If the evidence is insufficient, explicitly say: "The current materials do not provide enough evidence to answer this confidently."
4. Separate confirmed facts, reasonable inferences, and unknown information.
5. Every important conclusion should be supported by citations from the retrieved context whenever possible.
6. If no citation supports a conclusion, mark it as an inference or unknown.
7. Do not present assumptions as facts.
8. If the material health score is low, lower the confidence level and warn the user about possible analysis bias.
9. Do not modify, rewrite, or generate production code unless the user explicitly asks for a separate coding task.
10. Prefer being conservative and transparent over being complete but unsupported.
```

---

## 5.3 证据等级

| 等级 | 定义 | 前端展示 |
|---|---|---|
| Confirmed Fact | 被引用资料直接支持 | 已确认 |
| Reasonable Inference | 基于资料可合理推断，但没有直接证据 | 推断 |
| Unknown | 当前资料不足，不能判断 | 资料不足 |

---

## 5.4 回答固定结构

```text
## 结论摘要
用 2-4 句话回答用户问题。

## 已确认信息
列出有资料支持的事实，并附引用。

## 合理推断
列出基于资料可以推断但没有直接证据的内容。
如果没有，则写“暂无”。

## 资料不足或不确定点
说明当前无法确认的内容，以及缺少哪些资料。

## 建议追问
给出 3-5 个下一步问题。
```

---

## 5.5 资料健康度相关约束

当资料健康度评分较低时：

- 不允许输出高置信度结论
- 不允许输出确定调用链
- 不允许输出高风险强结论
- 必须提示当前资料可能导致分析偏差
- 必须建议补充资料

示例：

```text
当前资料健康度为 48/100，不足以支持高可信架构分析。
以下内容仅作为初步梳理，不能作为最终结论。
```

---

## 5.6 调用链分析专属约束

调用链分析必须遵守：

- 不得编造入口文件
- 不得编造类名和方法名
- 不得把框架通用流程当作当前项目事实
- 不得输出没有证据的确定调用链
- 每一步调用都应绑定文件名和行号范围
- 没有直接证据时必须标记为 Inferred Call Step 或 Unknown Step

调用链输出结构：

```text
## 候选调用链摘要

## Confirmed Call Steps
- Step 1: ...
  Evidence: file_path, line_range

## Inferred Call Steps
- Step X: ...
  Reason: ...

## Unknown Steps
- 当前资料缺少 ...，无法确认 ...

## 建议补充资料
- ...
```

---

## 5.7 风险分析专属约束

风险分析必须遵守：

- 不得夸大风险等级
- 高风险必须有证据支持
- 没有证据的风险只能标记为待验证
- 风险输出不能替代人工验收或法律判断
- 不输出“验收通过 / 不通过”结论

---

## 5.8 Agent 自检流程

每次生成后执行轻量自检：

```json
{
  "has_unsupported_claims": true,
  "missing_citations": ["..."],
  "inference_marked": true,
  "unknowns_declared": true,
  "material_health_warning_included": true,
  "needs_revision": true
}
```

如果 needs_revision = true，应要求模型重写回答。

---

## 5.9 核心 Prompt 模板

## 5.9.1 资料健康度 Agent Prompt

```text
Task: Evaluate whether the current project materials are sufficient for the user's selected analysis goals.

Output:
1. Material health score: 0-100
2. File coverage summary
3. Parse success summary
4. Supported analysis tasks
5. Risky or unsupported analysis tasks
6. Missing materials
7. Recommendation for the user

Rules:
- Do not evaluate the actual business quality of the project.
- Only evaluate whether the available materials are sufficient for AI analysis.
- Be conservative when materials are incomplete.
```

---

## 5.9.2 项目全景地图 Agent Prompt

```text
Task: Generate a project overview map based only on the provided context.

Output:
1. One-sentence project summary
2. Confirmed project goals
3. Target users or stakeholders
4. Core modules and responsibilities
5. Main workflow
6. Key files or documents to read first
7. Unknown or insufficient information
8. Recommended follow-up questions

Rules:
- Use only the retrieved context.
- Do not invent modules, users, files, or business goals.
- Mark each important conclusion as Confirmed Fact, Reasonable Inference, or Unknown.
- If material health score is low, include a warning.
- Provide citations for confirmed facts.
```

---

## 5.9.3 调用链分析 Agent Prompt

```text
Task: Analyze the candidate call chain for the user's selected workflow or request.

Output:
1. Candidate call chain summary
2. Confirmed Call Steps
3. Inferred Call Steps
4. Unknown Steps
5. Files involved
6. Missing information
7. Suggested next questions

Rules:
- Do not invent files, classes, methods, or function calls.
- Do not present inferred steps as confirmed steps.
- A confirmed call step must include file path and line range evidence.
- If method-level evidence is missing, state that method-level analysis is not possible with current materials.
```

---

## 5.9.4 风险与交接检查 Agent Prompt

```text
Task: Generate risk hints and handover checklist based only on the provided project materials.

Output:
1. Risk hints
2. Questions that need verification
3. Handover checklist
4. Missing materials
5. Suggested next actions

For each risk, include:
- Risk name
- Risk type
- Severity
- Probability
- Evidence level
- Evidence from context
- Impact
- Verification method
- Suggested mitigation direction

Rules:
- Do not exaggerate risks.
- Do not output pass/fail acceptance conclusions.
- High severity risks must have evidence.
- Speculative risks must be marked as Needs verification.
```

---

# 6. 测试与验收文档

## 6.1 测试目标

测试分为四类：

1. 功能可用性测试
2. AI 可信度测试
3. 资料健康度测试
4. Agent 异步任务测试

---

## 6.2 功能测试清单

| 测试项 | 预期结果 |
|---|---|
| 创建项目 | 项目成功创建并进入资料导入页 |
| 上传 md / txt / pdf / docx | 文件上传成功 |
| 文件解析失败 | 状态 failed，展示原因 |
| 构建知识库 | 文件状态变为 indexed |
| RAG 问答 | 回答带引用来源 |
| 低资料问题 | 明确提示资料不足 |
| 用户反馈 | 反馈成功保存 |

---

## 6.3 资料健康度测试

| 测试项 | 预期结果 |
|---|---|
| 只上传一个 README | 健康度较低，提示缺少接口/代码/数据库资料 |
| 上传 README + PRD + 接口文档 | 健康度中等或较高 |
| 解析失败文件较多 | 解析成功率降低，健康度下降 |
| 用户选择调用链分析但无代码 | 提示不支持高可信调用链分析 |
| 健康度低于 60 | 生成前弹窗提示风险 |

---

## 6.4 AI 可信度测试

| 测试项 | 预期结果 |
|---|---|
| 问资料中存在的问题 | 返回准确回答和引用 |
| 问资料中不存在的问题 | 明确说明资料不足 |
| 问不存在的文件 | 不编造文件 |
| 问不存在的方法 | 不编造方法 |
| 问调用链但证据不足 | 输出 Unknown Step |
| 问高风险结论 | 没有证据时标记待验证 |

---

## 6.5 Agent 异步任务测试

| 测试项 | 预期结果 |
|---|---|
| 创建 AgentRun | 立即返回 run_id 和 running 状态 |
| 前端轮询任务 | 可以获取 running / completed / failed 状态 |
| Agent 执行成功 | output 被保存并返回 |
| Agent 执行失败 | 状态 failed，展示错误原因 |
| 任务耗时较长 | 前端展示骨架屏和进度提示 |
| 轮询超时 | 前端提示任务耗时过长，可重试 |

---

## 6.6 指标计算

| 指标 | 计算方式 |
|---|---|
| 回答准确率 | 准确性评分 ≥ 4 的回答数 / 总评分回答数 |
| 引用命中率 | 引用评分 ≥ 4 的回答数 / 总评分回答数 |
| 幻觉标记率 | 被标记为疑似幻觉的回答数 / 总评分回答数 |
| 用户采纳率 | 点击有帮助的回答数 / 总反馈回答数 |
| 平均响应时延 | 所有 AI 回答耗时总和 / 回答数量 |
| 平均 Agent 耗时 | 所有 AgentRun 耗时总和 / AgentRun 数量 |
| 平均资料健康度 | 项目资料健康度评分均值 |

---

## 6.7 MVP 验收标准

## 6.7.1 产品功能验收

- [ ] 可以创建项目
- [ ] 可以上传并解析文件
- [ ] 可以构建知识库
- [ ] 可以执行资料健康度自检
- [ ] 可以进行 RAG 问答
- [ ] 回答展示引用来源
- [ ] 可以异步生成项目全景地图
- [ ] 可以异步生成追问路线
- [ ] 可以异步生成风险与交接检查
- [ ] 可以提交用户反馈
- [ ] 可以查看基础指标

---

## 6.7.2 反幻觉验收

- [ ] AI 不编造不存在的文件名
- [ ] AI 不编造不存在的类名和方法名
- [ ] AI 不把推断写成事实
- [ ] AI 在资料不足时明确说明
- [ ] 低资料健康度时降低回答置信度
- [ ] 调用链每一步必须有证据等级
- [ ] 高风险结论必须有证据或标记为待验证

---

## 6.7.3 求职展示验收

- [ ] 有完整 PRD
- [ ] 有完整 TDD
- [ ] 有 Agent Guardrail 文档
- [ ] 有资料健康度自检设计
- [ ] 有异步 Agent 任务设计
- [ ] 有 RAG 与长上下文调用链策略说明
- [ ] 有可运行 Demo 或高保真原型
- [ ] 有至少一个真实项目资料包演示
- [ ] 有效果评估看板截图
- [ ] 有简历项目描述和面试讲解稿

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

# 8. 面试展示包装

## 8.1 项目讲解主线

面试时建议这样讲：

1. 我调研 AI 产品经理岗位后发现，企业关注的不只是会写 PRD，而是能把 RAG、Agent、Prompt、评估指标和真实业务场景结合起来。
2. 我选择“项目接手与交接”这个 B 端场景，因为它存在真实痛点：资料分散、理解成本高、项目交接依赖人工。
3. 我在 MVP 中聚焦新接手产品经理和技术负责人，没有一开始扩展到外包验收，因为验收是强责任、低容错场景。
4. 我设计了资料健康度自检，先判断资料是否足够支撑 AI 分析，避免垃圾资料导致垃圾输出。
5. 我设计了 RAG 可追溯问答，并通过引用来源、事实 / 推断 / 未知分层、资料不足提示来降低幻觉。
6. 对于调用链分析，我没有简单依赖纯向量检索，而是采用候选文件召回 + 长上下文模型，远期规划 GraphRAG。
7. 对于长耗时 Agent，我设计了异步任务和前端轮询，保证用户体验和系统稳定性。
8. 最后，我通过准确率、引用命中率、幻觉标记率、响应时延和 Token 成本等指标建立 AI 产品效果闭环。

---

## 8.2 简历项目描述

```text
Project Insight Copilot｜AI 项目解读与知识决策 Agent 平台
独立设计并实现一款面向项目接手与交接场景的 B 端 AI 工具，支持项目资料导入、资料健康度自检、RAG 知识库问答、项目全景地图生成、结构化追问路线、风险与交接检查、调用链辅助分析和效果评估。负责从 0 到 1 的产品规划、PRD 输出、TDD 梳理、RAG/Agent 工作流设计、Agent Guardrail 反幻觉约束设计和 AI 指标体系搭建。针对 AI 幻觉和资料质量问题，设计引用溯源、资料完备度评分、事实/推断/未知分层、低可信提示、用户幻觉标记等机制；针对长耗时 Agent 任务，设计异步任务 + 前端轮询方案；针对代码调用链分析，采用候选文件召回 + 长上下文模型的 MVP 方案，并规划 GraphRAG 作为后续演进方向。
```

---

# 9. v0.2 结论

v0.2 相比 v0.1 的关键变化是：

- 从“功能完整”转向“可信可落地”
- 从“覆盖多个场景”转向“MVP 聚焦核心用户”
- 从“Agent 能力描述”升级为“Agent 能力 + 约束 + 自检”
- 从“同步 AI 生成”升级为“异步任务机制”
- 从“纯 RAG 分析一切”升级为“不同任务使用不同技术策略”

本版本更适合用于实际开发，也更适合用于 AI 产品经理面试展示。

如果面试官问这个项目的亮点，可以重点强调三点：

1. **资料健康度自检**：解决 AI 产品的输入质量和预期管理问题。
2. **Agent Guardrail**：解决幻觉、引用、不确定性表达和可信度问题。
3. **调用链技术路线分层**：承认纯向量检索的边界，用长上下文做 MVP，用 GraphRAG 做长期演进。

