# Tasks: 公式实现对齐修复（后续功能计划）

**Input**: Design documents from `/specs/002-formula-alignment-fix/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: spec.md 定义 SC-001 至 SC-010，包含测试验证任务。

**Organization**: 任务按用户故事组织，确保每个故事可独立实现与测试。

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: 可并行执行（不同文件、无依赖）
- **[Story]**: 所属用户故事 (US1-US8)
- 描述中包含准确文件路径

---

## Phase 1: Setup（修订准备）

**Purpose**: 环境与文档确认

- [X] T001 确认在 `002-formula-alignment-fix` 分支上工作
- [X] T002 [P] 审查 contracts/roster-transition.md 的阵容变更契约
- [X] T003 [P] 审查 contracts/revenue-chain.md 的收入链路契约
- [X] T004 [P] 审查 contracts/dro-interface.md 的风险接口契约

---

## Phase 2: Foundational（阻塞性前置）

**Purpose**: 决策变量与状态结构扩展（所有故事依赖）

**⚠️ CRITICAL**: 必须先完成本阶段

- [X] T005 扩展 Decision 增加裁员/放弃合同变量在 src/core/types.py
- [X] T006 更新 Decision.to_vector()/from_vector()/vector_dim 在 src/core/types.py
- [X] T007 [P] 更新 build_decision_bounds() 增加裁员变量边界在 src/solver/constraints.py
- [X] T008 [P] 更新 fix_integer_solution() 处理裁员变量在 src/solver/bundle.py

**Checkpoint**: 新决策变量可被求解器处理

---

## Phase 3: User Story 1 - 收入链路符合论文公式 (Priority: P1) 🎯

**Goal**: 按论文 Eq.8–11/21–23 落地收入与需求弹性逻辑

**Independent Test**: TS_adj/Wins 变化导致 S_sat 与收入单调变化

### Tests for User Story 1

- [X] T009 [P] [US1] 更新 tests/unit/test_finance.py 覆盖价格弹性与市场饱和度影响

### Implementation for User Story 1

- [X] T010 [US1] 替换 compute_gate_revenue() 采用论文公式在 src/models/finance.py
- [X] T011 [US1] 替换 compute_merch_revenue() 采用论文公式在 src/models/finance.py
- [X] T012 [US1] 接入 f_demand 与 market_saturation 在 src/models/finance.py
- [X] T013 [US1] 贯通 demand_shock 到收入计算在 src/solver/objective.py
- [X] T014 [US1] 确认 compute_total_revenue() 使用 wins→S_sat 链路在 src/models/finance.py

**Checkpoint**: 收入与需求弹性符合论文链路

---

## Phase 4: User Story 4 - CVaR 预算硬约束 (Priority: P1) 🎯

**Goal**: CVaR 预算成为硬约束，违反即不可行

**Independent Test**: 高伤病场景触发 CVaR 违反并判定不可行

### Tests for User Story 4

- [X] T015 [P] [US4] 新增 CVaR 硬约束测试在 tests/unit/test_constraints.py

### Implementation for User Story 4

- [X] T016 [US4] 生成 durability_scenarios 矩阵在 src/scenarios/generator.py
- [X] T017 [US4] build_all_constraints() 调用 cvar_budget_constraint() 在 src/solver/constraints.py
- [X] T018 [US4] 将 cvar_budget 违反量纳入 violations 并参与 check_feasibility 在 src/solver/constraints.py
- [X] T019 [US4] CVXPY 求解器接入 build_cvar_budget_constraints_cvxpy() 在 src/solver/cvxpy_solver.py

**Checkpoint**: CVaR 预算违反即不可行

---

## Phase 5: User Story 7 - 阵容转移接入主流程 (Priority: P2)

**Goal**: 决策变量驱动阵容真实变化并写回状态

**Independent Test**: 引援/交易/裁员后阵容人数与薪资发生变化

### Tests for User Story 7

- [X] T020 [P] [US7] 新增阵容变更集成测试在 tests/unit/test_dynamics.py

### Implementation for User Story 7

- [X] T021 [US7] 新增裁员/放弃合同逻辑在 src/utils/roster_transition.py
- [X] T022 [US7] apply_all_roster_changes() 支持裁员在 src/utils/roster_transition.py
- [X] T023 [US7] 引擎 step 调用阵容转移并写回 roster 在 src/engine/engine.py
- [X] T024 [US7] 基线流程接入阵容转移在 src/baselines/greedy_win.py
- [X] T025 [US7] 基线流程接入阵容转移在 src/baselines/profit_first.py
- [X] T026 [US7] 基线流程接入阵容转移在 src/baselines/deterministic.py

**Checkpoint**: 主引擎与基线均能反映阵容变化

---

## Phase 6: User Story 8 - 裁员成本与工资帽影响 (Priority: P2)

**Goal**: 裁员按真实逻辑计入 dead money 并影响成本/工资帽

**Independent Test**: 裁员后 dead money 生效且影响工资帽与现金流

### Tests for User Story 8

- [X] T027 [P] [US8] 新增裁员成本测试在 tests/unit/test_finance.py

### Implementation for User Story 8

- [X] T028 [US8] 在 FinancialState 增加 dead_money 字段在 src/core/state.py
- [X] T029 [US8] 在 roster_transition 记录裁员产生的 dead money 在 src/utils/roster_transition.py
- [X] T030 [US8] compute_total_cost() 计入 dead money 在 src/models/finance.py
- [X] T031 [US8] 约束中使用更新后的薪资/成本在 src/solver/constraints.py

**Checkpoint**: 裁员成本被正确计入

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 文档与验证

- [X] T032 [P] 更新 specs/002-formula-alignment-fix/quickstart.md 的验证步骤
- [X] T033 [P] 更新 docs/formula-mapping.md 记录新增链路
- [ ] T034 运行 tests/unit/ 关键用例并记录结果到 docs/test-results.md

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) → Foundational (Phase 2) → US1/US4/US7/US8 → Polish

### User Story Dependencies

- US1 依赖 Phase 2
- US4 依赖 Phase 2 与 durability_scenarios
- US7 依赖 Phase 2
- US8 依赖 US7（裁员逻辑先落地）

### Parallel Execution Examples

- US1 并行：T010、T011、T012 在不同函数内并行修改
- US4 并行：T016 与 T015 并行，T017-T019 顺序执行
- US7 并行：T023 与 T024-T026 可并行（不同文件）

---

## Implementation Strategy

### MVP First

1. Phase 1 → Phase 2
2. 完成 US1（收入链路）
3. 完成 US4（CVaR 硬约束）
4. 完成 US7/US8（阵容与裁员）

### Incremental Delivery

1. 收入链路稳定 → 通过 SC-001
2. CVaR 硬约束生效 → 通过 SC-004
3. 阵容变更与裁员成本 → 通过 SC-007/SC-008
