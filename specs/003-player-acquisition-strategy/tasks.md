---
description: "球员获取策略任务清单"
---
# 任务：球员获取策略

**输入**：/specs/003-player-acquisition-strategy/ 中的设计文档
**前置条件**：plan.md（必需），spec.md（用户故事必需），research.md，data-model.md，contracts/

**测试**：本功能在 spec 和宪法中要求 TDD 与单元测试，已包含测试任务。

**组织方式**：任务按用户故事分组，以便独立实现和测试每个故事。

## 阶段 1：初始化（共享基础设施）

**目的**：项目初始化和基础结构搭建

- [X] T001 在 reports/.gitkeep 中创建报告输出标记
- [X] T002 在 run_acquisition.py 中创建获取策略 CLI 入口骨架

---

## 阶段 2：基础（阻塞性前置条件）

**目的**：核心基础设施，必须在**任何**用户故事实现前完成

- [X] T003 [P] 在 src/core/types.py 中定义获取决策类型
- [X] T004 [P] 在 src/utils/validation.py 中添加共享 CSV 模式验证器和错误帮助工具
- [X] T005 [P] 在 src/engine/output.py 中添加 StrategyReport 容器和 JSON 模式
- [X] T006 在 src/engine/inputs.py 中连接获取输入基础路径和演示选择

**检查点**：基础准备就绪 - 用户故事实现现在可以并行开始

---

## 阶段 3：用户故事 1 - 运行决策引擎生成球员获取策略（优先级：P1）🎯 MVP

**目标**：运行决策引擎，输出包含决策变量与影响的 JSON 结果

**独立测试**：运行 python run_acquisition.py --demo，输出 outputs/reports/acquisition_strategy.json

### 用户故事 1 的测试

- [X] T007 [P] [US1] 在 tests/unit/test_performance.py 中添加 PPS 权重和 expected_minutes 的单元测试
- [X] T008 [P] [US1] 在 tests/unit/test_finance.py 中添加收益链和终值的单元测试
- [X] T009 [P] [US1] 在 tests/unit/test_objective.py 中添加时间折现目标的单元测试
- [X] T010 [P] [US1] 在 tests/unit/test_constraints.py 中添加 CVaR 约束的单元测试
- [X] T011 [P] [US1] 在 tests/unit/test_dynamics.py 中添加 DRO 伤病系数和竞争力链的单元测试
- [X] T012 [P] [US1] 在 tests/unit/test_roster_transition.py 中添加阵容更新和续约逻辑的单元测试
- [X] T013 [P] [US1] 在 tests/integration/test_acquisition_demo.py 中添加演示获取运行的集成测试

### 用户故事 1 的实现

- [X] T014 [US1] 在 src/models/performance.py 中实现 PPS 权重、expected_minutes 使用率、球星分类和竞争力链
- [X] T015 [US1] 在 src/models/finance.py 中实现收益链 Eq.22-25 和 DCF 终值
- [X] T016 [US1] 在 src/models/dynamics.py 和 src/scenarios/ambiguity.py 中实现 DRO 伤病系数和模糊集
- [X] T017 [US1] 在 src/solver/objective.py 中实现时间折现目标累积
- [X] T018 [US1] 在 src/solver/constraints.py 中实现 CVaR 预算约束
- [X] T019 [US1] 在 src/utils/roster_transition.py 和 src/core/state.py 中实现交易/续约的阵容更新逻辑
- [X] T020 [US1] 在 src/data/loaders/csv_loader.py 中实现球员/财务/市场/员工/场馆的获取 CSV 加载器
- [X] T021 [US1] 在 src/engine/inputs.py 中连接 CSV 加载器和验证
- [X] T022 [US1] 在 src/engine/output.py 和 run_acquisition.py 中输出带影响的决策 JSON

**检查点**：用户故事 1 应可独立完整运行和测试

---

## 阶段 4：用户故事 2 - 查看决策报告 HTML（优先级：P2）

**目标**：生成静态 HTML 报告，展示决策摘要与关键影响

**独立测试**：打开 outputs/reports/acquisition_strategy.html，页面正确渲染各版块

### 用户故事 2 的测试

- [X] T023 [P] [US2] 在 tests/integration/test_report_html.py 中添加验证 HTML 报告版块的集成测试

### 用户故事 2 的实现

- [X] T024 [US2] 在 src/engine/report.py 中实现 HTML 报告渲染器（模板 + 表格 + SVG）
- [X] T025 [US2] 在 run_acquisition.py 和 src/engine/output.py 中连接 HTML 报告生成

**检查点**：用户故事 1 和 2 均可独立运行

---

## 阶段 5：用户故事 3 - 调整 Mock 数据格式并更新说明（优先级：P3）

**目标**：将 mock 数据调整为真实数据格式，并更新 README 说明

**独立测试**：运行 python run_acquisition.py --demo，mock 数据可正常解析；README 说明与字段一致

### 用户故事 3 的测试

- [X] T026 [P] [US3] 在 tests/unit/test_inputs_missing_fields.py 中添加 mock 数据字段一致性校验

### 用户故事 3 的实现

- [X] T027 [US3] 在 data/demo/ 中调整 mock CSV 字段为真实数据格式（对齐 roster/finance/market/staff/venue）
- [X] T028 [US3] 在 data/demo/README.md 中更新 mock 数据字段说明与示例
- [X] T029 [US3] 在 README.md 中更新 mock 数据使用说明与字段格式

**检查点**：mock 数据格式与 README 说明一致，可直接用于 demo 运行

---

## 阶段 6：打磨与跨领域问题

**目的**：影响多个用户故事的改进

- [X] T030 [P] 在 docs/formula-mapping.md 中更新完整变量链、Table 3 决策映射、触发逻辑与代码位置
- [X] T031 [P] 在 src/models/performance.py、src/models/finance.py、src/models/dynamics.py 中添加 @var/@formula 标记
- [X] T032 [P] 在 src/solver/objective.py、src/solver/constraints.py、src/scenarios/ambiguity.py、src/engine/output.py 中添加 @var/@formula 标记
- [X] T033 [P] 实现 scripts/check_formula_mapping.py
- [X] T034 运行快速入门验证并在 docs/test-results.md 中记录结果

---

## 依赖关系与执行顺序

### 阶段依赖

- 初始化（阶段 1）-&gt; 基础（阶段 2）
- 基础（阶段 2）-&gt; 用户故事（阶段 3+）
- 用户故事（阶段 3+）-&gt; 打磨（阶段 6）

### 用户故事依赖

- US1 仅依赖基础阶段
- US2 仅依赖基础阶段（读取 US1 的输出）
- US3 仅依赖基础阶段

### 并行机会

- 阶段内所有 [P] 任务可并行执行
- 基础阶段完成后，US1/US2/US3 可并行进行（如果人员充足）

---

## 并行示例：用户故事 1

- 契约和单元测试：T007、T008、T009、T010、T011、T012、T013
- 按文件划分的模型实现：T014、T015、T016、T017、T018、T019、T020

## 并行示例：用户故事 2

- T023 可与 T024 并行运行

## 并行示例：用户故事 3

- T026 可与 T027/T028 并行运行

---

## 实施策略

### 先 MVP（仅用户故事 1）

1. 完成阶段 1 和阶段 2
2. 实现并验证阶段 3（US1）
3. 停止并验证 JSON 输出 + 单元测试

### 增量交付

1. US1 -&gt; 验证
2. US2 -&gt; 验证 HTML
3. US3 -&gt; 验证真实数据处理
4. 打磨 -&gt; 最终确定公式映射和验证脚本
