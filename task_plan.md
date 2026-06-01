# 追问路线 Question Roadmap Agent 实现计划

## 项目概述
实现追问路线 Agent，根据项目资料生成阶段化的追问问题列表，帮助用户系统性地了解项目。

## 目标
1. 实现 POST /api/projects/{project_id}/agents/question-roadmap API
2. 异步生成 5 个阶段的追问路线
3. 前端展示阶段化追问路线
4. 支持复制问题或发送到 AI 对话
5. 低健康度时提示结果仅供初步参考

## 阶段计划

### 阶段 1：后端 Agent 服务实现
- 创建 question_roadmap_agent_service.py
- 实现阶段化追问生成逻辑（5个阶段）
- 遵循 Guardrail 证据与不确定性要求
- 状态：in_progress

### 阶段 2：Agent 注册
- 在 agent_service.py 中注册 question_roadmap 执行器
- 状态：pending

### 阶段 3：前端类型定义
- 添加 QuestionRoadmapOutput 类型
- 添加类型验证函数
- 状态：pending

### 阶段 4：前端组件实现
- 创建 QuestionRoadmapResult 组件
- 实现 5 个阶段的展示
- 支持复制问题和发送到对话
- 状态：pending

### 阶段 5：页面集成
- 在分析任务页面添加追问路线任务卡片
- 添加低健康度警告
- 状态：pending

### 阶段 6：验证与测试
- 验证 API 调用
- 测试前端交互
- 状态：pending

## 技术约束
- 遵循现有 Agent 服务的架构模式
- 使用 RAGGenerationService 进行检索增强生成
- 遵循 Guardrail 规范（证据等级、可信度、不编造信息）
- 不生成自动代码修改任务
- 不生成与项目资料无关的泛泛问题
- 不跳过不确定点

## 文件清单

### 后端新增/修改
- src/backend/app/services/question_roadmap_agent_service.py (新增)
- src/backend/app/services/agent_service.py (修改)

### 前端新增/修改
- src/frontend/src/types/index.ts (修改)
- src/frontend/src/components/QuestionRoadmapResult.tsx (新增)
- src/frontend/src/app/projects/[projectId]/analysis/page.tsx (修改)
