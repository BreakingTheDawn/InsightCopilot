# Project Insight Copilot v0.2

AI 驱动的项目洞察助手，帮助开发者快速理解陌生代码库，降低交接和维护成本。

## 项目简介

Insight Copilot 是一个 AI 驱动的项目理解与交接助手，可以：

- 自动解析项目文档和代码文件
- 生成项目全景地图和模块说明
- 支持可追溯的 RAG 问答（引用来源 + 证据等级）
- 分析代码调用链（MVP 采用候选文件召回 + 长上下文模式）
- 提供资料健康度自检
- 生成追问路线和风险检查报告

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Next.js 16.2.7 / React / Tailwind CSS |
| 后端 | Python FastAPI |
| 数据库 | SQLite（可升级 PostgreSQL） |
| 向量库 | Chroma（可升级 Qdrant） |
| 大模型 | OpenAI / Claude / DeepSeek / 通义千问 |

## 项目结构

```
InsightCopilot/
├── src/                    # 源代码目录
│   ├── frontend/           # 前端项目 (Next.js)
│   └── backend/            # 后端项目 (FastAPI)
│
├── docs/                   # 文档目录
│   ├── 00_文档导航_给vibecoding_agent.md
│   ├── 01_PRD_产品经理版.md
│   ├── 02_TDD_开发实现版.md
│   ├── 03_Agent_Guardrail_AI实现版.md
│   ├── 04_QA_测试验收版.md
│   ├── 05_VibeCoding_任务拆解与执行顺序.md
│   └── 06_面试作品集包装版.md
│
├── .gitignore
├── README.md
└── .env.example
```

## 开发阶段

### 批次 1：项目基础与资料导入
- 第一阶段：基础框架与项目管理
- 第二阶段：文件导入与知识库

### 批次 2：资料健康度 + RAG 问答
- 第三阶段：资料健康度自检
- 第四阶段：RAG 问答与 Guardrail

### 批次 3：异步 Agent + 结构化结果页
- 第五阶段：异步 Agent 工作流

### 批次 4：调用链分析 MVP + 反馈评估
- 第六阶段：调用链分析 MVP
- 第七阶段：反馈与效果评估

## 快速开始

### 环境要求
- Node.js 18+
- Python 3.10+
- 大模型 API Key（OpenAI / Claude 等）

### 前端启动

```bash
cd src/frontend
npm install
npm run dev
```

### 后端启动

```bash
cd src/backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 环境变量配置

复制 `.env.example` 为 `.env` 并填入实际值：

```bash
cp .env.example .env
```

## 核心特性

### 1. 可追溯问答
- 每个 AI 回答都绑定引用来源
- 显示证据等级（strong/weak/insufficient）
- 标记不确定点，避免幻觉

### 2. 异步 Agent 任务
- 全景地图生成
- 追问路线规划
- 风险与交接检查
- 调用链分析

### 3. 资料健康度自检
- 文件类型覆盖度统计
- 解析成功率监控
- 任务适配度评估
- 缺失资料建议

### 4. 源码资料导入
- 文档格式：`.md`、`.txt`、`.pdf`、`.docx`
- 文本源码格式：`.py`、`.js`、`.ts`、`.tsx`、`.jsx`、`.json`、`.yaml`、`.yml`
- 源码文件按文本解析，可用于候选文件召回和调用链上下文组装
- 前端通过 `GET /api/files/upload-policy` 动态加载后端上传规则，规则不可用或文件超限时禁止进入待上传列表
- 后端按块写入上传内容，并拒绝路径片段、越界路径和超限文件
- 后端原子占用同名文件目标路径，并在请求级存储或数据库异常时清理孤立落盘文件

## 当前实现边界

- 全景地图、追问路线、风险与交接检查、调用链分析已接入异步 AgentRun。
- 模块梳理 `basic_module_summary` 尚无后端执行器，分析页会显示“暂未开放”并阻止无效请求。
- 调用链 MVP 已实现候选文件召回和长上下文组装，但尚未生成可靠的逐步调用链结论。
- AST 级调用关系提取和 GraphRAG 仍属于后续版本能力。

## 验证基线

截至 2026-06-02：

```text
frontend: npm run lint       PASS
frontend: npx tsc --noEmit   PASS
frontend: npm run build      PASS
frontend: npm test -- --runInBand
                            67 passed
backend:  pytest tests -q    255 passed, 1 warning
```

依赖审计仍有 2 个来自 Next.js 内置 PostCSS 的中风险项，详见 [技术债务记录](docs/技术债务记录.md)。

## 文档导航

| 文档 | 用途 |
|------|------|
| [00_文档导航_给vibecoding_agent.md](docs/00_文档导航_给vibecoding_agent.md) | 文档索引和读取策略 |
| [01_PRD_产品经理版.md](docs/01_PRD_产品经理版.md) | 产品需求和用户故事 |
| [02_TDD_开发实现版.md](docs/02_TDD_开发实现版.md) | 技术设计和 API 规范 |
| [03_Agent_Guardrail_AI实现版.md](docs/03_Agent_Guardrail_AI实现版.md) | AI 能力和反幻觉机制 |
| [04_QA_测试验收版.md](docs/04_QA_测试验收版.md) | 测试用例和验收标准 |
| [05_VibeCoding_任务拆解与执行顺序.md](docs/05_VibeCoding_任务拆解与执行顺序.md) | 开发阶段划分和执行顺序 |

## MVP 约束

1. 代码切片不做 AST 级解析，使用文件级/行级切片
2. 调用链分析采用"候选文件召回 + 长上下文组装"策略，可靠的逐步调用链生成仍待完善
3. 异步任务使用 FastAPI BackgroundTasks（后续可升级 Celery）
4. Phase 2 能力（GraphRAG、函数级切片等）不在 v0.2 实现

## 许可证

MIT License
