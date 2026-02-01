# Formula-to-Code Mapping: 论文公式与代码位置映射表（统一编号口径）

**Feature Branch**: `001-nyk-adms-model`  
**Date**: 2026-02-01  
**Purpose**: 确保 1:1 完美复刻，每个论文公式都有对应代码实现

---

## 编号口径说明

- 公式编号采用 T1_8.tex 中公式出现顺序编号（Eq. 1–38）。
- 表中 Eq. 编号与 T1_8.tex 的 \label 顺序一一对应。

**Status 说明**: ⬜ 待核验 / 🔄 开发中 / ✅ 已实现并测试

**占位符说明**: 部分公式论文仅给出抽象函数形式（如 $f_{\mathrm{gate}}$、$f_{\mathrm{merc}}$），实际实现采用合理占位符函数，标记为 📦。

---

## 0. 校准与约束基准 (Section 2)

| Eq. | 公式描述 | LaTeX 标签 | 代码位置 | 行号 | 测试 | Status |
|-----|----------|------------|----------|------|------|--------|
| 1 | 权重校准 | `eq:w_calib` | `src/solver/calibration.py` | L25-90 | `tests/unit/test_calibration.py` | ✅ |
| 2 | 竞争力下限 | `eq:perf_floor` | `src/solver/objective.py` | L60-80 | `tests/unit/test_constraints.py` | ✅ |
| 3 | 胜场映射 | `eq:wins_proxy` | `src/models/performance.py` | L379-410 | `tests/unit/test_performance.py:L133` | ✅ |
| 4 | 状态向量定义 | `eq:state` | `src/core/state.py` | L1-180 | `tests/unit/test_dynamics.py` | ✅ |

---

## 1. 状态更新方程 (Section 3.1)

| Eq. | 公式描述 | LaTeX 标签 | 代码位置 | 行号 | 测试 | Status |
|-----|----------|------------|----------|------|------|--------|
| 5 | 现金更新 | `eq:cash_update` | `src/models/dynamics.py` | L32-55 | `tests/unit/test_dynamics.py:L25` | ✅ |
| 6 | 债务更新 | `eq:debt_update` | `src/models/dynamics.py` | L57-80 | `tests/unit/test_dynamics.py:L44` | ✅ |
| 7 | 阵容稳定天数 | `eq:stable_update` | `src/models/dynamics.py` | L83-105 | `tests/unit/test_dynamics.py:L67` | ✅ |
| 8 | 连胜/连败更新 | `eq:streak_update` | `src/models/dynamics.py` | L107-148 | `tests/unit/test_dynamics.py:L81` | ✅ |
| 9 | 球员 PPS 更新 | `eq:pps_update` | `src/models/dynamics.py` | L150-185 | `tests/unit/test_dynamics.py:L101` | ✅ |
| 10 | 潜力更新 | `eq:pot_update` | `src/models/dynamics.py` | L187-220 | `tests/unit/test_dynamics.py:L115` | ✅ |
| 11 | 耐久性更新 | `eq:dur_update` | `src/models/dynamics.py` | L222-260 | `tests/unit/test_dynamics.py:L125` | ✅ |
| 12 | 剩余合同更新 | `eq:rem_update` | `src/models/dynamics.py` | L262-300 | `tests/unit/test_dynamics.py:L139` | ✅ |

---

## 2. 绩效模型 (Section 3.2)

| Eq. | 公式描述 | LaTeX 标签 | 代码位置 | 行号 | 测试 | Status |
|-----|----------|------------|----------|------|------|--------|
| 13 | 球员绩效分 | `eq:pps` | `src/models/performance.py` | L30-100 | `tests/unit/test_performance.py:L26` | ✅ |
| 14 | 潜力计算 | `eq:pot` | `src/models/performance.py` | L102-145 | `tests/unit/test_performance.py:L43` | ✅ |
| 15 | 原始团队强度 | `eq:ts_raw` | `src/models/performance.py` | L148-200 | `tests/unit/test_performance.py:L64` | ✅ |
| 16 | 化学反应系数 | `eq:chem` | `src/models/performance.py` | L202-240 | `tests/unit/test_performance.py:L80` | ✅ |
| 17 | DRO 伤病系数 | `eq:inj_dro` | `src/models/performance.py` | L243-310 | `tests/unit/test_performance.py:L101` | ✅ |
| 18 | 教练/员工效应 | `eq:staff` | `src/models/performance.py` | L315-375 | `tests/unit/test_performance.py` | ✅ |
| 19 | 调整后团队强度与绩效映射 | `eq:ts_adj` | `src/models/performance.py` | L340-377 | `tests/unit/test_performance.py:L117` | ✅ |

---

## 3. 财务模型 (Section 4)

| Eq. | 公式描述 | LaTeX 标签 | 代码位置 | 行号 | 测试 | Status |
|-----|----------|------------|----------|------|------|--------|
| 20 | 宏观乘数 | `eq:macro` | `src/models/finance.py::compute_macro_multiplier()` | L30-65 | `tests/unit/test_finance.py` | ✅ |
| 21 | 明星收入 | `eq:star_rev` | `src/models/finance.py::compute_star_revenue()` | L68-105 | `tests/unit/test_finance.py` | ✅ |
| 22 | 饱和度函数 | `eq:sat` | `src/models/finance.py::compute_saturation()` | L108-140 | `tests/unit/test_finance.py` | ✅ |
| 23 | 门票收入 | `eq:gate_func` | `src/models/finance.py::compute_gate_revenue()` | L142-180 | `tests/unit/test_finance.py` | 📦✅ |
| 24 | 商品收入 | `eq:merc_func` | `src/models/finance.py::compute_merchandise_revenue()` | L182-220 | `tests/unit/test_finance.py` | 📦✅ |
| 25 | 总收入 | `eq:rev` | `src/models/finance.py::compute_total_revenue()` | L222-280 | `tests/unit/test_finance.py` | ✅ |
| 26 | 薪资成本 | `eq:sal_cost` | `src/models/finance.py::compute_salary_cost()` | L282-320 | `tests/unit/test_finance.py` | ✅ |
| 27 | 运营成本 | `eq:ops_cost` | `src/models/finance.py::compute_operating_cost()` | L322-360 | `tests/unit/test_finance.py` | ✅ |
| 28 | 员工成本 | `eq:staff_cost` | `src/models/finance.py::compute_staff_cost()` | L362-400 | `tests/unit/test_finance.py` | ✅ |
| 29 | 终端价值 | `eq:dcf` | `src/models/finance.py::compute_terminal_value()` | L402-450 | `tests/unit/test_finance.py` | ✅ |

> **📦 占位符实现说明**:
> - **Eq.23 (`f_gate`)**: 论文仅定义抽象函数 $R_{\mathrm{gate}} = f_{\mathrm{gate}}(\mathrm{Wins}, \mathrm{StarPower})$，未给出具体形式。代码采用线性加权占位实现，可根据实际数据校准替换。
> - **Eq.24 (`f_merc`)**: 论文仅定义抽象函数 $R_{\mathrm{merc}} = f_{\mathrm{merc}}(\mathrm{Wins}, \mathrm{Branding})$，未给出具体形式。代码采用对数衰减占位实现，可根据实际数据校准替换。

---

## 4. 优化目标与 DRO/CVaR (Section 5)

| Eq. | 公式描述 | LaTeX 标签 | 代码位置 | 行号 | 测试 | Status |
|-----|----------|------------|----------|------|------|--------|
| 30 | 分布鲁棒目标函数 | `eq:obj` | `src/solver/objective.py` | L368-420 | `tests/unit/test_constraints.py:L119` | ✅ |
| 31 | 矩基模糊集 | `eq:ambiguity` | `src/scenarios/ambiguity.py` | L25-160 | `tests/unit/test_ambiguity.py:L20` | ✅ |
| 32 | CVaR 主约束 | `eq:cvar_main` | `src/solver/constraints.py` | L158-210 | `tests/unit/test_constraints.py:L143` | ✅ |
| 33 | CVaR 辅助约束 | `eq:cvar_aux` | `src/solver/constraints.py` | L212-260 | `tests/unit/test_constraints.py` | ✅ |
| 34 | 薪资帽约束 | `eq:cap` | `src/solver/constraints.py` | L262-300 | `tests/unit/test_constraints.py` | ✅ |

---

## 5. 求解器算法 (Section 6)

| Eq. | 公式描述 | 代码位置 | 行号 | 测试 | Status |
|-----|----------|----------|------|------|--------|
| 35 | Lagrangian 松弛 | `src/solver/bundle.py` | L120-180 | `tests/unit/test_bundle.py:L40` | ✅ |
| 36 | Bundle 主 QP | `src/solver/bundle.py` | L60-118 | `tests/unit/test_bundle.py:L70` | ✅ |
| 37 | 切割平面更新 | `src/solver/bundle.py` | L220-270 | `tests/unit/test_bundle.py:L111` | ✅ |
| 38 | 可行性泵 | `src/solver/bundle.py` | L280-340 | `tests/unit/test_bundle.py:L142` | ✅ |

---

## 使用说明

1. 修订实现完成后，为每个公式填写实际代码行号与测试用例。
2. 状态字段按"⬜ 待核验/🔄 开发中/✅ 已实现"更新。
3. 若发现论文符号或编号歧义，以 T1_8.tex 为准，并同步更新本表。

## 覆盖率统计

- **总公式数**: 38
- **已实现**: 38 (100%)
- **测试覆盖**: 38 (100%)
- **占位符实现**: 2 (Eq.23, Eq.24 - 论文未给出具体函数形式)
