# Tasks: 公式实现对齐修复

**Input**: Design documents from `/specs/002-formula-alignment-fix/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅

**Tests**: 本功能在 spec.md 中定义了 SC-001 至 SC-010 成功标准，包含测试验证任务。

**Organization**: 任务按用户故事组织，每个故事可独立实现和测试。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行执行（不同文件，无依赖）
- **[Story]**: 所属用户故事 (US1-US8)
- 描述中包含准确的文件路径

---

## Phase 1: Setup (项目初始化)

**Purpose**: 分支确认和依赖验证

- [X] T001 确认在 `002-formula-alignment-fix` 分支上工作
- [X] T002 [P] 运行 `pytest tests/` 验证现有测试基线
- [X] T003 [P] 审查 contracts/ 目录中的 API 契约文档

---

## Phase 2: Foundational (阻塞性前置任务)

**Purpose**: 数据模型扩展 - 所有用户故事都依赖这些变更

**⚠️ CRITICAL**: 用户故事实现前必须完成此阶段

- [X] T004 [P] 扩展 PlayerState 增加 7 个 Optional 属性字段在 src/core/state.py (FR-B01)
- [X] T005 [P] 扩展 PlayerState 增加 expected_minutes 字段在 src/core/state.py (FR-B03)
- [X] T006 [P] 扩展 ContractDecision 增加 extension_targets 字段在 src/core/types.py (FR-C05)
- [X] T007 [P] 扩展 EngineConfig 增加 DRO 参数在 src/engine/engine.py
- [X] T008 更新数据加载器支持新属性字段在 src/data/loaders/nba_salaries.py

**Checkpoint**: 数据模型扩展完成，用户故事实现可开始

---

## Phase 3: User Story 1 - 收入计算正确使用饱和度链路 (Priority: P1) 🎯

**Goal**: 确保收入计算 (Eq.25) 正确使用从胜场数经过饱和度函数得到的 S_sat

**Independent Test**: 给定固定 TS_adj，验证 Wins → S_sat → Revenue 链路正确计算

### Implementation for User Story 1

- [X] T009 [US1] 修改 compute_total_revenue() 使 wins 参数必需在 src/models/finance.py (FR-A01)
- [X] T010 [US1] 在 compute_total_revenue() 内部调用 compute_saturation(wins) 在 src/models/finance.py
- [X] T011 [US1] 移除 s_sat 参数，统一从 wins 计算在 src/models/finance.py
- [X] T012 [US1] 更新 engine.py 中所有 compute_total_revenue 调用传入 wins (FR-A02)
- [X] T013 [US1] 更新 objective.py 中所有 compute_total_revenue 调用传入 wins (FR-A02)
- [X] T014 [US1] 添加收入链路单调性测试在 tests/unit/test_finance.py (SC-001)

**Checkpoint**: 收入链路修复完成，可独立验证

---

## Phase 4: User Story 2 - 目标函数正确实现时域累积和终端价值 (Priority: P1) 🎯

**Goal**: 目标函数 (Eq.30) 正确实现多期累积和终端价值

**Independent Test**: 运行 12 个月优化，验证目标值等于折现累积利润加终端价值

### Implementation for User Story 2

- [X] T015 [US2] 实现 compute_cumulative_objective() 多期累积函数在 src/solver/objective.py (FR-A03)
- [X] T016 [US2] 修复 compute_objective() 调用累积逻辑在 src/solver/objective.py
- [X] T017 [US2] 实现 compute_terminal_value_npv() 使用球员 NPV 求和在 src/models/finance.py (FR-A04, FR-B05)
- [X] T018 [US2] 修复终端价值折现因子计算在 src/solver/objective.py
- [X] T019 [US2] 添加目标函数累积测试在 tests/unit/test_objective.py (SC-002)

**Checkpoint**: 目标函数修复完成，可独立验证

---

## Phase 5: User Story 3 - DRO 框架正确接入引擎 (Priority: P1) 🎯

**Goal**: DRO 伤病系数 (Eq.17) 正确使用矩基模糊集计算最坏情况期望

**Independent Test**: 对比有无 DRO 的伤病系数差异，验证 DRO 产生更保守的结果

### Implementation for User Story 3

- [X] T020 [US3] 在 NYKADMSEngine.__init__() 创建 MomentAmbiguitySet 在 src/engine/engine.py (FR-A07)
- [X] T021 [US3] 修改 _compute_performance() 传递 ambiguity_set 到 compute_injury_dro() 在 src/engine/engine.py
- [X] T022 [US3] 更新 compute_scenario_profit() 传递 ambiguity_set 在 src/solver/objective.py
- [X] T023 [US3] 更新 compute_scenario_perf() 传递 ambiguity_set 在 src/solver/objective.py
- [X] T024 [US3] 添加 DRO 保守性测试在 tests/unit/test_performance.py (SC-003)

**Checkpoint**: DRO 接入完成，可独立验证

---

## Phase 6: User Story 4 - CVaR 预算约束正确接入求解器 (Priority: P1) 🎯

**Goal**: CVaR 预算约束 (Eq.32-33) 被正确构建并添加到优化问题中

**Independent Test**: 验证在高伤病场景下 CVaR 约束被激活并限制决策空间

### Implementation for User Story 4

- [ ] T025 [US4] 在 build_all_constraints() 调用 cvar_budget_constraint() 在 src/solver/constraints.py (FR-A05)
- [ ] T026 [US4] 添加场景耐久性矩阵生成方法在 src/scenarios/generator.py
- [ ] T027 [US4] 在 cvxpy_solver.py 添加 CVaR 约束到问题在 src/solver/cvxpy_solver.py (FR-A06)
- [ ] T028 [US4] 实现对偶变量提取返回 λ_CVaR 在 src/solver/constraints.py
- [ ] T029 [US4] 更新 SolverResult 记录 CVaR 诊断信息在 src/solver/objective.py
- [ ] T030 [US4] 添加 CVaR 约束激活测试在 tests/unit/test_constraints.py (SC-004)

**Checkpoint**: CVaR 约束接入完成，可独立验证

---

## Phase 7: User Story 5 - 竞争力约束使用完整计算链路 (Priority: P1) 🎯

**Goal**: 竞争力约束 S_sat >= S_min 使用完整的计算链路

**Independent Test**: 验证改变 DRO 伤病系数或教练效应会影响竞争力计算结果

### Implementation for User Story 5

- [ ] T031 [US5] 修改 build_all_constraints() 使用完整链路计算竞争力在 src/solver/constraints.py (FR-A08)
- [ ] T032 [US5] 移除 injury_dro=1.0 硬编码，传入实际计算值在 src/solver/constraints.py
- [ ] T033 [US5] 移除 staff_effect=1.0 硬编码，传入实际计算值在 src/solver/constraints.py
- [ ] T034 [US5] 添加 ambiguity_set 参数到 build_all_constraints() 签名
- [ ] T035 [US5] 添加竞争力链路测试在 tests/unit/test_constraints.py (SC-005)

**Checkpoint**: 竞争力链路修复完成，可独立验证

---

## Phase 8: User Story 6 - PPS 使用 Table 1 输入参数 (Priority: P2)

**Goal**: PPS 计算 (Eq.13) 使用从输入加载的 7 个属性和权重

**Independent Test**: 验证修改输入属性值直接影响 PPS 计算结果

### Implementation for User Story 6

- [ ] T036 [US6] 修改 compute_pps() 优先使用球员属性字段在 src/models/performance.py (FR-B02)
- [ ] T037 [US6] 实现属性缺失回退逻辑并记录警告在 src/models/performance.py
- [ ] T038 [US6] 修改 compute_ts_raw() 优先使用 expected_minutes 字段在 src/models/performance.py (FR-B04)
- [ ] T039 [US6] 实现 expected_minutes 缺失回退到薪资启发式在 src/models/performance.py
- [ ] T040 [US6] 添加 PPS 属性测试在 tests/unit/test_performance.py (SC-006)

**Checkpoint**: PPS 参数化修复完成，可独立验证

---

## Phase 9: User Story 7 - 阵容转移规则正确实现 (Priority: P2)

**Goal**: 决策变量（交易、引援、续约）能够实际更新阵容和薪资

**Independent Test**: 执行引援决策后验证阵容增加新球员

### Implementation for User Story 7

- [ ] T041 [P] [US7] 创建 RosterTransition 类在 src/utils/roster_transition.py (FR-C01)
- [ ] T042 [P] [US7] 创建 PlayerGenerator 类在 src/utils/roster_transition.py (FR-C07)
- [ ] T043 [US7] 实现 apply_acquisition() 方法在 src/utils/roster_transition.py (FR-C02)
- [ ] T044 [US7] 实现 apply_trade() 方法在 src/utils/roster_transition.py (FR-C03)
- [ ] T045 [US7] 实现 apply_minimum_signing() 方法在 src/utils/roster_transition.py
- [ ] T046 [US7] 在 step_state() 调用阵容转移函数在 src/models/dynamics.py (FR-C06)
- [ ] T047 [US7] 添加阵容转移测试在 tests/unit/test_dynamics.py (SC-007)

**Checkpoint**: 阵容转移实现完成，可独立验证

---

## Phase 10: User Story 8 - 续约逻辑正确生效 (Priority: P2)

**Goal**: 续约决策 y_ext 能够正确延长目标球员的合同年限

**Independent Test**: 对即将到期的球员执行续约，验证合同年限延长

### Implementation for User Story 8

- [ ] T048 [US8] 实现 apply_contract_extension() 方法在 src/utils/roster_transition.py (FR-C04)
- [ ] T049 [US8] 修复 step_state() 中 `player_id in []` 断裂逻辑在 src/models/dynamics.py
- [ ] T050 [US8] 使用 decision.contract.extension_targets 替换空列表在 src/models/dynamics.py
- [ ] T051 [US8] 添加续约逻辑测试在 tests/unit/test_dynamics.py (SC-008)

**Checkpoint**: 续约逻辑修复完成，可独立验证

---

## Phase 11: 求解算法完善 (Priority: P3)

**Goal**: Bundle Method 调用可行性恢复函数

### Implementation

- [ ] T052 [P] 在 ProximalBundleMethod.solve() 调用 fix_integer_solution() 在 src/solver/bundle.py (FR-D02)
- [ ] T053 [P] 添加 config.fix_integers 配置开关在 src/solver/bundle.py (FR-D01)
- [ ] T054 添加可行性恢复测试在 tests/unit/test_bundle.py

---

## Phase 12: 抽象函数参数化 (Priority: P3)

**Goal**: 抽象函数可通过配置替换

### Implementation

- [ ] T055 [P] 创建函数注册模块在 src/models/functions.py (FR-E01)
- [ ] T056 [P] 实现 register_function() 和 get_function() 在 src/models/functions.py (FR-E02)
- [ ] T057 定义默认函数 default_f_gate, default_f_merc, default_f_perf 在 src/models/functions.py
- [ ] T058 在 finance.py 中使用 get_function() 获取收入函数

---

## Phase 13: Polish & 集成验证

**Purpose**: 跨故事改进和最终验证

- [ ] T059 [P] 运行所有单元测试 `pytest tests/unit/` (SC-009)
- [ ] T060 [P] 运行所有集成测试 `pytest tests/integration/` (SC-010)
- [ ] T061 运行 quickstart.md 验证步骤
- [ ] T062 [P] 更新 docs/formula-mapping.md 公式映射文档
- [ ] T063 代码清理：移除调试代码和未使用导入
- [ ] T064 提交 PR 并附加阅读清单完成证明

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup)
    ↓
Phase 2 (Foundational) ← BLOCKS ALL USER STORIES
    ↓
┌───┴───┬───────┬───────┬───────┐
↓       ↓       ↓       ↓       ↓
US1    US2     US3     US4     US5   (P1 优先级，可并行)
(P3)   (P4)    (P5)    (P6)    (P7)
└───┬───┴───────┴───────┴───────┘
    ↓
┌───┴───┬───────┬───────┐
↓       ↓       ↓       ↓
US6    US7     US8    P3 Tasks  (P2/P3 优先级)
(P8)   (P9)   (P10)  (P11-12)
└───┬───┴───────┴───────┘
    ↓
Phase 13 (Polish)
```

### User Story Dependencies

- **US1-US5 (P1)**: 完成 Phase 2 后可并行开始
- **US6 (P2)**: 依赖 Phase 2 完成 (PlayerState 扩展)
- **US7-US8 (P2)**: 依赖 Phase 2 完成 (ContractDecision 扩展)
- **US3↔US5**: US5 竞争力链路需要 US3 DRO 接入
- **US7→US8**: 续约逻辑依赖 RosterTransition 类

### Within Each User Story

- 修改功能代码 → 添加测试 → 验证通过
- 核心逻辑修复 → 调用方更新 → 集成验证

### Parallel Opportunities

**Phase 2 并行**:
```bash
# 可同时执行:
T004: PlayerState 7 属性
T005: PlayerState expected_minutes  
T006: ContractDecision extension_targets
T007: EngineConfig DRO 参数
```

**P1 用户故事并行**:
```bash
# 完成 Phase 2 后可同时执行:
US1: 收入链路 (finance.py)
US2: 目标函数 (objective.py)
US3: DRO 接入 (engine.py)
US4: CVaR 约束 (constraints.py)
```

**Phase 13 并行**:
```bash
# 可同时执行:
T059: 单元测试
T060: 集成测试
T062: 文档更新
```

---

## Implementation Strategy

### MVP First (User Story 1-5)

1. 完成 Phase 1-2 (Setup + Foundational)
2. 完成 US1-US5 (P1 优先级链路修复)
3. **STOP and VALIDATE**: 运行 SC-001 至 SC-005 测试
4. 可部署验证核心链路修复

### Incremental Delivery

1. Foundational → 数据模型就绪
2. US1 (收入) → 链路验证
3. US2 (目标函数) → 优化验证
4. US3+US4+US5 (DRO+CVaR+竞争力) → 风险框架验证
5. US6+US7+US8 (PPS+阵容+续约) → 完整功能验证

### 任务统计

| 类别 | 任务数 |
|------|--------|
| Setup | 3 |
| Foundational | 5 |
| US1 收入链路 | 6 |
| US2 目标函数 | 5 |
| US3 DRO | 5 |
| US4 CVaR | 6 |
| US5 竞争力 | 5 |
| US6 PPS | 5 |
| US7 阵容转移 | 7 |
| US8 续约 | 4 |
| P3 求解算法 | 3 |
| P3 函数参数化 | 4 |
| Polish | 6 |
| **Total** | **64** |

---

## Notes

- [P] 任务 = 不同文件，无依赖，可并行
- [Story] 标签 = 任务追溯到特定用户故事
- 每个用户故事应可独立完成和测试
- 每个任务或逻辑组完成后提交
- 在任何检查点可停止验证故事独立性
- 避免: 模糊任务、同文件冲突、破坏独立性的跨故事依赖
