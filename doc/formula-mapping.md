# T1_8 论文公式与变量映射

本文档整理自 `T1_8.tex` 论文：**NYK-ADMS (New York Knicks Automated Dynamic Management System)**  一个基于 CVaR-DRO 和近端束方法的鲁棒滚动时域随机混合整数规划决策引擎。

---

## 1. 公式索引表

### 1.1 Section 2: 问题到模型映射（目标与交付物）

| 编号 | 公式 | 含义 |
|------|------|------|
| (1) `eq:w_calib` | $w^*=\arg\max_{w\in\mathcal W_{\text{feas}}}\left\{\max_{\bm{x}}\min_{P\in\mathcal P}\mathbb{E}_P\!\left[\sum_{t=0}^{H-1}\gamma^t\big(w\cdot \text{Profit}_t+(1-w)\cdot \text{Perf}_t\big)\right]+\text{Val}_{\text{long},H}(\bm{x})\right\}$ | **权重 $w$ 的内生校准**：在满足竞争力约束的前提下，选择使长期特许经营价值最大化的利润-绩效权衡参数 |
| (2) `eq:perf_floor` | $S_{\text{sat}}(\text{Wins}_t)\ge S^{\min}=0.48,\quad t=0,1,\dots,T_0-1$ | **竞争力下限约束**：在调整窗口 $T_0=24$ 个月内，饱和度必须不低于 0.48（约39-40胜，边缘季后赛水平） |
| (3) `eq:wins_proxy` | $\text{Wins}_t \approx a_0+a_1\cdot TS_{\text{adj},t}$ | **胜场预估**：将调整后球队实力线性映射到预期胜场数 |

### 1.2 Section 3: 状态定义与时间索引

| 编号 | 公式 | 含义 |
|------|------|------|
| (4) `eq:state` | $S_t=\Big(\{PPS_{i,t},Pot_{i,t},Dur_{i,t},Sal_{i,t},Rem_{i,t}\}_{i\in\mathcal I},\text{Cash}_t,\text{Debt}_t,\text{Streak}_t,\text{DaysStable}_t,\text{WinRate}_{\text{recent},t},Cap_t,\text{TV}_t,\hat{\mu}_t,\hat{\sigma}_t,\rho_{\mu,t},\rho_{\sigma,t}\Big)$ | **完整状态向量**：包含阵容/合同、资产负债表、化学反应/教练、联盟/市场、不确定性模型 |
| (5) `eq:cash_update` | $\text{Cash}_{t+1} = \text{Cash}_t + \text{Profit}_t - \text{DebtService}_t$ | **现金更新**：月度现金流转递推 |
| (6) `eq:debt_update` | $\text{Debt}_{t+1} = \text{Debt}_t + \Delta \text{Debt}_t$ | **债务更新**：债务变化递推 |
| (7) `eq:stable_update` | $\text{DaysStable}_{t+1} = \begin{cases}\text{DaysStable}_t+30, & \text{if roster unchanged}\\0, & \text{otherwise}\end{cases}$ | **阵容稳定天数更新**：阵容不变则累加30天，否则归零 |
| (8) `eq:streak_update` | $\text{Streak}_{t+1} = \text{UpdateStreak}(\text{Streak}_t,\text{Wins}_t)$ | **连胜/连败更新**：根据胜场更新连胜状态 |
| (9) `eq:pps_update` | $PPS_{i,t+1} = PPS_{i,t} + \Delta PPS_{i,t}$ | **球员表现得分更新**：月度PPS变化递推 |
| (10) `eq:pot_update` | $Pot_{i,t+1} = \text{PotUpdate}(PPS_{i,t+1},\lambda_i,\Delta_i,I_{\text{dur},i,t+1})$ | **潜力更新**：依据PPS、成长参数和耐久度更新 |
| (11) `eq:dur_update` | $Dur_{i,t+1} = \text{DurUpdate}(Dur_{i,t},\text{InjuryEvents}_{i,t})$ | **耐久度更新**：根据伤病事件更新耐久度 |
| (12) `eq:rem_update` | $Rem_{i,t+1} = \max(Rem_{i,t}-1,0)$ | **合同剩余月份更新**：每月递减直到0 |

### 1.3 Section 4: 模型组件（竞技表现与财务）

#### 4.1 竞技表现因素

| 编号 | 公式 | 含义 |
|------|------|------|
| (13) `eq:pps` | $PPS_{i,t}=w_O O_{i,t}+w_I I_{i,t}+w_P P_{i,t}+w_D D_{i,t}+w_R R_{i,t}+w_A A_{i,t}+w_B B_{i,t}$ | **球员表现得分 (Player Performance Score)**：7个属性的加权和，各属性为进攻、内线、外线、防守、篮板、助攻、品牌 |
| (14) `eq:pot` | $Pot_{i,t}=100\cdot\Big[(1-\lambda_i)PPS_{i,t}+\lambda_i\cdot \text{clip}\!\Big(PPS_{i,t}+\frac{\Delta_i}{99}\Big)\Big]\cdot I_{\text{dur},i,t}$ | **潜力代理 (Potential)**：当前表现与成长潜力的混合，乘以耐久度因子 |
| (15) `eq:ts_raw` | $TS_{\text{raw},t}=\sum_{i\in\mathcal I_t}\frac{\mathbb{E}[\text{Min}_{i,t}]}{48}\cdot PPS_{i,t}$ | **原始球队实力 (Raw Team Strength)**：按出场时间加权的阵容PPS总和 |
| (16) `eq:chem` | $C_{\text{chem},t}=1+\gamma_1\cdot \text{Streak}_t+\gamma_2\cdot\ln(\text{DaysStable}_t+e)$ | **化学反应系数 (Chemistry Coefficient)**：连胜和阵容稳定性带来的协同加成 |
| (17) `eq:inj_dro` | $I_{\text{inj},t}^{\text{DRO}}=\min_{P\in\mathcal P_{\text{inj},t}}\mathbb{E}_P\big[g(L_{\text{inj},t})\big]$ | **鲁棒伤病系数 (DRO Injury Coefficient)**：在模糊集下对伤病损失的最坏期望 |
| (18) `eq:staff` | $E_{\text{effect},t}=(\text{CoachScore}\cdot \text{WinRate}_{\text{recent},t})+\alpha_s\ln(E_{\text{staff},t})$ | **教练组效果 (Coach & Staff Effect)**：教练评分与近期胜率的乘积，加上员工投入的对数效果 |
| (19) `eq:ts_adj` | $TS_{\text{adj},t}=TS_{\text{raw},t}\cdot C_{\text{chem},t}\cdot I_{\text{inj},t}^{\text{DRO}}\cdot E_{\text{effect},t}$ | **调整后球队实力 (Adjusted Team Strength)**：原始实力乘以三个调整因子 |
|  | $\text{Perf}_t=f_{\text{perf}}(TS_{\text{adj},t})$ | **竞技绩效 (Performance)**：从调整后球队实力映射到绩效值 |

#### 4.2 财务模型（收入-成本-价值）

| 编号 | 公式 | 含义 |
|------|------|------|
|  | $\text{Profit}_t=\text{Rev}_t-\text{Cost}_t$ | **利润**：收入减去成本 |
| (20) `eq:macro` | $M_{\text{macro},t}=\frac{\text{DispIncome}_{NY,t}}{\text{BaselineDI}}\cdot(1-\text{Unemployment}_t)\cdot\Big(1-\delta\cdot \text{Attn}_{\text{AltSports},t}\Big)$ | **宏观乘数 (Macro Multiplier)**：可支配收入、失业率、替代体育注意力的综合影响 |
| (21) `eq:star_rev` | $R_{\text{star},t}=\sum_{i\in\mathcal I_t} \beta_{\star}\cdot \frac{B_{i,t}}{B_{\text{ref}}}$ | **球星收入 (Star-Power Revenue)**：阵容中所有球员品牌价值的加权和 |
| (22) `eq:sat` | $S_{\text{sat}}(\text{Wins}_t)=\frac{K}{1+\exp\big(-r(\text{Wins}_t-W_0)\big)}$ | **饱和度函数 (Saturation)**：胜场数到市场饱和度的S型映射 |
| (23) `eq:gate_func` | $\text{Gate}_t = f_{\text{gate}}(\bm{x}_{\text{tick},t}, S_{\text{sat},t})$ | **门票收入 (Gate Revenue)**：票务决策与饱和度的函数 |
| (24) `eq:merc_func` | $\text{Merc}_t = f_{\text{merc}}(\bm{x}_{\text{merc},t}, S_{\text{sat},t})$ | **商品/赞助收入 (Merchandise Revenue)**：商品决策与饱和度的函数 |
| (25) `eq:rev` | $\text{Rev}_t=M_{\text{macro},t}\cdot S_{\text{sat},t}\cdot\Big(\text{TV}_t+\text{Gate}_t+\text{Merc}_t\Big)+R_{\text{star},t}$ | **总收入 (Revenue)**：宏观乘数饱和度(电视+门票+商品) + 球星收入 |
| (26) `eq:sal_cost` | $\text{Cost}_{\text{sal},t} = \sum_{i\in\mathcal I_t} Sal_{i,t}+\text{LuxuryTax}\!\left(\sum_{i\in\mathcal I_t} Sal_{i,t};\ \theta_{\text{tax}}\right)$ | **薪资成本 (Salary Cost)**：球员薪资总和加奢侈税 |
| (27) `eq:ops_cost` | $\text{Cost}_{\text{ops},t} = C_{\text{fixed},t}+b_{\text{maint},t}$ | **运营成本 (Operating Cost)**：固定成本加场馆维护 |
| (28) `eq:staff_cost` | $\text{Cost}_{\text{staff},t} = E_{\text{staff},t}$ | **员工成本 (Staff Cost)**：教练组/员工支出 |
| (29) `eq:dcf` | $\text{Val}_{\text{long},H}^{\omega}=\gamma^{H}\left(\frac{\mathbb{E}[\text{FCF}_H]}{r_{\text{WACC}}-g_{\text{growth}}}+\sum_{i\in\mathcal I_H}\text{NPV}_H(i)\right)$ | **终值 (Terminal Value, DCF)**：折现到当前的自由现金流永续值 + 球员资产净现值 |

### 1.4 Section 5: 优化模型（RH-SMIP with CVaR-DRO）

| 编号 | 公式 | 含义 |
|------|------|------|
| (30) `eq:obj` | $\max_{\bm{x}}\min_{P\in\mathcal P}\mathbb{E}_P\left[\sum_{t=0}^{H-1}\gamma^t\big(w\cdot \text{Profit}_t(\bm{x})+(1-w)\cdot \text{Perf}_t(\bm{x})\big)\right]+\text{Val}_{\text{long},H}(\bm{x})$ | **分布鲁棒目标函数**：最大化最坏情况下的折现（利润+绩效）加终值 |
| (31) `eq:ambiguity` | $\mathcal P_t=\left\{P:\left\|\mathbb{E}_P[Z_t]-\hat{\mu}_t\right\|\le \rho_{\mu,t},\;\left\|\mathbb{V}_P[Z_t]-\hat{\sigma}_t^2\right\|\le \rho_{\sigma,t}\right\}$ | **模糊集 (Ambiguity Set)**：基于矩约束的分布鲁棒不确定性集合 |
| (32) `eq:cvar_main` | $\zeta_t+\frac{1}{(1-\alpha)\|\Omega\|}\sum_{\omega\in\Omega}\nu_t^{\omega}\le \eta\cdot \text{Cap}_t$ | **CVaR预算约束 (主)**：尾部风险预算不超过工资帽的 $\eta$ 倍 |
| (33) `eq:cvar_aux` | $\nu_t^{\omega}\ge\left(\sum_{i\in\mathcal I_t} Sal_{i,t}\cdot \mathbb{I}(\text{Dur}_{i,t}^{\omega}<\tau)\right)-\zeta_t,\quad\nu_t^{\omega}\ge 0$ | **CVaR辅助约束**：定义伤病导致的"死钱"超额部分 |

### 1.5 约束条件

| 描述 | 公式 | 含义 |
|------|------|------|
| 流动性约束 | $\text{Cash}_{t-1}+\text{Profit}_t \ge C_{\min}$ | 现金不低于最小流动性 |
| 偿债约束 | $\text{Debt}_t \le D_{\max}$ | 债务不超过上限 |
| DSCR约束 | $\frac{\text{EBITDA}_t}{\text{DebtService}_t} \ge \psi_{\text{DSCR}}$ | 偿债覆盖率不低于阈值 |
| 联盟规则 | $\text{TradeRules}(\bm{x}_t;\theta_{\text{rules}})=\text{True}$ | 满足交易和工资帽规则 |
| 阵容人数 | $14 \le \|\mathcal I_t\| \le 15$ | 阵容规模在14-15人 |

---

## 2. 变量索引表

### 2.1 时间与规划参数

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\Delta t$ | 时间步长（月） | 公式(5)(12) 月度状态递推假设 | 全部动态更新 | [src/core/params.py](src/core/params.py#L21-L43) |
| $H$ | 规划时域长度（月） | 公式(30) 折现期 + 公式(29) 终值 | 公式(30), 公式(29) | [src/core/params.py](src/core/params.py#L21-L43) |
| $T_0$ | 竞争力调整窗口（月） | 公式(2) 竞争力约束 | 公式(2), 公式(1) | [src/core/params.py](src/core/params.py#L21-L43) |
| $\gamma$ | 月度折现因子 | 公式(30) 目标函数折现 | 公式(30), 公式(29) | [src/solver/objective.py](src/solver/objective.py#L233-L334) |
| $t$ | 时间索引（月） | 公式(4) 状态定义 | 公式(4)(12) | [src/core/state.py](src/core/state.py#L211-L256) |

### 2.2 风险与鲁棒性参数

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\alpha$ | CVaR置信水平 | 公式(32) CVaR预算 | 公式(32), 公式(33) | [src/core/params.py](src/core/params.py#L24-L43) |
| $\eta$ | 尾部风险预算比例 | 公式(32) CVaR预算 | 公式(32) | [src/core/params.py](src/core/params.py#L24-L43) |
| $S^{\min}$ | 最低竞争力饱和度 | 公式(2) 竞争力约束 | 公式(2) | [src/core/params.py](src/core/params.py#L34-L43) |
| $w$ | 利润-绩效权衡权重 | 公式(1) 权重校准 | 公式(30) | [src/solver/objective.py](src/solver/objective.py#L288-L402) |
| $w^*$ | 校准后的最优权重 | 公式(1) 权重校准 | 公式(30) | [src/solver/calibration.py](src/solver/calibration.py#L62-L310) |
| $\lambda_{\text{CVaR}}$ | CVaR约束影子价格 | 公式(32)(33) 对偶解释 | 决策规则（球星/耐久） | [ConstraintDualInfo](src/solver/constraints.py#L58-L122) |

### 2.3 集合与索引

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\mathcal I_t$ | 第 $t$ 月阵容球员集合 | 公式(15) 球队实力汇总 | 公式(13), (15), (26) | [src/core/state.py](src/core/state.py#L211-L304) |
| $\mathcal P$ | 整体分布模糊集 | 公式(31) 模糊集定义 | 公式(1), (30), (31) | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L1-L210) |
| $\mathcal P_t$ | 第 $t$ 月模糊集 | 公式(31) 模糊集定义 | 公式(30), (31) | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py#L1-L210) |
| $\mathcal P_{\text{inj},t}$ | 伤病分布模糊集 | 公式(17) 鲁棒伤病 | 公式(17) | [src/models/performance.py](src/models/performance.py#L235-L305) |
| $\Omega$ | 情景集合 | 公式(32) CVaR求和 | 公式(32), (33) | [src/scenarios/generator.py](src/scenarios/generator.py#L51-L318) |
| $\omega$ | 情景索引 | 公式(32)(33) 场景索引 | 公式(33), (29) | [src/scenarios/generator.py](src/scenarios/generator.py#L51-L318) |

### 2.4 状态向量组件 $S_t$

#### 2.4.1 阵容/合同状态

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $PPS_{i,t}$ | 球员 $i$ 第 $t$ 月表现得分 | 公式(13) PPS定义 | 公式(14), (15), (9) | [src/core/state.py](src/core/state.py#L15-L88) |
| $Pot_{i,t}$ | 球员 $i$ 第 $t$ 月潜力值 | 公式(14) 潜力映射 | 公式(10), (14) | [src/core/state.py](src/core/state.py#L15-L88) |
| $Dur_{i,t}$ | 球员 $i$ 第 $t$ 月耐久度评分 | 公式(11) 耐久更新 | 公式(11), (14), (33) | [src/core/state.py](src/core/state.py#L15-L88) |
| $Sal_{i,t}$ | 球员 $i$ 第 $t$ 月薪资 | 公式(26) 薪资成本 | 公式(26), (33) | [src/core/state.py](src/core/state.py#L39-L88) |
| $Rem_{i,t}$ | 球员 $i$ 第 $t$ 月合同剩余月数 | 公式(12) 合同递推 | 公式(12) | [src/core/state.py](src/core/state.py#L39-L88) |

#### 2.4.2 资产负债表状态

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\text{Cash}_t$ | 第 $t$ 月现金余额 | 公式(5) 现金更新 | 公式(5), 流动性约束 | [src/core/state.py](src/core/state.py#L127-L154) |
| $\text{Debt}_t$ | 第 $t$ 月负债 | 公式(6) 债务更新 | 公式(6), 偿债约束 | [src/core/state.py](src/core/state.py#L127-L154) |

#### 2.4.3 化学反应/教练状态

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\text{Streak}_t$ | 第 $t$ 月连胜/连败状态 | 公式(8) 连胜递推 | 公式(16) | [src/core/state.py](src/core/state.py#L92-L124) |
| $\text{DaysStable}_t$ | 第 $t$ 月阵容稳定天数 | 公式(7) 稳定性更新 | 公式(16) | [src/core/state.py](src/core/state.py#L92-L124) |
| $\text{WinRate}_{\text{recent},t}$ | 第 $t$ 月近期胜率 | 公式(3) 胜场映射 | 公式(18), (30) | [src/core/state.py](src/core/state.py#L92-L124) |

#### 2.4.4 联盟/市场状态

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $Cap_t$ | 第 $t$ 月工资帽 | 公式(32) 风险预算基准 | 公式(32), 工资帽约束 | [src/core/state.py](src/core/state.py#L136-L154) |
| $\text{TV}_t$ | 第 $t$ 月电视转播收入基准 | 公式(25) 收入分解 | 公式(25) | [src/core/state.py](src/core/state.py#L159-L178) |

#### 2.4.5 不确定性模型参数

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\hat{\mu}_t$ | 第 $t$ 月不确定性向量名义均值 | 公式(31) 模糊集 | 公式(31) | [src/core/state.py](src/core/state.py#L174-L208) |
| $\hat{\sigma}_t$ | 第 $t$ 月不确定性向量名义标准差 | 公式(31) 模糊集 | 公式(31) | [src/core/state.py](src/core/state.py#L174-L208) |
| $\rho_{\mu,t}$ | 第 $t$ 月均值偏差半径 | 公式(31) 模糊集半径 | 公式(31) | [src/core/state.py](src/core/state.py#L174-L208) |
| $\rho_{\sigma,t}$ | 第 $t$ 月方差偏差半径 | 公式(31) 模糊集半径 | 公式(31) | [src/core/state.py](src/core/state.py#L174-L208) |

### 2.5 球员属性（PPS组成）

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $O_{i,t}$ | 球员 $i$ 进攻能力 (Outside/Offense) | 公式(13) PPS 权重分解 | 公式(13) | [src/core/state.py](src/core/state.py#L43-L88) |
| $I_{i,t}$ | 球员 $i$ 内线能力 (Inside) | 公式(13) PPS 权重分解 | 公式(13) | [src/core/state.py](src/core/state.py#L43-L88) |
| $P_{i,t}$ | 球员 $i$ 外线能力 (Perimeter/Playmaking) | 公式(13) PPS 权重分解 | 公式(13) | [src/core/state.py](src/core/state.py#L43-L88) |
| $D_{i,t}$ | 球员 $i$ 防守能力 (Defense) | 公式(13) PPS 权重分解 | 公式(13) | [src/core/state.py](src/core/state.py#L43-L88) |
| $R_{i,t}$ | 球员 $i$ 篮板能力 (Rebounding) | 公式(13) PPS 权重分解 | 公式(13) | [src/core/state.py](src/core/state.py#L43-L88) |
| $A_{i,t}$ | 球员 $i$ 助攻/组织能力 (Assist/Athleticism) | 公式(13) PPS 权重分解 | 公式(13) | [src/core/state.py](src/core/state.py#L43-L88) |
| $B_{i,t}$ | 球员 $i$ 品牌价值 (Brand) | 公式(13) PPS 权重分解 | 公式(13), (21) | [src/core/state.py](src/core/state.py#L43-L88) |
| $w_O, w_I, w_P, w_D, w_R, w_A, w_B$ | PPS 各属性权重 | 公式(13) PPS 权重分解 | 公式(13) | [src/models/performance.py](src/models/performance.py#L23-L92) |

### 2.6 潜力与成长参数

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\lambda_i$ | 球员 $i$ 当前表现 vs 潜力的混合权重 | 公式(14) 潜力映射 | 公式(14) | [src/models/performance.py](src/models/performance.py#L93-L139) |
| $\Delta_i$ | 球员 $i$ 成长空间代理 | 公式(14) 潜力映射 | 公式(14) | [src/models/performance.py](src/models/performance.py#L93-L139) |
| $I_{\text{dur},i,t}$ | 球员 $i$ 第 $t$ 月耐久度乘数 | 公式(14) 潜力映射 | 公式(14) | [src/models/performance.py](src/models/performance.py#L93-L139) |
| $f_{\text{dur}}(\cdot)$ | 耐久度到乘数的映射函数 | 公式(14) 潜力映射 | 公式(14) | 待实现 |
| $\text{clip}(\cdot)$ | 截断函数 | 公式(14) 潜力映射 | 公式(14) | [src/models/performance.py](src/models/performance.py#L123-L136) |

### 2.7 出场时间与球队实力

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\mathbb{E}[\text{Min}_{i,t}]$ | 球员 $i$ 第 $t$ 月期望出场时间 | 公式(15) 团队实力加权 | 公式(15) | [src/models/performance.py](src/models/performance.py#L143-L193) |
| $TS_{\text{raw},t}$ | 第 $t$ 月原始球队实力 | 公式(15) 团队实力加权 | 公式(19) | [src/models/performance.py](src/models/performance.py#L143-L193) |
| $TS_{\text{adj},t}$ | 第 $t$ 月调整后球队实力（由 compute_ts_adj 聚合 TS_raw、Chem、DRO、E_effect） | 公式(19) 调整强度 | 公式(3), (19) | [compute_ts_adj](src/models/performance.py#L355-L377) |
| $\text{Wins}_t$ | 第 $t$ 月预期胜场数 | 公式(3) 胜场映射 | 公式(22), (2) | [src/models/performance.py](src/models/performance.py#L371-L393) |
| $a_0, a_1$ | 胜场预估回归系数 | 公式(3) 胜场映射 | 公式(3) | [src/core/params.py](src/core/params.py#L68-L116) |

### 2.8 化学反应系数参数

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $C_{\text{chem},t}$ | 第 $t$ 月化学反应系数 | 公式(16) 化学模型 | 公式(19) | [src/models/performance.py](src/models/performance.py#L195-L233) |
| $\gamma_1$ | 连胜对化学反应的权重 | 公式(16) 化学模型 | 公式(16) | [src/models/performance.py](src/models/performance.py#L195-L233) |
| $\gamma_2$ | 阵容稳定性对化学反应的权重 | 公式(16) 化学模型 | 公式(16) | [src/models/performance.py](src/models/performance.py#L195-L233) |
| $e$ | 自然常数（欧拉数） | 公式(16) 化学模型 | 公式(16) | [src/models/performance.py](src/models/performance.py#L222-L230) |

### 2.9 伤病与鲁棒性

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $I_{\text{inj},t}^{\text{DRO}}$ | 第 $t$ 月鲁棒伤病系数 | 公式(17) 鲁棒伤病 | 公式(19) | [src/models/performance.py](src/models/performance.py#L235-L305) |
| $L_{\text{inj},t}^{\omega}$ | 情景 $\omega$ 第 $t$ 月伤病损失驱动 | 公式(17) 鲁棒伤病 | 公式(17) | [src/models/performance.py](src/models/performance.py#L249-L303) |
| $g(\cdot)$ | 伤病损失到系数的单调映射 | 公式(17) 鲁棒伤病 | 公式(17) | [src/models/performance.py](src/models/performance.py#L285-L304) |
| $\kappa$ | 伤病映射函数斜率参数 | 公式(17) 鲁棒伤病 | 公式(17) | [src/models/performance.py](src/models/performance.py#L241-L305) |
| $\text{InjuryEvents}_{i,t}$ | 球员 $i$ 第 $t$ 月伤病事件 | 公式(11) 耐久更新输入 | 公式(11), (17) | 数据输入，未实现 |
| $\text{Dur}_{i,t}^{\omega}$ | 情景 $\omega$ 下球员 $i$ 耐久度 | 公式(33) CVaR 辅助 | 公式(33) | DRO场景变量，待绑定 |
| $\tau$ | 伤病触发耐久度阈值 | 公式(33) CVaR 辅助 | 公式(33) | 待实现 |

### 2.10 教练与员工效果

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $E_{\text{effect},t}$ | 第 $t$ 月教练组效果 | 公式(19) 员工效应 | 公式(19) | [src/models/performance.py](src/models/performance.py#L307-L345) |
| $\text{CoachScore}$ | 教练能力评分 | 公式(19) 员工效应 | 公式(19) | [src/models/performance.py](src/models/performance.py#L307-L345) |
| $E_{\text{staff},t}$ | 第 $t$ 月员工投入（决策变量） | 公式(19) 员工效应 | 公式(19), (28) | [src/models/performance.py](src/models/performance.py#L307-L345) |
| $\alpha_s$ | 员工投入边际效果参数 | 公式(19) 员工效应 | 公式(19) | [src/models/performance.py](src/models/performance.py#L307-L345) |

### 2.11 绩效映射

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\text{Perf}_t$ | 第 $t$ 月竞技绩效值 | $\text{Perf}_t=f_{\text{perf}}(TS_{\text{adj},t})$ | 公式(30), 公式(1) | [src/solver/objective.py](src/solver/objective.py#L184-L229) |
| $f_{\text{perf}}(\cdot)$ | 调整球队实力到绩效的映射函数 | Logistic 映射假设 | 公式(19) | [src/solver/objective.py](src/solver/objective.py#L204-L229) |

### 2.12 宏观经济变量

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $M_{\text{macro},t}$ | 第 $t$ 月宏观乘数 | 公式(20) 宏观乘数 | 公式(25) | [src/models/finance.py](src/models/finance.py#L33-L82) |
| $\text{DispIncome}_{NY,t}$ | 第 $t$ 月纽约可支配收入 | 公式(20) 参数 | 公式(20) | [src/models/finance.py](src/models/finance.py#L33-L82) |
| $\text{BaselineDI}$ | 基准可支配收入 | 公式(20) 参数 | 公式(20) | [src/models/finance.py](src/models/finance.py#L33-L82) |
| $\text{Unemployment}_t$ | 第 $t$ 月失业率 | 公式(20) 参数 | 公式(20) | [src/models/finance.py](src/models/finance.py#L33-L82) |
| $\text{Attn}_{\text{AltSports},t}$ | 第 $t$ 月替代体育注意力 | 公式(20) 参数 | 公式(20) | [src/models/finance.py](src/models/finance.py#L33-L82) |
| $\delta$ | 替代体育竞争影响系数 | 公式(20) 参数 | 公式(20) | [src/models/finance.py](src/models/finance.py#L33-L82) |

### 2.13 收入变量

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\text{Rev}_t$ | 第 $t$ 月总收入 | 公式(25) 收入合成 | Profit, 公式(30) | [src/models/finance.py](src/models/finance.py#L260-L338) |
| $R_{\text{star},t}$ | 第 $t$ 月球星收入 | 公式(21) 球星收入 | 公式(25) | [src/models/finance.py](src/models/finance.py#L79-L123) |
| $\beta_{\star}$ | 球星收入比例系数 | 公式(21) 参数 | 公式(21) | [src/models/finance.py](src/models/finance.py#L79-L123) |
| $B_{\text{ref}}$ | 品牌参考值 | 公式(21) 参数 | 公式(21) | [src/models/finance.py](src/models/finance.py#L79-L123) |
| $S_{\text{sat},t}$ | 第 $t$ 月市场饱和度 | 公式(22) 饱和函数 | 公式(25), (23), (24), (2) | [src/models/performance.py](src/models/performance.py#L396-L416) |
| $K$ | 饱和度上限 | 公式(22) 参数 | 公式(22) | [src/models/performance.py](src/models/performance.py#L396-L416) |
| $r$ | 饱和度增长率 | 公式(22) 参数 | 公式(22) | [src/models/performance.py](src/models/performance.py#L396-L416) |
| $W_0$ | 饱和度中点胜场数 | 公式(22) 参数 | 公式(22) | [src/models/performance.py](src/models/performance.py#L396-L416) |
| $\text{Gate}_t$ | 第 $t$ 月门票收入 | 公式(23) 门票模型 | 公式(25) | [src/models/finance.py](src/models/finance.py#L124-L166) |
| $\text{Merc}_t$ | 第 $t$ 月商品/赞助收入 | 公式(24) 商品模型 | 公式(25) | [src/models/finance.py](src/models/finance.py#L167-L247) |
| $f_{\text{gate}}(\cdot)$ | 门票收入函数 | 公式(23) 函数形式 | 公式(23) | [src/models/functions.py](src/models/functions.py#L51-L140) |
| $f_{\text{merc}}(\cdot)$ | 商品收入函数 | 公式(24) 函数形式 | 公式(24) | [src/models/functions.py](src/models/functions.py#L51-L140) |

### 2.14 成本变量

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\text{Cost}_t$ | 第 $t$ 月总成本 | 公式(26)(28) 加总 | Profit | [src/models/finance.py](src/models/finance.py#L420-L470) |
| $\text{Cost}_{\text{sal},t}$ | 第 $t$ 月薪资成本 | 公式(26) 薪资成本 | Cost | [src/models/finance.py](src/models/finance.py#L345-L365) |
| $\text{Cost}_{\text{ops},t}$ | 第 $t$ 月运营成本 | 公式(27) 运营成本 | Cost | [src/models/finance.py](src/models/finance.py#L367-L399) |
| $\text{Cost}_{\text{staff},t}$ | 第 $t$ 月员工成本 | 公式(28) 员工成本 | Cost | [src/models/performance.py](src/models/performance.py#L307-L345) |
| $\text{LuxuryTax}(\cdot;\theta_{\text{tax}})$ | 奢侈税函数 | 公式(26) 函数项 | 公式(26) | [src/models/finance.py](src/models/finance.py#L401-L442) |
| $\theta_{\text{tax}}$ | 奢侈税参数（阈值、税率、档位） | 公式(26) 参数 | 公式(26) | [src/models/finance.py](src/models/finance.py#L401-L442) |
| $C_{\text{fixed},t}$ | 第 $t$ 月固定运营成本 | 公式(27) 参数 | 公式(27) | [src/models/finance.py](src/models/finance.py#L367-L399) |

### 2.15 终值与折现

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\text{Val}_{\text{long},H}$ | 终值（长期价值） | 公式(29) DCF | 公式(30), 公式(1) | [src/models/finance.py](src/models/finance.py#L503-L577) |
| $\text{FCF}_H$ | 第 $H$ 月自由现金流 | 公式(29) 输入 | 公式(29) | [src/models/finance.py](src/models/finance.py#L503-L542) |
| $r_{\text{WACC}}$ | 加权平均资本成本 | 公式(29) 参数 | 公式(29) | [src/models/finance.py](src/models/finance.py#L503-L542) |
| $g_{\text{growth}}$ | 永续增长率 | 公式(29) 参数 | 公式(29) | [src/models/finance.py](src/models/finance.py#L503-L542) |
| $\text{NPV}_H(i)$ | 球员 $i$ 在终期的净现值 | 公式(29) 球员NPV | 公式(29) | [src/models/finance.py](src/models/finance.py#L543-L620) |

### 2.16 约束相关变量

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $C_{\min}$ | 最低现金流动性 | 流动性约束 | 流动性约束 | 待实现 |
| $D_{\max}$ | 最大负债上限 | 偿债约束 | 偿债约束 | [debt_constraint](src/solver/constraints.py#L339-L360) |
| $\text{DebtService}_t$ | 第 $t$ 月偿债金额 | 公式(5) 输入 | 公式(5), DSCR约束 | [src/models/finance.py](src/models/finance.py#L452-L470) |
| $\text{EBITDA}_t$ | 第 $t$ 月息税折旧摊销前利润 | 定义: Rev - Opex | DSCR约束 | 待实现 |
| $\psi_{\text{DSCR}}$ | DSCR最低阈值 | DSCR约束 | DSCR约束 | 待实现 |
| $\text{TradeRules}(\cdot;\theta_{\text{rules}})$ | 交易规则检查函数 | 联盟规则约束 | 联盟规则约束 | 待实现 |
| $\theta_{\text{rules}}$ | 交易规则参数 | 联盟规则约束 | TradeRules | 待实现 |

### 2.17 CVaR相关变量

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $\zeta_t$ | 第 $t$ 月VaR阈值（辅助变量） | 公式(32) CVaR主约束 | 公式(32), (33) | [src/solver/constraints.py](src/solver/constraints.py#L589-L660) |
| $\nu_t^{\omega}$ | 情景 $\omega$ 第 $t$ 月超额损失（辅助变量） | 公式(33) CVaR辅助 | 公式(32), (33) | [src/solver/constraints.py](src/solver/constraints.py#L589-L660) |
| $\mathbb{I}(\cdot)$ | 指示函数 | 公式(33) 定义 | 公式(33) | 数学符号 |

### 2.18 决策变量 $\bm{x}_t$（6个模块）

#### 模块1: 票务决策 $\bm{x}_{\text{tick},t}$

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $p_{\text{reg},t}$ | 常规票价乘数 | 公式(23) 门票模型 | 公式(23) | [src/core/types.py](src/core/types.py#L31-L66) |
| $d_{\text{sea},t}$ | 季票折扣率 | 公式(23) 门票模型 | 公式(23) | [src/core/types.py](src/core/types.py#L31-L66) |
| $m_{\text{prem},t}$ | 溢价票乘数 | 公式(23) 门票模型 | 公式(23) | [src/core/types.py](src/core/types.py#L31-L66) |

#### 模块2: 商品/赞助决策 $\bm{x}_{\text{merc},t}$

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $p_{\text{merc},t}$ | 商品价格乘数 | 公式(24) 商品模型 | 公式(24) | [src/core/types.py](src/core/types.py#L68-L96) |
| $n_{\text{spon},t}$ | 赞助商数量 | 公式(24) 商品模型 | 公式(24) | [src/core/types.py](src/core/types.py#L68-L96) |
| $r_{\text{stream},t}$ | 流媒体收入乘数 | 公式(24) 商品模型 | 公式(24) | [src/core/types.py](src/core/types.py#L68-L96) |

#### 模块3: 场馆决策 $\bm{x}_{\text{ven},t}$

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $n_{\text{ads},t}$ | 广告位增减 | 公式(25) 场馆收入 | 公式(25) | [src/core/types.py](src/core/types.py#L98-L128) |
| $b_{\text{maint},t}$ | 场馆维护投入乘数 | 公式(27) 运营成本 | 公式(27) | [src/core/types.py](src/core/types.py#L98-L128) |
| $p_{\text{food},t}$ | 餐饮价格乘数 | 场馆收入假设 | 公式(25) | [src/core/types.py](src/core/types.py#L98-L128) |

#### 模块4: 球员引进决策 $\bm{x}_{\text{acq},t}$

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $y_{\text{star},t}$ | 是否引进球星（0/1/0.5） | 公式(1) 权衡策略 | 引援策略、CVaR约束 | [src/core/types.py](src/core/types.py#L130-L170) |
| $r_{\text{rookie},t}$ | 新秀投入比例 | 公式(15) 阵容演化 | 阵容重建策略 | [src/core/types.py](src/core/types.py#L130-L170) |

#### 模块5: 交易决策 $\bm{x}_{\text{trade},t}$

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $n_{\text{st},t}$ | 交易球员数量 | 阵容约束 | 阵容更新 | [src/core/types.py](src/core/types.py#L172-L206) |
| $n_{\text{pick\_keep},t}$ | 保留选秀权数量 | 阵容约束 | 资产管理 | [src/core/types.py](src/core/types.py#L172-L206) |
| $n_{\text{pick\_up},t}$ | 获取选秀权数量 | 阵容约束 | 资产管理 | [src/core/types.py](src/core/types.py#L172-L206) |

#### 模块6: 合同决策 $\bm{x}_{\text{cont},t}$

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $y_{\text{ext},t}$ | 续约年限 | 合同策略 | 合同管理 | [src/core/types.py](src/core/types.py#L208-L262) |
| $n_{\min,t}$ | 底薪合同数量 | 阵容约束 | 阵容结构 | [src/core/types.py](src/core/types.py#L208-L262) |
| $r_{\text{bonus},t}$ | 奖金比例（与出勤挂钩） | 合同激励 | 合同设计 | [src/core/types.py](src/core/types.py#L208-L262) |
| $n_{\text{waive},t}$ | 裁员/放弃合同数量 | 合同调整 | 阵容结构 | [src/core/types.py](src/core/types.py#L208-L262) |

### 2.19 算法相关变量

| 变量 | 含义 | 来源（公式） | 用于公式 | 代码状态 |
|------|------|-------------|----------|----------|
| $K_{\max}$ | 束方法最大迭代次数 | 算法1 伪代码 | Bundle 主循环 | [src/core/params.py](src/core/params.py#L109-L146) |
| $\epsilon$ | 收敛容差 | 算法1 收敛准则 | Bundle 收敛 | [src/core/params.py](src/core/params.py#L109-L146) |
| $u$ | 近端权重 | 算法1 近端项 | Proximal QP | [src/core/params.py](src/core/params.py#L109-L146) |
| $\bm{\lambda}, \bm{\mu}$ | 拉格朗日乘子 | 公式(32) 对偶 | 约束拉格朗日 | [src/solver/bundle.py](src/solver/bundle.py#L37-L118) |
| $\mathcal{B}$ | 束集合（subgradient + error） | 算法1 数据结构 | Bundle 主循环 | [src/solver/bundle.py](src/solver/bundle.py#L70-L200) |
| $g_k$ | 第 $k$ 次迭代次梯度 | 算法1 迭代更新 | Bundle 主循环 | [src/solver/bundle.py](src/solver/bundle.py#L180-L330) |
| $e_k$ | 第 $k$ 次迭代线性化误差 | 算法1 迭代更新 | Bundle 主循环 | [src/solver/bundle.py](src/solver/bundle.py#L212-L330) |
| $\bm{d}_k$ | 第 $k$ 次迭代步长向量 | 算法1 步长计算 | Bundle 主循环 | [src/solver/bundle.py](src/solver/bundle.py#L248-L390) |

---

## 3. 固定参数值汇总

| 参数 | 固定值 | 含义 |
|------|--------|------|
| $\Delta t$ | 1 月 | 时间步长 |
| $H$ | 120 月 | 10年规划时域 |
| $T_0$ | 24 月 | 2年竞争力调整窗口 |
| $S^{\min}$ | 0.48 | 最低饱和度（约39-40胜） |
| $\alpha$ | 0.95 | CVaR置信水平 |
| $\eta$ | 0.25 | 尾部风险预算（工资帽的25%） |

---

## 4. 评价指标 (Metrics)

| 编号 | 指标 | 公式 | 含义 |
|------|------|------|------|
| M1 | 期望利润 | $\mathbb{E}[\text{Profit}]$ over $t=0,\dots,T_0-1$ | 调整窗口内平均利润 |
| M2 | 期望绩效 | $\mathbb{E}[\text{Perf}]$ over $t=0,\dots,T_0-1$ | 调整窗口内平均竞技绩效 |
| M3 | CVaR激活率与影子价格 | $\lambda_{\text{CVaR}}$ | 尾部风险约束的紧张程度 |

---

## 5. 基线策略 (Baselines)

| 编号 | 策略名称 | 设置 | 说明 |
|------|----------|------|------|
| B1 | Greedy-Win | $w=0$ | 仅最大化竞技绩效 |
| B2 | Profit-First | $w=1$ | 仅最大化利润 |
| B3 | Deterministic Ablation | 移除DRO和CVaR | 用名义矩替代不确定项 |

---

*文档生成日期: 2026-02-01*
*来源: T1_8.tex (NYK-ADMS Decision Engine Paper)*
*最后更新: 2026-02-01 (T030 - 补充变量链、决策映射、触发逻辑)*

---

## 6. 变量依赖链 (Variable Dependency Chains)

### 6.1 竞技绩效链 (Performance Chain)

```
球员属性 (O,I,P,D,R,A,B) → PPS (Eq.13)
    ↓
PPS + 出场时间 → TS_raw (Eq.15)
    ↓
TS_raw × 化学反应 (Eq.16) × 伤病系数 (Eq.17) × 教练效果 (Eq.18) → TS_adj (Eq.19)
    ↓
TS_adj → Wins (Eq.3) → S_sat (Eq.22) → Perf_t
```

**上游依赖**: 球员数据 (roster.csv), 教练数据 (coach.csv), 阵容稳定性 (Eq.7), 连胜状态 (Eq.8)
**下游影响**: 目标函数 (Eq.30), 竞争力约束 (Eq.2), 收入 (Eq.25 via S_sat)

### 6.2 财务收入链 (Revenue Chain)

```
宏观经济 (disp_income, unemployment, alt_sports_attn) → M_macro (Eq.20)
    ↓
Wins → S_sat (Eq.22)
    ↓
决策变量 (x_tick, x_merc) + S_sat → Gate (Eq.23), Merc (Eq.24)
    ↓
品牌价值 (B) → R_star (Eq.21)
    ↓
M_macro × S_sat × (TV + Gate + Merc) + R_star → Rev_t (Eq.25)
    ↓
Rev_t - Cost_t → Profit_t
```

**上游依赖**: macro.csv, finance.csv, 球员品牌 B, 决策变量
**下游影响**: 目标函数 (Eq.30), 现金流 (Eq.5), DCF 终值 (Eq.29)

### 6.3 CVaR 风险链 (CVaR Risk Chain)

```
耐久度 (Dur) + 伤病场景 (ω) → Dur^ω (场景耐久度)
    ↓
Dur^ω < τ → 死钱触发指示器 (Eq.33)
    ↓
死钱薪资 → 超额损失 ν^ω (Eq.33)
    ↓
VaR (ζ) + CVaR (Σ ν^ω) → CVaR 预算约束 (Eq.32)
    ↓
λ_CVaR (影子价格) → 球星/耐久度权衡决策
```

**上游依赖**: 伤病场景 (ambiguity.py), 球员耐久度 (roster.csv), 薪资 (salary)
**下游影响**: 阵容决策 (y_star, n_st), 约束紧张度反馈

### 6.4 DCF 终值链 (Terminal Value Chain)

```
Profit_t → FCF_t (自由现金流)
    ↓
FCF_H / (r_WACC - g_growth) → 永续现金流价值
    ↓
球员 (PPS, Pot, Rem) → NPV_H(i) (球员资产净现值)
    ↓
γ^H × (永续现金流 + Σ NPV_H(i)) → Val_long (Eq.29)
    ↓
Val_long → 目标函数 (Eq.30) 终值项
```

**上游依赖**: 财务参数 (r_WACC, g_growth), 折现因子 (γ), 球员潜力
**下游影响**: 权重校准 (Eq.1), 长期价值最大化

---

## 7. Table 3: 决策映射 (Decision Mapping)

### 7.1 决策变量到公式的影响路径

| 决策变量 | 直接影响公式 | 间接影响公式 | 触发逻辑 | 代码位置 |
|---------|------------|------------|----------|---------|
| **y_star** (球星引进) | Eq.15, Eq.21 | Eq.19 → Eq.3 → Eq.22 → Eq.25 | CVaR 约束紧时 y_star→0；竞争力低时 y_star→1 | [src/core/types.py](src/core/types.py#L130-L170) |
| **r_rookie** (新秀投入) | Eq.15 | Eq.19 → Eq.3 → Eq.22 | 长期建队策略（w* < 0.5）激活 | [src/core/types.py](src/core/types.py#L130-L170) |
| **n_st** (交易球员) | Eq.7 (阵容稳定性), Eq.26 (薪资) | Eq.16 → Eq.19 | 化学反应权衡：交易破坏 DaysStable | [src/core/types.py](src/core/types.py#L172-L206) |
| **n_pick_keep** (保留选秀权) | Eq.29 (资产NPV) | - | 终值优化驱动 | [src/core/types.py](src/core/types.py#L172-L206) |
| **n_pick_up** (获取选秀权) | Eq.29 (资产NPV) | - | 重建策略（S_sat < S_min 时间长） | [src/core/types.py](src/core/types.py#L172-L206) |
| **y_ext** (续约年限) | Eq.26 (薪资), Eq.12 (Rem 更新) | Eq.29 (球员NPV) | 核心球员锁定 vs 灵活性权衡 | [src/core/types.py](src/core/types.py#L208-L262) |
| **n_min** (底薪合同) | Eq.26 (薪资) | - | 薪资帽紧张时填充阵容 | [src/core/types.py](src/core/types.py#L208-L262) |
| **r_bonus** (奖金比例) | Eq.26 (隐性薪资) | Eq.11 (耐久度激励) | 伤病风险对冲 | [src/core/types.py](src/core/types.py#L208-L262) |
| **p_reg, d_sea, m_prem** (票务) | Eq.23 (Gate) | Eq.25 → Profit → Eq.30 | 根据 S_sat 动态定价 | [src/core/types.py](src/core/types.py#L31-L66) |
| **p_merc, n_spon, r_stream** (商品/赞助) | Eq.24 (Merc) | Eq.25 → Profit → Eq.30 | 根据品牌价值 B 调整 | [src/core/types.py](src/core/types.py#L68-L96) |
| **n_ads, b_maint, p_food** (场馆) | Eq.27 (运营成本), 收入假设 | Eq.25 → Profit → Eq.30 | 场馆收入优化 | [src/core/types.py](src/core/types.py#L98-L128) |

### 7.2 关键触发逻辑说明

#### 7.2.1 球星引进触发 (y_star)

```
IF λ_CVaR > threshold_high (CVaR 约束紧)
    → y_star = 0 (避免高薪球星增加风险)
ELIF S_sat < S_min (竞争力不足)
    → y_star = 1 (引进球星提升竞争力)
ELSE
    → y_star = 0.5 (考虑阶段，基于 DCF 终值权衡)
```

**代码位置**: [src/solver/constraints.py](src/solver/constraints.py#L38-L120) (CVaR 影子价格), [src/solver/objective.py](src/solver/objective.py#L288-L402) (竞争力评估)

#### 7.2.2 交易时机触发 (n_st)

```
IF DaysStable > 180 AND S_sat >= S_min AND λ_CVaR < threshold_low
    → n_st = 0 (保持化学反应，Eq.16 收益高)
ELIF S_sat < S_min AND Val_long 改善显著
    → n_st = 2-3 (重组阵容)
ELSE
    → n_st = 0-1 (微调)
```

**代码位置**: [src/models/performance.py](src/models/performance.py#L195-L233) (化学反应), [src/models/finance.py](src/models/finance.py#L503-L577) (DCF 终值)

#### 7.2.3 续约决策触发 (y_ext)

```
IF NPV_H(i) > 0 AND i 是核心球员 (PPS > 75)
    → y_ext = 3-4 (长约锁定)
ELIF Pot_i > PPS_i + 10 (潜力球员)
    → y_ext = 2-3 (中期合同，观察成长)
ELSE
    → y_ext = 1 (短约或不续约)
```

**代码位置**: [src/models/finance.py](src/models/finance.py#L543-L620) (球员NPV), [src/models/performance.py](src/models/performance.py#L93-L139) (潜力评估)

---

## 8. 代码位置交叉引用 (Code Location Cross-Reference)

### 8.1 核心模型模块

| 公式组 | 主实现文件 | 关键函数/类 |
|--------|----------|-----------|
| Eq.13-19 (竞技表现) | [src/models/performance.py](src/models/performance.py) | `compute_pps()`, `compute_potential()`, `compute_team_strength()`, `compute_chemistry()`, `compute_adjusted_strength()` |
| Eq.20-29 (财务模型) | [src/models/finance.py](src/models/finance.py) | `compute_macro_multiplier()`, `compute_revenue()`, `compute_costs()`, `compute_terminal_value()` |
| Eq.5-12 (状态动态) | [src/models/dynamics.py](src/models/dynamics.py) | `update_cash()`, `update_roster()`, `update_chemistry_state()` |
| Eq.30 (目标函数) | [src/solver/objective.py](src/solver/objective.py) | `compute_objective()`, `calibrate_w_star()` |
| Eq.32-33 (CVaR 约束) | [src/solver/constraints.py](src/solver/constraints.py) | `add_cvar_budget_constraint()`, `compute_cvar_diagnostics()` |
| Eq.31 (模糊集) | [src/scenarios/ambiguity.py](src/scenarios/ambiguity.py) | `build_moment_ambiguity_set()`, `generate_scenarios()` |

### 8.2 决策变量定义

| 决策模块 | 定义位置 | 使用位置 |
|---------|---------|---------|
| AcquisitionDecision (y_star, r_rookie) | [src/core/types.py L130-170](src/core/types.py#L130-L170) | [src/solver/objective.py](src/solver/objective.py), [src/models/performance.py](src/models/performance.py) |
| TradeDecision (n_st, n_pick_*) | [src/core/types.py L172-206](src/core/types.py#L172-L206) | [src/models/dynamics.py](src/models/dynamics.py), [src/models/finance.py](src/models/finance.py) |
| ContractDecision (y_ext, n_min, r_bonus) | [src/core/types.py L208-262](src/core/types.py#L208-L262) | [src/models/finance.py](src/models/finance.py), [src/utils/roster_transition.py](src/utils/roster_transition.py) |
| TicketingDecision (p_reg, d_sea, m_prem) | [src/core/types.py L31-66](src/core/types.py#L31-L66) | [src/models/finance.py](src/models/finance.py) (Eq.23) |
| MerchDecision (p_merc, n_spon, r_stream) | [src/core/types.py L68-96](src/core/types.py#L68-L96) | [src/models/finance.py](src/models/finance.py) (Eq.24) |
| VenueDecision (n_ads, b_maint, p_food) | [src/core/types.py L98-128](src/core/types.py#L98-L128) | [src/models/finance.py](src/models/finance.py) (Eq.27) |

### 8.3 输入数据加载

| CSV 文件 | 加载器位置 | 对应变量表章节 |
|---------|----------|--------------|
| roster.csv | [src/data/loaders/csv_loader.py](src/data/loaders/csv_loader.py) | 2.4.1 阵容/合同状态 |
| finance.csv | [src/data/loaders/csv_loader.py](src/data/loaders/csv_loader.py) | 2.13 收入变量, 2.14 成本变量 |
| macro.csv | [src/data/loaders/csv_loader.py](src/data/loaders/csv_loader.py) | 2.12 宏观经济变量 |
| coach.csv | [src/data/loaders/csv_loader.py](src/data/loaders/csv_loader.py) | 2.10 教练与员工效果 |
| venue.csv | [src/data/loaders/csv_loader.py](src/data/loaders/csv_loader.py) | 2.14 成本变量 (场馆维护) |
| salary_cap.csv | [src/data/loaders/csv_loader.py](src/data/loaders/csv_loader.py) | 2.4.4 联盟/市场状态 |

### 8.4 输出与报告

| 输出类型 | 生成位置 | 数据结构 |
|---------|---------|---------|
| JSON 决策报告 | [src/engine/output.py](src/engine/output.py) | `StrategyReport` → JSON |
| HTML 可视化报告 | [src/engine/report.py](src/engine/report.py) | `StrategyReport` → HTML |
| CVaR 诊断信息 | [src/solver/constraints.py](src/solver/constraints.py) | `CVaRDiagnostics` |
| 基线对比结果 | [src/baselines/metrics.py](src/baselines/metrics.py) | `BaselineComparison` |

---

## 9. 公式验证检查点 (Formula Validation Checkpoints)

### 9.1 @formula 标记规范 (T031-T032)

所有实现论文公式的函数应包含 `@formula` 标记，格式：

```python
# @formula: Eq.XX - 公式简短描述
# @var: 变量名 (变量类型) - 变量说明
```

### 9.2 必需标记位置

| 文件 | 必需标记的公式 | 验证脚本 |
|------|--------------|---------|
| src/models/performance.py | Eq.13, Eq.14, Eq.15, Eq.16, Eq.17, Eq.18, Eq.19, Eq.22 | [scripts/check_formula_mapping.py](scripts/check_formula_mapping.py) |
| src/models/finance.py | Eq.20, Eq.21, Eq.23, Eq.24, Eq.25, Eq.26, Eq.27, Eq.28, Eq.29 | [scripts/check_formula_mapping.py](scripts/check_formula_mapping.py) |
| src/models/dynamics.py | Eq.5, Eq.6, Eq.7, Eq.8, Eq.9, Eq.10, Eq.11, Eq.12 | [scripts/check_formula_mapping.py](scripts/check_formula_mapping.py) |
| src/solver/objective.py | Eq.1, Eq.2, Eq.3, Eq.30 | [scripts/check_formula_mapping.py](scripts/check_formula_mapping.py) |
| src/solver/constraints.py | Eq.32, Eq.33 | [scripts/check_formula_mapping.py](scripts/check_formula_mapping.py) |
| src/scenarios/ambiguity.py | Eq.31 | [scripts/check_formula_mapping.py](scripts/check_formula_mapping.py) |

### 9.3 验证清单

- [ ] 所有 33 个公式都有 @formula 标记
- [ ] 所有决策变量都有 @var 标记并关联到 Table 3
- [ ] 变量链路图与代码实际依赖一致
- [ ] 触发逻辑与论文假设对齐
- [ ] 输入 CSV 字段与变量表 2.x 对应

**自动验证**: 运行 `python scripts/check_formula_mapping.py` (T033)

---

*最后更新: 2026-02-01*
*维护者: NYK-ADMS 开发团队*
