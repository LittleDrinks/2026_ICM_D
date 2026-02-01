# Feature Specification: 公式实现对齐修复

**Feature Branch**: `002-formula-alignment-fix`  
**Created**: 2026-02-01  
**Status**: Draft  
**Input**: 修复代码审计发现的公式实现问题，包括Eq.22-25链路断裂、PPS权重、DRO接入、CVaR约束接入等12个核心问题

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 收入计算正确使用饱和度链路 (Priority: P1)

作为模型验证者，我需要确保收入计算 (Eq.25) 正确使用从胜场数 (Eq.3) 经过饱和度函数 (Eq.22) 得到的 $S_{sat}$，而非直接从状态读取。

**Why this priority**: 这是财务模型的核心链路，断裂会导致收入计算完全错误，直接影响优化目标。

**Independent Test**: 给定固定 $TS_{adj}$，验证 $Wins \to S_{sat} \to Revenue$ 链路正确计算。

**Acceptance Scenarios**:

1. **Given** 调整后团队强度 $TS_{adj}=60$，**When** 计算收入，**Then** 先计算 $Wins = a_0 + a_1 \cdot 60$，再计算 $S_{sat} = \frac{K}{1+\exp(-r(Wins-W_0))}$，最后 $Rev = M_{macro} \cdot S_{sat} \cdot (TV + Gate + Merc) + R_{star}$
2. **Given** 不同的 $TS_{adj}$ 值 (40, 50, 60, 70)，**When** 计算收入，**Then** 收入应随 $TS_{adj}$ 单调递增（符合逻辑）
3. **Given** $S_{sat}$ 参数 $(K=1, r=0.15, W_0=41)$，**When** $Wins=41$，**Then** $S_{sat} = 0.5$（中点值）

---

### User Story 2 - 目标函数正确实现时域累积和终端价值 (Priority: P1)

作为优化求解者，我需要目标函数 (Eq.30) 正确实现多期累积 $\sum_{t=0}^{H-1} \gamma^t (\cdot)$ 和终端价值 $Val_{long,H}$。

**Why this priority**: 目标函数是整个优化的核心，错误的目标会导致完全错误的决策。

**Independent Test**: 运行 12 个月优化，验证目标值等于折现累积利润加终端价值。

**Acceptance Scenarios**:

1. **Given** 折现因子 $\gamma=0.99^{1/12}$ 和 12 期利润序列，**When** 计算目标，**Then** 返回 $\sum_{t=0}^{11} \gamma^t (w \cdot Profit_t + (1-w) \cdot Perf_t) + \gamma^{12} \cdot Val_{long}$
2. **Given** 终端价值参数 $(r_{WACC}=0.10, g=0.03)$，**When** 计算终端价值，**Then** 使用 Gordon Growth Model $\frac{FCF \cdot (1+g)}{r_{WACC}-g}$
3. **Given** 终端状态包含球员阵容，**When** 计算终端价值，**Then** 包含球员 NPV 求和项

---

### User Story 3 - DRO 框架正确接入引擎 (Priority: P1)

作为研究人员，我需要 DRO 伤病系数 (Eq.17) 正确使用矩基模糊集 $\mathcal{P}_{inj,t}$ 计算最坏情况期望。

**Why this priority**: DRO 是论文的核心理论贡献，未正确接入等于理论框架失效。

**Independent Test**: 对比有无 DRO 的伤病系数差异，验证 DRO 产生更保守的结果。

**Acceptance Scenarios**:

1. **Given** 模糊集参数 $(\hat{\mu}, \hat{\sigma}, \rho_\mu, \rho_\sigma)$ 和配置 `use_dro=True`，**When** 计算伤病系数，**Then** 调用 `ambiguity_set.worst_case_expectation()`
2. **Given** 相同的伤病场景，**When** 分别使用 DRO 和普通期望，**Then** DRO 结果 ≤ 普通期望（更保守）
3. **Given** 配置 `use_dro=False`，**When** 计算伤病系数，**Then** 使用普通场景平均值

---

### User Story 4 - CVaR 预算约束正确接入求解器 (Priority: P1)

作为风险管理者，我需要 CVaR 预算约束 (Eq.32-33) 被正确构建并添加到优化问题中。

**Why this priority**: CVaR 约束是控制尾部风险的关键机制，未接入等于风险控制失效。

**Independent Test**: 验证在高伤病场景下 CVaR 约束被激活并限制决策空间。

**Acceptance Scenarios**:

1. **Given** 阵容薪资和耐久性场景，**When** 构建约束，**Then** 生成 CVXPY 约束表达式并添加到问题中
2. **Given** $\alpha=0.95, \eta=0.25, Cap=140M$，**When** 低耐久性球员薪资超过 $35M$，**Then** CVaR 约束被激活 (is_active=True)
3. **Given** 求解结果，**When** 提取对偶变量，**Then** 返回 $\lambda_{CVaR}$ 影子价格

---

### User Story 5 - 竞争力约束使用完整计算链路 (Priority: P1)

作为模型实现者，我需要竞争力约束 $S_{sat} \geq S_{min}$ 使用完整的 Eq.15→16→17→18→19→3→22 链路。

**Why this priority**: 竞争力约束是保证球队表现的核心约束，链路不完整会导致约束形同虚设。

**Independent Test**: 验证改变 DRO 伤病系数或教练效应会影响竞争力计算结果。

**Acceptance Scenarios**:

1. **Given** 状态和场景参数，**When** 计算竞争力，**Then** 依次调用 `compute_ts_raw` → `compute_chemistry` → `compute_injury_dro` (with DRO) → `compute_staff_effect` → `compute_ts_adj` → `wins_from_strength` → `compute_competitiveness`
2. **Given** 两个场景（低伤病 vs 高伤病），**When** 计算竞争力，**Then** 低伤病场景的竞争力更高
3. **Given** 约束阈值 $S_{min}=0.48$，**When** 竞争力 < 0.48，**Then** 约束违反量 > 0

---

### User Story 6 - PPS 使用 Table 1 输入参数 (Priority: P2)

作为数据工程师，我需要 PPS 计算 (Eq.13) 使用从输入加载的 7 个属性 $(O,I,P,D,R,A,B)$ 和权重。

**Why this priority**: 使用推断值而非真实输入会导致球员能力评估不准确。

**Independent Test**: 验证修改输入属性值直接影响 PPS 计算结果。

**Acceptance Scenarios**:

1. **Given** 球员属性输入 $O=85, I=80, P=75, D=70, R=65, A=60, B=55$，**When** 计算 PPS，**Then** 使用加权公式 $\sum w_k \cdot attr_k$
2. **Given** 未提供属性输入，**When** 尝试计算 PPS，**Then** 抛出 `ValueError("Missing required player attributes")`
3. **Given** 权重配置 $w_O=0.25, w_I=0.15, ...$，**When** 计算 PPS，**Then** 使用配置的权重而非默认值

---

### User Story 7 - 阵容转移规则正确实现 (Priority: P2)

作为模型用户，我需要决策变量（交易、引援、续约）能够实际更新阵容和薪资。

**Why this priority**: 不实现阵容转移等于决策变量形同虚设，无法真正执行。

**Independent Test**: 执行引援决策后验证阵容增加新球员。

**Acceptance Scenarios**:

1. **Given** 决策 `y_star=1`，**When** 执行状态更新，**Then** 阵容中添加一名明星球员，总薪资增加
2. **Given** 决策 `n_st=2`（交易2人），**When** 执行状态更新，**Then** 移除2名球员并添加2名新球员
3. **Given** 决策 `y_ext=1` 且目标球员 "player_001"，**When** 执行状态更新，**Then** 该球员 remaining_years 增加
4. **Given** 阵容大小为 15，**When** 尝试 `n_min=1`，**Then** 约束阻止阵容超过 15 人

---

### User Story 8 - 续约逻辑正确生效 (Priority: P2)

作为运营团队，我需要续约决策 `y_ext` 能够正确延长目标球员的合同年限。

**Why this priority**: 续约是合同管理的核心操作，不生效会导致球员意外成为自由球员。

**Independent Test**: 对即将到期的球员执行续约，验证合同年限延长。

**Acceptance Scenarios**:

1. **Given** 球员 remaining_years=1，**When** 执行 `y_ext=3` 续约，**Then** remaining_years 变为 4
2. **Given** 续约目标列表 `["player_001", "player_002"]`，**When** 执行合同决策，**Then** 仅这两名球员获得续约
3. **Given** `y_ext=0` 或目标列表为空，**When** 执行状态更新，**Then** 所有球员 remaining_years 正常递减

---

### Edge Cases

- 阵容正好 14 人时执行交易（需保持 ≥14）
- 所有球员伤病率 > 50% 的极端场景
- CVaR 约束完全激活（预算用尽）时的决策空间
- 负利润场景下的目标函数计算
- 终端状态球员为空的边缘情况

---

## Requirements *(mandatory)*

### Functional Requirements

#### Phase A: 链路修复 (P0/P1 问题)

- **FR-A01**: `compute_total_revenue()` 必须接收 `wins` 参数，内部调用 `compute_saturation(wins)` 计算 $S_{sat}$
- **FR-A02**: 调用方（engine, objective）必须传入正确计算的 `wins` 值
- **FR-A03**: 目标函数必须累积多期值：$\sum_{t=0}^{H-1} \gamma^t (\cdot)$
- **FR-A04**: 终端价值必须使用 Gordon Growth Model，主体为球员 NPV 求和项 $\sum_{i \in \mathcal{I}_H} NPV_H(i)$（澄清：忽略运营 FCF）
- **FR-A05**: `build_all_constraints()` 必须调用 `cvar_budget_constraint()` 并添加到约束字典
- **FR-A06**: CVXPY 求解必须包含 `build_cvar_budget_constraints_cvxpy()` 生成的约束
- **FR-A07**: `NYKADMSEngine` 必须创建并传递 `MomentAmbiguitySet` 到 DRO 计算
- **FR-A08**: 竞争力计算必须使用完整链路，不硬编码 injury_dro=1.0 或 staff_effect=1.0

#### Phase B: 参数化修复 (P2 问题)

- **FR-B01**: `PlayerState` 必须包含 7 个属性字段：`offense, impact, playmaking, defense, rebounding, athleticism, brand`（澄清：为 Optional 字段，缺失时使用回退逻辑并记录警告）
- **FR-B02**: `compute_pps()` 必须优先从球员属性计算；若属性缺失，使用现有 `pps` 字段并记录警告
- **FR-B03**: `PlayerState` 必须包含 `expected_minutes` 字段（澄清：Optional，默认使用薪资启发式并记录警告）
- **FR-B04**: `compute_ts_raw()` 优先使用输入的 `expected_minutes`，缺失时回退到薪资启发式
- **FR-B05**: 终端价值使用球员 NPV 求和：$\sum_{i \in \mathcal{I}_H} NPV_H(i)$（澄清：忽略运营 FCF）

#### Phase C: 阵容动态修复 (P2 问题)

- **FR-C01**: 实现 `RosterTransition` 类，封装阵容变更逻辑
- **FR-C02**: `apply_acquisition(decision, roster)` 必须添加引援球员（澄清：新球员使用参数化模拟生成，根据薪资水平 + 位置分布生成 7 属性）
- **FR-C03**: `apply_trade(decision, roster)` 必须执行阵容交易（澄清：换入球员使用相同模拟生成规则）
- **FR-C04**: `apply_contract_extension(decision, roster, targets)` 必须延长目标球员合同
- **FR-C05**: `ContractDecision` 必须包含 `extension_targets: List[str]` 字段（澄清：Optional，默认空列表）
- **FR-C06**: `step_state()` 必须调用阵容转移函数
- **FR-C07**: 实现 `generate_player(salary, position)` 函数，根据薪资水平和位置生成合理的球员属性

#### Phase D: 求解算法修复 (P3 问题)

- **FR-D01**: `ProximalBundleMethod.solve()` 必须调用 `feasibility_pump()` 修复整数解
- **FR-D02**: 或使用 `fix_integer_solution()` 作为后处理
- **FR-D03**: Lagrangian 松弛子问题可选调用（作为高级模式）

#### Phase E: 抽象函数参数化 (P3 问题)

- **FR-E01**: $f_{gate}, f_{merc}, f_{perf}, g$ 保持当前占位实现，但需定义为可配置函数接口（澄清：当前 logistic/线性形式作为默认）
- **FR-E02**: 增加函数注册机制，允许用户通过配置或代码注入自定义实现
- **FR-E03**: 通过配置文件选择使用哪种实现（可选，低优先级）

---

### Key Entities

- **PlayerState (扩展)**: 增加 7 个 Optional 属性字段 + expected_minutes（宽松模式，缺失时使用回退逻辑）
- **ContractDecision (扩展)**: 增加 Optional extension_targets 字段（默认空列表）
- **RosterTransition (新增)**: 封装阵容变更操作，包含球员生成逻辑
- **PlayerGenerator (新增)**: 参数化模拟生成新球员（根据薪资水平 + 位置分布）
- **MomentAmbiguitySet**: 矩基模糊集（已存在，需正确使用）

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 收入链路测试：改变 $TS_{adj}$ 从 40 到 70，收入单调递增
- **SC-002**: 目标函数测试：12 期累积值等于手动折现求和
- **SC-003**: DRO 效果测试：DRO 伤病系数 ≤ 普通期望值
- **SC-004**: CVaR 约束测试：高伤病场景下约束激活率 > 0
- **SC-005**: 竞争力测试：伤病增加时竞争力下降
- **SC-006**: PPS 测试：属性变化直接影响 PPS 值
- **SC-007**: 阵容转移测试：引援后阵容增加一人
- **SC-008**: 续约测试：续约后合同年限增加
- **SC-009**: 所有单元测试通过（`pytest tests/unit/`）
- **SC-010**: 所有集成测试通过（`pytest tests/integration/`）

---

## Implementation Plan

### Phase 1: 链路修复 (预计 4-6 小时)

1. 修复 `finance.py` 的 `compute_total_revenue()` 接收 wins 参数
2. 修复 `objective.py` 的多期累积和终端价值
3. 修复 `constraints.py` 接入 CVaR 预算约束
4. 修复 `engine.py` 创建和传递 `MomentAmbiguitySet`
5. 修复 `constraints.py` 竞争力计算链路

### Phase 2: 参数化修复 (预计 3-4 小时)

1. 扩展 `PlayerState` 增加 7 属性 + expected_minutes
2. 修复 `compute_pps()` 使用真实属性
3. 修复 `compute_ts_raw()` 使用输入 expected_minutes
4. 修复终端价值 FCF 计算逻辑

### Phase 3: 阵容动态修复 (预计 3-4 小时)

1. 创建 `RosterTransition` 类
2. 实现 `apply_acquisition()`, `apply_trade()`, `apply_contract_extension()`
3. 扩展 `ContractDecision` 增加 extension_targets
4. 在 `step_state()` 中调用阵容转移

### Phase 4: 求解算法与函数参数化 (预计 2-3 小时)

1. 在 Bundle Method 中调用 `feasibility_pump()` 或 `fix_integer_solution()`
2. 定义抽象函数接口
3. 提供备选实现

### Phase 5: 测试与验证 (预计 2-3 小时)

1. 编写单元测试验证每个修复
2. 运行集成测试验证端到端行为
3. 更新公式映射文档

---

## Assumptions

1. 现有测试框架可以扩展使用
2. 数据加载器可以扩展支持新属性
3. CVXPY 约束构建函数已可用（需接入求解器）
4. 不改变现有 API 签名（向后兼容）

---

## Clarifications

### Session 2026-02-01

- Q: 新球员生成规则（引援/交易/底薪签约时如何确定新球员属性） → A: 参数化模拟生成（根据薪资水平 + 位置分布生成合理的 7 属性 O,I,P,D,R,A,B）
- Q: 抽象函数 $f_{gate}, f_{merc}, f_{perf}, g$ 实现优先级 → A: 保持当前占位实现 + 增加可配置接口，允许通过配置替换
- Q: 向后兼容性范围（扩展 PlayerState 和 ContractDecision） → A: 宽松模式，新字段为 Optional 并提供默认值，缺失时使用回退逻辑并记录警告
- Q: 终端价值 FCF 计算方法 → A: 使用论文 NPV 定义，仅使用球员 NPV 求和项 $\sum_{i \in \mathcal{I}_H} NPV_H(i)$，忽略运营 FCF

---

## Dependencies

- 现有代码库结构
- [docs/code-audit-analysis.md](../../docs/code-audit-analysis.md) 审计报告
- [specs/001-nyk-adms-model/spec.md](../001-nyk-adms-model/spec.md) 原始规格
