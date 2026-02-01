# Formula-to-Code Mapping: 论文公式与代码位置映射表

**Feature Branch**: `001-nyk-adms-model`  
**Date**: 2026-02-01  
**Purpose**: 确保 1:1 完美复刻，每个论文公式都有对应代码实现

---

## 映射约定

- **Eq.**: 论文公式编号
- **File:Line**: 源代码位置（实现后填写行号）
- **Test**: 对应单元测试函数
- **Status**: ⬜ 未实现 / 🔄 开发中 / ✅ 已实现并测试

---

## 1. 绩效模型 (Section 3.2)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| 1 | 胜场映射 | $\text{Wins}_t = a_0 + a_1 \cdot TS_{\text{adj},t}$ | `models/performance.py::wins_from_strength()` | `test_performance.py::test_eq1_wins` | ⬜ |
| 2 | 球员绩效分 | $PPS_{i,t} = \text{base}_i + \text{growth}_i \cdot \exp_i$ | `models/performance.py::compute_pps()` | `test_performance.py::test_eq2_pps` | ⬜ |
| 3 | 潜力计算 | $Pot_{i,t} = f_{pot}(\text{age}_i, PPS_{i,t})$ | `models/performance.py::compute_potential()` | `test_performance.py::test_eq3_potential` | ⬜ |
| 4 | 原始团队强度 | $TS_{\text{raw},t} = \sum_{i \in R_t} w_i \cdot PPS_{i,t}$ | `models/performance.py::compute_ts_raw()` | `test_performance.py::test_eq4_ts_raw` | ⬜ |
| 5 | 化学反应系数 | $\text{Chem}_t = f_{chem}(\text{Streak}_t, \text{DaysStable}_t)$ | `models/performance.py::compute_chemistry()` | `test_performance.py::test_eq5_chemistry` | ⬜ |
| 6 | DRO 伤病系数 | $\text{Inj}_t = g(L_{\text{inj},t}) \in (0, 1]$ | `models/performance.py::compute_injury_dro()` | `test_performance.py::test_eq6_injury` | ⬜ |
| 7 | 调整后团队强度 | $TS_{\text{adj},t} = TS_{\text{raw},t} \cdot \text{Chem}_t \cdot \text{Inj}_t \cdot \text{Staff}_t$ | `models/performance.py::compute_ts_adj()` | `test_performance.py::test_eq7_ts_adj` | ⬜ |

---

## 2. 状态更新方程 (Section 3.3)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| 8 | 现金更新 | $\text{Cash}_{t+1} = \text{Cash}_t + \text{Revenue}_t - \text{Cost}_t - \text{DebtService}_t$ | `models/dynamics.py::update_cash()` | `test_dynamics.py::test_eq8_cash` | ⬜ |
| 9 | 债务更新 | $\text{Debt}_{t+1} = \text{Debt}_t \cdot (1 + r_d / 12) - \text{Principal}_t$ | `models/dynamics.py::update_debt()` | `test_dynamics.py::test_eq9_debt` | ⬜ |
| 10 | 阵容稳定天数 | $\text{DaysStable}_{t+1} = \text{DaysStable}_t + 30 \cdot \mathbb{1}[\text{NoTrade}]$ | `models/dynamics.py::update_days_stable()` | `test_dynamics.py::test_eq10_stability` | ⬜ |
| 11 | 连胜/连败更新 | $\text{Streak}_{t+1} = f_{streak}(\text{Streak}_t, \text{WinRate}_t)$ | `models/dynamics.py::update_streak()` | `test_dynamics.py::test_eq11_streak` | ⬜ |
| 12 | 球员 PPS 更新 | $PPS_{i,t+1} = PPS_{i,t} + \Delta_{train} - \Delta_{age}$ | `models/dynamics.py::update_pps()` | `test_dynamics.py::test_eq12_pps_update` | ⬜ |
| 13 | 潜力更新 | $Pot_{i,t+1} = Pot_{i,t} \cdot \gamma_{decay}$ | `models/dynamics.py::update_potential()` | `test_dynamics.py::test_eq13_potential_update` | ⬜ |
| 14 | 耐久性更新 | $Dur_{i,t+1} = Dur_{i,t} - \Delta_{wear} + \Delta_{recovery}$ | `models/dynamics.py::update_durability()` | `test_dynamics.py::test_eq14_durability` | ⬜ |
| 15 | 剩余合同更新 | $Rem_{i,t+1} = \max(0, Rem_{i,t} - \frac{1}{12})$ | `models/dynamics.py::update_remaining()` | `test_dynamics.py::test_eq15_remaining` | ⬜ |

---

## 3. 财务模型 (Section 4)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| F1 | 饱和度计算 | $s_{\text{sat},t} = \alpha \cdot \text{Perf}_t + \beta \cdot \text{Brand}_t$ | `models/finance.py::compute_saturation()` | `test_finance.py::test_saturation` | ⬜ |
| F2 | 门票收入 | $\text{Gate}_t = f_{\text{gate}}(x_{\text{tick}}, s_{\text{sat},t})$ | `models/finance.py::compute_gate_revenue()` | `test_finance.py::test_gate_revenue` | ⬜ |
| F3 | 商品收入 | $\text{Merc}_t = f_{\text{merc}}(x_{\text{merc}}, s_{\text{sat},t})$ | `models/finance.py::compute_merch_revenue()` | `test_finance.py::test_merch_revenue` | ⬜ |
| F4 | 场馆收入 | $\text{Venue}_t = f_{\text{ven}}(x_{\text{ven}}, \text{Attendance}_t)$ | `models/finance.py::compute_venue_revenue()` | `test_finance.py::test_venue_revenue` | ⬜ |
| F5 | 总收入 | $\text{Revenue}_t = \text{Gate}_t + \text{Merc}_t + \text{Venue}_t + \text{TV}_t$ | `models/finance.py::compute_total_revenue()` | `test_finance.py::test_total_revenue` | ⬜ |
| F6 | 薪资成本 | $\text{Salary}_t = \sum_{i \in R_t} \text{Sal}_{i,t}$ | `models/finance.py::compute_salary_cost()` | `test_finance.py::test_salary_cost` | ⬜ |
| F7 | 奢侈税 | $\text{LuxTax}_t = f_{\text{tax}}(\text{Salary}_t - \text{Cap}_t)$ | `models/finance.py::compute_luxury_tax()` | `test_finance.py::test_luxury_tax` | ⬜ |
| F8 | 运营成本 | $\text{OpEx}_t = f_{\text{opex}}(x_{\text{ven}})$ | `models/finance.py::compute_operating_cost()` | `test_finance.py::test_operating_cost` | ⬜ |
| F9 | 总成本 | $\text{Cost}_t = \text{Salary}_t + \text{LuxTax}_t + \text{OpEx}_t$ | `models/finance.py::compute_total_cost()` | `test_finance.py::test_total_cost` | ⬜ |
| F10 | 税前利润 | $\text{EBITDA}_t = \text{Revenue}_t - \text{Cost}_t$ | `models/finance.py::compute_ebitda()` | `test_finance.py::test_ebitda` | ⬜ |
| F11 | 税后利润 | $\pi_t = \text{EBITDA}_t \cdot (1 - \tau)$ | `models/finance.py::compute_profit()` | `test_finance.py::test_profit` | ⬜ |

---

## 4. DRO 与 CVaR (Section 5)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| 16 | 矩基模糊集 | $\mathcal{P} = \{P : \| \mathbb{E}[\xi] - \hat{\mu} \| \leq \rho_\mu, \| \text{Var}[\xi] - \hat{\sigma}^2 \| \leq \rho_\sigma \}$ | `scenarios/ambiguity.py::MomentAmbiguitySet` | `test_ambiguity.py::test_eq16_ambiguity` | ⬜ |
| 17 | CVaR 主约束 | $\text{CVaR}_\alpha(\pi) = \zeta + \frac{1}{1-\alpha} \mathbb{E}[(\pi - \zeta)^-]$ | `solver/constraints.py::cvar_main_constraint()` | `test_constraints.py::test_eq17_cvar_main` | ⬜ |
| 18 | CVaR 辅助约束 | $\zeta - \pi_\omega \leq u_\omega, \quad u_\omega \geq 0$ | `solver/constraints.py::cvar_aux_constraint()` | `test_constraints.py::test_eq18_cvar_aux` | ⬜ |

---

## 5. 优化目标 (Section 6)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| O1 | 主目标函数 | $\max \mathbb{E}_P[\sum_{t=0}^{H-1} \beta^t \pi_t] - w \cdot \mathbb{E}_P[\sum_{t=0}^{T_0} (S^{\min} - S_t)^+]$ | `solver/objective.py::build_objective()` | `test_objective.py::test_main_objective` | ⬜ |
| O2 | 竞争力惩罚 | $\text{Penalty}_t = (S^{\min} - S_t)^+ = \max(0, S^{\min} - S_t)$ | `solver/objective.py::competitiveness_penalty()` | `test_objective.py::test_penalty` | ⬜ |

---

## 6. 约束条件 (Section 6.2)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| C1 | 流动性约束 | $\text{Cash}_t \geq 0, \forall t$ | `solver/constraints.py::liquidity_constraint()` | `test_constraints.py::test_liquidity` | ⬜ |
| C2 | DSCR 约束 | $\frac{\text{EBITDA}_t}{\text{DebtService}_t} \geq \text{DSCR}^{\min}$ | `solver/constraints.py::dscr_constraint()` | `test_constraints.py::test_dscr` | ⬜ |
| C3 | CVaR 尾部预算 | $\text{CVaR}_\alpha(\pi) \geq -\eta \cdot \mathbb{E}[\pi]$ | `solver/constraints.py::cvar_budget_constraint()` | `test_constraints.py::test_cvar_budget` | ⬜ |
| C4 | 阵容规模约束 | $12 \leq |R_t| \leq 15$ | `solver/constraints.py::roster_size_constraint()` | `test_constraints.py::test_roster_size` | ⬜ |
| C5 | 工资帽软约束 | $\sum_i \text{Sal}_{i,t} \leq \text{Cap}_t + \text{Exception}_t$ | `solver/constraints.py::salary_cap_constraint()` | `test_constraints.py::test_salary_cap` | ⬜ |
| C6 | 硬上限约束 | $\sum_i \text{Sal}_{i,t} \leq \text{Apron}_t$ | `solver/constraints.py::apron_constraint()` | `test_constraints.py::test_apron` | ⬜ |

---

## 7. 求解算法 (Section 7)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| L1 | Lagrangian 松弛 | $L(\lambda) = f(x) + \lambda^T g(x)$ | `solver/lagrangian.py::compute_lagrangian()` | `test_lagrangian.py::test_lagrangian` | ⬜ |
| B1 | Bundle 主问题 | $\min_\lambda \max_k \{f_k + g_k^T(\lambda - \lambda_k)\} + \frac{\mu}{2}\|\lambda\|^2$ | `solver/bundle.py::bundle_master_step()` | `test_bundle.py::test_master_step` | ⬜ |
| B2 | 子问题求解 | $x^*(\lambda) = \arg\min_x \{c^T x + \lambda^T Ax\}$ | `solver/subproblems.py::solve_subproblem()` | `test_subproblems.py::test_subproblem` | ⬜ |
| F1 | 可行性泵 | $\min_x \|x - x^{\text{int}}\|_1 \text{ s.t. } Ax \leq b$ | `solver/feasibility.py::feasibility_pump()` | `test_feasibility.py::test_pump` | ⬜ |

---

## 8. 基线对比 (Section 8)

| ID | 基线描述 | 配置 | 代码位置 | 测试 | Status |
|----|----------|------|----------|------|--------|
| B1 | 纯胜利最大化 | $w = 0$ | `baselines/greedy_win.py` | `test_baselines.py::test_b1_greedy_win` | ⬜ |
| B2 | 纯利润最大化 | $w = 1$ | `baselines/profit_first.py` | `test_baselines.py::test_b2_profit_first` | ⬜ |
| B3 | 确定性优化 | 无 DRO/CVaR | `baselines/deterministic.py` | `test_baselines.py::test_b3_deterministic` | ⬜ |

---

## 9. 评估指标 (Section 8.2)

| ID | 指标描述 | 公式 | 代码位置 | 测试 | Status |
|----|----------|------|----------|------|--------|
| M1 | 累积税后利润 | $\sum_{t=0}^{H-1} \pi_t$ | `baselines/metrics.py::compute_m1_profit()` | `test_metrics.py::test_m1` | ⬜ |
| M2 | 竞争力窗口满足率 | $\frac{1}{T_0} \sum_{t=0}^{T_0} \mathbb{1}[S_t \geq S^{\min}]$ | `baselines/metrics.py::compute_m2_competitiveness()` | `test_metrics.py::test_m2` | ⬜ |
| M3 | 尾部风险违反次数 | $\sum_t \mathbb{1}[\pi_t < \text{CVaR}_\alpha]$ | `baselines/metrics.py::compute_m3_tail_violation()` | `test_metrics.py::test_m3` | ⬜ |

---

## 使用说明

### 开发者

1. 实现公式时，在代码中添加注释引用本表
2. 完成测试后更新 Status 列
3. 填写实际行号到 File:Line 列

### 示例代码注释格式

```python
def compute_pps(base: float, growth: float, experience: int) -> float:
    """
    计算球员绩效分 PPS。
    
    # Formula Ref: Eq. 2 (See contracts/formula-mapping.md)
    # PPS_{i,t} = base_i + growth_i * exp_i
    
    Args:
        base: 基础 PPS 值
        growth: 成长系数
        experience: NBA 经验年数
    
    Returns:
        PPS 值
    """
    return base + growth * experience
```

### 审计

运行以下命令检查覆盖率：

```bash
python scripts/check_formula_coverage.py
```
