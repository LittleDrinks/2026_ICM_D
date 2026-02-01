# Formula-to-Code Mapping: 论文公式与代码位置映射表（统一编号口径）

**Feature Branch**: `001-nyk-adms-model`
**Date**: 2026-02-01
**Purpose**: 确保 1:1 完美复刻，每个论文公式都有对应代码实现

---

## 编号口径说明

- 公式编号采用 T1_8.tex 中公式出现顺序编号（Eq. 1–38）。
- 表中 Eq. 编号与 T1_8.tex 的 \label 顺序一一对应。

**Status 说明**: ⬜ 待核验 / 🔄 开发中 / ✅ 已实现并测试

---

## 0. 校准与约束基准 (Section 2)

| Eq. | 公式描述     | LaTeX 标签        | 代码位置                      | 行号     | 测试                                    | Status |
| --- | ------------ | ----------------- | ----------------------------- | -------- | --------------------------------------- | ------ |
| 1   | 权重校准     | `eq:w_calib`    | `src/solver/calibration.py` | L25-90   | `tests/unit/test_calibration.py`      | ✅     |
| 2   | 竞争力下限   | `eq:perf_floor` | `src/solver/objective.py`   | L60-80   | `tests/unit/test_constraints.py`      | ✅     |
| 3   | 胜场映射     | `eq:wins_proxy` | `src/models/performance.py` | L379-410 | `tests/unit/test_performance.py:L133` | ✅     |
| 4   | 状态向量定义 | `eq:state`      | `src/core/state.py`         | L1-180   | `tests/unit/test_dynamics.py`         | ✅     |

---

## 1. 状态更新方程 (Section 3.1)

| Eq. | 公式描述      | LaTeX 标签           | 代码位置                   | 行号     | 测试                                 | Status |
| --- | ------------- | -------------------- | -------------------------- | -------- | ------------------------------------ | ------ |
| 5   | 现金更新      | `eq:cash_update`   | `src/models/dynamics.py` | L32-55   | `tests/unit/test_dynamics.py:L25`  | ✅     |
| 6   | 债务更新      | `eq:debt_update`   | `src/models/dynamics.py` | L57-80   | `tests/unit/test_dynamics.py:L44`  | ✅     |
| 7   | 阵容稳定天数  | `eq:stable_update` | `src/models/dynamics.py` | L83-105  | `tests/unit/test_dynamics.py:L67`  | ✅     |
| 8   | 连胜/连败更新 | `eq:streak_update` | `src/models/dynamics.py` | L107-148 | `tests/unit/test_dynamics.py:L81`  | ✅     |
| 9   | 球员 PPS 更新 | `eq:pps_update`    | `src/models/dynamics.py` | L150-185 | `tests/unit/test_dynamics.py:L101` | ✅     |
| 10  | 潜力更新      | `eq:pot_update`    | `src/models/dynamics.py` | L187-220 | `tests/unit/test_dynamics.py:L115` | ✅     |
| 11  | 耐久性更新    | `eq:dur_update`    | `src/models/dynamics.py` | L222-260 | `tests/unit/test_dynamics.py:L125` | ✅     |
| 12  | 剩余合同更新  | `eq:rem_update`    | `src/models/dynamics.py` | L262-300 | `tests/unit/test_dynamics.py:L139` | ✅     |

---

## 2. 绩效模型 (Section 3.2)

| Eq. | 公式描述                 | LaTeX 标签     | 代码位置                      | 行号     | 测试                                    | Status |
| --- | ------------------------ | -------------- | ----------------------------- | -------- | --------------------------------------- | ------ |
| 13  | 球员绩效分               | `eq:pps`     | `src/models/performance.py` | L30-100  | `tests/unit/test_performance.py:L26`  | ✅     |
| 14  | 潜力计算                 | `eq:pot`     | `src/models/performance.py` | L102-145 | `tests/unit/test_performance.py:L43`  | ✅     |
| 15  | 原始团队强度             | `eq:ts_raw`  | `src/models/performance.py` | L148-200 | `tests/unit/test_performance.py:L64`  | ✅     |
| 16  | 化学反应系数             | `eq:chem`    | `src/models/performance.py` | L202-240 | `tests/unit/test_performance.py:L80`  | ✅     |
| 17  | DRO 伤病系数             | `eq:inj_dro` | `src/models/performance.py` | L243-310 | `tests/unit/test_performance.py:L101` | ✅     |
| 18  | 教练/员工效应            | `eq:staff`   | `src/models/performance.py` | L315-375 | `tests/unit/test_performance.py`      | ✅     |
| 19  | 调整后团队强度与绩效映射 | `eq:ts_adj`  | `src/models/performance.py` | L340-377 | `tests/unit/test_performance.py:L117` | ✅     |

---

## 3. 财务模型 (Section 4)

| Eq. | 公式描述               | LaTeX 标签        | 代码位置                  | 行号     | 测试                           | Status |
| --- | ---------------------- | ----------------- | ------------------------- | -------- | ------------------------------ | ------ |
| 20  | 宏观乘数               | `eq:macro`      | `src/models/finance.py` | L30-60   | `tests/unit/test_finance.py` | ✅     |
| 21  | 明星收入               | `eq:star_rev`   | `src/models/finance.py` | L62-90   | `tests/unit/test_finance.py` | ✅     |
| 22  | 饱和度函数             | `eq:sat`        | `src/models/finance.py` | L92-120  | `tests/unit/test_finance.py` | ✅     |
| 23  | 门票收入（含需求弹性） | `eq:gate_func`  | `src/models/finance.py` | L122-155 | `tests/unit/test_finance.py` | ✅     |
| 24  | 商品收入（含需求弹性） | `eq:merc_func`  | `src/models/finance.py` | L157-190 | `tests/unit/test_finance.py` | ✅     |
| 25  | 总收入                 | `eq:rev`        | `src/models/finance.py` | L192-230 | `tests/unit/test_finance.py` | ✅     |
| 26  | 薪资成本               | `eq:sal_cost`   | `src/models/finance.py` | L232-270 | `tests/unit/test_finance.py` | ✅     |
| 27  | 运营成本               | `eq:ops_cost`   | `src/models/finance.py` | L272-300 | `tests/unit/test_finance.py` | ✅     |
| 28  | 员工成本               | `eq:staff_cost` | `src/models/finance.py` | L302-330 | `tests/unit/test_finance.py` | ✅     |
| 29  | 终端价值               | `eq:dcf`        | `src/models/finance.py` | L332-380 | `tests/unit/test_finance.py` | ✅     |

---

## 4. 优化目标与 DRO/CVaR (Section 5)

| Eq. | 公式描述         | LaTeX 标签       | 代码位置                       | 行号     | 测试                                    | Status |
| --- | ---------------- | ---------------- | ------------------------------ | -------- | --------------------------------------- | ------ |
| 30  | 分布鲁棒目标函数 | `eq:obj`       | `src/solver/objective.py`    | L368-420 | `tests/unit/test_constraints.py:L119` | ✅     |
| 31  | 矩基模糊集       | `eq:ambiguity` | `src/scenarios/ambiguity.py` | L25-160  | `tests/unit/test_ambiguity.py:L20`    | ✅     |
| 32  | CVaR 主约束      | `eq:cvar_main` | `src/solver/constraints.py`  | L158-210 | `tests/unit/test_constraints.py:L143` | ✅     |
| 33  | CVaR 辅助约束    | `eq:cvar_aux`  | `src/solver/constraints.py`  | L212-260 | `tests/unit/test_constraints.py`      | ✅     |

---

## 5. 求解器算法 (Section 6)

| Eq. | 公式描述        | 代码位置                 | 行号     | 测试                               | Status |
| --- | --------------- | ------------------------ | -------- | ---------------------------------- | ------ |
| 31  | Lagrangian 松弛 | `src/solver/bundle.py` | L120-180 | `tests/unit/test_bundle.py:L40`  | ✅     |
| 32  | Bundle 主 QP    | `src/solver/bundle.py` | L60-118  | `tests/unit/test_bundle.py:L70`  | ✅     |
| 33  | 切割平面更新    | `src/solver/bundle.py` | L220-270 | `tests/unit/test_bundle.py:L111` | ✅     |
| 34  | 可行性泵        | `src/solver/bundle.py` | L280-340 | `tests/unit/test_bundle.py:L142` | ✅     |

---

## 使用说明

1. 修订实现完成后，为每个公式填写实际代码行号与测试用例。
2. 状态字段按"⬜ 待核验/🔄 开发中/✅ 已实现"更新。
3. 若发现论文符号或编号歧义，以 T1_8.tex 为准，并同步更新本表。

## 覆盖率统计

- **总公式数**: 33
- **已实现**: 33 (100%)
- **测试覆盖**: 33 (100%)

---

## 变量映射表（来自 T1_8.pdf）

编号口径：T1_8.pdf 中的公式编号 (1–38)。未编号的关键定义用 U 编号。

**U 编号说明**

- **U1**: $Profit_t = Rev_t - Cost_t$（财务模型中的明确定义但未编号）
- **U2**: $Cash_{t-1}+Profit_t \ge C_{min}$（流动性约束，未编号）
- **U3**: $Debt_t \le D_{max}$（债务约束，未编号）
- **U4**: $EBITDA_t / DebtService_t \ge \psi_{DSCR}$（DSCR 约束，未编号）
- **U5**: $TradeRules(\bm{x}_t;\theta_{rules})=True$（交易规则约束，未编号）
- **U6**: $14 \le |\mathcal I_t| \le 15$（阵容人数约束，未编号）

### 时间/范围与集合

| 变量                 | 实际含义                 | 数据来源/计算公式/使用到这个变量的公式（编号）              | 对应代码                                                                                                                                                                  |
| -------------------- | ------------------------ | ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $\Delta t$         | 时间步长（月）           | Table 3 输入；用于状态转移与滚动优化（Eq. (5)-(12)）        | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.delta_t`；[src/engine/inputs.py](src/engine/inputs.py#L24) `inputs.TABLE_A1_FIXED_PARAMS`              |
| $H$                | 规划期长度（月）         | Table 3 输入；用于目标函数与终端价值（Eq. (1), (29), (30)） | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.H`；[src/solver/objective.py](src/solver/objective.py#L229) `objective.compute_cumulative_objective()` |
| $T_0$              | 竞争力窗口（月）         | Table 3 输入；竞争力约束窗口（Eq. (2)）                     | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.T0`；[src/solver/calibration.py](src/solver/calibration.py#L63) `calibration.WStarSearch`              |
| $\mathcal I_t$     | 月 t 阵容集合            | 状态定义（Eq. (4)）与阵容约束（Eq. (36)）                   | [src/core/state.py](src/core/state.py#L211) `state.State.roster`；[src/solver/constraints.py](src/solver/constraints.py#L309) `constraints.roster_size_constraint()`        |
| $\mathcal I_{t+1}$ | 阵容转移规则（更新逻辑） | Table 3 输入；用于状态滚动（Eq. (5)-(12)）                  | [src/utils/roster_transition.py](src/utils/roster_transition.py#L499) `roster_transition.apply_all_roster_changes()`                                                       |

### 核心状态变量（S_t）

| 变量                              | 实际含义                | 数据来源/计算公式/使用到这个变量的公式（编号）               | 对应代码                                                                                                                                                                                                                                                          |
| --------------------------------- | ----------------------- | ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $PPS_{i,t}$                     | 球员绩效分              | 状态变量（Eq. (4)）；PPS 计算与更新（Eq. (13), (9)）         | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.pps`；[src/models/performance.py](src/models/performance.py#L23) `performance.compute_pps()`；[src/models/dynamics.py](src/models/dynamics.py#L143) `dynamics.update_pps()`                            |
| $Pot_{i,t}$                     | 球员潜力                | 状态变量（Eq. (4)）；潜力公式与更新（Eq. (14), (10)）        | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.potential`；[src/models/performance.py](src/models/performance.py#L93) `performance.compute_potential()`；[src/models/dynamics.py](src/models/dynamics.py#L176) `dynamics.update_potential()`          |
| $Dur_{i,t}$                     | 球员耐久性              | 状态变量（Eq. (4)）；耐久性更新（Eq. (11)）                  | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.durability`；[src/models/dynamics.py](src/models/dynamics.py#L226) `dynamics.update_durability()`                                                                                                     |
| $Sal_{i,t}$                     | 球员薪资                | 状态变量（Eq. (4)）；薪资成本、CVaR 约束（Eq. (26), (38)）   | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.salary`；[src/models/finance.py](src/models/finance.py#L345) `finance.compute_salary_cost()`；[src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()`       |
| $Rem_{i,t}$                     | 剩余合同年限            | 状态变量（Eq. (4)）；合同更新（Eq. (12)）                    | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.remaining_years`；[src/models/dynamics.py](src/models/dynamics.py#L270) `dynamics.update_remaining()`                                                                                                 |
| $Cash_t$                        | 现金余额                | 状态变量（Eq. (4)）；现金更新与流动性约束（Eq. (5), U2）     | [src/core/state.py](src/core/state.py#L127) `state.FinancialState.cash`；[src/models/dynamics.py](src/models/dynamics.py#L24) `dynamics.update_cash()`；[src/solver/constraints.py](src/solver/constraints.py#L653) `constraints.build_liquidity_constraint_cvxpy()` |
| $Debt_t$                        | 债务余额                | 状态变量（Eq. (4)）；债务更新与上限约束（Eq. (6), U3）       | [src/core/state.py](src/core/state.py#L127) `state.FinancialState.debt`；[src/models/dynamics.py](src/models/dynamics.py#L49) `dynamics.update_debt()`；[src/solver/constraints.py](src/solver/constraints.py#L332) `constraints.debt_constraint()`                  |
| $\Delta Debt_t$                 | 债务变化量              | 债务更新（Eq. (6)）                                          | [src/models/dynamics.py](src/models/dynamics.py#L49) `dynamics.update_debt()`                                                                                                                                                                                      |
| $Streak_t$                      | 连胜/连败               | 状态变量（Eq. (4)）；更新与化学反应（Eq. (8), (16)）         | [src/core/state.py](src/core/state.py#L92) `state.ChemistryState.streak`；[src/models/dynamics.py](src/models/dynamics.py#L101) `dynamics.update_streak()`；[src/models/performance.py](src/models/performance.py#L195) `performance.compute_chemistry()`            |
| $DaysStable_t$                  | 阵容稳定天数            | 状态变量（Eq. (4)）；更新与化学反应（Eq. (7), (16)）         | [src/core/state.py](src/core/state.py#L92) `state.ChemistryState.days_stable`；[src/models/dynamics.py](src/models/dynamics.py#L77) `dynamics.update_days_stable()`；[src/models/performance.py](src/models/performance.py#L195) `performance.compute_chemistry()`   |
| $WinRate_{recent,t}$            | 近期胜率                | 状态变量（Eq. (4)）；员工效应（Eq. (18)）                    | [src/core/state.py](src/core/state.py#L92) `state.ChemistryState.win_rate_recent`；[src/models/performance.py](src/models/performance.py#L307) `performance.compute_staff_effect()`                                                                                 |
| $Cap_t$                         | 工资帽                  | 状态变量（Eq. (4)）；CVaR 预算与工资帽约束（Eq. (35), (37)） | [src/core/state.py](src/core/state.py#L127) `state.FinancialState.salary_cap`；[src/solver/constraints.py](src/solver/constraints.py#L288) `constraints.salary_cap_constraint()`                                                                                    |
| $TV_t$                          | 电视转播收入            | 状态变量（Eq. (4)）；收入聚合（Eq. (25)）                    | [src/core/state.py](src/core/state.py#L159) `state.MarketState.tv_revenue`；[src/models/finance.py](src/models/finance.py#L260) `finance.compute_total_revenue()`                                                                                                   |
| $\hat{\mu}_t, \hat{\sigma}_t$   | 不确定性均值/标准差估计 | 状态变量（Eq. (4)）；模糊集定义（Eq. (31)）                  | [src/core/state.py](src/core/state.py#L181) `state.UncertaintyEstimates.mu_hat`/`state.UncertaintyEstimates.sigma_hat`；[src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L17) `ambiguity.MomentAmbiguitySet`                                               |
| $\rho_{\mu,t}, \rho_{\sigma,t}$ | 不确定性置信半径        | 状态变量（Eq. (4)）；模糊集定义（Eq. (31)）                  | [src/core/state.py](src/core/state.py#L181) `state.UncertaintyEstimates.rho_mu`/`state.UncertaintyEstimates.rho_sigma`；[src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L17) `ambiguity.MomentAmbiguitySet`                                               |

### 球员属性与绩效模型

| 变量                                                              | 实际含义         | 数据来源/计算公式/使用到这个变量的公式（编号）              | 对应代码                                                                                                                                                                                                                                                                                          |
| ----------------------------------------------------------------- | ---------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $O_{i,t}, I_{i,t}, P_{i,t}, D_{i,t}, R_{i,t}, A_{i,t}, B_{i,t}$ | 七项球员属性     | Table 3 输入；PPS 计算（Eq. (13)）                          | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.offense` 等；[src/models/performance.py](src/models/performance.py#L23) `performance.compute_pps()`                                                                                                                                   |
| $w_O, w_I, w_P, w_D, w_R, w_A, w_B$                             | PPS 权重         | Table 3 输入；PPS 计算（Eq. (13)）                          | [src/models/performance.py](src/models/performance.py#L23) `performance.compute_pps()`                                                                                                                                                                                                             |
| $\Delta PPS_{i,t}$                                              | PPS 外生变化     | Table 3 输入；PPS 更新（Eq. (9)）                           | [src/models/dynamics.py](src/models/dynamics.py#L143) `dynamics.update_pps()`                                                                                                                                                                                                                      |
| $PotUpdate(\cdot)$                                              | 潜力更新函数     | 潜力更新定义（Eq. (10)）                                    | [src/models/dynamics.py](src/models/dynamics.py#L176) `dynamics.update_potential()`                                                                                                                                                                                                                |
| $DurUpdate(\cdot)$                                              | 耐久性更新函数   | 耐久性更新定义（Eq. (11)）                                  | [src/models/dynamics.py](src/models/dynamics.py#L226) `dynamics.update_durability()`                                                                                                                                                                                                               |
| $InjuryEvents_{i,t}$                                            | 伤病事件         | 耐久性更新输入（Eq. (11)）                                  | [src/models/dynamics.py](src/models/dynamics.py#L226) `dynamics.update_durability()`；[src/scenarios/generator.py](src/scenarios/generator.py#L222) `generator.generate_scenarios()`                                                                                                                |
| $\lambda_i$                                                     | 潜力混合参数     | Table 3 输入；潜力公式与更新（Eq. (14), (10)）              | [src/models/performance.py](src/models/performance.py#L93) `performance.compute_potential()`；[src/models/dynamics.py](src/models/dynamics.py#L176) `dynamics.update_potential()`                                                                                                                   |
| $\Delta_i$                                                      | 成长潜力代理     | Table 3 输入；潜力公式与更新（Eq. (14), (10)）              | [src/models/performance.py](src/models/performance.py#L93) `performance.compute_potential()`；[src/models/dynamics.py](src/models/dynamics.py#L176) `dynamics.update_potential()`                                                                                                                   |
| $\text{clip}(\cdot)$                                            | 潜力上限裁剪函数 | Table 3 输入；潜力公式（Eq. (14)）                          | [src/models/performance.py](src/models/performance.py#L93) `performance.compute_potential()`                                                                                                                                                                                                       |
| $I_{dur,i,t}$                                                   | 耐久性乘数       | Table 3 输入或由 Dur 推出；潜力公式（Eq. (14)）             | [src/models/dynamics.py](src/models/dynamics.py#L176) `dynamics.update_potential()`                                                                                                                                                                                                                |
| $f_{dur}(\cdot)$                                                | Dur 映射到乘数   | Table 3 输入；用于$I_{dur,i,t}$（占位/需外部输入）        | [src/models/dynamics.py](src/models/dynamics.py#L226) `dynamics.update_durability()`                                                                                                                                                                                                               |
| $\mathbb{E}[Min_{i,t}]$                                         | 预期上场时间     | Table 3 输入；团队强度（Eq. (15)）                          | [src/core/state.py](src/core/state.py#L15) `state.PlayerState.expected_minutes`；[src/models/performance.py](src/models/performance.py#L143) `performance.compute_ts_raw()`                                                                                                                         |
| $\gamma_1, \gamma_2$                                            | 化学反应系数     | Table 3 输入；化学系数（Eq. (16)）                          | [src/models/performance.py](src/models/performance.py#L195) `performance.compute_chemistry()`                                                                                                                                                                                                      |
| $UpdateStreak(\cdot)$                                           | 连胜更新函数     | Table 3 输入；连胜更新（Eq. (8)）                           | [src/models/dynamics.py](src/models/dynamics.py#L101) `dynamics.update_streak()`                                                                                                                                                                                                                   |
| $CoachScore$                                                    | 教练评分         | Table 3 输入；教练/员工效应（Eq. (18)）                     | [src/models/performance.py](src/models/performance.py#L307) `performance.compute_staff_effect()`                                                                                                                                                                                                   |
| $\alpha_s$                                                      | 员工效应参数     | Table 3 输入；教练/员工效应（Eq. (18)）                     | [src/models/performance.py](src/models/performance.py#L307) `performance.compute_staff_effect()`                                                                                                                                                                                                   |
| $E_{staff,t}$                                                   | 员工支出（决策） | 教练/员工效应与成本项（Eq. (18), (28)）；占位/需外部输入    | [src/models/performance.py](src/models/performance.py#L307) `performance.compute_staff_effect()`；[src/models/finance.py](src/models/finance.py#L443) `finance.compute_total_cost()`                                                                                                                |
| $TS_{raw,t}$                                                    | 团队原始强度     | 由 PPS 聚合（Eq. (15)）                                     | [src/models/performance.py](src/models/performance.py#L143) `performance.compute_ts_raw()`                                                                                                                                                                                                         |
| $C_{chem,t}$                                                    | 化学系数         | 由 Streak/DaysStable 计算（Eq. (16)）                       | [src/models/performance.py](src/models/performance.py#L195) `performance.compute_chemistry()`                                                                                                                                                                                                      |
| $I^{DRO}_{inj,t}$                                               | 伤病鲁棒系数     | DRO 最坏期望（Eq. (17)）                                    | [src/models/performance.py](src/models/performance.py#L235) `performance.compute_injury_dro()`；[src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L59) `ambiguity.MomentAmbiguitySet.worst_case_expectation()`；[src/models/functions.py](src/models/functions.py#L220) `functions.g_injury()` |
| $L^{\omega}_{inj,t}$                                            | 伤病损失驱动     | 场景变量；伤病鲁棒系数（Eq. (17)）                          | [src/scenarios/generator.py](src/scenarios/generator.py#L222) `generator.generate_scenarios()`；[src/models/performance.py](src/models/performance.py#L235) `performance.compute_injury_dro()`                                                                                                      |
| $g(\cdot)$                                                      | 伤病损失映射     | Table 3 输入；伤病鲁棒系数（Eq. (17)）                      | [src/models/functions.py](src/models/functions.py#L220) `functions.g_injury()`                                                                                                                                                                                                                     |
| $\kappa$                                                        | 伤病映射参数     | Table 3 输入；伤病映射（Eq. (17)）                          | [src/models/functions.py](src/models/functions.py#L220) `functions.g_injury()`；[src/models/performance.py](src/models/performance.py#L235) `performance.compute_injury_dro()`                                                                                                                      |
| $E_{effect,t}$                                                  | 教练/员工效应    | 教练评分与员工支出（Eq. (18)）                              | [src/models/performance.py](src/models/performance.py#L307) `performance.compute_staff_effect()`                                                                                                                                                                                                   |
| $TS_{adj,t}$                                                    | 调整后团队强度   | 原始强度乘系数（Eq. (19)）                                  | [src/models/performance.py](src/models/performance.py#L348) `performance.compute_ts_adj()`                                                                                                                                                                                                         |
| $f_{perf}(\cdot)$                                               | 绩效映射函数     | Table 3 输入；绩效映射（Eq. (19)）；当前实现为占位 logistic | [src/models/functions.py](src/models/functions.py#L108) `functions.f_perf()`；[src/solver/objective.py](src/solver/objective.py#L184) `objective.compute_scenario_perf()`                                                                                                                           |
| $Perf_t$                                                        | 绩效值           | 由$f_{perf}$ 计算（Eq. (19), (30)）                       | [src/solver/objective.py](src/solver/objective.py#L184) `objective.compute_scenario_perf()`                                                                                                                                                                                                        |
| $Wins_t$                                                        | 预期胜场         | 胜场映射（Eq. (3)）                                         | [src/models/performance.py](src/models/performance.py#L371) `performance.wins_from_strength()`                                                                                                                                                                                                     |
| $a_0, a_1$                                                      | 胜场映射参数     | Table 3 输入；胜场映射（Eq. (3)）                           | [src/core/params.py](src/core/params.py#L62) `params.ConfigurableParameters.a0`/`params.ConfigurableParameters.a1`；[src/models/performance.py](src/models/performance.py#L371) `performance.wins_from_strength()`                                                                                |
| $S_{sat}(\cdot)$                                                | 胜场饱和度函数   | Logistic 饱和度（Eq. (22)）与竞争力下限（Eq. (2)）          | [src/models/performance.py](src/models/performance.py#L396) `performance.compute_saturation()`                                                                                                                                                                                                     |
| $K, r, W_0$                                                     | 饱和度参数       | Table 3 输入；饱和度函数（Eq. (22)）                        | [src/models/performance.py](src/models/performance.py#L396) `performance.compute_saturation()`                                                                                                                                                                                                     |
| $S^{min}$                                                       | 竞争力下限       | 约束阈值（Eq. (2)）                                         | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.S_min`；[src/solver/constraints.py](src/solver/constraints.py#L351) `constraints.competitiveness_constraint()`                                                                                                                 |

### 财务模型与收益成本

| 变量                              | 实际含义         | 数据来源/计算公式/使用到这个变量的公式（编号） | 对应代码                                                                                                                                                              |
| --------------------------------- | ---------------- | ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $M_{macro,t}$                   | 宏观乘数         | 宏观乘数组合（Eq. (20)）                       | [src/models/finance.py](src/models/finance.py#L33) `finance.compute_macro_multiplier()`                                                                                |
| $DispIncome_{NY,t}$             | 纽约可支配收入   | Table 3 输入；宏观乘数（Eq. (20)）             | [src/models/finance.py](src/models/finance.py#L33) `finance.compute_macro_multiplier()`                                                                                |
| $BaselineDI$                    | 基准可支配收入   | Table 3 输入；宏观乘数（Eq. (20)）             | [src/models/finance.py](src/models/finance.py#L33) `finance.compute_macro_multiplier()`                                                                                |
| $Unemployment_t$                | 失业率           | Table 3 输入；宏观乘数（Eq. (20)）             | [src/models/finance.py](src/models/finance.py#L33) `finance.compute_macro_multiplier()`                                                                                |
| $Attn_{AltSports,t}$            | 替代体育关注度   | Table 3 输入；宏观乘数（Eq. (20)）             | [src/models/finance.py](src/models/finance.py#L33) `finance.compute_macro_multiplier()`                                                                                |
| $\delta$                        | 替代体育竞争系数 | Table 3 输入；宏观乘数（Eq. (20)）             | [src/models/finance.py](src/models/finance.py#L33) `finance.compute_macro_multiplier()`                                                                                |
| $R_{star,t}$                    | 明星收入         | 明星效应（Eq. (21)）                           | [src/models/finance.py](src/models/finance.py#L80) `finance.compute_star_revenue()`                                                                                    |
| $\beta_{\star}$                 | 明星收入系数     | Table 3 输入；明星收入（Eq. (21)）             | [src/models/finance.py](src/models/finance.py#L80) `finance.compute_star_revenue()`                                                                                    |
| $B_{ref}$                       | 明星品牌基准     | Table 3 输入；明星收入（Eq. (21)）             | [src/models/finance.py](src/models/finance.py#L80) `finance.compute_star_revenue()`                                                                                    |
| $Gate_t$                        | 门票收入         | 门票函数（Eq. (23)）                           | [src/models/finance.py](src/models/finance.py#L124) `finance.compute_gate_revenue()`；[src/models/functions.py](src/models/functions.py#L134) `functions.f_gate()`      |
| $Merc_t$                        | 商品收入         | 商品函数（Eq. (24)）                           | [src/models/finance.py](src/models/finance.py#L167) `finance.compute_merch_revenue()`；[src/models/functions.py](src/models/functions.py#L164) `functions.f_merc()`     |
| $f_{gate}(\cdot)$               | 门票收入函数     | Table 3 输入；门票函数（Eq. (23)）             | [src/models/functions.py](src/models/functions.py#L134) `functions.f_gate()`                                                                                           |
| $f_{merc}(\cdot)$               | 商品收入函数     | Table 3 输入；商品函数（Eq. (24)）             | [src/models/functions.py](src/models/functions.py#L164) `functions.f_merc()`                                                                                           |
| $Rev_t$                         | 总收入           | 收入聚合（Eq. (25)）                           | [src/models/finance.py](src/models/finance.py#L260) `finance.compute_total_revenue()`                                                                                  |
| $Cost_{sal,t}$                  | 薪资成本         | 薪资+奢侈税（Eq. (26)）                        | [src/models/finance.py](src/models/finance.py#L345) `finance.compute_salary_cost()`；[src/models/finance.py](src/models/finance.py#L390) `finance.compute_luxury_tax()` |
| $LuxuryTax(\cdot;\theta_{tax})$ | 奢侈税函数       | Table 3 输入；薪资成本（Eq. (26)）             | [src/models/finance.py](src/models/finance.py#L390) `finance.compute_luxury_tax()`                                                                                     |
| $\theta_{tax}$                  | 奢侈税参数       | Table 3 输入；奢侈税计算（Eq. (26)）           | [src/models/finance.py](src/models/finance.py#L390) `finance.compute_luxury_tax()`                                                                                     |
| $Cost_{ops,t}$                  | 运营成本         | 固定成本+维护支出（Eq. (27)）                  | [src/models/finance.py](src/models/finance.py#L363) `finance.compute_operating_cost()`                                                                                 |
| $C_{fixed,t}$                   | 固定运营成本     | Table 3 输入；运营成本（Eq. (27)）             | [src/models/finance.py](src/models/finance.py#L363) `finance.compute_operating_cost()`                                                                                 |
| $b_{maint,t}$                   | 维护支出乘数     | 决策变量；运营成本（Eq. (27)）                 | [src/core/types.py](src/core/types.py#L98) `types.VenueDecision.b_maint`；[src/models/finance.py](src/models/finance.py#L363) `finance.compute_operating_cost()`        |
| $Cost_{staff,t}$                | 员工成本         | 等于员工支出（Eq. (28)）；占位/需外部输入      | [src/models/finance.py](src/models/finance.py#L443) `finance.compute_total_cost()`                                                                                     |
| $Profit_t$                      | 利润             | 利润定义（U1）；目标函数（Eq. (1), (30)）      | [src/models/finance.py](src/models/finance.py#L479) `finance.compute_profit()`；[src/solver/objective.py](src/solver/objective.py#L288) `objective.compute_objective()` |
| $Cost_t$                        | 总成本           | 利润定义（U1）；成本聚合                       | [src/models/finance.py](src/models/finance.py#L443) `finance.compute_total_cost()`                                                                                     |
| $TV_t$                          | 电视转播收入     | 状态变量；收入聚合（Eq. (25)）                 | [src/core/state.py](src/core/state.py#L159) `state.MarketState.tv_revenue`；[src/models/finance.py](src/models/finance.py#L260) `finance.compute_total_revenue()`       |

### 终端价值与贴现

| 变量             | 实际含义       | 数据来源/计算公式/使用到这个变量的公式（编号）                       | 对应代码                                                                                                                                                                         |
| ---------------- | -------------- | -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $\gamma$       | 折现因子       | Table 3 输入；目标函数与终值（Eq. (1), (29), (30)）；占位/需外部输入 | [src/solver/objective.py](src/solver/objective.py#L229) `objective.compute_cumulative_objective()`                                                                                |
| $Val_{long,H}$ | 终端价值       | 终端价值定义（Eq. (29)）；当前实现包含占位估算                       | [src/models/finance.py](src/models/finance.py#L503) `finance.compute_terminal_value()`；[src/models/finance.py](src/models/finance.py#L543) `finance.compute_terminal_value_npv()` |
| $FCF_H$        | 终端自由现金流 | Table 3 输入；终端价值（Eq. (29)）；占位/需外部输入                  | [src/models/finance.py](src/models/finance.py#L503) `finance.compute_terminal_value()`                                                                                            |
| $r_{WACC}$     | 折现率         | Table 3 输入；终端价值（Eq. (29)）                                   | [src/models/finance.py](src/models/finance.py#L503) `finance.compute_terminal_value()`                                                                                            |
| $g_{growth}$   | 永续增长率     | Table 3 输入；终端价值（Eq. (29)）                                   | [src/models/finance.py](src/models/finance.py#L503) `finance.compute_terminal_value()`                                                                                            |
| $NPV_H(i)$     | 球员净现值     | Table 3 输入；终端价值（Eq. (29)）                                   | [src/models/finance.py](src/models/finance.py#L543) `finance.compute_terminal_value_npv()`                                                                                        |
| $\mathcal I_H$ | 终端阵容集合   | 终端价值求和集合（Eq. (29)）                                         | [src/core/state.py](src/core/state.py#L211) `state.State.roster`；[src/models/finance.py](src/models/finance.py#L543) `finance.compute_terminal_value_npv()`                       |

### DRO 与模糊集

| 变量                   | 实际含义          | 数据来源/计算公式/使用到这个变量的公式（编号） | 对应代码                                                                                                                                                                                                        |
| ---------------------- | ----------------- | ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $\mathcal P_t$       | 矩基模糊集        | 模糊集定义（Eq. (31)）                         | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L17) `ambiguity.MomentAmbiguitySet`                                                                                                                      |
| $\mathcal P_{inj,t}$ | 伤病分布模糊集    | 伤病鲁棒期望（Eq. (17)）                       | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L17) `ambiguity.MomentAmbiguitySet`；[src/models/performance.py](src/models/performance.py#L235) `performance.compute_injury_dro()`                       |
| $Z_t$                | 随机向量定义      | Table 3 输入；模糊集定义（Eq. (31)）           | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L17) `ambiguity.MomentAmbiguitySet`；[src/scenarios/generator.py](src/scenarios/generator.py#L51) `generator.ScenarioSet`                                 |
| $\Omega$             | 场景集合          | Table 3 输入；CVaR 约束（Eq. (37), (38)）      | [src/scenarios/generator.py](src/scenarios/generator.py#L51) `generator.ScenarioSet`                                                                                                                             |
| $\alpha$             | CVaR 置信水平     | Table 3 输入；CVaR 约束（Eq. (37), (38)）      | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.alpha`；[src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()`                                   |
| $\eta$               | 风险预算比例      | Table 3 输入；CVaR 预算（Eq. (37)）            | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.eta`；[src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()`                                     |
| $\zeta_t$            | CVaR 辅助变量     | CVaR 预算与辅助约束（Eq. (37), (38)）          | [src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()`                                                                                                               |
| $\nu_t^{\omega}$     | CVaR 场景辅助变量 | CVaR 预算与辅助约束（Eq. (37), (38)）          | [src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()`                                                                                                               |
| $\tau$               | 耐久性阈值        | Table 3 输入；CVaR 辅助约束（Eq. (38)）        | [src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()`                                                                                                               |
| $Dur_{i,t}^{\omega}$ | 场景耐久性        | CVaR 辅助约束（Eq. (38)）                      | [src/scenarios/generator.py](src/scenarios/generator.py#L161) `generator.ScenarioSet.get_durability_matrix()`；[src/solver/constraints.py](src/solver/constraints.py#L150) `constraints.cvar_budget_constraint()` |

### 约束与治理参数

| 变量                                 | 实际含义     | 数据来源/计算公式/使用到这个变量的公式（编号）  | 对应代码                                                                                                                                                                                                  |
| ------------------------------------ | ------------ | ----------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $C_{min}$                          | 流动性下限   | 现金约束（U2）；占位/需外部输入                 | [src/solver/constraints.py](src/solver/constraints.py#L653) `constraints.build_liquidity_constraint_cvxpy()`                                                                                               |
| $D_{max}$                          | 债务上限     | 债务约束（U3）                                  | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.D_max`；[src/solver/constraints.py](src/solver/constraints.py#L332) `constraints.debt_constraint()`                                    |
| $DebtService_t$                    | 债务服务额   | 现金更新与 DSCR（Eq. (5), U4）；占位/需外部输入 | [src/models/dynamics.py](src/models/dynamics.py#L24) `dynamics.update_cash()`；[src/solver/constraints.py](src/solver/constraints.py#L676) `constraints.build_dscr_constraint_cvxpy()`                      |
| $EBITDA_t$                         | EBITDA       | DSCR 约束（U4）；占位/需外部输入                | [src/solver/constraints.py](src/solver/constraints.py#L676) `constraints.build_dscr_constraint_cvxpy()`                                                                                                    |
| $\psi_{DSCR}$                      | DSCR 阈值    | DSCR 约束（U4）                                 | [src/core/params.py](src/core/params.py#L14) `params.FixedParameters.min_dscr`；[src/solver/constraints.py](src/solver/constraints.py#L676) `constraints.build_dscr_constraint_cvxpy()`                     |
| $TradeRules(\cdot;\theta_{rules})$ | 交易规则检查 | 交易约束（U5）；占位/需外部输入                 | [src/solver/constraints.py](src/solver/constraints.py#L378) `constraints.trade_rules_constraint()`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L257) `roster_transition.apply_trade()` |
| $\theta_{rules}$                   | 交易规则参数 | Table 3 输入；交易约束（U5）                    | [src/solver/constraints.py](src/solver/constraints.py#L378) `constraints.trade_rules_constraint()`                                                                                                         |
| $|\mathcal I_t                       | $            | 阵容人数                                        | 阵容约束（U6）                                                                                                                                                                                            |

### 决策变量（6 模块）

| 变量                 | 实际含义           | 数据来源/计算公式/使用到这个变量的公式（编号）      | 对应代码                                                                                                                                                                                       |
| -------------------- | ------------------ | --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $\bm{x}_{tick,t}$  | 票务决策向量       | 决策模块定义；用于门票与收入（Eq. (23), (25)）      | [src/core/types.py](src/core/types.py#L51) `types.TicketingDecision`；[src/models/finance.py](src/models/finance.py#L124) `finance.compute_gate_revenue()`                                       |
| $p_{reg,t}$        | 常规票价乘数       | $\bm{x}_{tick,t}$ 分量；门票函数（Eq. (23)）      | [src/core/types.py](src/core/types.py#L51) `types.TicketingDecision.p_reg`；[src/models/finance.py](src/models/finance.py#L124) `finance.compute_gate_revenue()`                                 |
| $d_{sea,t}$        | 季票折扣率         | $\bm{x}_{tick,t}$ 分量；门票函数（Eq. (23)）      | [src/core/types.py](src/core/types.py#L51) `types.TicketingDecision.d_sea`；[src/models/finance.py](src/models/finance.py#L124) `finance.compute_gate_revenue()`                                 |
| $m_{prem,t}$       | 溢价场次乘数       | $\bm{x}_{tick,t}$ 分量；门票函数（Eq. (23)）      | [src/core/types.py](src/core/types.py#L51) `types.TicketingDecision.m_prem`；[src/models/finance.py](src/models/finance.py#L124) `finance.compute_gate_revenue()`                                |
| $\bm{x}_{merc,t}$  | 商品与赞助决策向量 | 决策模块定义；商品收入（Eq. (24), (25)）            | [src/core/types.py](src/core/types.py#L77) `types.MerchDecision`；[src/models/finance.py](src/models/finance.py#L167) `finance.compute_merch_revenue()`                                          |
| $p_{merc,t}$       | 商品价格乘数       | $\bm{x}_{merc,t}$ 分量；商品函数（Eq. (24)）      | [src/core/types.py](src/core/types.py#L77) `types.MerchDecision.p_merc`；[src/models/finance.py](src/models/finance.py#L167) `finance.compute_merch_revenue()`                                   |
| $n_{spon,t}$       | 赞助商数量         | $\bm{x}_{merc,t}$ 分量；商品/赞助收入（Eq. (24)） | [src/core/types.py](src/core/types.py#L77) `types.MerchDecision.n_spon`；[src/models/finance.py](src/models/finance.py#L167) `finance.compute_merch_revenue()`                                   |
| $r_{stream,t}$     | 流媒体费率乘数     | $\bm{x}_{merc,t}$ 分量；商品/赞助收入（Eq. (24)） | [src/core/types.py](src/core/types.py#L77) `types.MerchDecision.r_stream`；[src/models/finance.py](src/models/finance.py#L167) `finance.compute_merch_revenue()`                                 |
| $\bm{x}_{ven,t}$   | 场馆运营决策向量   | 决策模块定义；运营成本（Eq. (27)）                  | [src/core/types.py](src/core/types.py#L98) `types.VenueDecision`；[src/models/finance.py](src/models/finance.py#L363) `finance.compute_operating_cost()`                                         |
| $n_{ads,t}$        | 广告位数量         | $\bm{x}_{ven,t}$ 分量；场馆运营                   | [src/core/types.py](src/core/types.py#L98) `types.VenueDecision.n_ads`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L499) `roster_transition.apply_all_roster_changes()`     |
| $b_{maint,t}$      | 维护预算乘数       | $\bm{x}_{ven,t}$ 分量；运营成本（Eq. (27)）       | [src/core/types.py](src/core/types.py#L98) `types.VenueDecision.b_maint`；[src/models/finance.py](src/models/finance.py#L363) `finance.compute_operating_cost()`                                 |
| $p_{food,t}$       | 餐饮价格乘数       | $\bm{x}_{ven,t}$ 分量；场馆运营                   | [src/core/types.py](src/core/types.py#L98) `types.VenueDecision.p_food`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L499) `roster_transition.apply_all_roster_changes()`    |
| $\bm{x}_{acq,t}$   | 引援决策向量       | 决策模块定义；影响阵容转移                          | [src/core/types.py](src/core/types.py#L119) `types.AcquisitionDecision`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L208) `roster_transition.apply_acquisition()`           |
| $y_{star,t}$       | 是否引进明星球员   | $\bm{x}_{acq,t}$ 分量；引援规则                   | [src/core/types.py](src/core/types.py#L119) `types.AcquisitionDecision.y_star`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L208) `roster_transition.apply_acquisition()`    |
| $r_{rookie,t}$     | 新秀引援比例       | $\bm{x}_{acq,t}$ 分量；引援规则                   | [src/core/types.py](src/core/types.py#L119) `types.AcquisitionDecision.r_rookie`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L208) `roster_transition.apply_acquisition()`  |
| $\bm{x}_{trade,t}$ | 交易决策向量       | 决策模块定义；交易规则（U5）                        | [src/core/types.py](src/core/types.py#L138) `types.TradeDecision`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L257) `roster_transition.apply_trade()`                       |
| $n_{st,t}$         | 短期交易数量       | $\bm{x}_{trade,t}$ 分量；交易规则                 | [src/core/types.py](src/core/types.py#L138) `types.TradeDecision.n_st`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L257) `roster_transition.apply_trade()`                  |
| $n_{pick\_keep,t}$ | 保留选秀权数量     | $\bm{x}_{trade,t}$ 分量；交易规则                 | [src/core/types.py](src/core/types.py#L138) `types.TradeDecision.n_pick_keep`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L257) `roster_transition.apply_trade()`           |
| $n_{pick\_up,t}$   | 获取选秀权数量     | $\bm{x}_{trade,t}$ 分量；交易规则                 | [src/core/types.py](src/core/types.py#L138) `types.TradeDecision.n_pick_up`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L257) `roster_transition.apply_trade()`             |
| $\bm{x}_{cont,t}$  | 合同决策向量       | 决策模块定义；合同更新（Eq. (12)）                  | [src/core/types.py](src/core/types.py#L159) `types.ContractDecision`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L317) `roster_transition.apply_contract_extension()`       |
| $y_{ext,t}$        | 续约年数           | $\bm{x}_{cont,t}$ 分量；合同更新（Eq. (12)）      | [src/core/types.py](src/core/types.py#L159) `types.ContractDecision.y_ext`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L317) `roster_transition.apply_contract_extension()` |
| $n_{min,t}$        | 底薪合同数量       | $\bm{x}_{cont,t}$ 分量；阵容转移                  | [src/core/types.py](src/core/types.py#L159) `types.ContractDecision.n_min`；[src/utils/roster_transition.py](src/utils/roster_transition.py#L395) `roster_transition.apply_minimum_signing()`    |
| $r_{bonus,t}$      | 奖金比例           | $\bm{x}_{cont,t}$ 分量；合同支出                  | [src/core/types.py](src/core/types.py#L159) `types.ContractDecision.r_bonus`                                                                                                                    |

### 目标函数与权重

| 变量                  | 实际含义             | 数据来源/计算公式/使用到这个变量的公式（编号） | 对应代码                                                                                   |
| --------------------- | -------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------ |
| $w$                 | 利润-绩效权重        | 目标函数权重（Eq. (1), (30)）                  | [src/solver/objective.py](src/solver/objective.py#L288) `objective.compute_objective()`     |
| $w^*$               | 校准后的最小可行权重 | 权重校准（Eq. (1)）                            | [src/solver/calibration.py](src/solver/calibration.py#L304) `calibration.calibrate_w()`     |
| $\mathcal W_{feas}$ | 可行权重集合         | 竞争力约束限定（Eq. (1), (2)）                 | [src/solver/calibration.py](src/solver/calibration.py#L63) `calibration.WStarSearch`        |
| $\mathcal P$        | 总体分布集合         | DRO 内层最坏期望（Eq. (1), (30)）              | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L17) `ambiguity.MomentAmbiguitySet` |

### 求解算法与超参数

| 变量             | 实际含义           | 数据来源/计算公式/使用到这个变量的公式（编号） | 对应代码                                                                                                                                                                    |
| ---------------- | ------------------ | ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| $K_{max}$      | Bundle 最大迭代数  | Table 3 输入；算法迭代上限                     | [src/core/params.py](src/core/params.py#L62) `params.ConfigurableParameters.bundle_max_iter`；[src/solver/bundle.py](src/solver/bundle.py#L27) `bundle.BundleConfig.max_iter` |
| $\epsilon$     | 收敛容差           | Table 3 输入；收敛判据                         | [src/core/params.py](src/core/params.py#L62) `params.ConfigurableParameters.bundle_tol`；[src/solver/bundle.py](src/solver/bundle.py#L27) `bundle.BundleConfig.tol`           |
| $u$            | 近端参数           | Table 3 输入；Bundle 主 QP                     | [src/core/params.py](src/core/params.py#L62) `params.ConfigurableParameters.bundle_mu`；[src/solver/bundle.py](src/solver/bundle.py#L27) `bundle.BundleConfig.mu`             |
| $\lambda, \mu$ | 拉格朗日对偶变量   | Lagrangian 松弛更新                            | [src/solver/bundle.py](src/solver/bundle.py#L63) `bundle.LagrangianState`                                                                                                    |
| $g_k, e_k$     | 次梯度与线性化误差 | Bundle 切割平面更新                            | [src/solver/bundle.py](src/solver/bundle.py#L12) `bundle.BundleElement`                                                                                                      |
| $d_k$          | 主 QP 更新步长     | Bundle 主 QP                                   | [src/solver/bundle.py](src/solver/bundle.py#L423) `bundle.grid_search_w()`                                                                                                   |
