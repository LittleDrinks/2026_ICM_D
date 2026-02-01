# Tasks: NYK-ADMS 决策引擎 1:1 完美实现（修订）

**Input**: Design documents from `specs/001-nyk-adms-model/`  
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/formula-mapping.md ✅

**Tests**: 包含单元测试和集成测试，验证公式正确性与整体合理性。

**Organization**: 按用户故事组织，确保每个故事可独立实现与测试。

---

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: 可并行执行（不同文件、无依赖）
- **[US?]**: 对应 User Story 编号
- 描述必须包含明确文件路径

---

## Phase 1: Setup（修订准备）

**Purpose**: 为 1:1 修订实现提供配置与接口基础

- [X] T001 更新求解器与算法配置项到 data/config/defaults.yaml 与 src/engine/inputs.py
- [X] T002 [P] 新增 CVXPY/HiGHS 求解封装接口在 src/solver/cvxpy_solver.py
- [X] T003 [P] 扩展约束与对偶数据结构在 src/solver/constraints.py
- [X] T004 [P] 扩展输出诊断字段在 src/engine/output.py 与 src/engine/engine.py

---

## Phase 2: Foundational（阻塞性前置）

**Purpose**: 核心求解与约束基础设施（所有 User Story 依赖）

**⚠️ CRITICAL**: Phase 3+ 的所有任务都依赖本阶段完成

- [X] T005 实现 CVXPY 目标函数表达式构建在 src/solver/objective.py
- [X] T006 [P] 实现 CVaR 预算主/辅约束的 CVXPY 表达式在 src/solver/constraints.py
- [X] T007 [P] 实现流动性/DSCR/阵容/工资帽/硬上限约束的 CVXPY 表达式在 src/solver/constraints.py
- [X] T008 实现 DRO 最坏期望接口与模糊集校验在 src/scenarios/ambiguity.py
- [X] T009 [P] 更新场景生成接口以支持 DRO 参数在 src/scenarios/generator.py

**Checkpoint**: 具备 CVXPY 目标与约束建模能力，DRO/CVaR 接口可调用

---

## Phase 3: User Story 1 - 年度行动计划输出 (Priority: P1) 🎯 MVP

**Goal**: 输出 6 个模块决策 + CVaR 激活率与 $\lambda_{\text{CVaR}}$

**Independent Test**: 运行引擎后输出包含 6 模块决策值与风险诊断字段

### Tests for User Story 1

- [X] T010 [P] [US1] 更新 tests/integration/test_engine.py 覆盖 CVaR 激活率与 $\lambda_{\text{CVaR}}$

### Implementation for User Story 1

- [X] T011 [US1] 更新 src/engine/output.py 增加 CVaR 诊断与格式化输出
- [X] T012 [US1] 更新 src/engine/engine.py 将求解器诊断写入 SolverResult/Year1ActionPlan

**Checkpoint**: 年度行动计划可独立输出并包含风险诊断字段

---

## Phase 4: User Story 2 - 滚动窗口月度重优化 (Priority: P1)

**Goal**: 月度滚动优化使用严格状态更新方程

**Independent Test**: 连续两个月更新，状态变量按 Eq. 5–12 更新

### Tests for User Story 2

- [X] T013 [P] [US2] 更新 tests/integration/test_engine.py 验证滚动状态更新链

### Implementation for User Story 2

- [X] T014 [US2] 替换 src/models/dynamics.py 中占位符更新逻辑为论文公式实现
- [X] T015 [US2] 更新 src/engine/engine.py 的 step 流程使用修订后的状态更新

**Checkpoint**: 滚动优化可按论文状态方程稳定运行

---

## Phase 5: User Story 3 - DRO 分布鲁棒优化 (Priority: P1)

**Goal**: 模糊集与最坏期望进入求解流程

**Independent Test**: DRO 解与确定性消融存在可测差异

### Tests for User Story 3

- [X] T016 [P] [US3] 新增 tests/unit/test_ambiguity.py 覆盖最坏期望与矩约束

### Implementation for User Story 3

- [X] T017 [US3] 实现 src/scenarios/ambiguity.py::MomentAmbiguitySet.worst_case_expectation
- [X] T018 [US3] 更新 src/models/performance.py::compute_injury_dro 接入模糊集
- [X] T019 [US3] 更新 src/solver/objective.py 将 DRO 内层最坏期望接入目标

**Checkpoint**: DRO 内层最坏期望参与优化

---

## Phase 6: User Story 4 - CVaR 尾部风险预算控制 (Priority: P1)

**Goal**: CVaR 预算约束作为硬约束，输出影子价格

**Independent Test**: 高伤病场景下 CVaR 激活率与 $\lambda_{\text{CVaR}}$ 可被观测

### Tests for User Story 4

- [X] T020 [P] [US4] 更新 tests/unit/test_constraints.py 覆盖 CVaR 预算硬约束

### Implementation for User Story 4

- [X] T021 [US4] 实现 src/solver/constraints.py 的 CVaR 预算约束与对偶变量提取
- [X] T022 [US4] 更新 src/solver/objective.py 移除将 CVaR 作为目标项的近似
- [X] T023 [US4] 更新 src/engine/engine.py 计算并输出 $\lambda_{\text{CVaR}}$ 与激活率

**Checkpoint**: CVaR 预算约束生效且输出符合论文要求

---

## Phase 7: User Story 5 - Proximal Bundle Method 求解算法 (Priority: P2)

**Goal**: 实现真实 Bundle 主 QP、Lagrangian 松弛与子问题分解

**Independent Test**: 迭代收敛且 $\|\mathbf{d}_k\| < \epsilon$

### Tests for User Story 5

- [X] T024 [P] [US5] 更新 tests/unit/test_bundle.py 覆盖主 QP 与对偶更新

### Implementation for User Story 5

- [X] T025 [US5] 实现 src/solver/bundle.py 的 Lagrangian 松弛与对偶变量结构
- [X] T026 [US5] 实现 src/solver/bundle.py 的 Bundle 主 QP（CVXPY+HiGHS）
- [X] T027 [US5] 实现 src/solver/bundle.py 的子问题分解与切割平面更新
- [X] T028 [US5] 实现 src/solver/bundle.py 的可行性泵与整数修复流程

**Checkpoint**: Proximal Bundle Method 可按论文步骤运行

---

## Phase 8: User Story 6 - 权重 w 内生校准 (Priority: P2)

**Goal**: 网格搜索 $w^*$ 使用完整 RH-SMIP 求解器

**Independent Test**: 返回满足竞争力约束的最小 $w$

### Tests for User Story 6

- [X] T029 [P] [US6] 更新 tests/unit/test_calibration.py 覆盖完整求解器调用

### Implementation for User Story 6

- [X] T030 [US6] 更新 src/solver/calibration.py 以 CVXPY 求解器评估 $w$

**Checkpoint**: $w^*$ 校准使用完整求解器输出

---

## Phase 9: User Story 7 - 基线对比实验 (Priority: P2)

**Goal**: 基线与主模型统一输出 M1/M2/M3 与 $\lambda_{\text{CVaR}}$

**Independent Test**: 同输入下输出包含 M1/M2/M3 与风险诊断

### Tests for User Story 7

- [X] T031 [P] [US7] 更新 tests/integration/test_baselines.py 覆盖 M3 与 $\lambda_{\text{CVaR}}$

### Implementation for User Story 7

- [X] T032 [US7] 更新 src/baselines/metrics.py 输出 CVaR 激活率与 $\lambda_{\text{CVaR}}$
- [X] T033 [US7] 更新 src/baselines/comparison.py 统一打印与报告字段

**Checkpoint**: 基线对比输出满足论文指标

---

## Phase 10: User Story 8 - 完整输入参数加载 (Priority: P2)

**Goal**: Table A1 输入参数完整校验

**Independent Test**: 缺失参数时阻断求解并给出提示

### Tests for User Story 8

- [X] T034 [P] [US8] 更新 tests/unit/test_inputs.py 覆盖缺失参数校验

### Implementation for User Story 8

- [X] T035 [US8] 更新 src/engine/inputs.py 补齐 Table A1 参数加载与校验

**Checkpoint**: 输入参数完整性可验证

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: 全局一致性与交付验证

- [X] T036 [P] 更新 specs/001-nyk-adms-model/contracts/formula-mapping.md 补齐行号与状态
- [X] T037 [P] 更新 docs/formula-mapping.md 与 specs 映射一致
- [X] T038 [P] 更新 specs/001-nyk-adms-model/quickstart.md 的修订运行步骤
- [X] T039 运行 pytest tests/ -v 并记录结果到 docs/（新增）
- [X] T040 运行性能基准脚本并记录 SC-001 结果到 docs/（新增）
- [X] T041 [P] 新增公式注释一致性扫描或清单核验任务（对应 FR-J01）

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) → Foundational (Phase 2) → P1 User Stories (Phase 3–6) → P2 User Stories (Phase 7–10) → Polish (Phase 11)

### User Story Dependencies

- US1/US2/US3/US4 依赖 Foundational
- US5 依赖 US3/US4 的约束与目标接口
- US6 依赖 US5 求解器完成
- US7 依赖 US1 与 US4 的输出字段
- US8 可并行于 US5–US7，但需在最终交付前完成

---

## Parallel Example: User Story 3

- [ ] T016 [P] [US3] 新增 tests/unit/test_ambiguity.py 覆盖最坏期望与矩约束
- [ ] T017 [US3] 实现 src/scenarios/ambiguity.py::MomentAmbiguitySet.worst_case_expectation
- [ ] T018 [US3] 更新 src/models/performance.py::compute_injury_dro 接入模糊集

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. 完成 Phase 1–2（求解器/约束基础）
2. 完成 US1 输出与诊断字段
3. 独立验证 US1

### Incremental Delivery

1. 完成 US2–US4（滚动/DRO/CVaR）
2. 完成 US5–US6（Bundle + w*）
3. 完成 US7–US8（基线/输入）
4. 最终 Polish