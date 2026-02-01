# NYK-ADMS 代码审计分析报告

**文档版本**: 1.0  
**日期**: 2026-02-01  
**状态**: 第二轮审计完成  

---

## 1. 审计概述

本文档汇总第二轮代码审计的核心问题，分析问题根因，并为每个问题提供详细的证据链接和修复方向。

### 1.1 问题分类

| 类别 | 描述 | 问题数量 |
|------|------|----------|
| **I类 - 实现错误/简化** | 论文给出公式，但实现与公式不一致或被简化 | 6 |
| **II类 - 未实现/占位** | 论文给出公式，但代码未接入或形同占位 | 4 |
| **III类 - 有待讨论** | 论文未给具体函数/规则，需要给临时实现 | 2 |

---

## 2. I类问题 - 实现错误/简化

### I1. Eq.22–25 链路断裂：收入计算未正确使用饱和度

**问题描述**:  
`compute_total_revenue()` 直接使用 `state.market.market_saturation`，未从 `Wins_t` 经过 `compute_saturation()` 得到 $S_{sat}$。

**论文公式链路**:
```
Eq.3: Wins_t = a_0 + a_1 * TS_adj,t
        ↓
Eq.22: S_sat(Wins_t) = K / (1 + exp(-r * (Wins_t - W_0)))
        ↓
Eq.25: Rev_t = M_macro,t * S_sat(Wins_t) * (TV_t + Gate_t + Merc_t) + R_star,t
```

**当前实现** ([finance.py](../src/models/finance.py#L175-L180)):
```python
def compute_total_revenue(...):
    # 获取饱和度
    if s_sat is None:
        # 从市场状态获取，或使用默认值
        s_sat = state.market.market_saturation  # ❌ 未经过 compute_saturation(wins)
```

**正确实现应该**:
1. 先计算 `wins = wins_from_strength(ts_adj)` (Eq.3)
2. 再计算 `s_sat = compute_saturation(wins)` (Eq.22)
3. 最后用 `s_sat` 调制收入 (Eq.25)

**修复方案**:
- 在 `compute_total_revenue()` 内部调用 `compute_saturation(wins)` 而非使用 `state.market.market_saturation`
- 或在调用方（engine.py）确保传入正确计算的 `s_sat`

**影响范围**: [finance.py](../src/models/finance.py), [engine.py](../src/engine/engine.py), [objective.py](../src/solver/objective.py)

---

### I2. Eq.13 PPS 使用默认权重和属性推断

**问题描述**:  
PPS 计算使用默认权重和从 `player.pps` 推断属性，未强制使用 Table A1 的 $O,I,P,D,R,A,B$ 与权重输入。

**论文公式 (Eq.13)**:
$$PPS_{i,t} = w_O \cdot O_{i,t} + w_I \cdot I_{i,t} + w_P \cdot P_{i,t} + w_D \cdot D_{i,t} + w_R \cdot R_{i,t} + w_A \cdot A_{i,t} + w_B \cdot B_{i,t}$$

**当前实现** ([performance.py](../src/models/performance.py#L37-L75)):
```python
def compute_pps(player, *, attributes=None, weights=None):
    # 默认权重（可通过 Table 1 输入覆盖）
    if weights is None:
        weights = {'w_O': 0.20, 'w_I': 0.15, ...}  # ❌ 硬编码默认值
    
    if attributes is None:
        # ❌ 使用 player.pps 作为基础，生成合理的属性分布
        base = player.pps
        attributes = {'O': base * 1.0, 'I': base * 0.9, ...}  # 不是真实属性！
```

**正确实现应该**:
- `O, I, P, D, R, A, B` 必须是从 Table 1 加载的输入数据
- 权重 `w_O, w_I, ...` 必须是从配置加载的输入参数
- 不允许从 `player.pps` 反推属性

**修复方案**:
1. 扩展 `PlayerState` 数据结构，增加 7 个属性字段
2. 扩展数据加载器，从输入文件读取属性和权重
3. 移除默认值回退逻辑，缺少属性时抛异常

**影响范围**: [performance.py](../src/models/performance.py), [state.py](../src/core/state.py), [loaders/](../src/data/loaders/)

---

### I3. Eq.15 期望上场时间使用启发式分配

**问题描述**:  
$\mathbb{E}[Min_{i,t}]$ 使用基于薪资排序的启发式分配，而非输入参数。

**论文公式 (Eq.15)**:
$$TS_{raw,t} = \sum_{i \in \mathcal{I}_t} \frac{\mathbb{E}[Min_{i,t}]}{48} \cdot PPS_{i,t}$$

**当前实现** ([performance.py](../src/models/performance.py#L125-L145)):
```python
def compute_ts_raw(roster, expected_minutes=None):
    if expected_minutes is None:
        expected_minutes = {}
        # ❌ 按薪资排序，高薪球员获得更多上场时间
        sorted_players = sorted(roster.values(), key=lambda p: (p.salary, p.pps), reverse=True)
        minutes_allocation = [36, 34, 32, 30, 28, 24, 20, 16, 14, 12, 10, 8, 6, 4, 2]
        ...
```

**正确实现应该**:
- $\mathbb{E}[Min_{i,t}]$ 应该是 Table 1 的输入参数
- 或至少保持 $\mathbb{E}[Min_{i,t}] = \mathbb{E}[Min_{i,0}]$（初值）

**修复方案**:
1. 在 `PlayerState` 中增加 `expected_minutes` 字段
2. 从输入数据加载初始期望上场时间
3. 移除启发式分配逻辑

**影响范围**: [performance.py](../src/models/performance.py), [state.py](../src/core/state.py)

---

### I4. Eq.30 目标函数缺少时域累积与折现

**问题描述**:  
目标函数仅计算单期加权期望，缺少时域累积 $\sum_{t=0}^{H-1} \gamma^t$ 和正确的终端价值处理。

**论文公式 (Eq.30)**:
$$J = \max_{\bm{x}} \min_{P \in \mathcal{P}} \mathbb{E}_P\left[\sum_{t=0}^{H-1} \gamma^t \big(w \cdot \text{Profit}_t + (1-w) \cdot \text{Perf}_t\big)\right] + \text{Val}_{long,H}$$

**当前实现** ([objective.py](../src/solver/objective.py#L118-L200)):
```python
def compute_objective(...):
    # 计算加权目标: w * Profit + (1-w) * Perf (Eq. 30)
    weighted_values = w * profits + (1 - w) * perfs
    
    # ❌ 期望值 - 仅单期，无 γ^t 时域累积
    expected_weighted = float(np.dot(probs, weighted_values))
    
    # 终端价值
    if include_terminal and remaining_horizon > 0:
        terminal_value = compute_terminal_value(state)
        # ❌ 折现处理不正确
        discount_factor = 1 / (1 + discount_rate) ** (remaining_horizon / 12)
        objective += discount_factor * terminal_value / remaining_horizon  # 为什么除以 remaining_horizon?
```

**修复方案**:
1. 在引擎层面累积多期目标值（滚动窗口内）
2. 正确应用折现因子 $\gamma^t$
3. 终端价值直接加到目标函数（不除以 remaining_horizon）

**影响范围**: [objective.py](../src/solver/objective.py), [engine.py](../src/engine/engine.py)

---

### I5. Eq.29 终端价值用品牌值乘 5% 估算 FCF

**问题描述**:  
终端价值使用 `brand_value * 0.05` 估算 FCF，非论文 DCF 定义。

**论文公式 (Eq.29)**:
$$\text{Val}_{long,H}^\omega = \gamma^H \left(\frac{\mathbb{E}[\text{FCF}_H]}{r_{WACC} - g_{growth}} + \sum_{i \in \mathcal{I}_H} \text{NPV}_H(i)\right)$$

**当前实现** ([finance.py](../src/models/finance.py#L270-L295)):
```python
def compute_terminal_value(final_state, ...):
    # ❌ 估算终端年 FCF（简化：使用品牌价值的一定比例）
    estimated_fcf = final_state.market.brand_value * 0.05  # 完全是猜测
    
    # Gordon Growth Model
    if discount_rate > terminal_growth_rate:
        terminal_value = estimated_fcf * (1 + terminal_growth_rate) / (discount_rate - terminal_growth_rate)
```

**修复方案**:
1. FCF 应该基于实际财务模型计算：$FCF = EBITDA - CapEx - \Delta WorkingCapital$
2. 增加球员 NPV 求和项：$\sum_{i \in \mathcal{I}_H} NPV_H(i)$
3. 将 FCF 计算逻辑定义为可配置函数

**影响范围**: [finance.py](../src/models/finance.py), [params.py](../src/core/params.py)

---

### I6. 竞争力约束链路问题

**问题描述**:  
竞争力约束将 `ts_adj` 直接作为 `compute_competitiveness()` 输入，且伤病/员工效应固定为 1.0。

**论文链路**:
```
Eq.15: TS_raw = Σ (E[Min]/48) * PPS
Eq.16: C_chem = 1 + γ₁*Streak + γ₂*ln(DaysStable+e)
Eq.17: I_inj^DRO = min_{P∈P} E_P[g(L_inj)]  ← 需要 DRO！
Eq.18: E_effect = CoachScore*WinRate + α_s*ln(E_staff)
Eq.19: TS_adj = TS_raw * C_chem * I_inj^DRO * E_effect
Eq.3:  Wins = a_0 + a_1 * TS_adj
Eq.22: S_sat = K / (1 + exp(-r*(Wins - W_0)))
```

**当前实现** ([constraints.py](../src/solver/constraints.py#L220-L230)):
```python
ts_raw = compute_ts_raw(state.roster)
chem = compute_chemistry(state.chemistry)
ts_adj = compute_ts_adj(ts_raw, chem, 1.0, 1.0)  # ❌ 伤病=1.0, 员工=1.0
competitiveness = compute_competitiveness(ts_adj)  # ❌ 应该传 wins 而非 ts_adj
```

**正确调用链**:
```python
ts_raw = compute_ts_raw(state.roster, expected_minutes)
chem = compute_chemistry(state.chemistry)
injury_dro = compute_injury_dro(state.roster, scenario_injury_rates, ambiguity_set=...)  # DRO
staff_effect = compute_staff_effect(coach_score, win_rate, alpha_s, e_staff)
ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff_effect)
wins = wins_from_strength(ts_adj, a0, a1)
s_sat = compute_competitiveness(wins)  # 传 wins，不是 ts_adj
```

**修复方案**:
1. 在 `build_all_constraints()` 中完整计算 DRO 伤病系数
2. 传入实际的教练/员工参数
3. `compute_competitiveness()` 接收 `wins` 而非 `ts_adj`

**影响范围**: [constraints.py](../src/solver/constraints.py), [performance.py](../src/models/performance.py)

---

## 3. II类问题 - 未实现/占位

### II1. Eq.32–33 CVaR 预算约束未接入求解链路

**问题描述**:  
CVaR 预算硬约束函数已实现，但未被 `build_all_constraints()` 和求解器调用。

**证据** ([constraints.py](../src/solver/constraints.py#L85-L160)):
```python
def cvar_budget_constraint(roster_salaries, durability_scenarios, ...):
    # ✓ 函数实现完整
    ...
    return CVaRConstraintResult(...)

def build_all_constraints(state, decision, scenario_set, profit_scenarios, params):
    # ❌ 只调用 cvar_value() 用于诊断，未接入 cvar_budget_constraint()
    cvar, var = cvar_value(profit_scenarios, probabilities, alpha=params.alpha)
    violations['cvar'] = -cvar  # 仅存储值，非约束违反
```

**修复方案**:
1. 在 `build_all_constraints()` 中调用 `cvar_budget_constraint()`
2. 将结果添加到约束违反字典
3. 在 CVXPY 求解中添加 `build_cvar_budget_constraints_cvxpy()` 约束

**影响范围**: [constraints.py](../src/solver/constraints.py), [cvxpy_solver.py](../src/solver/cvxpy_solver.py)

---

### II2. Eq.17 DRO 伤病系数未被引擎使用

**问题描述**:  
`compute_injury_dro()` 提供了 `ambiguity_set` 参数，但引擎未传入，`use_dro` 配置未生效。

**证据** ([engine.py](../src/engine/engine.py#L155-L165)):
```python
def step(self, state, decision, scenario_idx=0):
    ...
    # ❌ 未传入 ambiguity_set
    injury_dro = compute_injury_dro(state.roster, scenario.injury_rates)  # ambiguity_set=None
```

([objective.py](../src/solver/objective.py#L75)):
```python
def compute_scenario_profit(...):
    injury_dro = compute_injury_dro(
        roster=state.roster,
        scenario_injury_rates=scenario.injury_rates,
        # ❌ 未传入 ambiguity_set
    )
```

**修复方案**:
1. 在 `NYKADMSEngine.__init__()` 或 `load_inputs()` 中创建 `MomentAmbiguitySet`
2. 在 `step()` 和求解器中传入 `ambiguity_set`
3. 根据 `config.use_dro` 决定是否启用

**影响范围**: [engine.py](../src/engine/engine.py), [objective.py](../src/solver/objective.py), [ambiguity.py](../src/scenarios/ambiguity.py)

---

### II3. 续约逻辑 `y_ext` 永不生效

**问题描述**:  
续约决策 `y_ext` 在状态更新中永不生效，因为判断条件 `player_id in []` 恒为 False。

**证据** ([dynamics.py](../src/models/dynamics.py#L230)):
```python
def step_state(...):
    for player_id, player in new_state.roster.items():
        ...
        new_remaining = update_remaining(
            player=player,
            months_passed=delta_t_months,
            extended_years=decision.contract.y_ext if player_id in [] else 0,  # ❌ 空列表！
        )
```

**修复方案**:
1. 在 `Decision` 中添加续约目标球员列表 `extension_targets: List[str]`
2. 或实现续约策略函数，确定哪些球员应该续约
3. 将条件改为 `player_id in decision.contract.extension_targets`

**影响范围**: [dynamics.py](../src/models/dynamics.py), [types.py](../src/core/types.py)

---

### II4. Lagrangian 子问题与可行性泵未被调用

**问题描述**:  
`_solve_lagrangian_subproblem()` 和 `feasibility_pump()` 已定义但未被主流程调用。

**证据** ([bundle.py](../src/solver/bundle.py#L190-L250)):
```python
def _solve_lagrangian_subproblem(self, ...):
    # ✓ 函数实现完整
    ...
    
def feasibility_pump(x_relaxed, integer_indices, ...):
    # ✓ 函数实现完整
    ...
```

但在 `solve()` 方法中：
```python
def solve(self, ...):
    # ❌ 只使用 _solve_qp_subproblem()，未调用 _solve_lagrangian_subproblem()
    x_new = self._solve_qp_subproblem(x, lb, ub)
    # ❌ 未调用 feasibility_pump() 修复整数解
```

**修复方案**:
1. 在求解流程中添加 Lagrangian 松弛迭代
2. 在获得连续解后调用 `feasibility_pump()` 修复整数变量
3. 或使用 `fix_integer_solution()` 作为后处理

**影响范围**: [bundle.py](../src/solver/bundle.py)

---

## 4. III类问题 - 有待讨论并实现

### III1. 抽象函数需要具体实现

**问题描述**:  
$f_{gate}, f_{merc}, f_{perf}, g$ 均为论文抽象函数，当前实现为简化占位形式。

**涉及函数**:

| 函数 | 论文表示 | 当前实现 | 文件位置 |
|------|---------|---------|---------|
| $f_{gate}$ | Eq.23: $Gate_t = f_{gate}(\bm{x}_{tick,t}, S_{sat,t})$ | 简单乘积形式 | [finance.py#L80-L110](../src/models/finance.py#L80) |
| $f_{merc}$ | Eq.24: $Merc_t = f_{merc}(\bm{x}_{merc,t}, S_{sat,t})$ | 简单乘积形式 | [finance.py#L113-L140](../src/models/finance.py#L113) |
| $f_{perf}$ | Eq.19: $Perf_t = f_{perf}(TS_{adj,t})$ | Logistic 映射 | [objective.py#L85-L100](../src/solver/objective.py#L85) |
| $g$ | Eq.17: $g(L_{inj})$ | $\exp(-\kappa \cdot L)$ | [performance.py#L180-L220](../src/models/performance.py#L180) |

**修复方案**:
1. 与论文作者确认函数的期望形式
2. 定义通用接口，允许用户插入自定义函数
3. 提供多种备选实现（线性、幂次、logistic）
4. 在测试中验证函数行为的合理性

---

### III2. 阵容转移规则未实现

**问题描述**:  
论文明确阵容动态包括交易/引援/新秀/底薪合同，但代码未实现对 roster 的增删与薪资更新。

**证据** ([engine.py](../src/engine/engine.py#L165-L170)):
```python
def step(self, ...):
    # ❌ 只设置标志，未真正更新阵容
    roster_changed = (decision.trade.n_st > 0 or 
                     decision.acquisition.y_star or
                     decision.contract.y_ext > 0)
```

([dynamics.py](../src/models/dynamics.py)):
```python
# 未看到任何添加/删除球员的逻辑
```

**应实现的操作**:

| 决策变量 | 阵容操作 |
|---------|---------|
| `y_star = 1` | 添加明星球员到 roster，增加相应薪资 |
| `n_st > 0` | 交易 n_st 名球员，移除并换入新球员 |
| `r_rookie > 0` | 添加新秀球员，根据选秀顺位分配薪资 |
| `n_min > 0` | 添加底薪球员，使用联盟最低薪资 |
| `y_ext > 0` | 给目标球员续约，延长 remaining_years |

**修复方案**:
1. 定义 `RosterTransition` 类封装阵容变更逻辑
2. 实现 `apply_acquisition()`, `apply_trade()`, `apply_contract()` 方法
3. 在 `step_state()` 中调用阵容转移函数
4. 更新 `total_salary` 和 `roster_size`

**影响范围**: [dynamics.py](../src/models/dynamics.py), [engine.py](../src/engine/engine.py), [state.py](../src/core/state.py)

---

## 5. 问题优先级排序

根据对模型正确性的影响程度排序：

| 优先级 | 问题ID | 问题描述 | 影响程度 |
|--------|--------|----------|----------|
| P0 | I1 | Eq.22–25 链路断裂 | 收入计算完全错误 |
| P0 | I4 | Eq.30 目标函数缺少时域累积 | 优化目标错误 |
| P0 | I6 | 竞争力约束链路问题 | 约束不生效 |
| P1 | II1 | CVaR 预算约束未接入 | 风险控制失效 |
| P1 | II2 | DRO 伤病系数未使用 | DRO 框架失效 |
| P1 | III2 | 阵容转移规则未实现 | 决策无法执行 |
| P2 | I2 | PPS 使用默认权重 | 参数不准确 |
| P2 | I3 | 期望上场时间启发式 | 参数不准确 |
| P2 | I5 | 终端价值估算简化 | 长期价值不准确 |
| P2 | II3 | 续约逻辑不生效 | 合同决策失效 |
| P3 | II4 | Lagrangian/可行性泵未调用 | 求解质量下降 |
| P3 | III1 | 抽象函数占位实现 | 需要参数化 |

---

## 6. 下一步行动

1. **创建修复特性规格** - 使用 `/speckit.specify` 创建修复计划
2. **按优先级顺序修复** - P0 → P1 → P2 → P3
3. **编写测试用例** - 每个修复需要对应的单元/集成测试
4. **更新公式映射文档** - 确保所有公式都有正确的代码对应

---

## 附录：代码位置索引

| 文件 | 关联问题 | 描述 |
|------|---------|------|
| [src/models/finance.py](../src/models/finance.py) | I1, I5, III1 | 财务模型 |
| [src/models/performance.py](../src/models/performance.py) | I2, I3, I6, II2, III1 | 绩效模型 |
| [src/solver/objective.py](../src/solver/objective.py) | I4, II2, III1 | 目标函数 |
| [src/solver/constraints.py](../src/solver/constraints.py) | I6, II1 | 约束函数 |
| [src/engine/engine.py](../src/engine/engine.py) | I1, II2, III2 | 决策引擎 |
| [src/models/dynamics.py](../src/models/dynamics.py) | II3, III2 | 状态动力学 |
| [src/solver/bundle.py](../src/solver/bundle.py) | II4 | Bundle Method |
