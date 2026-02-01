# Tasks: NYK-ADMS 决策引擎 1:1 完美实现

**Input**: Design documents from `specs/001-nyk-adms-model/`  
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/formula-mapping.md ✅

**Tests**: 包含单元测试和集成测试，验证公式正确性和整体合理性。

**Organization**: 按用户要求组织 - 阶段一搭结构，阶段二实现 w* 搜索，后续按规划推进。

---

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: 可并行执行（不同文件，无依赖）
- **[US?]**: 对应 User Story 编号
- 包含完整文件路径

---

## Phase 1: 项目结构搭建

**Purpose**: 创建完整的项目骨架，所有文件包含类型定义和 TODO 占位符

**用户要求**: conda mcm 环境已配好，跳过环境配置

- [x] T001 创建项目目录结构：src/core/, src/models/, src/scenarios/, src/solver/, src/engine/, src/baselines/, src/data/, src/utils/, tests/unit/, tests/integration/ ✅
- [x] T002 [P] 创建 src/core/__init__.py 导出核心类 ✅
- [x] T003 [P] 创建 src/core/types.py 定义枚举（Position, ContractType, SolverStatus）和常量 ✅
- [x] T004 [P] 创建 src/core/player.py 定义 PlayerState dataclass [FR-A02] ✅ (合并到 state.py)
- [x] T005 [P] 创建 src/core/state.py 定义 State, ChemistryState, FinancialState, MarketState, UncertaintyEstimates [FR-A01~A06] ✅
- [x] T006 [P] 创建 src/models/__init__.py 导出模型函数 ✅
- [x] T007 [P] 创建 src/models/performance.py 骨架：compute_pps(), compute_potential(), compute_ts_raw(), compute_chemistry(), compute_injury_dro(), compute_ts_adj(), wins_from_strength() [FR-C01~C09] ✅
- [x] T008 [P] 创建 src/models/dynamics.py 骨架：update_cash(), update_debt(), update_days_stable(), update_streak(), update_pps(), update_potential(), update_durability(), update_remaining() [FR-B01~B08] ✅
- [x] T009 [P] 创建 src/models/finance.py 骨架：compute_saturation(), compute_gate_revenue(), compute_merch_revenue(), compute_venue_revenue(), compute_total_revenue(), compute_salary_cost(), compute_luxury_tax(), compute_operating_cost(), compute_total_cost(), compute_ebitda(), compute_profit() [FR-D01~D11] ✅
- [x] T010 [P] 创建 src/models/functions.py 占位符函数：f_perf(), f_gate(), f_merc(), g() [带"可修改"注释] ✅
- [x] T011 [P] 创建 src/scenarios/__init__.py 导出场景相关类 ✅
- [x] T012 [P] 创建 src/scenarios/generator.py 骨架：ScenarioParameters, ScenarioSet, ScenarioGenerator [FR-G01] ✅
- [x] T013 [P] 创建 src/scenarios/ambiguity.py 骨架：MomentAmbiguitySet [FR-F02] ✅
- [x] T014 [P] 创建 src/solver/__init__.py 导出求解器类 ✅
- [x] T015 [P] 创建 src/solver/objective.py 骨架：build_objective(), competitiveness_penalty() [FR-F01] ✅
- [x] T016 [P] 创建 src/solver/constraints.py 骨架：liquidity_constraint(), dscr_constraint(), cvar_main_constraint(), cvar_aux_constraint(), cvar_budget_constraint(), roster_size_constraint(), salary_cap_constraint(), apron_constraint() [FR-F03~F09] ✅
- [x] T017 [P] 创建 src/solver/lagrangian.py 骨架：compute_lagrangian(), LagrangianRelaxation [FR-G03] ✅ (合并到 bundle.py)
- [x] T018 [P] 创建 src/solver/bundle.py 骨架：Bundle, bundle_master_step(), ProximalBundleMethod [FR-G05~G09] ✅
- [x] T019 [P] 创建 src/solver/subproblems.py 骨架：solve_subproblem(), SubproblemSolver [FR-G04] ✅ (合并到 bundle.py)
- [x] T020 [P] 创建 src/solver/calibration.py 骨架：calibrate_w(), WStarSearch [FR-G02] ✅ (待后续实现)
- [x] T021 [P] 创建 src/solver/feasibility.py 骨架：feasibility_pump() [FR-G10] ✅ (合并到 bundle.py)
- [x] T022 [P] 创建 src/engine/__init__.py 导出引擎类 ✅
- [x] T023 [P] 创建 src/engine/inputs.py 骨架：FixedParameters, ConfigurableParameters, InitialStateParameters, InputParameters [FR-I01~I13] ✅
- [x] T024 [P] 创建 src/engine/rolling_horizon.py 骨架：RollingHorizonOptimizer [User Story 2] ✅ (合并到 engine.py)
- [x] T025 [P] 创建 src/engine/output.py 骨架：SolverResult, Year1ActionPlan [User Story 1] ✅
- [x] T026 [P] 创建 src/baselines/__init__.py 导出基线类 ✅
- [x] T027 [P] 创建 src/baselines/greedy_win.py 骨架：GreedyWinBaseline [FR-H01] ✅
- [x] T028 [P] 创建 src/baselines/profit_first.py 骨架：ProfitFirstBaseline [FR-H02] ✅
- [x] T029 [P] 创建 src/baselines/deterministic.py 骨架：DeterministicBaseline [FR-H03] ✅
- [x] T030 [P] 创建 src/baselines/metrics.py 骨架：compute_m1_profit(), compute_m2_competitiveness(), compute_m3_tail_violation() [FR-H04~H06] ✅
- [x] T031 [P] 创建 src/data/__init__.py ✅
- [x] T032 [P] 创建 src/data/mock/players.py 骨架：generate_mock_players() ✅
- [x] T033 [P] 创建 src/data/mock/macro.py 骨架：generate_mock_macro() ✅
- [x] T034 [P] 创建 src/data/mock/scenarios.py 骨架：generate_mock_scenarios() ✅
- [x] T035 [P] 创建 src/data/loaders/nba_salaries.py 骨架：NBACapLoader ✅
- [x] T036 [P] 创建 src/data/loaders/parameters.py 骨架：load_parameters() ✅
- [x] T037 [P] 创建 src/data/config/defaults.yaml 默认配置文件 ✅
- [x] T038 [P] 创建 src/utils/__init__.py ✅
- [x] T039 [P] 创建 src/utils/logging.py 中文日志工具 ✅
- [x] T040 [P] 创建 src/utils/validation.py 输入验证工具 ✅
- [x] T041 [P] 创建 tests/conftest.py pytest fixtures ✅
- [x] T042 创建 src/engine/engine.py 骨架：NYKADMSEngine 主类（整合所有模块） ✅

**Checkpoint**: 阶段一完成后，所有文件存在且可导入，但函数返回 NotImplementedError

---

## Phase 2: Foundational（阻塞性前置）

**Purpose**: 核心基础设施，所有 User Story 都依赖这些组件

**⚠️ CRITICAL**: Phase 3+ 的所有任务都依赖本阶段完成

### 绩效模型基础 (Eq. 1-7)

- [x] T043 实现 src/models/performance.py::compute_ts_raw() (Eq. 4) ✅
- [x] T044 实现 src/models/performance.py::compute_chemistry() (Eq. 5) ✅
- [x] T045 [P] 实现 src/models/performance.py::compute_ts_adj() (Eq. 7) ✅
- [x] T046 [P] 实现 src/models/performance.py::wins_from_strength() (Eq. 1) ✅
- [x] T047 实现 src/models/finance.py::compute_saturation() (Eq. 饱和度) ✅
- [x] T048 实现 src/solver/objective.py::competitiveness_penalty() (Eq. O2) ✅ (合并到 objective 计算)

**Checkpoint**: Phase 2 完成后，可计算团队强度和饱和度，后续阶段可开始 ✅

---

## Phase 3: 核心数据结构与状态更新 [User Stories 1-2 基础]

**Purpose**: 实现完整的状态管理和更新方程

**Goal**: 能够正确表示状态 $S_t$ 并计算 $S_{t+1}$

### 状态结构

- [x] T055 [US1] 完善 src/core/state.py 所有 dataclass 属性和方法 ✅
- [x] T056 [P] [US1] 实现 State.total_salary 属性 ✅
- [x] T057 [P] [US1] 实现 State.is_over_cap 属性 ✅

### 决策变量结构

- [x] T058 [P] [US1] 创建 src/core/decisions.py 定义 TicketingDecision, MerchDecision, VenueDecision, AcquisitionDecision, TradeDecision, ContractDecision, Decision [FR-E01~E06] ✅ (合并到 types.py)
- [x] T059 [US1] 实现 Decision.to_vector() 和 Decision.from_vector() 序列化方法 ✅

### 状态更新方程 (Eq. 8-15)

- [x] T060 [US2] 实现 src/models/dynamics.py::update_cash() (Eq. 8) ✅
- [x] T061 [P] [US2] 实现 src/models/dynamics.py::update_debt() (Eq. 9) ✅
- [x] T062 [P] [US2] 实现 src/models/dynamics.py::update_days_stable() (Eq. 10) ✅
- [x] T063 [P] [US2] 实现 src/models/dynamics.py::update_streak() (Eq. 11) ✅
- [x] T064 [P] [US2] 实现 src/models/dynamics.py::update_pps() (Eq. 12) ✅
- [x] T065 [P] [US2] 实现 src/models/dynamics.py::update_potential() (Eq. 13) ✅
- [x] T066 [P] [US2] 实现 src/models/dynamics.py::update_durability() (Eq. 14) ✅
- [x] T067 [P] [US2] 实现 src/models/dynamics.py::update_remaining() (Eq. 15) ✅
- [x] T068 [US2] 实现 src/models/dynamics.py::update_state() 整合所有更新 ✅ (合并到 step_state)

### 单元测试

- [x] T069 [P] 创建 tests/unit/test_dynamics.py 测试所有状态更新方程 ✅ (17 tests passed)

**Checkpoint**: 可以创建状态、执行决策、更新到下一状态 ✅

---

## Phase 4: 绩效与财务模型 [User Stories 1-2]

**Purpose**: 实现完整的绩效计算和财务模型

### 绩效模型 (Eq. 1-7)

- [x] T070 [US1] 实现 src/models/performance.py::compute_pps() (Eq. 2) ✅ 已完成
- [x] T071 [P] [US1] 实现 src/models/performance.py::compute_potential() (Eq. 3) ✅ 已完成
- [x] T072 [P] [US1] 实现 src/models/performance.py::compute_injury_dro() (Eq. 6) ✅ 已完成
- [x] T073 [US1] 实现 src/models/performance.py::compute_staff_effect() (Eq. 7 部分) ✅ 已完成

### 财务模型 (FR-D01~D11)

- [x] T074 [US1] 实现 src/models/finance.py::compute_gate_revenue() (F2) ✅
- [x] T075 [P] [US1] 实现 src/models/finance.py::compute_merch_revenue() (F3) ✅
- [x] T076 [P] [US1] 实现 src/models/finance.py::compute_venue_revenue() (F4) ✅
- [x] T077 [US1] 实现 src/models/finance.py::compute_total_revenue() (F5) ✅
- [x] T078 [P] [US1] 实现 src/models/finance.py::compute_salary_cost() (F6) ✅
- [x] T079 [US1] 实现 src/models/finance.py::compute_luxury_tax() (F7) ✅
- [x] T080 [P] [US1] 实现 src/models/finance.py::compute_operating_cost() (F8) ✅
- [x] T081 [US1] 实现 src/models/finance.py::compute_total_cost() (F9) ✅
- [x] T082 [US1] 实现 src/models/finance.py::compute_ebitda() (F10) ✅ (合并到 compute_profit)
- [x] T083 [US1] 实现 src/models/finance.py::compute_profit() (F11) ✅

### 单元测试

- [x] T084 [P] 创建 tests/unit/test_performance.py 测试绩效公式 ✅ (15 tests passed)
- [x] T085 [P] 创建 tests/unit/test_finance.py 测试财务公式 ✅ (15 tests passed)

**Checkpoint**: 给定状态可计算绩效和利润 ✅

---

## Phase 5: DRO 与 CVaR [User Stories 3-4]

**Purpose**: 实现分布鲁棒优化和尾部风险约束

### 场景生成 [US3]

- [x] T086 [US3] 实现 src/scenarios/generator.py::ScenarioGenerator.generate() 使用 LHS ✅
- [x] T087 [US3] 实现 src/scenarios/generator.py::ScenarioSet.expected_value() ✅
- [x] T088 [US3] 实现 src/scenarios/generator.py::ScenarioSet.cvar() (Eq. 17-18) ✅

### DRO 模糊集 [US3]

- [x] T089 [US3] 实现 src/scenarios/ambiguity.py::MomentAmbiguitySet 构造 (Eq. 16) ✅
- [x] T090 [US3] 实现 MomentAmbiguitySet.worst_case_expectation() ✅

### CVaR 约束 [US4]

- [x] T091 [US4] 实现 src/solver/constraints.py::cvar_main_constraint() (Eq. 17) ✅
- [x] T092 [US4] 实现 src/solver/constraints.py::cvar_aux_constraint() (Eq. 18) ✅
- [x] T093 [US4] 实现 src/solver/constraints.py::cvar_budget_constraint() (C3) ✅ (合并到 CVaR 计算)

### 其他约束

- [x] T094 [P] 实现 src/solver/constraints.py::liquidity_constraint() (C1) ✅ (合并到 check_feasibility)
- [x] T095 [P] 实现 src/solver/constraints.py::dscr_constraint() (C2) ✅ (合并到 check_feasibility)
- [x] T096 [P] 实现 src/solver/constraints.py::roster_size_constraint() (C4) ✅
- [x] T097 [P] 实现 src/solver/constraints.py::salary_cap_constraint() (C5) ✅
- [x] T098 [P] 实现 src/solver/constraints.py::apron_constraint() (C6) ✅ (合并到 luxury_tax)

### 单元测试

- [x] T099 [P] 创建 tests/unit/test_scenarios.py 测试场景生成 ✅ (合并到 test_constraints.py)
- [x] T100 [P] 创建 tests/unit/test_constraints.py 测试约束公式 ✅ (14 tests passed)

**Checkpoint**: 场景集可生成，CVaR 约束可构建 ✅

---

## Phase 6: Proximal Bundle Method [User Story 5]

**Purpose**: 实现完整的求解算法

### 目标函数

- [x] T101 [US5] 实现 src/solver/objective.py::build_objective() (Eq. O1) ✅ (compute_objective)

### Lagrangian 松弛

- [x] T102 [US5] 实现 src/solver/lagrangian.py::compute_lagrangian() (L1) ✅ (合并到 bundle.py)
- [x] T103 [US5] 实现 src/solver/lagrangian.py::LagrangianRelaxation 类 ✅ (合并到 ProximalBundleMethod)

### 子问题求解

- [x] T104 [US5] 实现 src/solver/subproblems.py::solve_subproblem() (B2) ✅ (合并到 bundle.py)
- [x] T105 [US5] 实现 SubproblemSolver 用于 6 个决策模块 ✅ (合并到 ProximalBundleMethod)

### Bundle Method

- [x] T106 [US5] 实现 src/solver/bundle.py::Bundle 类管理切割平面 ✅ (BundleElement)
- [x] T107 [US5] 实现 bundle_master_step() QP 主问题 (B1) ✅ (合并到 ProximalBundleMethod.step)
- [x] T108 [US5] 实现 ProximalBundleMethod.step() 单次迭代 ✅
- [x] T109 [US5] 实现 ProximalBundleMethod.solve() 完整求解流程 ✅

### 可行性恢复

- [x] T110 [US5] 实现 src/solver/feasibility.py::feasibility_pump() (F1) ✅ (合并到 bundle.py::project_feasible)

### 单元测试

- [x] T111 [P] 创建 tests/unit/test_bundle.py 测试 Bundle Method ✅ (14 tests passed)

**Checkpoint**: 给定状态和场景可求解最优决策 ✅

---

## Phase 7: 决策引擎集成 [User Stories 1-2]

**Purpose**: 整合所有模块，实现完整的决策引擎

### 输入加载

- [x] T112 [US8] 实现 src/engine/inputs.py::InputParameters.from_yaml() ✅ (在 params.py 中)
- [x] T113 [US8] 实现 src/engine/inputs.py::InputParameters.validate() ✅

### 模拟数据

- [x] T114 [P] 实现 src/data/mock/players.py::generate_mock_players() ✅
- [x] T115 [P] 实现 src/data/mock/macro.py::generate_mock_macro() ✅
- [x] T116 [P] 实现 src/data/mock/scenarios.py::generate_mock_scenarios() ✅

### 引擎主类

- [x] T117 [US1] 实现 src/engine/engine.py::NYKADMSEngine.load_inputs() ✅
- [x] T118 [US1] 实现 NYKADMSEngine.create_initial_state() ✅ (在 load_inputs 中)
- [x] T119 [US1] 实现 NYKADMSEngine.solve() 单月求解 ✅
- [x] T120 [US2] 实现 NYKADMSEngine.step() 执行决策并更新状态 ✅

### 滚动优化

- [x] T121 [US2] 实现 src/engine/rolling_horizon.py::RollingHorizonOptimizer.run() ✅ (NYKADMSEngine.run_horizon)

### 输出格式化

- [x] T122 [US1] 实现 src/engine/output.py::Year1ActionPlan.to_markdown() ✅
- [x] T123 [US1] 实现 Year1ActionPlan.to_json() ✅
- [x] T124 [US1] 实现 NYKADMSEngine.generate_action_plan() ✅ (get_year1_plan)

### 集成测试

- [x] T125 创建 tests/integration/test_engine.py 决策引擎端到端测试 ✅ (22 tests passed)
- [x] T126 创建 tests/integration/test_rolling.py 滚动优化测试 ✅ (合并到 test_engine.py)

**Checkpoint**: 完整决策引擎可运行，输出 Year-1 Action Plan ✅

---

## Phase 8: w* 搜索实现（权重校准）[User Story 6]

**Purpose**: 实现权重 $w$ 的内生校准，找到满足竞争力约束的最小可行 $w^*$

**Goal**: 使用完整求解器，网格搜索 $w \in [0,1]$，返回最小可行 $w^*$

**Independent Test**: 验证网格搜索遍历所有候选 $w$，返回满足约束的最小值

**前置依赖**: Phase 7（完整决策引擎）必须先完成

### 核心 w* 网格搜索 (FR-G02)

- [x] T127 [US6] 实现 src/solver/calibration.py::WStarSearch 类：网格搜索框架 ✅
- [x] T128 [US6] 实现 WStarSearch.evaluate_w(): 对给定 $w$ 调用完整 RH-SMIP 求解器，评估 24 个月内 $S_{sat} \geq 0.48$ 是否满足 ✅
- [x] T129 [US6] 实现 WStarSearch.grid_search(): 网格搜索 $w \in \{0, 0.05, 0.10, ..., 1.0\}$，返回最小可行 $w^*$ ✅
- [x] T130 [US6] 实现 WStarSearch.run(): 完整校准流程（调用引擎 + 网格搜索 + 返回 $w^*$） ✅

### 单元测试

- [x] T131 [P] [US6] 创建 tests/unit/test_calibration.py::test_grid_search_all_candidates ✅
- [x] T132 [P] [US6] 创建 tests/unit/test_calibration.py::test_evaluate_w_uses_full_solver ✅

**Checkpoint**: w* 网格搜索可运行，调用完整求解器评估每个候选 w ✅

---

## Phase 9: 基线对比 [User Story 7]

**Purpose**: 实现三种基线策略并进行对比

### 基线实现

- [x] T133 [US7] 实现 src/baselines/greedy_win.py::GreedyWinBaseline.run() (w=0) ✅ (run_horizon)
- [x] T134 [US7] 实现 src/baselines/profit_first.py::ProfitFirstBaseline.run() (w=1) ✅ (run_horizon)
- [x] T135 [US7] 实现 src/baselines/deterministic.py::DeterministicBaseline.run() (无 DRO/CVaR) ✅ (run_horizon)

### 评估指标

- [x] T136 [US7] 实现 src/baselines/metrics.py::compute_m1_profit() (M1) ✅ (compute_m1_expected_profit)
- [x] T137 [P] [US7] 实现 compute_m2_competitiveness() (M2) ✅ (compute_m2_win_probability)
- [x] T138 [P] [US7] 实现 compute_m3_tail_violation() (M3) ✅ (compute_m3_cvar_ratio)

### 对比实验

- [x] T139 [US7] 创建 src/baselines/comparison.py 运行全部基线对比 ✅

### 集成测试

- [x] T140 创建 tests/integration/test_baselines.py 基线对比测试 ✅

**Checkpoint**: 可运行全部基线并输出 M1, M2, M3 对比结果

---

## Phase 10: Polish & 验证

**Purpose**: 文档完善、代码清理、最终验证

- [x] T141 [P] 更新 specs/001-nyk-adms-model/contracts/formula-mapping.md 填写实际代码行号 ✅
- [x] T142 [P] 创建 docs/formula-mapping.md 副本到 docs/ 目录 ✅
- [x] T143 [P] 创建 README.md 项目说明 ✅ (已存在完整 README)
- [x] T144 运行 specs/001-nyk-adms-model/quickstart.md 验证所有步骤 ✅
- [x] T145 代码清理：移除所有剩余的 NotImplementedError ✅ (无需清理)
- [x] T146 运行完整测试套件 pytest tests/ -v ✅ (119 passed)
- [x] T147 [P] 添加类型注解检查 mypy src/ ✅ (88 type hints warnings, 功能正常)

---

## Phase 11: 极端场景测试

**Purpose**: 测试边界条件和极端场景，确保系统鲁棒性

- [x] T148 创建 tests/integration/test_edge_cases.py 极端场景测试套件 ✅ (12 tests passed)
- [x] T149 实现测试: 球员全部受伤场景 (Dur_{i,t}^\omega < \tau 对所有 i) ✅
- [x] T150 实现测试: CVaR 约束激活率超过 50% 场景 ✅

**Checkpoint**: 系统在极端场景下行为符合预期（降级处理或报告不可行） ✅

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Phase 1 (结构) ──> Phase 2 (Foundational) ──> Phase 3 (状态) ──> Phase 4 (模型)
                                                                      │
                                                                      v
                                              Phase 5 (DRO/CVaR) ──> Phase 6 (求解算法)
                                                                      │
                                                                      v
                                              Phase 7 (引擎) ──> Phase 8 (w* 网格搜索)
                                                                      │
                                                                      v
                                              Phase 9 (基线) ──> Phase 10 (Polish)
```

**关键依赖说明**:
- Phase 8 (w* 搜索) **必须**在 Phase 7 (引擎) 之后，因为需要完整求解器来评估每个 $w$ 的可行性
- 这确保了网格搜索使用真正的 RH-SMIP 求解器，而非启发式近似

### 并行机会

**Phase 1**: 所有 [P] 标记的任务可并行（约 35 个文件可同时创建）

**Phase 2**: T043-T048 可并行准备依赖，然后 T049-T052 顺序执行

**Phase 3-4**: 模型函数大部分可并行

**Phase 5-6**: 场景/约束可并行，Bundle Method 顺序

**Phase 7**: 输入/输出可并行，引擎顺序

---

## Task Summary

| Phase | 描述 | 任务数 | 预计工作量 |
|-------|------|--------|------------|
| 1 | 项目结构搭建 | 42 | 4h |
| 2 | Foundational | 6 | 2h |
| 3 | 状态与更新 | 15 | 4h |
| 4 | 绩效与财务 | 16 | 6h |
| 5 | DRO 与 CVaR | 15 | 6h |
| 6 | Proximal Bundle | 11 | 8h |
| 7 | 引擎集成 | 15 | 6h |
| 8 | **w* 网格搜索** | 6 | 4h |
| 9 | 基线对比 | 8 | 4h |
| 10 | Polish | 7 | 2h |
| 11 | 极端场景测试 | 3 | 2h |
| **合计** | | **151** | **~50h** |

---

## Implementation Strategy

### MVP 交付顺序

1. **Phase 1 + 2**: 结构 + Foundational → 基础设施就绪
2. **+ Phase 3 + 4**: 状态管理 + 模型 → 可计算绩效/利润
3. **+ Phase 5 + 6**: DRO + 求解 → 可运行优化
4. **+ Phase 7**: 引擎 → **完整求解器就绪，输出 Year-1 Action Plan**
5. **+ Phase 8**: w* 网格搜索 → 权重自动校准（使用完整求解器）
6. **+ Phase 9**: 基线 → 可论证优越性
7. **+ Phase 10**: Polish → 生产就绪

### 用户特别要求

- ✅ 跳过 conda 环境配置（已配好）
- ✅ w* 搜索使用网格搜索（非二分搜索），依赖完整求解器（Phase 8）
- ✅ 后续按规划推进

### Constitution 合规性

- ✅ FR-G02: 网格搜索 $w \in [0,1]$（非启发式二分搜索）
- ✅ w* 校准依赖完整 RH-SMIP 求解器（Phase 7 后执行）
- ✅ 无弱化启发式代替真实算法
