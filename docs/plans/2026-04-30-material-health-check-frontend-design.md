# 资料健康度前端页面设计文档

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现资料健康度前端页面，展示健康度评分、文件覆盖度、任务适配度、缺失资料和系统建议。

**Architecture:** Next.js 13+ App Router，采用两栏网格布局，左侧展示总评分和操作按钮，右侧展示详细分析结果。

**Tech Stack:** Next.js 13+ (App Router), React, TypeScript, Tailwind CSS

---

## 1. 页面路由与结构

### 1.1 路由配置

```
页面路由：/projects/[projectId]/health-check

文件结构：
src/frontend/src/app/projects/[projectId]/health-check/page.tsx
```

### 1.2 页面布局

```
┌─────────────────────────────────────────────────────────────┐
│  顶部导航栏（与项目详情页保持一致）                            │
│  - 返回按钮 → /projects/[projectId]                          │
│  - 项目名称 + 类型标签                                        │
│  - 项目状态（活跃/已归档/已删除）                              │
├───────────────────────┬─────────────────────────────────────┤
│                       │                                     │
│  左侧栏（30%宽度）     │  右侧栏（70%宽度）                   │
│  sticky 定位           │  可滚动                              │
│                       │                                     │
│  ┌─────────────────┐  │  ┌─────────────────────────────┐  │
│  │ 总评分展示       │  │  │ 文件覆盖度展示               │  │
│  │ - 环形进度条     │  │  │ - 5种关键文件类型            │  │
│  │ - 分数（X/100）  │  │  │   README、PRD、接口文档、    │  │
│  │ - 分数区间标签    │  │  │   数据库说明、代码文件        │  │
│  │ - 产品提示文本    │  │  │ - 每种显示：存在状态+数量     │  │
│  └─────────────────┘  │  └─────────────────────────────┘  │
│                       │                                     │
│  ┌─────────────────┐  │  ┌─────────────────────────────┐  │
│  │ 重新检测按钮     │  │  │ 解析成功率展示               │  │
│  │ (主按钮)         │  │  │ - 百分比显示（86%）          │  │
│  └─────────────────┘  │  │ - 成功/失败文件数量           │  │
│                       │  └─────────────────────────────┘  │
│  ┌─────────────────┐  │                                     │
│  │ 返回资料导入页   │  │  ┌─────────────────────────────┐  │
│  │ (次要按钮)       │  │  │ 支持的分析任务               │  │
│  └─────────────────┘  │  │ - 标签列表（绿色背景）        │  │
│                       │  │ - 悬停显示提示信息            │  │
│                       │  └─────────────────────────────┘  │
│                       │                                     │
│                       │  ┌─────────────────────────────┐  │
│                       │  │ 高风险/不适合的分析任务       │  │
│                       │  │ - 标签列表（红色背景）        │  │
│                       │  │ - 悬停显示为什么不适合         │  │
│                       │  └─────────────────────────────┘  │
│                       │                                     │
│                       │  ┌─────────────────────────────┐  │
│                       │  │ 缺失资料列表                 │  │
│                       │  │ - 每种缺失类型+图标提示       │  │
│                       │  │ - 简短说明为什么需要           │  │
│                       │  └─────────────────────────────┘  │
│                       │                                     │
│                       │  ┌─────────────────────────────┐  │
│                       │  │ 系统建议                     │  │
│                       │  │ - 文本段落                   │  │
│                       │  │ - 可包含换行和格式化          │  │
│                       │  └─────────────────────────────┘  │
│                       │                                     │
└───────────────────────┴─────────────────────────────────────┘
```

---

## 2. 数据模型与类型定义

### 2.1 新增类型定义

```typescript
// ========================================
// 健康度报告相关类型
// ========================================

// 单个文件类型的覆盖情况
interface FileCoverageItem {
  exists: boolean;      // 该类型文件是否存在
  count: number;        // 该类型文件的数量
}

// 文件类型覆盖情况
interface FileCoverage {
  readme: FileCoverageItem;       // README 文件
  prd: FileCoverageItem;          // PRD/需求文档
  api_doc: FileCoverageItem;      // 接口文档
  database_doc: FileCoverageItem; // 数据库说明
  code_file: FileCoverageItem;    // 代码文件
}

// 健康度报告
interface HealthReport {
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
```

### 2.2 中文映射常量

```typescript
// ========================================
// 中文映射常量
// ========================================

// 任务类型映射（英文键 → 中文显示）
const TASK_LABELS: Record<string, string> = {
  project_overview: '项目全景地图',
  basic_module_summary: '模块梳理',
  risk_handover_check: '风险与交接检查',
  call_chain_analysis: '调用链分析',
  risk_analysis: '风险分析',
  database_analysis: '数据库分析',
};

// 缺失资料类型映射（英文键 → 中文显示）
const MATERIAL_LABELS: Record<string, string> = {
  readme: 'README 说明',
  prd: 'PRD/需求文档',
  api_doc: '接口文档',
  database_doc: '数据库说明',
  code_file: '代码文件',
};

// 分数区间配置
interface ScoreLevel {
  min: number;
  max: number;
  label: string;           // 等级标签（如：资料较完整）
  productHint: string;     // 产品提示文本
  colorClass: string;      // Tailwind 颜色类（文字）
  bgColorClass: string;    // Tailwind 颜色类（背景）
  borderColorClass: string; // Tailwind 颜色类（边框）
}

const SCORE_LEVELS: ScoreLevel[] = [
  {
    min: 80,
    max: 100,
    label: '资料较完整',
    productHint: '可以进行高可信分析',
    colorClass: 'text-green-600',
    bgColorClass: 'bg-green-50',
    borderColorClass: 'border-green-200',
  },
  {
    min: 60,
    max: 79,
    label: '资料基本可用',
    productHint: '可以继续，但部分结论可能需要验证',
    colorClass: 'text-yellow-600',
    bgColorClass: 'bg-yellow-50',
    borderColorClass: 'border-yellow-200',
  },
  {
    min: 40,
    max: 59,
    label: '资料不足',
    productHint: '建议补充关键资料后再生成',
    colorClass: 'text-orange-600',
    bgColorClass: 'bg-orange-50',
    borderColorClass: 'border-orange-200',
  },
  {
    min: 0,
    max: 39,
    label: '资料严重不足',
    productHint: '不建议生成结构化分析',
    colorClass: 'text-red-600',
    bgColorClass: 'bg-red-50',
    borderColorClass: 'border-red-200',
  },
];

// 辅助函数：根据分数获取等级信息
function getScoreLevel(score: number): ScoreLevel {
  for (const level of SCORE_LEVELS) {
    if (score >= level.min && score <= level.max) {
      return level;
    }
  }
  return SCORE_LEVELS[SCORE_LEVELS.length - 1]; // 默认最低等级
}
```

---

## 3. API 调用设计

### 3.1 新增 API 函数

```typescript
// ========================================
// 健康度检查 API
// ========================================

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
```

### 3.2 API 响应示例

```json
{
  "report_id": "550e8400-e29b-41d4-a716-446655440000",
  "project_id": "project-123",
  "health_score": 62,
  "parse_success_rate": 0.86,
  "file_coverage": {
    "readme": {"exists": true, "count": 1},
    "prd": {"exists": true, "count": 2},
    "api_doc": {"exists": false, "count": 0},
    "database_doc": {"exists": false, "count": 0},
    "code_file": {"exists": true, "count": 5}
  },
  "missing_materials": ["api_doc", "database_doc"],
  "supported_tasks": ["project_overview", "basic_module_summary"],
  "risky_tasks": ["call_chain_analysis", "database_analysis"],
  "recommendation": "当前资料支持项目背景理解和基础模块梳理，但缺少接口文档和数据库说明，不建议进行调用链分析和数据库结构分析。建议补充：数据库字典、核心接口文档。",
  "created_at": "2026-04-30T12:00:00Z"
}
```

---

## 4. 交互流程设计

### 4.1 页面加载流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Page as 健康度页面
    participant API as 后端 API
    participant DB as 数据库

    User->>Page: 进入页面 /projects/[id]/health-check
    Page->>API: GET /health-report/latest
    alt 有报告（200）
        API-->>Page: 返回 HealthReport
        Page->>User: 渲染报告内容
    else 无报告（404）
        API-->>Page: 返回 404 错误
        Page->>User: 显示空状态
        Note over User,Page: 显示"开始检测"按钮
    else 其他错误
        API-->>Page: 返回错误信息
        Page->>User: 显示错误提示
    end
```

### 4.2 重新检测流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Page as 健康度页面
    participant API as 后端 API
    participant DB as 数据库

    User->>Page: 点击"重新检测"按钮
    Page->>Page: 显示加载状态（按钮禁用+loading）
    Page->>API: POST /health-check
    alt 检测成功（201）
        API->>DB: 创建/更新报告
        API-->>Page: 返回最新 HealthReport
        Page->>Page: 更新报告数据
        Page->>User: 渲染最新报告内容
    else 检测失败
        API-->>Page: 返回错误信息
        Page->>Page: 恢复按钮状态
        Page->>User: 显示错误提示
    end
```

### 4.3 返回资料导入页流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Page as 健康度页面
    participant Router as Next.js Router

    User->>Page: 点击"返回资料导入页"按钮
    Page->>Router: push('/projects/[projectId]')
    Router-->>User: 跳转到项目详情页（资料导入页）
```

---

## 5. 组件设计

### 5.1 主页面组件结构

```typescript
// src/frontend/src/app/projects/[projectId]/health-check/page.tsx

"use client";

// 状态管理
const [project, setProject] = useState<Project | null>(null);
const [report, setReport] = useState<HealthReport | null>(null);
const [isLoading, setIsLoading] = useState(true);
const [isChecking, setIsChecking] = useState(false);
const [error, setError] = useState<string | null>(null);
const [hasReport, setHasReport] = useState(true);

// 主要函数
- loadProject(): 加载项目信息
- loadHealthReport(): 加载最新健康度报告
- handleReCheck(): 执行重新检测
- handleGoBack(): 返回资料导入页
```

### 5.2 子组件（内联实现）

```
页面组件内联实现的子组件：

1. ScoreRing - 环形进度条（显示总评分）
   - Props: score (number), colorClass (string)
   - 使用 SVG 绘制环形进度条

2. FileCoverageCard - 文件覆盖度卡片
   - Props: fileCoverage (FileCoverage)
   - 显示 5 种文件类型的存在状态和数量

3. ParseRateCard - 解析成功率卡片
   - Props: rate (number), totalFiles (number)
   - 显示解析成功率百分比和成功/失败数量

4. TaskList - 任务列表
   - Props: tasks (string[]), type ('supported' | 'risky')
   - 支持的任务用绿色标签，高风险用红色标签

5. MissingMaterialsList - 缺失资料列表
   - Props: materials (string[])
   - 显示缺失的文件类型和图标提示

6. RecommendationCard - 系统建议卡片
   - Props: recommendation (string | null)
   - 显示系统建议文本
```

### 5.3 空状态组件

```
空状态显示条件：
- 第一次进入页面，没有健康度报告（404）

空状态内容：
- 图标：带问号的文件图标
- 标题：暂无健康度报告
- 说明：点击下方按钮开始检测项目资料的健康度
- 按钮：开始检测（主按钮样式）
```

---

## 6. 实现文件清单

### 6.1 需修改的文件

| 文件路径 | 操作 | 说明 |
|---|---|---|
| `src/frontend/src/types/index.ts` | 修改 | 新增健康度相关类型定义 |
| `src/frontend/src/lib/api.ts` | 修改 | 新增健康度 API 函数 |
| `src/frontend/src/app/projects/[projectId]/health-check/page.tsx` | 新增 | 资料健康度页面主组件 |

### 6.2 类型定义新增内容

在 `src/frontend/src/types/index.ts` 中新增：

```typescript
// 健康度报告相关类型
interface FileCoverageItem {
  exists: boolean;
  count: number;
}

interface FileCoverage {
  readme: FileCoverageItem;
  prd: FileCoverageItem;
  api_doc: FileCoverageItem;
  database_doc: FileCoverageItem;
  code_file: FileCoverageItem;
}

interface HealthReport {
  report_id: string;
  project_id: string;
  health_score: number;
  parse_success_rate: number;
  file_coverage: FileCoverage;
  missing_materials: string[];
  supported_tasks: string[];
  risky_tasks: string[];
  recommendation: string | null;
  created_at: string;
}
```

### 6.3 API 函数新增内容

在 `src/frontend/src/lib/api.ts` 中新增：

```typescript
// 健康度检查 API
export async function getLatestHealthReport(
  projectId: string
): Promise<HealthReport>;

export async function performHealthCheck(
  projectId: string
): Promise<HealthReport>;
```

---

## 7. 设计约束与注意事项

### 7.1 禁止事项（严格遵守）

1. **禁止展示项目质量评级**
   - 不要添加任何类似"项目质量：A/B/C/D"的评级
   - 只展示健康度评分和分数区间说明

2. **禁止输出强验收结论**
   - 不要输出"验收通过/不通过"等结论性语句
   - 只输出风险提示、待验证问题、系统建议

3. **禁止实现 AI 自动修复资料**
   - 不要添加任何 AI 自动修复功能
   - 只提供"返回资料导入页补充资料"的入口

### 7.2 样式规范

1. **与现有页面保持一致**
   - 使用与项目详情页相同的 Tailwind 类名风格
   - 顶部导航栏样式完全一致
   - 卡片样式使用相同的 `bg-white rounded-lg border border-gray-200`

2. **颜色使用**
   - 主色：蓝色（`blue-600` 等）
   - 成功/支持：绿色（`green-600` 等）
   - 警告：黄色（`yellow-600` 等）
   - 风险：橙色（`orange-600` 等）
   - 严重：红色（`red-600` 等）

3. **响应式**
   - 桌面端：两栏布局（30% + 70%）
   - 移动端：单列布局（左侧栏在上，右侧栏在下）

---

## 8. 测试要点

### 8.1 功能测试

1. **页面加载**
   - [ ] 有报告时正常显示
   - [ ] 无报告时显示空状态
   - [ ] 项目不存在时显示错误

2. **重新检测**
   - [ ] 点击按钮显示加载状态
   - [ ] 检测成功后更新报告
   - [ ] 检测失败显示错误提示

3. **返回资料导入页**
   - [ ] 点击按钮正确跳转到项目详情页

4. **数据展示**
   - [ ] 总评分环形进度条正确显示
   - [ ] 分数区间标签颜色正确
   - [ ] 文件覆盖度状态正确
   - [ ] 解析成功率计算正确
   - [ ] 支持/风险任务标签颜色正确
   - [ ] 缺失资料列表显示正确
   - [ ] 系统建议文本正常显示

### 8.2 边界情况测试

1. **满分情况（100 分）**
   - [ ] 环形进度条满圈
   - [ ] 显示"资料较完整"标签

2. **零分情况（0 分）**
   - [ ] 环形进度条为空
   - [ ] 显示"资料严重不足"标签

3. **没有缺失资料**
   - [ ] 缺失资料列表区域隐藏或显示"无缺失资料"

4. **所有任务都支持**
   - [ ] 高风险任务区域隐藏或显示"所有任务都支持"

5. **解析成功率为 0%**
   - [ ] 显示解析成功率为 0%
   - [ ] 系统建议中包含解析失败提示

---

## 9. 完成后输出清单

### 9.1 修改文件列表

| 文件路径 | 操作 | 说明 |
|---|---|---|
| `src/frontend/src/types/index.ts` | 修改 | 新增 HealthReport 等类型定义 |
| `src/frontend/src/lib/api.ts` | 修改 | 新增健康度相关 API 函数 |
| `src/frontend/src/app/projects/[projectId]/health-check/page.tsx` | 新增 | 资料健康度页面 |

### 9.2 页面字段说明

| 字段 | 来源 | 说明 |
|---|---|---|
| 总评分 | `health_score` | 0-100 分，环形进度条显示 |
| 分数区间 | 计算得出 | 根据分数匹配 SCORE_LEVELS |
| 文件覆盖度 | `file_coverage` | 5 种文件类型的存在状态 |
| 解析成功率 | `parse_success_rate` | 0.0-1.0 转换为百分比 |
| 支持的任务 | `supported_tasks` | 绿色标签列表 |
| 高风险任务 | `risky_tasks` | 红色标签列表 |
| 缺失资料 | `missing_materials` | 带图标提示的列表 |
| 系统建议 | `recommendation` | 文本段落 |

### 9.3 调用 API

| API 端点 | 方法 | 调用时机 |
|---|---|---|
| `/api/projects/{projectId}` | GET | 页面加载时获取项目信息 |
| `/api/projects/{projectId}/health-report/latest` | GET | 页面加载时获取最新报告 |
| `/api/projects/{projectId}/health-check` | POST | 点击"重新检测"或"开始检测"时 |

### 9.4 交互说明

1. **页面进入**
   - 自动加载项目信息和最新健康度报告
   - 有报告则显示，无报告则显示空状态

2. **重新检测**
   - 点击按钮后禁用按钮并显示 loading
   - 调用 POST API 执行检测
   - 成功后更新报告数据，失败后显示错误

3. **返回资料导入页**
   - 使用 Next.js Router 跳转到 `/projects/[projectId]`

### 9.5 测试方式

1. **手动测试**
   - 启动前端开发服务器：`npm run dev`
   - 启动后端服务：`uvicorn app.main:app --reload`
   - 创建测试项目并上传文件
   - 访问 `/projects/[projectId]/health-check`

2. **API 测试**
   - 使用 Swagger UI：`http://localhost:8000/docs`
   - 先执行 POST `/health-check` 创建报告
   - 再使用 GET `/health-report/latest` 获取报告

3. **前端验证**
   - 验证所有数据字段正确显示
   - 验证按钮交互正常
   - 验证响应式布局（桌面端/移动端）

---

## 10. 实施计划

### 任务 1: 更新类型定义

**文件:** `src/frontend/src/types/index.ts`

**步骤:**
1. 读取现有文件内容
2. 添加健康度相关类型定义
3. 确保类型导出正确

### 任务 2: 更新 API 服务层

**文件:** `src/frontend/src/lib/api.ts`

**步骤:**
1. 读取现有文件内容
2. 添加 `getLatestHealthReport` 函数
3. 添加 `performHealthCheck` 函数
4. 导入新增的类型定义

### 任务 3: 创建健康度页面组件

**文件:** `src/frontend/src/app/projects/[projectId]/health-check/page.tsx`

**步骤:**
1. 创建页面文件基础结构
2. 添加状态管理（项目、报告、加载状态、错误状态）
3. 实现 `loadProject` 和 `loadHealthReport` 函数
4. 实现 `handleReCheck` 重新检测函数
5. 实现 `handleGoBack` 返回函数
6. 实现环形进度条组件 `ScoreRing`
7. 实现各卡片组件（文件覆盖度、解析成功率、任务列表、缺失资料、系统建议）
8. 实现空状态 UI
9. 实现错误状态 UI
10. 实现加载状态（骨架屏）

### 任务 4: 验证与测试

**步骤:**
1. 检查 TypeScript 类型错误
2. 启动前后端服务进行手动测试
3. 验证页面路由和导航
4. 验证数据展示和交互

---

**文档创建时间:** 2026-04-30
**文档版本:** v1.0
**对应 PRD 版本:** v0.2
