# Project Insight Copilot 实现 Prompt 文档 v0.5｜基于 05 执行顺序的 Prompt 指令库

## 文档说明

本文件是基于 **Project Insight Copilot v0.2 职能拆分文档** 和 `05_VibeCoding_任务拆解与执行顺序.md` 升级后的 vibecoding 执行 Prompt 文档。

相比 v0.4，本版最重要的变化是：**明确主从关系，避免 Prompt 文档和 05 执行顺序文档发生定位重叠。**

---

# 0. 重要定位声明

## 0.1 本文档不是什么

本文档 **不是项目执行路线图**，也不是第二份 `05_VibeCoding_任务拆解与执行顺序.md`。

本文档不负责决定：

```text
1. 项目应该按哪个阶段推进。
2. 哪个批次应该先做、哪个批次应该后做。
3. 当前项目是否进入下一阶段。
4. 某个阶段是否已经验收通过。
5. 是否需要调整 MVP 总体执行路线。
```

这些事项都应以 `05_VibeCoding_任务拆解与执行顺序.md` 为准。

## 0.2 本文档是什么

本文档是 **基于 05 执行顺序的细颗粒度 Prompt 指令库**。

它的作用是：

```text
当 05 文档已经确定“当前处于哪个执行阶段”之后，
本文档提供该阶段可直接复制给 vibecoding agent 的执行 Prompt。
```

可以把二者关系理解为：

```text
05_VibeCoding_任务拆解与执行顺序.md = 施工总进度表
本 Prompt 文档 = 每一道工序的施工指令卡
```

## 0.3 冲突处理原则

如果后续文档发生不一致，请按以下优先级判断：

```text
1. 执行阶段与先后顺序：以 05_VibeCoding_任务拆解与执行顺序.md 为准。
2. 文档读取策略：以 00_文档导航_给vibecoding_agent.md 为准。
3. 产品范围、用户流程、页面验收：以 01_PRD_产品经理版.md 为准。
4. 技术架构、数据模型、API、服务职责：以 02_TDD_开发实现版.md 为准。
5. RAG、Agent、Prompt、引用、反幻觉、调用链：以 03_Agent_Guardrail_AI实现版.md 为准。
6. 测试、验收、阶段检查：以 04_QA_测试验收版.md 为准。
7. 简历、面试、作品集表达：以 06_面试作品集包装版.md 为准。
8. 本文档只提供执行话术；若与上述事实源冲突，应修改本文档，而不是覆盖事实源。
```

---

# 1. 当前文档适配的职能文档

本 Prompt 指令库默认项目文档已经被拆分为以下文件：

```text
00_文档导航_给vibecoding_agent.md
01_PRD_产品经理版.md
02_TDD_开发实现版.md
03_Agent_Guardrail_AI实现版.md
04_QA_测试验收版.md
05_VibeCoding_任务拆解与执行顺序.md
06_面试作品集包装版.md
```

## 1.1 文档职责关系

| 文档 | 定位 | 是否作为主控 |
|---|---|---|
| 00_文档导航_给vibecoding_agent.md | 文档索引 / 读取策略 | 是，决定读哪份文档 |
| 05_VibeCoding_任务拆解与执行顺序.md | 阶段路线图 / 总控执行顺序 | 是，决定执行阶段 |
| 本 Prompt 文档 | 可复制执行指令库 | 否，只提供执行话术 |
| 01_PRD_产品经理版.md | 产品事实源 | 是，产品层面 |
| 02_TDD_开发实现版.md | 技术事实源 | 是，技术层面 |
| 03_Agent_Guardrail_AI实现版.md | AI 约束事实源 | 是，AI 层面 |
| 04_QA_测试验收版.md | 验收事实源 | 是，测试层面 |
| 06_面试作品集包装版.md | 求职包装事实源 | 是，作品集层面 |

## 1.2 文档读取原则

给 agent 发送 Prompt 时，不要一次性让它阅读所有文档。

推荐策略：

| 任务类型 | 应读取文档 |
|---|---|
| 总控规划 / 阶段拆解 | `00` + `05` |
| 产品页面 / 用户流程 | `00` + `01` + `05` |
| 后端 / 数据库 / API / 服务分层 | `00` + `02` + `05` |
| RAG / Agent / Prompt / 调用链 / 反幻觉 | `00` + `02`相关部分 + `03` |
| 测试 / 验收 / 修 bug | `00` + `04` + `05` |
| 简历 / 面试 / 作品集包装 | `06` + `01` + `03` |

---

# 2. 使用流程

## 2.1 正确使用顺序

请按下面顺序使用，而不是直接从本文档中随机挑 Prompt：

```text
Step 1：先看 00 文档导航，确认本次任务应该读取哪些职能文档。
Step 2：再看 05 执行顺序，确认当前处于哪个阶段。
Step 3：再从本文档选择该阶段对应的 Prompt。
Step 4：每次只发送一条 Prompt。
Step 5：agent 完成后，用 04_QA_测试验收版.md 或该阶段验收项检查。
Step 6：确认没有越界、没有缺测试、没有和事实源冲突后，再进入下一条。
```

## 2.2 不建议一次性发送全部 Prompt

每条 Prompt 完成后，先检查：

```text
1. 是否只读取了指定文档？
2. 是否只完成了当前任务？
3. 是否修改了无关文件？
4. 是否提前实现了 Phase 2？
5. 是否有测试方式？
6. 是否保留了 v0.2 的可信度机制？
7. 是否和 05 当前阶段保持一致？
```

确认没有问题后，再发送下一条 Prompt。

## 2.3 每条 Prompt 的完成标准

每条 Prompt 完成后，agent 必须输出：

```text
1. 本次读取了哪些文档
2. 当前对应 05 文档中的哪个阶段
3. 本次修改了哪些文件
4. 本次新增了哪些接口 / 组件 / 服务
5. 如何运行或测试
6. 本次没有做什么
7. 是否存在与 PRD / TDD / Guardrail / QA / 05 不一致的地方
8. 下一步建议
```

---

# 3. 全局禁止事项

无论执行哪条 Prompt，都禁止：

```text
1. 不要实现完整 Git 仓库自动扫描。
2. 不要实现 AST / tree-sitter 级代码解析。
3. 不要实现 GraphRAG / Code Graph。
4. 不要实现企业级权限 / 多租户 / 支付 / 审计。
5. 不要输出外包验收通过 / 不通过结论。
6. 不要让 AI 自动修改用户上传的项目代码。
7. 不要把资料健康度做成项目质量评分。
8. 不要把推断包装成事实。
9. 不要编造文件、类、方法、接口、数据库表、业务规则。
10. 不要跨阶段大改。
11. 不要用本文档覆盖 05 文档的阶段顺序。
12. 不要用本文档覆盖 PRD / TDD / Guardrail / QA 的事实源内容。
```

---

# 4. 执行前总控 Prompt（依附 05，不替代 05）

---

## Prompt 0：总控约束与文档读取策略确认

适用场景：第一次让 agent 进入项目时使用。

```text
你现在要协助我实现 Project Insight Copilot v0.2。

在开始任何代码修改之前，请只阅读以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 05_VibeCoding_任务拆解与执行顺序.md

本次任务不是写代码，而是确认你理解当前项目的文档读取策略和执行方式。

请完成：

1. 总结为什么不能一次性读取完整总文档。
2. 说明不同任务类型应该读取哪些职能文档。
3. 总结每次实现必须遵守的通用约束。
4. 总结当前 MVP 的执行批次。
5. 明确你不会提前实现 Phase 2 功能。
6. 明确后续每次实现前都会先检查当前代码结构，再给出最小实现计划。

禁止：

- 不要写代码。
- 不要创建文件。
- 不要修改项目。
- 不要重新定义产品范围。

输出格式：

1. 我已读取的文档
2. 文档读取策略总结
3. 分阶段实现原则
4. 禁止实现范围
5. 下一步建议
```

---

## Prompt 1：当前仓库审查与阶段定位

适用场景：正式开始实现前，用来检查仓库现状。

```text
请基于 Project Insight Copilot v0.2 的职能拆分文档，对当前代码仓库进行审查。

本次只读取以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 02_TDD_开发实现版.md
3. 05_VibeCoding_任务拆解与执行顺序.md

本次任务只做仓库审查，不写业务代码。

请完成：

1. 扫描当前仓库目录结构。
2. 判断当前是否已有前端项目。
3. 判断当前是否已有后端项目。
4. 判断当前是否已有数据库配置。
5. 判断当前是否已有 API / services / models / schemas 等目录。
6. 判断当前项目处于哪个实现阶段。
7. 对照 `05_VibeCoding_任务拆解与执行顺序.md`，给出下一步最小闭环建议。

请特别检查：

- 是否存在不符合 v0.2 MVP 范围的复杂实现。
- 是否已经提前实现 Phase 2 能力。
- 是否存在前后端结构混乱的问题。

禁止：

- 不要写代码。
- 不要重构项目。
- 不要删除文件。
- 不要安装依赖。

输出格式：

1. 当前仓库结构总结
2. 技术栈判断
3. 已完成能力
4. 未完成能力
5. 当前最适合进入的 Prompt 编号
6. 风险或技术债
```

---

## Prompt 2：生成本阶段最小实现计划

适用场景：每个阶段正式写代码前使用。

```text
请根据当前仓库状态和 Project Insight Copilot v0.2 职能文档，为当前阶段生成最小实现计划。注意：当前阶段必须先由 `05_VibeCoding_任务拆解与执行顺序.md` 确定，本文档只提供可执行 Prompt，不重新定义阶段顺序。

本次只读取以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 05_VibeCoding_任务拆解与执行顺序.md
3. 当前阶段相关职能文档：
   - 如果涉及页面和流程，读取 01_PRD_产品经理版.md
   - 如果涉及后端、数据模型、API，读取 02_TDD_开发实现版.md
   - 如果涉及 RAG、Agent、调用链、Prompt，读取 03_Agent_Guardrail_AI实现版.md
   - 如果涉及验收，读取 04_QA_测试验收版.md

本次只生成计划，不写代码。

请完成：

1. 明确当前阶段目标。
2. 明确本阶段必须读取的文档。
3. 拆成本阶段的 3-6 个小任务。
4. 为每个小任务列出预期修改文件。
5. 明确本阶段不做什么。
6. 明确本阶段验收方式。

禁止：

- 不要直接写代码。
- 不要跨阶段规划太远。
- 不要加入 v0.2 没有要求的功能。

输出格式：

1. 当前阶段名称
2. 本阶段读取文档
3. 小任务列表
4. 预计修改文件
5. 本阶段禁止事项
6. 验收标准
7. 下一条建议执行的 Prompt 编号
```

---

# 5. 05 阶段 1A：基础工程与数据模型 Prompt

---

## Prompt 3：后端 FastAPI 基础骨架

```text
请实现 Project Insight Copilot v0.2 的后端基础骨架。

本次只读取以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 02_TDD_开发实现版.md
3. 05_VibeCoding_任务拆解与执行顺序.md

本次任务只做后端基础结构，不实现具体业务模块。

请实现：

1. FastAPI 应用入口。
2. 基础目录结构：
   - app/main.py
   - app/api/
   - app/services/
   - app/models/
   - app/schemas/
   - app/db/
   - app/core/
3. 健康检查接口：GET /api/health。
4. 统一配置入口。
5. 统一错误返回结构的基础设计。

禁止：

- 不要实现 Project API。
- 不要实现文件上传。
- 不要实现 RAG。
- 不要实现 Agent。
- 不要加入权限系统。

完成后输出：

1. 修改文件列表
2. 后端目录结构
3. 启动命令
4. 健康检查接口测试方式
5. 当前未实现内容
```

---

## Prompt 4：前端基础路由与页面骨架

```text
请实现 Project Insight Copilot v0.2 的前端基础页面骨架。

本次只读取以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 01_PRD_产品经理版.md
3. 05_VibeCoding_任务拆解与执行顺序.md

本次任务只做前端页面骨架，不接入真实后端业务。

请实现以下页面或等价路由：

1. 项目工作台
2. 资料导入
3. 资料健康度
4. 项目全景地图
5. AI 解读对话
6. 追问路线
7. 风险与交接检查
8. 效果评估

请实现：

- 基础导航结构
- 项目空间页面布局
- 空状态提示
- 当前页面标题和说明
- 简单的占位卡片

禁止：

- 不要实现真实 AI 调用。
- 不要实现复杂 UI 动效。
- 不要写死虚假业务结果。
- 不要实现 Phase 2 页面。

完成后输出：

1. 修改文件列表
2. 页面路由说明
3. 页面与 PRD 信息架构的对应关系
4. 启动和访问方式
5. 后续需要接入的 API
```

---

## Prompt 5：数据库连接与基础模型框架

```text
请实现 Project Insight Copilot v0.2 的数据库连接和基础模型框架。

本次只读取以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 02_TDD_开发实现版.md
3. 05_VibeCoding_任务拆解与执行顺序.md

本次任务只做数据库基础能力和模型框架。

请实现：

1. SQLite 数据库连接。
2. 基础 BaseModel / ORM 配置。
3. 数据库初始化脚本或迁移入口。
4. 以下模型的空壳或字段定义：
   - Project
   - FileAsset
   - DocumentChunk
   - MaterialHealthReport
   - ChatSession
   - ChatMessage
   - AgentRun
   - Feedback

字段以 `02_TDD_开发实现版.md` 为准。

禁止：

- 不要加入 User / Organization / Tenant / Permission。
- 不要加入支付、审计、多租户字段。
- 不要实现具体业务 API。

完成后输出：

1. 修改文件列表
2. 数据模型列表
3. 数据库初始化方式
4. 与 TDD 字段的对应关系
5. 暂未实现或需要确认的字段
```

---

## Prompt 6：基础 API 注册、Schema 与错误处理规范

```text
请为 Project Insight Copilot v0.2 建立基础 API 注册、Schema 和错误处理规范。

本次只读取以下文档：

1. 00_文档导航_给vibecoding_agent.md
2. 02_TDD_开发实现版.md

本次任务不实现具体业务逻辑，只建立接口组织规范。

请实现：

1. API Router 注册机制。
2. 通用响应结构。
3. 通用错误结构。
4. 基础分页参数或列表返回结构。
5. Pydantic Schema 组织方式。
6. 基础时间字段序列化。

禁止：

- 不要实现具体 Project / File / Chat 业务。
- 不要重构已经可运行的启动流程。
- 不要引入复杂网关或鉴权。

完成后输出：

1. 修改文件列表
2. API 组织方式
3. Schema 组织方式
4. 错误处理方式
5. 示例接口返回
```

---

# 6. 05 阶段 1B：Project 项目管理闭环 Prompt

---

## Prompt 7：Project 数据模型与基础校验

```text
请实现 Project 模型的字段、Schema 和基础校验。

本次只读取以下文档：

1. 01_PRD_产品经理版.md
2. 02_TDD_开发实现版.md

本次只处理 Project 相关模型和 Schema。

请实现：

1. Project ORM 字段。
2. ProjectCreate Schema。
3. ProjectUpdate Schema。
4. ProjectRead Schema。
5. 必填校验：
   - name
   - type
   - analysis_goals
6. 默认 status 初始化。

禁止：

- 不要实现文件上传。
- 不要实现 AI 分析。
- 不要加入用户权限。

完成后输出：

1. 修改文件列表
2. Project 字段说明
3. Schema 说明
4. 校验规则
5. 测试方式
```

---

## Prompt 8：Project Service 与 Project API

```text
请实现 Project Service 和 Project API。

本次只读取以下文档：

1. 01_PRD_产品经理版.md
2. 02_TDD_开发实现版.md

请实现以下接口：

1. POST /api/projects
2. GET /api/projects
3. GET /api/projects/{project_id}
4. PATCH /api/projects/{project_id}
5. DELETE /api/projects/{project_id}

实现要求：

- Project Service 只负责项目 CRUD 和状态维护。
- 不要让 Project Service 解析文件。
- 不要让 Project Service 直接操作向量库。
- 删除项目前可先做软删除或最小可行删除，但需要说明选择。

禁止：

- 不要实现企业权限。
- 不要实现团队协作。
- 不要实现文件、RAG、Agent。

完成后输出：

1. 修改文件列表
2. API 列表
3. 请求 / 响应示例
4. Service 职责边界
5. 测试方式
```

---

## Prompt 9：项目工作台前端页面

```text
请实现 Project Insight Copilot 的项目工作台页面。

本次只读取以下文档：

1. 01_PRD_产品经理版.md
2. 02_TDD_开发实现版.md 中 Project API 部分

请实现：

1. 项目列表展示。
2. 创建项目按钮。
3. 创建项目表单或弹窗。
4. 项目卡片展示：
   - 项目名称
   - 项目类型
   - 文档数量占位
   - 知识库状态占位
   - 最近更新时间
5. 空状态引导。
6. 创建成功后进入资料导入页。

禁止：

- 不要实现文件上传。
- 不要实现 AI 分析。
- 不要实现复杂权限。

完成后输出：

1. 修改文件列表
2. 页面交互说明
3. 调用的 API
4. 与 PRD 流程的对应关系
5. 测试方式
```

---

## Prompt 10：项目管理闭环联调与 QA

```text
请对 Project 管理模块做联调和阶段验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 05_VibeCoding_任务拆解与执行顺序.md
3. 01_PRD_产品经理版.md 中项目创建流程

本次任务以修 bug 和验收为主，不新增大功能。

请验证：

1. 可以创建项目。
2. 必填项为空时不能提交。
3. 创建后进入资料导入页。
4. 项目工作台展示新项目。
5. 可以查看项目详情。
6. 可以更新项目基础信息。
7. 可以删除项目或至少有删除入口和安全提示。

禁止：

- 不要扩展权限。
- 不要新增 AI 功能。
- 不要重构无关模块。

完成后输出：

1. 验收项结果
2. 修复了哪些问题
3. 仍存在的问题
4. 下一阶段建议进入哪个 Prompt
```

---

# 7. 05 阶段 2A：文件导入、解析与切片 Prompt

---

## Prompt 11：FileAsset 模型与文件上传 API

```text
请实现 FileAsset 模型和基础文件上传 API。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料导入流程
2. 02_TDD_开发实现版.md 中 FileAsset / File API 部分

请实现：

1. FileAsset 模型字段。
2. POST /api/projects/{project_id}/files
3. GET /api/projects/{project_id}/files
4. DELETE /api/files/{file_id}
5. 文件保存到本地存储。
6. 文件状态初始化为 uploaded。
7. 支持文件类型限制：
   - .md
   - .txt
   - .pdf
   - .docx

禁止：

- 不要实现完整 Git 仓库导入。
- 不要实现 AST 代码解析。
- 不要实现向量索引。
- 不要实现 RAG。

完成后输出：

1. 修改文件列表
2. FileAsset 字段说明
3. API 示例
4. 文件保存路径规则
5. 测试方式
```

---

## Prompt 12：Markdown 与 TXT 解析

```text
请实现 Markdown 和 TXT 文件的基础文本解析。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Document Parser Service 部分

请实现：

1. Markdown 文件读取。
2. TXT 文件读取。
3. 基础文本清洗。
4. 解析成功时 FileAsset 状态变为 parsed。
5. 解析失败时状态变为 failed，并记录 error_message。
6. POST /api/files/{file_id}/parse 支持 md/txt。

禁止：

- 不要实现 PDF / DOCX。
- 不要实现向量索引。
- 不要实现 AI 总结。

完成后输出：

1. 修改文件列表
2. 解析流程
3. 错误处理
4. 测试文件示例
5. 测试方式
```

---

## Prompt 13：PDF 与 DOCX 解析

```text
请在现有 Document Parser Service 中补充 PDF 和 DOCX 解析能力。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Document Parser Service 部分
2. 04_QA_测试验收版.md 中文件解析失败测试部分

请实现：

1. PDF 文本提取，可使用 pypdf 或当前项目适配库。
2. DOCX 文本提取，可使用 python-docx 或当前项目适配库。
3. 空文本检测。
4. 解析失败错误记录。
5. parse_status 正确流转。

禁止：

- 不要实现 OCR。
- 不要实现复杂版面还原。
- 不要实现向量索引。
- 不要让解析失败导致整个服务崩溃。

完成后输出：

1. 修改文件列表
2. PDF / DOCX 解析方案
3. 失败场景处理
4. 依赖安装说明
5. 测试方式
```

---

## Prompt 14：DocumentChunk 切片与元数据保留

```text
请实现 DocumentChunk 切片逻辑和元数据保留。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 DocumentChunk 和文档切片策略部分
2. 03_Agent_Guardrail_AI实现版.md 中调用链和证据约束相关部分

请实现：

1. DocumentChunk 模型字段。
2. Markdown 按标题层级 + 字符长度切片。
3. 普通文档按段落 + 固定长度切片。
4. 每个 chunk 控制在 500-800 中文字符左右。
5. overlap 控制在 50-100 字符。
6. 保留 metadata：
   - project_id
   - file_id
   - file_name
   - file_path
   - section_title
   - page_number
   - chunk_index
   - language
   - start_line
   - end_line
7. 解析后写入 DocumentChunk。
8. 更新 FileAsset.chunk_count。

代码文件策略：

- MVP 只做文件级 / 行级切片。
- 不做 AST。
- 不提取函数级调用关系。

禁止：

- 不要实现 tree-sitter。
- 不要实现 GraphRAG。
- 不要生成 AI 解释。

完成后输出：

1. 修改文件列表
2. 切片策略说明
3. metadata 字段说明
4. 代码文件处理边界
5. 测试方式
```

---

## Prompt 15：资料导入前端页面

```text
请实现资料导入前端页面。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料导入流程
2. 02_TDD_开发实现版.md 中 File API 部分

请实现：

1. 文件上传区域。
2. 支持 md/txt/pdf/docx 的提示。
3. 文件列表展示：
   - 文件名
   - 文件类型
   - 文件大小
   - parse_status
   - chunk_count
   - error_message
4. 上传成功后刷新文件列表。
5. 删除文件按钮。
6. 解析文件按钮。
7. 解析中 / 解析失败 / 解析成功状态展示。

禁止：

- 不要实现知识库索引按钮。
- 不要实现 RAG。
- 不要实现健康度评分。

完成后输出：

1. 修改文件列表
2. 页面交互说明
3. 调用的 API
4. 状态展示说明
5. 测试方式
```

---

## Prompt 16：文件导入与解析阶段 QA

```text
请对文件导入、解析、切片阶段做 QA 验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 01_PRD_产品经理版.md 中资料导入验收标准

请验证：

1. 可以上传 .md 文件。
2. 可以上传 .txt 文件。
3. 可以上传 .pdf 文件。
4. 可以上传 .docx 文件。
5. 不支持类型会被拒绝。
6. 解析失败时展示失败原因。
7. 解析成功后展示 chunk_count。
8. DocumentChunk 中 metadata 完整。
9. 删除文件后列表正确刷新。

禁止：

- 不要新增知识库功能。
- 不要重构无关模块。

完成后输出：

1. QA 测试结果
2. 发现的问题
3. 已修复的问题
4. 未修复问题和原因
5. 下一阶段建议
```

---

# 8. 05 阶段 2B：知识库、Embedding 与检索 Prompt

---

## Prompt 17：Embedding Service 适配层

```text
请实现 Embedding Service 适配层。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Knowledge Base Service / Embedding Service 部分

请实现：

1. EmbeddingService 抽象或封装类。
2. 读取环境变量中的模型配置。
3. 支持批量文本生成 embedding。
4. 当未配置真实模型 key 时，提供清晰错误提示或本地 mock 模式。
5. 不把模型厂商逻辑散落到业务代码中。

禁止：

- 不要实现多模型调度。
- 不要实现复杂缓存。
- 不要实现 RAG 回答。

完成后输出：

1. 修改文件列表
2. Embedding 配置方式
3. Service 调用方式
4. 错误处理
5. 测试方式
```

---

## Prompt 18：Chroma 向量库写入

```text
请实现 Chroma 向量库写入能力。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Knowledge Base Service 和 Vector Store 部分

请实现：

1. Chroma 客户端初始化。
2. 按 project_id 组织 collection 或 metadata。
3. 将 DocumentChunk 写入向量库。
4. 写入 metadata：
   - project_id
   - file_id
   - file_name
   - file_path
   - section_title
   - chunk_index
   - page_number
   - start_line
   - end_line
5. 写入成功后保存 vector_id。

禁止：

- 不要实现 Hybrid Search。
- 不要实现 Rerank。
- 不要实现 GraphRAG。

完成后输出：

1. 修改文件列表
2. 向量库组织方式
3. metadata 结构
4. 写入流程
5. 测试方式
```

---

## Prompt 19：项目知识库索引 API

```text
请实现项目知识库索引 API。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Knowledge Base API 部分
2. 04_QA_测试验收版.md 中构建知识库测试部分

请实现：

1. POST /api/projects/{project_id}/index
2. 对项目下 parsed 文件进行索引。
3. 生成 embedding。
4. 写入 Chroma。
5. 文件状态从 parsed/indexing/indexed/failed 正确流转。
6. 失败时记录 error_message。

禁止：

- 不要实现 RAG 对话。
- 不要实现 Agent。
- 不要实现复杂任务队列。

完成后输出：

1. 修改文件列表
2. API 示例
3. 状态流转说明
4. 错误处理
5. 测试方式
```

---

## Prompt 20：Search API 与基础检索

```text
请实现项目内基础检索 API。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Knowledge Base API 和 RAG 技术流程部分
2. 03_Agent_Guardrail_AI实现版.md 中资料不足和引用要求部分

请实现：

1. POST /api/projects/{project_id}/search
2. GET /api/projects/{project_id}/chunks
3. 默认 TopK = 5。
4. 支持 TopK 参数，复杂问题可到 8。
5. 支持最低相似度阈值。
6. 检索结果返回：
   - chunk_id
   - content / snippet
   - file_name
   - file_path
   - section_title
   - chunk_index
   - page_number
   - start_line
   - end_line
   - similarity_score
7. 检索不足时返回结构化“资料不足”提示。

禁止：

- 不要生成最终 AI 回答。
- 不要实现 Rerank。
- 不要实现 GraphRAG。

完成后输出：

1. 修改文件列表
2. Search API 说明
3. 返回结构示例
4. 资料不足处理
5. 测试方式
```

---

## Prompt 21：检索测试入口前端页面

```text
请在资料导入或知识库区域增加检索测试入口。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料导入和知识库构建流程
2. 02_TDD_开发实现版.md 中 Search API 部分

请实现：

1. 构建知识库按钮。
2. 构建中 / 成功 / 失败状态展示。
3. 检索测试输入框。
4. 展示召回片段列表。
5. 展示引用 metadata。
6. 检索无结果时展示资料不足提示。

禁止：

- 不要实现完整 AI 对话。
- 不要让页面展示虚假的 AI 总结。

完成后输出：

1. 修改文件列表
2. 页面交互说明
3. 调用 API
4. 检索结果展示字段
5. 测试方式
```

---

## Prompt 22：知识库阶段 QA

```text
请对知识库索引和检索阶段做 QA 验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 02_TDD_开发实现版.md 中 Knowledge Base 部分

请验证：

1. parsed 文件可以被索引。
2. indexed 状态正确更新。
3. failed 状态能记录错误。
4. 向量库中 metadata 完整。
5. search 能返回相关片段。
6. search 无结果时返回资料不足提示。
7. chunks API 能返回切片列表。

禁止：

- 不要新增 RAG 生成。
- 不要重构已通过测试的文件导入模块。

完成后输出：

1. QA 测试结果
2. 发现的问题
3. 修复内容
4. 当前限制
5. 下一阶段建议
```

---

# 9. 05 阶段 3：资料健康度 Pre-flight Check Prompt

---

## Prompt 23：MaterialHealthReport 模型与 API

```text
请实现资料健康度报告模型与基础 API。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料健康度自检流程
2. 02_TDD_开发实现版.md 中 MaterialHealthReport / Health Check API 部分

请实现：

1. MaterialHealthReport 模型字段。
2. POST /api/projects/{project_id}/health-check
3. GET /api/projects/{project_id}/health-report/latest
4. 保存以下字段：
   - health_score
   - parse_success_rate
   - file_coverage
   - missing_materials
   - supported_tasks
   - risky_tasks
   - recommendation
   - created_at

禁止：

- 不要让大模型主观打分作为唯一依据。
- 不要把健康度当成项目质量评分。
- 不要实现外包验收判断。

完成后输出：

1. 修改文件列表
2. 模型字段说明
3. API 示例
4. 数据保存方式
5. 测试方式✅️
```

---

## Prompt 24：健康度规则评分逻辑

```text
请实现资料健康度规则评分逻辑。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料健康度评分建议
2. 02_TDD_开发实现版.md 中 Health Check Service 部分
3. 04_QA_测试验收版.md 中资料健康度测试部分

请实现规则评分，不要完全依赖大模型。

评分维度包括：

1. 文件类型覆盖度：README / PRD / 接口文档 / 数据库说明 / 代码文件。
2. 解析成功率。
3. 内容结构完整度：标题、模块说明、流程说明。
4. 任务适配度：
   - project_overview
   - basic_module_summary
   - risk_handover_check
   - call_chain_analysis

评分区间：

- 80-100：资料较完整
- 60-79：资料基本可用
- 40-59：资料不足
- 0-39：资料严重不足

禁止：

- 不要评价项目业务质量。
- 不要输出验收通过 / 不通过。
- 不要做需求覆盖率检查。

完成后输出：

1. 修改文件列表
2. 评分规则
3. supported_tasks / risky_tasks 判断逻辑
4. 缺失资料判断逻辑
5. 测试样例
```

---

## Prompt 25：资料健康度前端页面

```text
请实现资料健康度前端页面。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料健康度页面和交互提示
2. 02_TDD_开发实现版.md 中 Health Check API 部分

请实现：

1. 总评分展示。
2. 分数区间提示。
3. 文件覆盖度展示。
4. 解析成功率展示。
5. 支持的分析任务。
6. 高风险 / 不适合的分析任务。
7. 缺失资料列表。
8. 系统建议。
9. 重新检测按钮。
10. 返回资料导入页补充资料入口。

禁止：

- 不要展示项目质量评级。
- 不要输出强验收结论。
- 不要实现 AI 自动修复资料。

完成后输出：

1. 修改文件列表
2. 页面字段说明
3. 调用 API
4. 交互说明
5. 测试方式
```

---

## Prompt 26：低健康度任务拦截与弹窗

```text
请实现低资料健康度时的任务拦截与弹窗提示。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中资料健康度自检和全景地图生成流程
2. 03_Agent_Guardrail_AI实现版.md 中资料健康度相关约束
4. 04_QA_测试验收版.md 中健康度低于 60 测试项

请实现：

当用户尝试生成以下任务时，如果最新 health_score < 60，需要弹窗提示：

1. 项目全景地图
2. 风险与交接检查
3. 调用链分析

弹窗必须说明：

- 当前资料不足。
- 哪些任务可能低可信。
- 可以继续生成，但结果会降低置信度。
- 可以返回资料导入页补充资料。

禁止：

- 不要阻断所有操作。
- 不要把低健康度说成项目有问题。
- 不要输出外包验收结论。

完成后输出：

1. 修改文件列表
2. 弹窗触发逻辑
3. 弹窗文案
4. 用户继续 / 补充资料逻辑
5. 测试方式
```

---

## Prompt 27：资料健康度阶段 QA

```text
请对资料健康度模块做 QA 验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 01_PRD_产品经理版.md 中资料健康度验收标准

请验证：

1. 只上传 README 时健康度较低。
2. README + PRD + 接口文档时健康度中等或较高。
3. 解析失败文件较多时健康度下降。
4. 调用链分析但无代码时提示不支持高可信调用链。
5. 健康度低于 60 时生成前弹窗提示风险。
6. 健康度报告能被保存和读取。

禁止：

- 不要新增 RAG。
- 不要新增 Agent。
- 不要重构无关模块。

完成后输出：

1. QA 测试结果
2. 评分是否合理
3. 弹窗是否符合 PRD
4. 已修复问题
5. 下一阶段建议
```

---

# 10. 05 阶段 4：RAG 问答与 Guardrail Prompt

---

## Prompt 28：ChatSession / ChatMessage API

```text
请实现 ChatSession 和 ChatMessage 的基础 API。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 ChatSession / ChatMessage / Chat API 部分
2. 01_PRD_产品经理版.md 中 AI 解读对话流程

请实现：

1. POST /api/projects/{project_id}/chat/sessions
2. GET /api/projects/{project_id}/chat/sessions
3. GET /api/chat/sessions/{session_id}/messages
4. ChatSession 模型保存。
5. ChatMessage 模型保存。
6. 消息字段预留：
   - citations
   - confidence_level
   - evidence_level
   - strategy
   - token_usage
   - latency_ms

本阶段可先不调用大模型。

禁止：

- 不要实现 AgentRun。
- 不要实现调用链分析。
- 不要让 AI 生成无引用强结论。

完成后输出：

1. 修改文件列表
2. API 示例
3. 数据模型说明
4. 当前未实现的 AI 生成部分
5. 测试方式✅️
```

---

## Prompt 29：问题类型识别与策略路由

```text
请实现 AI 解读对话中的问题类型识别与策略路由。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Chat Service 问题类型策略
2. 03_Agent_Guardrail_AI实现版.md 中 RAG 不是万能方案和调用链边界

请实现：

根据用户问题识别以下类型：

1. project_background
2. module_summary
3. document_explanation
4. risk_hint
5. call_chain
6. material_missing
7. general_unknown

策略映射：

- 项目背景 / 模块说明 / 文档解释：RAG
- 风险提示：RAG + Guardrail
- 调用链 / 代码路径：候选文件召回 + 长上下文
- 资料缺失判断：Health Check + RAG

本阶段只实现分类和路由，不实现最终调用链分析。

禁止：

- 不要用纯向量检索硬做调用链确定结论。
- 不要实现 GraphRAG。
- 不要新增 Phase 2 能力。

完成后输出：

1. 修改文件列表
2. 问题类型列表
3. 策略路由逻辑
4. 边界情况处理
5. 测试问题示例
```

---

## Prompt 30：RAG 上下文组装与回答生成

```text
请实现 RAG 上下文组装和基础回答生成。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 RAG 技术流程
2. 03_Agent_Guardrail_AI实现版.md 中全局 System Prompt 和回答固定结构

请实现：

1. 用户问题进入 Chat API。
2. 文档理解类问题执行向量检索。
3. 获取 TopK 片段。
4. 判断证据是否充足。
5. 组装 RAG Prompt。
6. 调用大模型或当前项目配置的 LLM 适配层。
7. 保存 assistant ChatMessage。
8. 返回结构化回答。

回答结构必须包含：

1. 结论摘要
2. 已确认信息
3. 合理推断
4. 资料不足或不确定点
5. 建议追问

禁止：

- 不要输出无引用的强结论。
- 不要编造项目细节。
- 不要处理调用链问题为确定链路。

完成后输出：

1. 修改文件列表
2. RAG 流程说明
3. Prompt 结构
4. 资料不足处理
5. 测试问题示例
```

---

## Prompt 31：Citation Binder 引用绑定

```text
请实现 Citation Binder 引用绑定能力。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 RAG 流程和 ChatMessage 字段
2. 03_Agent_Guardrail_AI实现版.md 中引用优先和证据等级要求

请实现：

每条 AI 回答返回 citations，字段包括：

- file_name
- file_path
- section_title
- chunk_index
- page_number
- start_line
- end_line
- snippet
- similarity_score

要求：

1. Confirmed Fact 尽量绑定 citation。
2. 没有 citation 的内容必须标记为推断或未知。
3. citations 保存到 ChatMessage。
4. 前端可直接渲染引用来源。

禁止：

- 不要伪造 citation。
- 不要把检索不到的内容写成已确认事实。
- 不要把 citation 简化成只有文件名。

完成后输出：

1. 修改文件列表
2. Citation 数据结构
3. 绑定逻辑
4. ChatMessage 存储方式
5. 测试方式
```

---

## Prompt 32：Guardrail Checker 自检与重写机制

```text
请实现 Guardrail Checker 的轻量自检机制。

本次只读取以下文档：

1. 03_Agent_Guardrail_AI实现版.md 中 Agent 自检流程、证据等级和资料健康度约束
2. 04_QA_测试验收版.md 中 AI 可信度测试

请实现：

生成回答后执行轻量自检，检查：

1. 是否存在 unsupported claims。
2. 是否有关键结论缺少 citation。
3. 是否区分事实 / 推断 / 未知。
4. 资料健康度低时是否降低置信度。
5. 是否声明资料不足。
6. 是否需要重写。

自检结构参考：

```json
{
  "has_unsupported_claims": true,
  "missing_citations": [],
  "inference_marked": true,
  "unknowns_declared": true,
  "material_health_warning_included": true,
  "needs_revision": false
}
```

如果 needs_revision = true，应触发一次重写或返回低可信提示。

禁止：

- 不要让自检结果只停留在日志里。
- 不要允许 unsupported claims 作为强结论展示。

完成后输出：

1. 修改文件列表
2. Guardrail 检查项
3. 重写或降级策略
4. 低健康度处理方式
5. 测试问题示例
```

---

## Prompt 33：AI 解读对话前端页面

```text
请实现 AI 解读对话前端页面。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中 AI 解读对话流程
2. 03_Agent_Guardrail_AI实现版.md 中回答固定结构和证据等级
3. 02_TDD_开发实现版.md 中 Chat API 部分

请实现：

1. 会话列表。
2. 新建会话。
3. 对话输入框。
4. 用户消息展示。
5. AI 回答展示。
6. 回答分区展示：
   - 结论摘要
   - 已确认信息
   - 合理推断
   - 资料不足或不确定点
   - 建议追问
7. 引用来源展示。
8. 可信度标签。
9. 证据等级标签。
10. 推荐追问点击填入输入框。

禁止：

- 不要隐藏资料不足提示。
- 不要只展示一整段大文本。
- 不要伪造引用。

完成后输出：

1. 修改文件列表
2. 页面交互说明
3. 回答结构渲染说明
4. 引用展示方式
5. 测试方式
```

---

## Prompt 34：RAG 与 Guardrail 阶段 QA

```text
请对 RAG 问答与 Guardrail 做 QA 验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 03_Agent_Guardrail_AI实现版.md

请验证：

1. 问资料中存在的问题，返回准确回答和引用。
2. 问资料中不存在的问题，明确说明资料不足。
3. 问不存在的文件，不编造文件。
4. 问不存在的方法，不编造方法。
5. 低资料健康度时降低 confidence_level。
6. 引用为空时回答标记为低可信。
7. 回答区分事实、推断、未知。

禁止：

- 不要新增 AgentRun。
- 不要实现调用链分析。
- 不要重构无关模块。

完成后输出：

1. QA 测试结果
2. 发现的幻觉风险
3. 已修复问题
4. 未修复问题
5. 下一阶段建议
```

---

# 11. 05 阶段 5：异步 AgentRun 与结构化 Agent Prompt

---

## Prompt 35：AgentRun 模型与异步任务框架

```text
请实现 AgentRun 模型和通用异步任务框架。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 AgentRun / Agent API / 异步执行流程
2. 05_VibeCoding_任务拆解与执行顺序.md 中第五阶段

请实现：

1. AgentRun 模型字段。
2. GET /api/agent-runs/{run_id}
3. 通用 create_agent_run 方法。
4. BackgroundTasks 执行逻辑。
5. 状态流转：
   - pending
   - running
   - retrieving
   - generating
   - checking
   - completed
   - failed
6. 错误记录 error_message。
7. completed_at / latency_ms 记录。

本阶段只实现框架，不实现具体 Agent 输出。

禁止：

- 不要同步等待长任务返回。
- 不要引入 Celery/RQ。
- 不要实现 GraphRAG。

完成后输出：

1. 修改文件列表
2. AgentRun 字段说明
3. 状态流转说明
4. API 示例
5. 测试方式
```

---

## Prompt 36：前端轮询 Hook 与任务状态组件

```text
请实现 AgentRun 的前端轮询 Hook 和任务状态组件。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中全景地图 / 追问路线 / 风险检查流程
2. 02_TDD_开发实现版.md 中前端轮询策略

请实现：

1. 根据 run_id 轮询 GET /api/agent-runs/{run_id}。
2. 默认每 3-5 秒轮询一次。
3. 展示状态：pending / running / retrieving / generating / checking / completed / failed。
4. 展示 progress_message。
5. 任务运行中展示骨架屏或 loading。
6. failed 展示错误原因和重试入口。
7. completed 返回结果给页面渲染。

禁止：

- 不要前端同步等待长请求。
- 不要无限轮询不停止。
- 不要隐藏失败原因。

完成后输出：

1. 修改文件列表
2. 轮询逻辑说明
3. 状态组件说明
4. 超时处理
5. 测试方式
```

---

## Prompt 37：Overview Agent 后端实现

```text
请实现项目全景地图 Overview Agent。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中项目全景地图输出结构
2. 02_TDD_开发实现版.md 中 Agent API 和 RAG 流程
3. 03_Agent_Guardrail_AI实现版.md 中项目全景地图 Agent Prompt

请实现：

1. POST /api/projects/{project_id}/agents/overview
2. 创建 AgentRun。
3. 异步检索项目资料。
4. 生成项目全景地图。
5. 输出结构必须包含：
   - 项目一句话摘要
   - 项目目标与业务价值
   - 目标用户或角色
   - 核心模块列表
   - 主流程说明
   - 关键文件或文档
   - 不确定信息
   - 推荐追问
6. 绑定 citations。
7. 低资料健康度时降低置信度并提示风险。

禁止：

- 不要编造模块、文件、业务目标。
- 不要同步返回完整结果。
- 不要实现 Phase 2 图谱能力。

完成后输出：

1. 修改文件列表
2. API 示例
3. Agent Prompt 说明
4. 输出结构示例
5. 测试方式
```

---

## Prompt 38：项目全景地图前端结果页

```text
请实现项目全景地图前端结果页。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中项目全景地图生成流程
2. 03_Agent_Guardrail_AI实现版.md 中证据等级要求

请实现：

1. 生成全景地图按钮。
2. 健康度低于 60 时触发风险提示。
3. 创建 AgentRun 后进入轮询状态。
4. 展示结构化结果：
   - 一句话摘要
   - 项目目标
   - 目标用户
   - 核心模块
   - 主流程
   - 关键文件
   - 不确定信息
   - 推荐追问
5. 展示引用来源。
6. 展示可信度提示。

禁止：

- 不要展示没有依据的强结论。
- 不要隐藏不确定信息。
- 不要生成外包验收结论。

完成后输出：

1. 修改文件列表
2. 页面交互说明
3. 轮询使用方式
4. 低健康度提示说明
5. 测试方式
```

---

## Prompt 39：Question Roadmap Agent 与页面

```text
请实现追问路线 Question Roadmap Agent 和前端展示。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中追问路线生成流程
2. 02_TDD_开发实现版.md 中 Agent API
3. 03_Agent_Guardrail_AI实现版.md 中证据与不确定性要求

请实现：

1. POST /api/projects/{project_id}/agents/question-roadmap
2. 异步生成 5 个阶段：
   - 项目背景
   - 产品与业务逻辑
   - 系统架构
   - 实现细节
   - 风险与交接
3. 每阶段包含：
   - 阶段目标
   - 推荐问题
   - 预期产出
   - 优先级
4. 前端展示阶段化追问路线。
5. 支持复制问题或发送到 AI 对话。
6. 低健康度时提示结果仅供初步参考。

禁止：

- 不要生成和项目资料无关的泛泛问题。
- 不要生成自动代码修改任务。
- 不要跳过不确定点。

完成后输出：

1. 修改文件列表
2. API 示例
3. Agent 输出结构
4. 前端交互说明
5. 测试方式
```

---

## Prompt 40：Risk Handover Agent 与页面

```text
请实现风险与交接检查 Risk Handover Agent 和前端展示。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中风险与交接检查流程
2. 02_TDD_开发实现版.md 中 Agent API
3. 03_Agent_Guardrail_AI实现版.md 中风险分析专属约束

请实现：

1. POST /api/projects/{project_id}/agents/risk-handover-check
2. 异步生成：
   - 风险提示
   - 待验证问题
   - 交接检查清单
3. 每个风险包含：
   - 风险名称
   - 风险类型
   - 严重程度
   - 发生概率
   - 证据等级
   - 依据来源
   - 影响范围
   - 验证方式
   - 建议方向
4. 前端展示风险卡片和检查清单。
5. 高风险必须有证据，否则标记为待验证。

禁止：

- 不要输出“验收通过”。
- 不要输出“验收不通过”。
- 不要输出“是否可以付款”。
- 不要夸大没有证据的风险。

完成后输出：

1. 修改文件列表
2. API 示例
3. Agent Prompt 说明
4. 风险输出结构
5. 测试方式✅️
```

---

## Prompt 41：异步 Agent 阶段 QA

```text
请对异步 AgentRun 和三个核心 Agent 做 QA 验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md 中 Agent 异步任务测试
2. 03_Agent_Guardrail_AI实现版.md 中 Agent 约束

请验证：

1. 创建 AgentRun 后立即返回 run_id。
2. 前端通过 run_id 轮询状态。
3. running / retrieving / generating / checking / completed / failed 状态正确。
4. Overview Agent 输出包含不确定信息和引用。
5. Roadmap Agent 至少包含 5 个阶段。
6. Risk Agent 不输出验收通过 / 不通过。
7. 低健康度时 Agent 输出降低置信度。
8. failed 时展示错误原因。

禁止：

- 不要新增调用链 Agent。
- 不要新增 Phase 2 能力。
- 不要重构无关模块。

完成后输出：

1. QA 测试结果
2. 异步流程是否达标
3. AI 可信度问题
4. 已修复问题
5. 下一阶段建议
```

---

# 12. 05 阶段 6：调用链分析 MVP Prompt

---

## Prompt 42：调用链分析 AgentRun 入口与问题识别

```text
请实现调用链分析 MVP 的 AgentRun 入口和问题识别。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中调用链分析技术方案
2. 03_Agent_Guardrail_AI实现版.md 中调用链分析专属约束

请实现：

1. POST /api/projects/{project_id}/agents/call-chain
2. 创建 call_chain 类型 AgentRun。
3. 识别用户是否在询问：
   - 调用链
   - 执行路径
   - 入口方法
   - 类方法调用关系
   - 代码路径
4. 非调用链问题返回明确提示或走普通 RAG。
5. 保持异步任务机制。

禁止：

- 不要同步返回完整调用链。
- 不要实现 AST 解析。
- 不要实现 GraphRAG。
- 不要声称可以精准分析所有调用链。

完成后输出：

1. 修改文件列表
2. API 示例
3. 问题识别逻辑
4. 任务状态流转
5. 测试方式
```

---

## Prompt 43：候选文件召回与长上下文组装

```text
请实现调用链分析 MVP 的候选文件召回和长上下文组装。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 MVP 调用链方案
2. 03_Agent_Guardrail_AI实现版.md 中调用链不能编造的约束

请实现：

1. 根据用户问题中的关键词、文件名、路径、模块名召回候选文件。
2. 可以结合向量检索结果辅助召回。
3. 优先选择 2-3 个最相关文件。
4. 判断文件大小和上下文长度。
5. 小文件输入完整内容。
6. 大文件使用行级切片。
7. 保留 file_path、file_name、start_line、end_line。
8. 如果候选资料不足，输出 Unknown Step 所需结构。

禁止：

- 不要把语义相似文件直接当成调用链证据。
- 不要编造未上传文件。
- 不要引入 AST / tree-sitter。

完成后输出：

1. 修改文件列表
2. 候选文件召回逻辑
3. 长上下文组装规则
4. 资料不足处理
5. 测试方式
```

---

## Prompt 44：调用链证据等级输出与前端展示

```text
请实现调用链分析结果输出结构和前端展示。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中研发负责人需求和调用链边界
2. 03_Agent_Guardrail_AI实现版.md 中调用链输出结构
4. 04_QA_测试验收版.md 中调用链证据不足测试

调用链输出必须包含：

1. 候选调用链摘要
2. Confirmed Call Steps
3. Inferred Call Steps
4. Unknown Steps
5. 涉及文件
6. 缺失资料
7. 建议下一步追问

每一步规则：

- Confirmed Call Step：必须有 file_path + line_range。
- Inferred Call Step：必须说明推断原因。
- Unknown Step：必须说明缺失资料。

前端展示：

- 分组展示 Confirmed / Inferred / Unknown。
- 展示文件路径和行号。
- 展示资料不足提示。
- 展示建议补充资料。

禁止：

- 没有文件和行号证据时，不得标记为 Confirmed。
- 不得把框架通用流程当作当前项目事实。
- 不得编造类名、方法名、入口文件。

完成后输出：

1. 修改文件列表
2. 调用链输出结构
3. 前端展示说明
4. 示例结果
5. 测试方式
```

---

## Prompt 45：调用链分析 MVP QA

```text
请对调用链分析 MVP 做 QA 验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 03_Agent_Guardrail_AI实现版.md 中调用链专属约束

请验证：

1. 无代码资料时，不输出确定调用链。
2. 有候选文件但证据不足时，输出 Inferred 或 Unknown。
3. Confirmed Step 必须有文件路径和行号。
4. 不编造入口文件。
5. 不编造类名和方法名。
6. 不把框架通用流程当作当前项目事实。
7. 前端能清晰展示 Confirmed / Inferred / Unknown。

禁止：

- 不要实现 AST。
- 不要实现 GraphRAG。
- 不要扩大为完整代码审查平台。

完成后输出：

1. QA 测试结果
2. 是否存在幻觉风险
3. 已修复问题
4. 当前能力边界
5. Phase 2 可演进方向，但不要实现
```

---

# 13. 05 阶段 7：反馈、指标与效果评估 Prompt

---

## Prompt 46：Feedback API 与回答反馈组件

```text
请实现 Feedback API 和 AI 回答反馈组件。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中用户反馈要求
2. 02_TDD_开发实现版.md 中 Feedback 模型和 Feedback API
3. 04_QA_测试验收版.md 中用户反馈测试项

请实现：

1. POST /api/messages/{message_id}/feedback
2. Feedback 字段：
   - helpful
   - accuracy_score
   - citation_score
   - hallucination_flag
   - comment
3. AI 回答卡片下展示反馈组件：
   - 有帮助 / 无帮助
   - 准确性评分 1-5
   - 引用评分 1-5
   - 疑似幻觉：是 / 否 / 不确定
   - 备注输入框
4. 提交成功提示。

禁止：

- 不要做复杂问卷系统。
- 不要做 BI 分析。
- 不要要求用户登录。

完成后输出：

1. 修改文件列表
2. Feedback API 示例
3. 前端反馈组件说明
4. 数据保存方式
5. 测试方式
```

---

## Prompt 47：Metrics API 与基础指标计算

```text
请实现 Metrics API 和基础指标计算。

本次只读取以下文档：

1. 02_TDD_开发实现版.md 中 Metrics Service
2. 04_QA_测试验收版.md 中指标计算方式

请实现：

GET /api/projects/{project_id}/metrics

返回以下指标：

1. 回答准确率
2. 引用命中率
3. 幻觉标记率
4. 用户采纳率
5. 平均响应时延
6. 平均 Agent 耗时
7. 平均资料健康度

计算方式以 `04_QA_测试验收版.md` 为准。

要求：

- 没有数据时返回 0 或 null，并说明含义。
- 不要让除零错误导致接口失败。
- 指标只做 MVP 基础统计。

禁止：

- 不要做复杂 BI。
- 不要接入第三方埋点平台。
- 不要新增复杂图表库，除非项目已有。

完成后输出：

1. 修改文件列表
2. Metrics API 示例
3. 指标计算公式
4. 空数据处理
5. 测试方式
```

---

## Prompt 48：效果评估页面

```text
请实现效果评估页面。

本次只读取以下文档：

1. 01_PRD_产品经理版.md 中效果评估信息架构
2. 04_QA_测试验收版.md 中指标计算和求职展示验收
3. 02_TDD_开发实现版.md 中 Metrics API

请实现：

1. 指标卡片：
   - 回答准确率
   - 引用命中率
   - 幻觉标记率
   - 用户采纳率
   - 平均响应时延
   - 平均 Agent 耗时
   - 平均资料健康度
2. 低质量回答列表。
3. 疑似幻觉回答列表。
4. 低引用评分回答列表。
5. 空状态提示。
6. 指标说明文字。

禁止：

- 不要做复杂 BI 系统。
- 不要输出虚假指标。
- 不要隐藏无数据状态。

完成后输出：

1. 修改文件列表
2. 页面结构说明
3. 调用 API
4. 空状态处理
5. 测试方式
```

---

## Prompt 49：最终 MVP 端到端验收

```text
请对 Project Insight Copilot v0.2 MVP 做最终端到端验收。

本次只读取以下文档：

1. 04_QA_测试验收版.md
2. 05_VibeCoding_任务拆解与执行顺序.md
3. 00_文档导航_给vibecoding_agent.md

请按以下主链路验收：

```text
创建项目
→ 上传资料
→ 解析文件
→ 构建知识库
→ 资料健康度自检
→ RAG 问答
→ 生成项目全景地图
→ 生成追问路线
→ 生成风险与交接检查
→ 调用链分析 MVP
→ 用户反馈
→ 查看效果评估
```

请检查产品功能验收：

- 可以创建项目
- 可以上传并解析文件
- 可以构建知识库
- 可以执行资料健康度自检
- 可以进行 RAG 问答
- 回答展示引用来源
- 可以异步生成项目全景地图
- 可以异步生成追问路线
- 可以异步生成风险与交接检查
- 可以提交用户反馈
- 可以查看基础指标

请检查反幻觉验收：

- AI 不编造不存在的文件名
- AI 不编造不存在的类名和方法名
- AI 不把推断写成事实
- AI 在资料不足时明确说明
- 低资料健康度时降低回答置信度
- 调用链每一步必须有证据等级
- 高风险结论必须有证据或标记为待验证

禁止：

- 不要新增新功能。
- 不要大规模重构。
- 只修复影响验收的 bug。

完成后输出：

1. 端到端验收结果
2. 功能验收清单
3. 反幻觉验收清单
4. 当前未通过项
5. 建议修复优先级
6. 是否达到作品集 Demo 标准
```

---

# 14. 作品集包装 Prompt（Demo 成型后使用，不属于开发主线）

---

## Prompt 50：作品集展示材料整理

```text
请基于当前已实现的 Project Insight Copilot v0.2，整理作品集展示材料。

本次只读取以下文档：

1. 06_面试作品集包装版.md
2. 01_PRD_产品经理版.md
3. 03_Agent_Guardrail_AI实现版.md
4. 04_QA_测试验收版.md 中求职展示验收部分

本次不写产品代码，只整理展示材料。

请输出：

1. 项目一句话介绍。
2. 项目背景和用户痛点。
3. MVP 核心功能说明。
4. 三个最重要的产品亮点：
   - 资料健康度自检
   - Agent Guardrail
   - 调用链技术路线分层
5. 技术方案讲解：
   - RAG
   - 异步 AgentRun
   - 候选文件召回 + 长上下文
   - 引用和证据等级
6. 面试讲解稿。
7. 简历项目描述。
8. Demo 演示路线。
9. 面试官可能追问与回答。

禁止：

- 不要夸大成企业级成熟产品。
- 不要声称实现了 GraphRAG / AST。
- 不要声称 AI 100% 正确。
- 不要把风险与交接检查说成外包验收结论。

完成后输出：

1. 作品集文案
2. 简历描述
3. 面试讲解稿
4. Demo 演示脚本
5. 项目边界说明
```

---

# 15. 纠偏与修复类 Prompt（任意阶段可用）

---

## 补充 Prompt A：Agent 越界时的纠偏 Prompt

适用场景：agent 开始实现 Phase 2、乱扩展权限、乱加 GraphRAG、乱改架构时使用。

```text
你刚才的实现存在越界风险。请立即停止继续扩展，并重新对照 Project Insight Copilot v0.2 职能文档进行收敛。

请只读取：

1. 00_文档导航_给vibecoding_agent.md
2. 05_VibeCoding_任务拆解与执行顺序.md
3. 当前任务对应的职能文档

请检查你刚才是否做了以下越界行为：

1. 提前实现 Phase 2 功能。
2. 引入 GraphRAG / AST / tree-sitter。
3. 加入企业权限、多租户、支付、审计。
4. 修改了与当前任务无关的文件。
5. 让 AI 输出无引用强结论。
6. 把推断写成事实。
7. 把风险检查写成外包验收结论。

请输出：

1. 哪些内容越界。
2. 哪些文件需要回滚或收敛。
3. 如何恢复到当前阶段的最小可行实现。
4. 保留哪些必要改动。
5. 修正后的测试方式。

在我确认前，不要继续新增功能。
```

---

## 补充 Prompt B：实现后缺少测试时的补测 Prompt

```text
你刚才完成了实现，但测试说明不充分。请不要新增功能，只补充测试和验收。

请读取：

1. 04_QA_测试验收版.md
2. 当前功能对应的 PRD / TDD / Guardrail 文档

请完成：

1. 列出当前功能对应的验收标准。
2. 给出手动测试步骤。
3. 如果项目已有测试框架，补充自动化测试。
4. 如果没有测试框架，至少给出 curl / 页面操作 / 输入输出样例。
5. 检查是否存在 AI 幻觉、引用缺失、低健康度未提示等问题。
6. 输出测试结果。

禁止：

- 不要新增业务功能。
- 不要大规模重构。
- 不要跳到下一阶段。
```

---

## 补充 Prompt C：上下文过长时的阶段重置 Prompt

```text
当前对话上下文可能已经过长。请不要依赖之前的所有上下文，而是基于当前阶段相关职能文档重新校准任务。

请只读取：

1. 00_文档导航_给vibecoding_agent.md
2. 05_VibeCoding_任务拆解与执行顺序.md
3. 当前阶段相关职能文档

请完成：

1. 总结当前阶段目标。
2. 扫描当前代码实现状态。
3. 判断当前完成到哪一步。
4. 列出剩余最小任务。
5. 提出下一步只做一个小闭环的实现计划。

禁止：

- 不要重新设计架构。
- 不要回到总文档重读全部内容。
- 不要一次性继续实现多个阶段。
```

---

## 补充 Prompt D：实现过度复杂时的降级 Prompt

```text
当前实现看起来过度复杂。请按照 Project Insight Copilot v0.2 MVP 原则进行降级。

请只读取：

1. 05_VibeCoding_任务拆解与执行顺序.md
2. 当前模块对应的职能文档

请检查：

1. 是否用了超出 MVP 的技术。
2. 是否引入了不必要的抽象。
3. 是否提前实现了 Phase 2。
4. 是否一次性改动过多。
5. 是否导致当前阶段难以验收。

请输出：

1. 哪些实现可以保留。
2. 哪些实现应该删除或延后。
3. 降级后的最小可行方案。
4. 降级需要修改哪些文件。
5. 降级后的测试方式。

在完成降级前，不要继续新增功能。
```

---

## 补充 Prompt E：AI 输出疑似幻觉时的修复 Prompt

```text
当前 AI 输出存在疑似幻觉或引用不足问题。请只修复 Guardrail 和引用逻辑，不新增业务功能。

请读取：

1. 03_Agent_Guardrail_AI实现版.md
2. 04_QA_测试验收版.md 中 AI 可信度测试部分

请检查：

1. 是否编造了文件、类、方法、接口、数据库表或业务规则。
2. 是否把推断写成事实。
3. 是否缺少 citations。
4. 是否在资料不足时没有明确说明。
5. 是否低健康度时仍输出高置信结论。
6. 调用链是否没有文件和行号却标记为 Confirmed。

请修复：

1. Prompt 模板。
2. Citation Binder。
3. Guardrail Checker。
4. confidence_level / evidence_level 规则。
5. 前端展示中的事实 / 推断 / 未知分区。

完成后输出：

1. 修复文件列表
2. 幻觉风险来源
3. 修复策略
4. 测试问题
5. 测试结果
```

---


# 16. 与 05 文档的阶段映射索引

> 注意：本节不是新的执行顺序，只是为了方便从 `05_VibeCoding_任务拆解与执行顺序.md` 映射到本文档中的 Prompt。

| 05 文档阶段 | 阶段目标 | 对应 Prompt |
|---|---|---|
| 执行前总控 | 确认读取策略、仓库状态、当前阶段 | Prompt 0-2 |
| 第一阶段：基础框架与项目管理 | 搭建基础结构，完成创建项目闭环 | Prompt 3-10 |
| 第二阶段：文件导入与知识库 | 上传、解析、切片、Embedding、索引、检索 | Prompt 11-22 |
| 第三阶段：资料健康度自检 | 完成 Pre-flight Check 和低健康度提示 | Prompt 23-27 |
| 第四阶段：RAG 问答与 Guardrail | 完成可追溯问答、引用、反幻觉自检 | Prompt 28-34 |
| 第五阶段：异步 Agent 工作流 | 完成 AgentRun、全景地图、追问路线、风险交接 Agent | Prompt 35-41 |
| 第六阶段：调用链分析 MVP | 完成候选文件召回 + 长上下文 + 证据等级 | Prompt 42-45 |
| 第七阶段：反馈与效果评估 | 完成反馈、指标、最终 MVP 验收 | Prompt 46-49 |
| Demo 成型后 | 作品集与面试包装 | Prompt 50 |
| 任意阶段 | 越界纠偏、补测试、上下文重置、复杂度降级、幻觉修复 | 补充 Prompt A-E |

---

# 17. v0.5 相比 v0.4 的升级点

1. 明确本文档不是路线图，而是 Prompt 指令库。
2. 明确 `05_VibeCoding_任务拆解与执行顺序.md` 是执行顺序主控文档。
3. 增加“冲突处理原则”，避免 Prompt 文档覆盖 PRD / TDD / Guardrail / QA。
4. 把原来的“推荐执行顺序总览”改为“与 05 文档的阶段映射索引”。
5. 每条 Prompt 的完成标准中增加“当前对应 05 文档中的哪个阶段”。
6. 保留 v0.4 的细颗粒度 Prompt，但弱化其路线图属性。
7. 增加禁止项：不得用本文档覆盖 05 的阶段顺序，也不得覆盖其他事实源文档。

---

# 18. 使用建议

1. 每次先用 `05_VibeCoding_任务拆解与执行顺序.md` 判断当前阶段，再来本文档选 Prompt。
2. 每次只发一条 Prompt。
3. 每条 Prompt 完成后先验收，再进入下一条。
4. 涉及 AI 输出的任务，必须额外检查：引用、证据等级、不确定点、低健康度提示。
5. 涉及长任务的功能，必须走 AgentRun 异步机制。
6. 涉及调用链的功能，必须保守输出 Confirmed / Inferred / Unknown。
7. Demo 成型后，再使用 Prompt 50 做作品集包装。
8. 如果 agent 越界，立即使用补充 Prompt A 纠偏。
9. 如果 05 文档后续升级，本 Prompt 文档只需要更新阶段映射和相关 Prompt，不应该重新定义执行路线。
