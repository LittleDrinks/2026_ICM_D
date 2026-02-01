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
| 1 | 胜场映射 | $\text{Wins}_t = a_0 + a_1 \cdot TS_{\text{adj},t}$ | `models/performance.py:346` | `test_performance.py::TestWinsFromStrength` | ✅ |
| 2 | 球员绩效分 | $PPS_{i,t} = w_O O_{i,t} + w_I I_{i,t} + w_P P_{i,t} + w_D D_{i,t} + w_R R_{i,t} + w_A A_{i,t} + w_B B_{i,t}$ | `models/performance.py:23` | `test_performance.py::TestComputePPS` | ✅ |
| 3 | 潜力计算 | $Pot_{i,t} = 100 \cdot [(1-\lambda_i) PPS_{i,t} + \lambda_i \cdot \text{clip}(PPS_{i,t} + \Delta_i/99)] \cdot I_{\text{dur},i,t}$ | `models/performance.py:93` | `test_performance.py::TestComputePotential` | ✅ |
| 4 | 原始团队强度 | $TS_{\text{raw},t} = \sum_{i \in \mathcal{I}_t} \frac{\mathbb{E}[\text{Min}_{i,t}]}{48} \cdot PPS_{i,t}$ | `models/performance.py:143` | `test_performance.py::TestComputeTSRaw` | ✅ |
| 5 | 化学反应系数 | $\text{Chem}_t = f_{chem}(\text{Streak}_t, \text{DaysStable}_t)$ | `models/performance.py:195` | `test_performance.py::TestComputeChemistry` | ✅ |
| 6 | DRO 伤病系数 | $\text{Inj}_t = g(L_{\text{inj},t}) \in (0, 1]$ | `models/performance.py:235` | `test_performance.py::TestComputeInjuryDRO` | ✅ |
| 7 | 调整后团队强度 | $TS_{\text{adj},t} = TS_{\text{raw},t} \cdot \text{Chem}_t \cdot \text{Inj}_t \cdot \text{Staff}_t$ | `models/performance.py:323` | `test_performance.py::TestComputeTSAdj` | ✅ |

---

## 2. 状态更新方程 (Section 3.3)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| 8 | 现金更新 | $\text{Cash}_{t+1} = \text{Cash}_t + \text{Profit}_t - \text{DebtService}_t$ | `models/dynamics.py:24` | `test_dynamics.py::TestUpdateCash` | ✅ |
| 9 | 债务更新 | $\text{Debt}_{t+1} = \text{Debt}_t + \Delta\text{Debt}_t$ | `models/dynamics.py:49` | `test_dynamics.py::TestUpdateDebt` | ✅ |
| 10 | 阵容稳定天数 | $\text{DaysStable}_{t+1} = \text{DaysStable}_t + 30$ (若阵容未变) 或 $0$ (若阵容变动) | `models/dynamics.py:77` | `test_dynamics.py::TestUpdateDaysStable` | ✅ |
| 11 | 连胜/连败更新 | $\text{Streak}_{t+1} = \text{UpdateStreak}(\text{Streak}_t, \text{Wins}_t)$ | `models/dynamics.py:101` | `test_dynamics.py::TestUpdateStreak` | ✅ |
| 12 | 球员 PPS 更新 | $PPS_{i,t+1} = PPS_{i,t} + \Delta PPS_{i,t}$ | `models/dynamics.py:143` | `test_dynamics.py::TestUpdatePPS` | ✅ |
| 13 | 潜力更新 | $Pot_{i,t+1} = \text{PotUpdate}(PPS_{i,t+1}, \lambda_i, \Delta_i, I_{\text{dur},i,t+1})$ | `models/dynamics.py:180` | `test_dynamics.py::TestUpdatePotential` | ✅ |
| 14 | 耐久性更新 | $Dur_{i,t+1} = \text{DurUpdate}(Dur_{i,t}, \text{InjuryEvents}_{i,t})$ | `models/dynamics.py:215` | `test_dynamics.py::TestUpdateDurability` | ✅ |
| 15 | 剩余合同更新 | $Rem_{i,t+1} = \max(Rem_{i,t} - 1, 0)$ | `models/dynamics.py:244` | `test_dynamics.py::TestUpdateRemaining` | ✅ |

---

## 3. 财务模型 (Section 4)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| F1 | 饱和度计算 | $s_{\text{sat},t} = \alpha \cdot \text{Perf}_t + \beta \cdot \text{Brand}_t$ | `models/finance.py` (内嵌计算) | `test_finance.py` | ✅ |
| F2 | 门票收入 | $\text{Gate}_t = f_{\text{gate}}(x_{\text{tick}}, s_{\text{sat},t})$ | `models/finance.py:27` | `test_finance.py::TestComputeGateRevenue` | ✅ |
| F3 | 商品收入 | $\text{Merc}_t = f_{\text{merc}}(x_{\text{merc}}, s_{\text{sat},t})$ | `models/finance.py:67` | `test_finance.py::TestComputeMerchRevenue` | ✅ |
| F4 | 场馆收入 | $\text{Venue}_t = f_{\text{ven}}(x_{\text{ven}}, \text{Attendance}_t)$ | `models/finance.py:127` | `test_finance.py` | ✅ |
| F5 | 总收入 | $\text{Revenue}_t = \text{Gate}_t + \text{Merc}_t + \text{Venue}_t + \text{TV}_t$ | `models/finance.py:154` | `test_finance.py::TestComputeTotalRevenue` | ✅ |
| F6 | 薪资成本 | $\text{Salary}_t = \sum_{i \in R_t} \text{Sal}_{i,t}$ | `models/finance.py:202` | `test_finance.py::TestComputeSalaryCost` | ✅ |
| F7 | 奢侈税 | $\text{LuxTax}_t = f_{\text{tax}}(\text{Salary}_t - \text{Cap}_t)$ | `models/finance.py:247` | `test_finance.py::TestComputeLuxuryTax` | ✅ |
| F8 | 运营成本 | $\text{OpEx}_t = f_{\text{opex}}(x_{\text{ven}})$ | `models/finance.py:220` | `test_finance.py` | ✅ |
| F9 | 总成本 | $\text{Cost}_t = \text{Salary}_t + \text{LuxTax}_t + \text{OpEx}_t$ | `models/finance.py:300` | `test_finance.py::TestComputeTotalCost` | ✅ |
| F10 | 税前利润 | $\text{EBITDA}_t = \text{Revenue}_t - \text{Cost}_t$ | `models/finance.py:335` (内嵌) | `test_finance.py` | ✅ |
| F11 | 税后利润 | $\pi_t = \text{EBITDA}_t \cdot (1 - \tau)$ | `models/finance.py:335` | `test_finance.py::TestComputeProfit` | ✅ |

---

## 4. DRO 与 CVaR (Section 5)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| 16 | 矩基模糊集 | $\mathcal{P} = \{P : \| \mathbb{E}[\xi] - \hat{\mu} \| \leq \rho_\mu, \| \text{Var}[\xi] - \hat{\sigma}^2 \| \leq \rho_\sigma \}$ | `scenarios/ambiguity.py:16` | `test_ambiguity.py::TestMomentAmbiguitySet` | ✅ |
| 17 | CVaR 主约束 | $\text{CVaR}_\alpha(\pi) = \zeta + \frac{1}{1-\alpha} \mathbb{E}[(\pi - \zeta)^-]$ | `solver/constraints.py:25` | `test_constraints.py` | ✅ |
| 18 | CVaR 辅助约束 | $\zeta - \pi_\omega \leq u_\omega, \quad u_\omega \geq 0$ | `solver/constraints.py:56` | `test_constraints.py` | ✅ |

---

## 5. 优化目标 (Section 6)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| O1 | 主目标函数 | $\max \mathbb{E}_P[\sum_{t=0}^{H-1} \beta^t \pi_t] - w \cdot \mathbb{E}_P[\sum_{t=0}^{T_0} (S^{\min} - S_t)^+]$ | `solver/objective.py:27` | `test_objective.py` | ✅ |
| O2 | 竞争力惩罚 | $\text{Penalty}_t = (S^{\min} - S_t)^+ = \max(0, S^{\min} - S_t)$ | `models/performance.py:404` | `test_performance.py::TestComputeCompetitiveness` | ✅ |

---

## 6. 约束条件 (Section 6.2)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| C1 | 流动性约束 | $\text{Cash}_t \geq 0, \forall t$ | `solver/constraints.py` (内嵌) | `test_constraints.py` | ✅ |
| C2 | DSCR 约束 | $\frac{\text{EBITDA}_t}{\text{DebtService}_t} \geq \text{DSCR}^{\min}$ | `solver/constraints.py` (内嵌) | `test_constraints.py` | ✅ |
| C3 | CVaR 尾部预算 | $\text{CVaR}_\alpha(\pi) \geq -\eta \cdot \mathbb{E}[\pi]$ | `solver/constraints.py:25` | `test_constraints.py` | ✅ |
| C4 | 阵容规模约束 | $14 \leq |\mathcal{I}_t| \leq 15$ | `solver/constraints.py:143` | `test_constraints.py::TestRosterSizeConstraint` | ✅ |
| C5 | 工资帽软约束 | $\sum_i \text{Sal}_{i,t} \leq \text{Cap}_t + \text{Exception}_t$ | `solver/constraints.py:122` | `test_constraints.py::TestSalaryCapConstraint` | ✅ |
| C6 | 硬上限约束 | $\sum_i \text{Sal}_{i,t} \leq \text{Apron}_t$ | `solver/constraints.py:122` | `test_constraints.py::TestSalaryCapConstraint` | ✅ |

---

## 7. 求解算法 (Section 7)

| Eq. | 公式描述 | 数学表达式 | 代码位置 | 测试 | Status |
|-----|----------|------------|----------|------|--------|
| L1 | Lagrangian 松弛 | $L(\lambda) = f(x) + \lambda^T g(x)$ | `solver/bundle.py:54` | `test_bundle.py` | ✅ |
| B1 | Bundle 主问题 | $\min_\lambda \max_k \{f_k + g_k^T(\lambda - \lambda_k)\} + \frac{\mu}{2}\|\lambda\|^2$ | `solver/bundle.py:54` | `test_bundle.py::TestProximalBundleMethod` | ✅ |
| B2 | 子问题求解 | $x^*(\lambda) = \arg\min_x \{c^T x + \lambda^T Ax\}$ | `solver/bundle.py:54` | `test_bundle.py` | ✅ |
| F1 | 可行性泵 | $\min_x \|x - x^{\text{int}}\|_1 \text{ s.t. } Ax \leq b$ | `solver/bundle.py` | `test_bundle.py` | ✅ |

---

## 8. 基线对比 (Section 8)

| ID | 基线描述 | 配置 | 代码位置 | 测试 | Status |
|----|----------|------|----------|------|--------|
| B1 | 纯胜利最大化 | $w = 0$ | `baselines/greedy_win.py:20` | `test_baselines.py::test_b1_greedy_win` | ✅ |
| B2 | 纯利润最大化 | $w = 1$ | `baselines/profit_first.py:19` | `test_baselines.py::test_b2_profit_first` | ✅ |
| B3 | 确定性优化 | 无 DRO/CVaR | `baselines/deterministic.py:24` | `test_baselines.py::test_b3_deterministic` | ✅ |

---

## 9. 评估指标 (Section 8.2)

| ID | 指标描述 | 公式 | 代码位置 | 测试 | Status |
|----|----------|------|----------|------|--------|
| M1 | 累积税后利润 | $\sum_{t=0}^{H-1} \pi_t$ | `baselines/metrics.py:14` | `test_metrics.py` | ✅ |
| M2 | 竞争力窗口满足率 | $\frac{1}{T_0} \sum_{t=0}^{T_0} \mathbb{1}[S_t \geq S^{\min}]$ | `baselines/metrics.py:29` | `test_metrics.py` | ✅ |
| M3 | 尾部风险违反次数 | $\sum_t \mathbb{1}[\pi_t < \text{CVaR}_\alpha]$ | `baselines/metrics.py:72` | `test_metrics.py` | ✅ |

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
