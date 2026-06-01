# 资料健康度模块 QA 验收 - 发现记录

## 代码分析发现

### 1. 评分计算逻辑验证

#### 评分公式 (health_check_service.py:324-350)
```python
健康度评分 = (解析成功率 × 30% + 文件覆盖度 × 40% + 内容结构完整度 × 30%) × 100
```

**验证结果**: ✅ 符合预期

#### 关键文件类型定义 (health_check_service.py:27-53)
| 类型 | 匹配模式 |
|------|---------|
| readme | readme, readme.md, readme.txt |
| prd | prd, 需求, product, requirement, spec |
| api_doc | api, 接口, openapi, swagger, postman |
| database_doc | database, db, 数据库, schema, 字典 |
| code_file | .py, .js, .ts, .java, .go, .rs, .cpp, .c, .h, .cs, .php, .rb |

**验证结果**: ✅ 5种关键文件类型

#### 任务依赖定义 (health_check_service.py:57-78)
| 任务 | 所需文件 |
|------|---------|
| project_overview | readme, prd |
| basic_module_summary | readme, prd, api_doc |
| risk_handover_check | readme, prd, api_doc, code_file |
| call_chain_analysis | code_file, api_doc |

**验证结果**: ✅ 调用链分析需要 code_file + api_doc

---

### 2. 场景模拟分析

#### 场景 1: 只有 README.md (解析成功)
**输入**:
- 文件: README.md (1个文件)
- 解析状态: parsed (成功)
- 内容: 包含标题 (# Project Name)

**评分计算**:
```
解析成功率 = 1/1 = 1.0 → 1.0 × 30% = 0.3
文件覆盖度 = 1/5 = 0.2 → 0.2 × 40% = 0.08
内容结构:
  - has_title: true (有 #)
  - has_module: false (无模块关键词)
  - has_flow: false (无流程关键词)
  → score = 1/3 ≈ 0.333 → 0.333 × 30% = 0.1

总评分 = (0.3 + 0.08 + 0.1) × 100 = 48分
```

**预期结果** (PRD):
- 40-59分: 资料不足
- 健康度较低 ✓

**缺失资料提示**:
- prd (PRD/需求文档)
- api_doc (接口文档)
- database_doc (数据库说明)
- code_file (代码文件)

**支持的任务**:
- 无 (因为所有任务都需要至少2个文件类型)

**风险任务**:
- project_overview (需要 prd)
- basic_module_summary (需要 prd, api_doc)
- risk_handover_check (需要 prd, api_doc, code_file)
- call_chain_analysis (需要 code_file, api_doc)

**验证结果**: ✅ 符合预期 (48分 < 60分)

---

#### 场景 2: README + PRD + API 文档 (全部解析成功)
**输入**:
- 文件: README.md, PRD.md, API.md (3个文件)
- 解析状态: 全部 parsed
- 内容: 都包含标题、模块说明、流程说明

**评分计算**:
```
解析成功率 = 3/3 = 1.0 → 0.3
文件覆盖度 = 3/5 = 0.6 → 0.6 × 0.4 = 0.24
内容结构:
  - has_title: true
  - has_module: true
  - has_flow: true
  → score = 1.0 → 0.3

总评分 = (0.3 + 0.24 + 0.3) × 100 = 84分
```

**预期结果** (PRD):
- 80-100分: 资料较完整
- 健康度中等或较高 ✓

**缺失资料提示**:
- database_doc (数据库说明)
- code_file (代码文件)

**支持的任务**:
- project_overview (readme + prd ✓)
- basic_module_summary (readme + prd + api_doc ✓)

**风险任务**:
- risk_handover_check (缺少 code_file)
- call_chain_analysis (缺少 code_file)

**验证结果**: ✅ 符合预期 (84分 >= 60分)

---

#### 场景 3: 5个文件，2个解析失败
**输入**:
- 文件: README.md (parsed), PRD.md (parsed), API.md (failed), DB.md (parsed), code.py (failed)
- 总文件数: 5
- 解析成功: 3个

**评分计算**:
```
解析成功率 = 3/5 = 0.6 → 0.6 × 0.3 = 0.18
文件覆盖度 = 5/5 = 1.0 → 1.0 × 0.4 = 0.4
内容结构: 假设完整 → 0.3

总评分 = (0.18 + 0.4 + 0.3) × 100 = 88分
```

**问题发现**: ⚠️ 评分逻辑疑问

**分析**:
- 文件覆盖度只检查"文件是否存在"，不检查"是否解析成功"
- 所以即使 API.md 和 code.py 解析失败，文件覆盖度仍然是 5/5 = 1.0
- 解析成功率单独影响评分 (权重 30%)

**预期行为** (QA文档):
- "解析失败文件较多时，解析成功率降低，健康度下降"

**实际行为**:
- 解析成功率确实降低 (0.6)
- 但文件覆盖度仍然是 1.0
- 总评分: 88分 (仍然很高)

**对比场景**:
- 如果 0 个文件解析成功: 解析成功率 = 0 → 评分 = 40分
- 如果 1 个文件解析成功: 解析成功率 = 0.2 → 评分 = 46分
- 如果 2 个文件解析成功: 解析成功率 = 0.4 → 评分 = 52分
- 如果 3 个文件解析成功: 解析成功率 = 0.6 → 评分 = 58分 (如果文件覆盖度是 0/5)
- 如果 3 个文件解析成功: 解析成功率 = 0.6 → 评分 = 88分 (如果文件覆盖度是 5/5)

**结论**:
- 当前逻辑: 文件覆盖度和解析成功率是独立计算的
- 解析失败确实会降低健康度 (从 100分降到 88分)
- 但因为文件覆盖度权重较高 (40%)，所以即使部分解析失败，评分仍然可能较高

**验证结果**: ⚠️ 部分符合预期
- 解析成功率确实降低 ✓
- 健康度确实下降 (从 100 → 88) ✓
- 但下降幅度可能不够明显 (取决于预期)

---

#### 场景 4: 有 API 文档但无代码文件，尝试调用链分析
**输入**:
- 文件: README.md, PRD.md, API.md (无代码文件)

**任务适配度分析** (health_check_service.py:352-389):
```python
call_chain_analysis 需要: ["code_file", "api_doc"]
- api_doc: 存在 ✓
- code_file: 不存在 ✗
→ 标记为 risky_tasks
```

**支持的任务**:
- project_overview ✓
- basic_module_summary ✓

**风险任务**:
- risk_handover_check (缺少 code_file)
- call_chain_analysis (缺少 code_file)

**建议文本** (health_check_service.py:441-447):
```python
# 风险任务
if risky_tasks:
    parts.append(f"当前资料不足以可靠支持：调用链分析、风险与交接检查。")
```

**前端提示** (LowHealthWarningModal.tsx):
- 如果调用链分析在 risky_tasks 中，会在弹窗中显示
- 标签颜色: 红色背景 (bg-red-100 text-red-800)

**验证结果**: ✅ 符合预期
- 无代码文件时，调用链分析被标记为 risky_tasks ✓
- 建议文本会提示"不足以可靠支持" ✓
- 前端弹窗会显示红色标签 ✓

---

### 3. 弹窗逻辑验证

#### 弹窗触发条件 (LowHealthWarningModal.tsx:89-99)
```typescript
export function shouldShowWarning(
  healthScore: number | null | undefined,
  targetTask: string
): boolean {
  // 如果没有健康度数据，默认不拦截
  if (healthScore === null || healthScore === undefined) {
    return false;
  }
  // 健康度 < 60 且是需要拦截的任务
  return healthScore < 60 && isInterceptTask(targetTask);
}
```

#### 需要拦截的任务 (LowHealthWarningModal.tsx:29-33)
```typescript
const INTERCEPT_TASKS = [
  "project_overview",
  "risk_handover_check",
  "call_chain_analysis",
];
```

**注意**: `basic_module_summary` 不在拦截列表中！

#### PRD 要求 (01_PRD_产品经理版.md:363-365)
```
- 低资料健康度时必须提示风险
```

#### 当前实现分析:
| 任务 | 是否拦截 | 原因 |
|------|---------|------|
| project_overview | ✅ 是 | 在 INTERCEPT_TASKS 中 |
| risk_handover_check | ✅ 是 | 在 INTERCEPT_TASKS 中 |
| call_chain_analysis | ✅ 是 | 在 INTERCEPT_TASKS 中 |
| basic_module_summary | ❌ 否 | 不在 INTERCEPT_TASKS 中 |

**问题发现**: ⚠️ `basic_module_summary` 没有被拦截

**分析**:
- PRD 说"低资料健康度时必须提示风险"
- 但当前只拦截了 3 个任务
- `basic_module_summary` 虽然在代码中定义了任务，但没有在拦截列表中

**验证结果**: ⚠️ 部分符合预期
- 健康度 < 60 时会弹窗 ✓
- 但不是所有任务都被拦截 ✗

---

### 4. 报告读写验证

#### 保存报告 (health_check_service.py:510-535)
```python
async def create_report(self, result: HealthCheckResult) -> MaterialHealthReport:
    report = MaterialHealthReport(
        project_id=self.project_id,
        health_score=result.health_score,
        parse_success_rate=result.parse_success_rate,
        file_coverage=result.file_coverage,
        missing_materials=result.missing_materials,
        supported_tasks=result.supported_tasks,
        risky_tasks=result.risky_tasks,
        recommendation=result.recommendation
    )
    
    self.db.add(report)
    await self.db.commit()
    await self.db.refresh(report)
    
    return report
```

#### 读取报告 (health_check_service.py:558-580)
```python
async def get_latest_report(
    db: AsyncSession,
    project_id: str
) -> Optional[MaterialHealthReport]:
    query = (
        select(MaterialHealthReport)
        .where(MaterialHealthReport.project_id == project_id)
        .order_by(MaterialHealthReport.created_at.desc())
        .limit(1)
    )
    
    result = await db.execute(query)
    return result.scalar_one_or_none()
```

#### API 端点 (health_check.py):
| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/projects/{project_id}/health-check` | POST | 执行检查并创建报告 |
| `/api/projects/{project_id}/health-report/latest` | GET | 获取最新报告 |

#### 前端调用 (useHealthCheck.ts):
```typescript
// 加载报告
const loadHealthReport = useCallback(async () => {
    const report = await getLatestHealthReport(projectId);
    setHealthReport(report);
}, [projectId]);

// 执行检查 (在 page.tsx 中)
const handleReCheck = useCallback(async () => {
    const data = await performHealthCheck(projectId);
    setReport(data);
}, [projectId]);
```

**验证结果**: ✅ 符合预期
- 报告可以保存到数据库 ✓
- 报告可以从数据库读取 ✓
- API 端点完整 ✓
- 前端正确调用 ✓

---

## 问题汇总

### 问题 1: basic_module_summary 任务未被拦截
**位置**: `src/frontend/src/components/LowHealthWarningModal.tsx:29-33`
**状态**: ⚠️ 待确认
**描述**: `INTERCEPT_TASKS` 列表中不包含 `basic_module_summary`
**影响**: 当健康度 < 60 时，触发模块梳理任务不会弹窗提示

**需要确认**:
1. PRD 是否要求所有任务都拦截？
2. 还是只有部分高风险任务需要拦截？

### 问题 2: 文件覆盖度不考虑解析状态
**位置**: `src/backend/app/services/health_check_service.py:192-232`
**状态**: ⚠️ 设计问题
**描述**: `calculate_file_coverage` 只检查文件是否存在，不检查是否解析成功
**影响**: 即使文件解析失败，只要文件存在，文件覆盖度仍然算 100%

**当前逻辑**:
```
文件覆盖度 = 已覆盖的关键文件类型数 / 总关键文件类型数
解析成功率 = 已解析成功的文件数 / 总文件数
```

**可能的改进**:
- 选项 A: 文件覆盖度只计算"解析成功"的文件
- 选项 B: 保持当前逻辑，在建议中明确提示哪些文件解析失败
- 选项 C: 调整权重，增加解析成功率的权重

### 问题 3: 内容结构检测可能不够准确
**位置**: `src/backend/app/services/health_check_service.py:234-302`
**状态**: ⚠️ 待优化
**描述**: 内容结构检测基于关键词匹配，可能产生误判

**当前检测方式**:
- 标题: section_title 存在或内容包含 "#", "标题", "一、" 等
- 模块: 内容包含 "模块", "module", "功能" 等
- 流程: 内容包含 "流程", "flow", "调用链" 等

**问题**:
- 如果文档中有 "模块" 这个词但实际上没有模块说明 → 误判为有模块
- 如果文档结构很好但用了不同的词汇 → 误判为没有

**建议**:
- 这是 MVP 阶段的简化实现
- 后续可以考虑使用 NLP 或大模型来更准确地分析文档结构

---

## 评分合理性评估

### 当前评分模型
```
总分 = 解析成功率 × 30% + 文件覆盖度 × 40% + 内容结构完整度 × 30%
```

### 权重分析
| 维度 | 权重 | 合理性 |
|------|------|--------|
| 文件覆盖度 | 40% | ✅ 合理，文件类型是基础 |
| 解析成功率 | 30% | ⚠️ 可能偏低 |
| 内容结构 | 30% | ⚠️ 检测方式较简单 |

### 建议调整 (可选)
如果希望解析失败对评分影响更大：
```
方案 A: 增加解析成功率权重
总分 = 解析成功率 × 40% + 文件覆盖度 × 35% + 内容结构 × 25%

方案 B: 文件覆盖度只算解析成功的
文件覆盖度 = 解析成功的关键文件类型数 / 总关键文件类型数
```

### 当前方案的优点
1. 简单易懂，易于解释
2. 客观统计，不依赖大模型
3. 解析失败会在建议中明确提示

### 评估结论
**当前评分模型在 MVP 阶段是合理的**，原因：
1. 符合 PRD 中的评分区间定义
2. 解析失败确实会降低评分 (虽然幅度可能不够大)
3. 建议文本会补充说明哪些文件解析失败
4. 用户可以通过建议文本了解完整情况

---

## 弹窗符合 PRD 验证

### PRD 要求 (01_PRD_产品经理版.md:363-366)
```
验收标准：
- 有知识库时可以生成全景地图
- 无知识库时提示先上传资料
- 低资料健康度时必须提示风险
- 输出必须包含不确定信息区域
- 关键结论应尽量绑定引用来源
```

### PRD 评分建议 (01_PRD_产品经理版.md:296-302)
| 分数区间 | 含义 | 产品提示 |
|----------|------|---------|
| 80-100 | 资料较完整 | 可以进行高可信分析 |
| 60-79 | 资料基本可用 | 可以继续，但部分结论可能需要验证 |
| 40-59 | 资料不足 | 建议补充关键资料后再生成 |
| 0-39 | 资料严重不足 | 不建议生成结构化分析 |

### 当前实现
1. **阈值**: 健康度 < 60 时弹窗 ✅
2. **拦截任务**: project_overview, risk_handover_check, call_chain_analysis ⚠️
3. **弹窗内容**:
   - 显示当前健康度分数
   - 显示哪些任务可能低可信
   - 提供"继续生成（低可信）"按钮
   - 提供"返回补充资料"按钮
   - 说明继续生成的后果

### 验证结论
✅ **基本符合 PRD 要求**

需要确认的问题:
1. `basic_module_summary` 是否应该被拦截？
2. 弹窗中的"继续生成（低可信）"按钮文案是否符合预期？

---

## 发现的问题清单

| # | 问题 | 位置 | 严重程度 | 状态 |
|---|------|------|---------|------|
| 1 | basic_module_summary 任务未被弹窗拦截 | LowHealthWarningModal.tsx | 中 | 待确认 |
| 2 | 文件覆盖度不考虑解析状态 | health_check_service.py | 低 | 设计问题 |
| 3 | 内容结构检测基于关键词匹配 | health_check_service.py | 低 | 待优化 |

---

## 测试用例设计

### 测试用例 1: 只有 README
**输入**:
- 项目: test-project-1
- 文件: README.md (内容: "# Test Project\n这是一个测试项目")
- 解析状态: parsed

**预期输出**:
- 健康度评分: ~48分 (40-59区间)
- 缺失资料: prd, api_doc, database_doc, code_file
- 支持的任务: 无
- 风险任务: 全部 4 个任务
- 建议: "当前资料不足，建议补充关键资料..."

### 测试用例 2: README + PRD + API 文档
**输入**:
- 项目: test-project-2
- 文件: 
  - README.md (有标题、模块、流程)
  - PRD.md (有标题、模块、流程)
  - API.md (有标题、模块、流程)
- 解析状态: 全部 parsed

**预期输出**:
- 健康度评分: 84分 (80-100区间)
- 缺失资料: database_doc, code_file
- 支持的任务: project_overview, basic_module_summary
- 风险任务: risk_handover_check, call_chain_analysis
- 建议: "当前资料较完整，可以进行高可信分析..."

### 测试用例 3: 部分文件解析失败
**输入**:
- 项目: test-project-3
- 文件:
  - README.md (parsed)
  - PRD.md (parsed)
  - API.md (failed, error_message: "格式错误")
  - DB.md (parsed)
  - code.py (failed, error_message: "无法解析")

**预期输出**:
- 解析成功率: 60%
- 建议中包含: "部分文件解析失败（成功率 60%），可能影响分析结果的完整性"
- 健康度评分: 应该比全部成功时低

### 测试用例 4: 弹窗触发
**前置条件**:
- 项目健康度: 48分 (< 60)

**操作**:
- 点击"生成项目全景地图"

**预期输出**:
- 弹出 LowHealthWarningModal
- 显示当前健康度: 48/100
- 显示风险任务列表
- 有"继续生成（低可信）"和"返回补充资料"按钮

### 测试用例 5: 报告保存和读取
**操作**:
1. 调用 POST /api/projects/{id}/health-check
2. 调用 GET /api/projects/{id}/health-report/latest

**预期输出**:
1. POST 返回完整的健康度报告
2. GET 返回相同的报告数据
3. 两次返回的 report_id 相同
4. created_at 字段有值
