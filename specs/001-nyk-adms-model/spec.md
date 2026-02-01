# Feature Specification: NYK-ADMS 决策引擎 1:1 完美实现

**Feature Branch**: `001-nyk-adms-model`
**Created**: 2026-02-01
**Status**: Draft
**Input**: 用户需求: "我正在实现论文中的模型。我的要求是1:1完美实现，每一个细节都不能放过"

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 运行完整决策引擎生成年度行动计划 (Priority: P1)

作为模型使用者，我需要能够输入当前状态 $S_t$，运行 NYK-ADMS 决策引擎，获得完整的年度行动计划 $\bm{x}^*_0$（包含6个决策模块的具体数值）。

**Why this priority**: 这是论文的核心产出，Year-1 Action Plan 是整个系统的最终可交付成果，直接对应论文 Table 3。

**Independent Test**: 可以通过加载测试数据集运行引擎，验证输出包含所有6个模块的决策变量值。

**Acceptance Scenarios**:

1. **Given** 完整的状态向量 $S_0$（球员数据、财务数据、不确定性参数），**When** 调用决策引擎，**Then** 返回包含 Ticketing、Merch&Spons、Venue、Acquisition、Trades、Contracts 六个模块的决策变量值
2. **Given** 初始状态和场景集 $\Omega$，**When** 引擎执行，**Then** 同时输出 CVaR 激活率和影子价格 $\lambda_{\text{CVaR}}$
3. **Given** 有效输入，**When** 引擎执行完成，**Then** 确保竞争力约束 $S_{\text{sat}}(\text{Wins}_t) \geq 0.48$ 在 $t=0,\dots,23$ 月内满足

---

### User Story 2 - 滚动窗口月度重优化 (Priority: P1)

作为运营团队，我需要决策引擎能够每月接收更新后的状态 $S_{t+1}$，重新求解并输出下个月的最优决策 $\bm{x}^*_{t+1}$。

**Why this priority**: 论文明确强调这是一个"decision engine"而非一次性计算，月度滚动执行是核心特性。

**Independent Test**: 执行连续两个月的优化，验证状态更新方程 (Eq. 5-12) 正确应用。

**Acceptance Scenarios**:

1. **Given** 月份 $t$ 的执行结果和观测更新，**When** 调用状态更新模块，**Then** 正确计算 $S_{t+1}$（Cash、Debt、DaysStable、Streak、PPS、Pot、Dur、Rem 全部更新）
2. **Given** 更新后的状态 $S_{t+1}$，**When** 重新求解 RH-SMIP，**Then** 输出新的最优决策 $\bm{x}^*_{t+1}$

---

### User Story 3 - DRO 分布鲁棒优化求解 (Priority: P1)

作为研究人员，我需要系统实现完整的分布鲁棒优化（DRO）框架，通过矩约束模糊集 $\mathcal{P}_t$ 处理宏观经济和伤病不确定性。

**Why this priority**: DRO 是论文的核心理论贡献，区别于普通随机优化的关键特性。

**Independent Test**: 对比 DRO 解与确定性消融（B3基线）的结果差异。

**Acceptance Scenarios**:

1. **Given** 模糊集参数 $(\hat{\mu}_t, \hat{\sigma}_t, \rho_{\mu,t}, \rho_{\sigma,t})$，**When** 求解内层最小化问题，**Then** 正确计算最坏情况期望值
2. **Given** 随机向量 $Z_t$（宏观乘数+伤病损失驱动），**When** 构造模糊集，**Then** 模糊集满足公式(31)的矩约束形式

---

### User Story 4 - CVaR 尾部风险预算控制 (Priority: P1)

作为风险管理者，我需要系统实现 CVaR 尾部风险预算约束，确保伤病导致的"死钱"不超过工资帽的 25%。

**Why this priority**: CVaR 预算是论文的重要创新点，控制伤病带来的下行风险。

**Independent Test**: 在高伤病场景下验证 CVaR 约束是否被激活并正确限制风险敞口。

**Acceptance Scenarios**:

1. **Given** 置信水平 $\alpha=0.95$ 和预算比例 $\eta=0.25$，**When** 计算 CVaR 约束，**Then** 辅助变量 $\zeta_t, \nu_t^\omega$ 满足公式(32)-(33)
2. **Given** 场景集 $\Omega$ 和耐久性阈值 $\tau$，**When** 有球员 $Dur_{i,t}^\omega < \tau$，**Then** 该球员薪资计入风险敞口

---

### User Story 5 - Proximal Bundle Method 求解算法 (Priority: P2)

作为算法开发者，我需要实现完整的 Lagrangian 松弛 + Proximal Bundle Method 求解流程。

**Why this priority**: 这是论文规定的求解算法，确保可重现性。

**Independent Test**: 验证算法在给定迭代次数内收敛（$\|\bm{d}_k\| < \epsilon$）。

**Acceptance Scenarios**:

1. **Given** 初始对偶乘子 $\bm{\lambda}, \bm{\mu}$ 和空 bundle $\mathcal{B}$，**When** 执行迭代，**Then** 正确更新 bundle 并求解 QP 主问题
2. **Given** 子梯度 $g_k$ 和线性化误差 $e_k$，**When** 更新 bundle，**Then** $\mathcal{B} \leftarrow \mathcal{B} \cup \{(g_k, e_k)\}$
3. **Given** 收敛判据 $\epsilon$，**When** $\|\bm{d}_k\| < \epsilon$，**Then** 算法终止并输出解

---

### User Story 6 - 权重 w 内生校准 (Priority: P2)

作为模型用户，我需要系统自动校准利润-绩效权衡参数 $w$，无需人工调参。

**Why this priority**: 论文明确批评了"任意权重"问题，$w$ 的内生校准是理论创新。

**Independent Test**: 验证在竞争力约束下找到最小可行 $w$ 值。

**Acceptance Scenarios**:

1. **Given** 竞争力窗口 $T_0=24$ 月和最低饱和度 $S^{\min}=0.48$，**When** 网格搜索 $w \in [0,1]$，**Then** 返回满足约束的最小 $w^*$
2. **Given** 每个候选 $w$，**When** 检查 $S_{\text{sat}}(\text{Wins}_t) \geq 0.48$ 对 $t=0,\dots,23$，**Then** 标记该 $w$ 是否可行

---

### User Story 7 - 基线对比实验 (Priority: P2)

作为研究人员，我需要运行三种基线策略（B1: Greedy-Win, B2: Profit-First, B3: Deterministic Ablation）进行对比。

**Why this priority**: 论文要求展示对基线策略的优越性。

**Independent Test**: 使用相同输入数据分别运行 NYK-ADMS 和三种基线，对比 M1、M2、M3 指标。

**Acceptance Scenarios**:

1. **Given** 相同初始状态，**When** 运行 B1（$w=0$），**Then** 仅最大化 $\text{Perf}_t$
2. **Given** 相同初始状态，**When** 运行 B2（$w=1$），**Then** 仅最大化 $\text{Profit}_t$
3. **Given** 相同初始状态，**When** 运行 B3，**Then** 移除 DRO 和 CVaR，使用名义矩替代

---

### User Story 8 - 完整输入参数加载 (Priority: P2)

作为数据工程师，我需要系统能够加载论文 Table A1 中定义的所有必需输入参数。

**Why this priority**: 论文明确列出了所有必需输入，确保可重现性。

**Independent Test**: 验证所有 60+ 符号/对象都有对应的数据加载接口。

**Acceptance Scenarios**:

1. **Given** 输入配置文件，**When** 加载时间/时域参数，**Then** 正确读取 $\Delta t, H, T_0, \gamma$
2. **Given** 球员数据，**When** 加载 PPS 属性，**Then** 正确读取 $O_{i,t}, I_{i,t}, P_{i,t}, D_{i,t}, R_{i,t}, A_{i,t}, B_{i,t}$ 及权重
3. **Given** 不确定性参数，**When** 加载 DRO 参数，**Then** 正确读取 $\hat{\mu}_t, \hat{\sigma}_t, \rho_{\mu,t}, \rho_{\sigma,t}$

---

### Edge Cases

- 球员阵容边界：$|\mathcal{I}_t|$ 正好为 14 或 15 时的处理
- CVaR 约束激活率超过 50% 时的合同策略调整
- 竞争力下限 $S^{\min}$ 在极端场景下无法满足时的降级处理
- 场景集 $\Omega$ 规模过大时的计算资源约束
- 球员全部受伤（$Dur_{i,t}^\omega < \tau$ 对所有 $i$）的极端场景

---

## Requirements *(mandatory)*

### Functional Requirements

#### 模块 A：状态管理与数据结构

- **FR-A01**: 系统必须实现完整的状态向量 $S_t$，包含5个子组件：球员/合同、资产负债表、化学反应/教练、联盟/市场、不确定性模型
- **FR-A02**: 系统必须实现球员属性结构 $\{PPS_{i,t}, Pot_{i,t}, Dur_{i,t}, Sal_{i,t}, Rem_{i,t}\}$ 对每个球员 $i \in \mathcal{I}_t$
- **FR-A03**: 系统必须实现财务状态 $(\text{Cash}_t, \text{Debt}_t)$
- **FR-A04**: 系统必须实现化学反应/教练状态 $(\text{Streak}_t, \text{DaysStable}_t, \text{WinRate}_{\text{recent},t})$
- **FR-A05**: 系统必须实现联盟/市场状态 $(Cap_t, \text{TV}_t)$
- **FR-A06**: 系统必须实现不确定性参数 $(\hat{\mu}_t, \hat{\sigma}_t, \rho_{\mu,t}, \rho_{\sigma,t})$

#### 模块 B：状态更新方程

- **FR-B01**: 系统必须实现现金更新 $\text{Cash}_{t+1} = \text{Cash}_t + \text{Profit}_t - \text{DebtService}_t$ (Eq. 5)
- **FR-B02**: 系统必须实现债务更新 $\text{Debt}_{t+1} = \text{Debt}_t + \Delta\text{Debt}_t$ (Eq. 6)
- **FR-B03**: 系统必须实现阵容稳定天数更新：若阵容未变则 $+30$，否则重置为 $0$ (Eq. 7)
- **FR-B04**: 系统必须实现连胜/连败更新 $\text{Streak}_{t+1} = \text{UpdateStreak}(\text{Streak}_t, \text{Wins}_t)$ (Eq. 8)
- **FR-B05**: 系统必须实现球员 PPS 更新 $PPS_{i,t+1} = PPS_{i,t} + \Delta PPS_{i,t}$ (Eq. 9)
- **FR-B06**: 系统必须实现潜力更新 $Pot_{i,t+1} = \text{PotUpdate}(PPS_{i,t+1}, \lambda_i, \Delta_i, I_{\text{dur},i,t+1})$ (Eq. 10)
- **FR-B07**: 系统必须实现耐久性更新 $Dur_{i,t+1} = \text{DurUpdate}(Dur_{i,t}, \text{InjuryEvents}_{i,t})$ (Eq. 11)
- **FR-B08**: 系统必须实现剩余合同年限更新 $Rem_{i,t+1} = \max(Rem_{i,t} - 1, 0)$ (Eq. 12)

#### 模块 C：球员绩效计算

- **FR-C01**: 系统必须实现 PPS 公式 $PPS_{i,t} = w_O O_{i,t} + w_I I_{i,t} + w_P P_{i,t} + w_D D_{i,t} + w_R R_{i,t} + w_A A_{i,t} + w_B B_{i,t}$ (Eq. 13)
- **FR-C02**: 系统必须实现潜力计算 $Pot_{i,t} = 100 \cdot [(1-\lambda_i)PPS_{i,t} + \lambda_i \cdot \text{clip}_{[0,1]}(PPS_{i,t} + \Delta_i/99)] \cdot I_{\text{dur},i,t}$ (Eq. 14)。注：PPS 使用归一化值 [0,1]，clip 函数将值限制在 [0, 1] 范围内
- **FR-C03**: 系统必须实现团队原始强度 $TS_{\text{raw},t} = \sum_{i \in \mathcal{I}_t} \frac{\mathbb{E}[\text{Min}_{i,t}]}{48} \cdot PPS_{i,t}$ (Eq. 15)。注：$\mathbb{E}[\text{Min}_{i,t}]$ 为期望上场时间，是 Table 1 输入的一部分；当前实现保持 $\mathbb{E}[\text{Min}_{i,t}] = \mathbb{E}[\text{Min}_{i,0}]$（初值）
- **FR-C04**: 系统必须实现化学反应系数 $C_{\text{chem},t} = 1 + \gamma_1 \cdot \text{Streak}_t + \gamma_2 \cdot \ln(\text{DaysStable}_t + e)$ (Eq. 16)
- **FR-C05**: 系统必须实现 DRO 伤病系数 $I_{\text{inj},t}^{\text{DRO}} = \min_{P \in \mathcal{P}_{\text{inj},t}} \mathbb{E}_P[g(L_{\text{inj},t})]$ (Eq. 17)
- **FR-C06**: 系统必须实现教练/员工效应 $E_{\text{effect},t} = (\text{CoachScore} \cdot \text{WinRate}_{\text{recent},t}) + \alpha_s \ln(E_{\text{staff},t})$ (Eq. 18)
- **FR-C07**: 系统必须实现调整后团队强度 $TS_{\text{adj},t} = TS_{\text{raw},t} \cdot C_{\text{chem},t} \cdot I_{\text{inj},t}^{\text{DRO}} \cdot E_{\text{effect},t}$ (Eq. 19)
- **FR-C08**: 系统必须实现绩效映射 $\text{Perf}_t = f_{\text{perf}}(TS_{\text{adj},t})$ (Eq. 19)
- **FR-C09**: 系统必须实现胜场映射 $\text{Wins}_t \approx a_0 + a_1 \cdot TS_{\text{adj},t}$ (Eq. 3)

#### 模块 D：财务模型

- **FR-D01**: 系统必须实现利润计算 $\text{Profit}_t = \text{Rev}_t - \text{Cost}_t$
- **FR-D02**: 系统必须实现宏观乘数 $M_{\text{macro},t} = \frac{\text{DispIncome}_{NY,t}}{\text{BaselineDI}} \cdot (1-\text{Unemployment}_t) \cdot (1 - \delta \cdot \text{Attn}_{\text{AltSports},t})$ (Eq. 20)
- **FR-D03**: 系统必须实现明星收入 $R_{\text{star},t} = \sum_{i \in \mathcal{I}_t} \beta_\star \cdot \frac{B_{i,t}}{B_{\text{ref}}}$ (Eq. 21)
- **FR-D04**: 系统必须实现饱和度函数 $S_{\text{sat}}(\text{Wins}_t) = \frac{K}{1 + \exp(-r(\text{Wins}_t - W_0))}$ (Eq. 22)
- **FR-D05**: 系统必须实现门票收入函数 $\text{Gate}_t = f_{\text{gate}}(\bm{x}_{\text{tick},t}, S_{\text{sat},t})$ (Eq. 23)
- **FR-D06**: 系统必须实现商品收入函数 $\text{Merc}_t = f_{\text{merc}}(\bm{x}_{\text{merc},t}, S_{\text{sat},t})$ (Eq. 24)
- **FR-D07**: 系统必须实现聚合收入 $\text{Rev}_t = M_{\text{macro},t} \cdot S_{\text{sat},t} \cdot (\text{TV}_t + \text{Gate}_t + \text{Merc}_t) + R_{\text{star},t}$ (Eq. 25)
- **FR-D08**: 系统必须实现薪资成本 $\text{Cost}_{\text{sal},t} = \sum_{i \in \mathcal{I}_t} Sal_{i,t} + \text{LuxuryTax}(\sum_{i} Sal_{i,t}; \theta_{\text{tax}})$ (Eq. 26)
- **FR-D09**: 系统必须实现运营成本 $\text{Cost}_{\text{ops},t} = C_{\text{fixed},t} + b_{\text{maint},t}$ (Eq. 27)
- **FR-D10**: 系统必须实现员工成本 $\text{Cost}_{\text{staff},t} = E_{\text{staff},t}$ (Eq. 28)
- **FR-D11**: 系统必须实现终端价值 DCF $\text{Val}_{\text{long},H}^\omega = \gamma^H (\frac{\mathbb{E}[\text{FCF}_H]}{r_{\text{WACC}} - g_{\text{growth}}} + \sum_{i \in \mathcal{I}_H} \text{NPV}_H(i))$ (Eq. 29)

#### 模块 E：决策变量（6个模块）

- **FR-E01**: 系统必须实现票务决策模块 $\bm{x}_{\text{tick},t}$：常规票价 $p_{\text{reg},t}$, 季票折扣 $d_{\text{sea},t}$, 溢价乘数 $m_{\text{prem},t}$
- **FR-E02**: 系统必须实现商品/赞助决策模块 $\bm{x}_{\text{merc},t}$：商品价格 $p_{\text{merc},t}$, 赞助商数量 $n_{\text{spon},t}$, 流媒体费率 $r_{\text{stream},t}$
- **FR-E03**: 系统必须实现场馆决策模块 $\bm{x}_{\text{ven},t}$：广告位数量 $n_{\text{ads},t}$, 维护预算 $b_{\text{maint},t}$, 餐饮价格 $p_{\text{food},t}$
- **FR-E04**: 系统必须实现引援决策模块 $\bm{x}_{\text{acq},t}$：明星引援二元变量 $y_{\text{star},t} \in \{0,1\}$, 新秀引援比例 $r_{\text{rookie},t}$
- **FR-E05**: 系统必须实现交易决策模块 $\bm{x}_{\text{trade},t}$：短期交易数量 $n_{\text{st},t}$, 保留选秀权数量 $n_{\text{pick\_keep},t}$, 获取选秀权数量 $n_{\text{pick\_up},t}$
- **FR-E06**: 系统必须实现合同决策模块 $\bm{x}_{\text{cont},t}$：续约年数 $y_{\text{ext},t}$, 底薪合同数量 $n_{\text{min},t}$, 奖金比例 $r_{\text{bonus},t}$

#### 模块 F：优化模型

- **FR-F01**: 系统必须实现分布鲁棒目标函数 $\max_{\bm{x}} \min_{P \in \mathcal{P}} \mathbb{E}_P[\sum_{t=0}^{H-1} \gamma^t (w \cdot \text{Profit}_t + (1-w) \cdot \text{Perf}_t)] + \text{Val}_{\text{long},H}$ (Eq. 30)
- **FR-F02**: 系统必须实现矩基模糊集 $\mathcal{P}_t = \{P: |\mathbb{E}_P[Z_t] - \hat{\mu}_t| \leq \rho_{\mu,t}, |\mathbb{V}_P[Z_t] - \hat{\sigma}_t^2| \leq \rho_{\sigma,t}\}$ (Eq. 31)
- **FR-F03**: 系统必须实现流动性约束 $\text{Cash}_{t-1} + \text{Profit}_t \geq C_{\min}$
- **FR-F04**: 系统必须实现偿债能力约束 $\text{Debt}_t \leq D_{\max}$
- **FR-F05**: 系统必须实现 DSCR 约束 $\frac{\text{EBITDA}_t}{\text{DebtService}_t} \geq \psi_{\text{DSCR}}$
- **FR-F06**: 系统必须实现联盟规则约束 $\text{TradeRules}(\bm{x}_t; \theta_{\text{rules}}) = \text{True}$
- **FR-F07**: 系统必须实现阵容规模约束 $14 \leq |\mathcal{I}_t| \leq 15$
- **FR-F08**: 系统必须实现 CVaR 主约束 $\zeta_t + \frac{1}{(1-\alpha)|\Omega|} \sum_{\omega \in \Omega} \nu_t^\omega \leq \eta \cdot Cap_t$，其中 $\alpha=0.95, \eta=0.25$ (Eq. 32)
- **FR-F09**: 系统必须实现 CVaR 辅助约束 $\nu_t^\omega \geq (\sum_{i \in \mathcal{I}_t} Sal_{i,t} \cdot \mathbb{I}(Dur_{i,t}^\omega < \tau)) - \zeta_t$ 且 $\nu_t^\omega \geq 0$ (Eq. 33)

#### 模块 G：求解算法

- **FR-G01**: 系统必须实现场景生成，使用模糊集参数 $(\hat{\mu}_t, \hat{\sigma}_t, \rho_{\mu,t}, \rho_{\sigma,t})$ 生成场景集 $\Omega$
- **FR-G02**: 系统必须实现权重 $w$ 校准：网格搜索 $w \in [0,1]$，强制竞争力下限，保留最小可行 $w$
- **FR-G03**: 系统必须实现 Lagrangian 松弛，初始化对偶乘子 $\bm{\lambda}, \bm{\mu}$
- **FR-G04**: 系统必须实现分解子问题求解（球员/合同/定价/运营）
- **FR-G05**: 系统必须实现子梯度计算（从 cap/roster/CVaR 约束违反）和线性化误差计算
- **FR-G06**: 系统必须实现 Bundle 更新 $\mathcal{B} \leftarrow \mathcal{B} \cup \{(g_k, e_k)\}$
- **FR-G07**: 系统必须实现 Bundle 主 QP 求解，获得步长 $\bm{d}_k$
- **FR-G08**: 系统必须实现对偶更新 $\bm{\lambda}^{(k+1)} \leftarrow \bm{\lambda}^{(k)} + \bm{d}_k$
- **FR-G09**: 系统必须实现收敛检查：若 $\|\bm{d}_k\| < \epsilon$ 则终止
- **FR-G10**: 系统必须实现可行性泵：修复整数性并强制 CVaR 约束

#### 模块 H：基线与评估

- **FR-H01**: 系统必须实现 B1 基线 (Greedy-Win)：设 $w=0$，仅最大化 $\text{Perf}_t$
- **FR-H02**: 系统必须实现 B2 基线 (Profit-First)：设 $w=1$，仅最大化 $\text{Profit}_t$
- **FR-H03**: 系统必须实现 B3 基线 (Deterministic Ablation)：移除 DRO 和 CVaR，使用名义矩替代
- **FR-H04**: 系统必须计算评估指标 M1：$\mathbb{E}[\text{Profit}]$ over $t=0,\dots,T_0-1$
- **FR-H05**: 系统必须计算评估指标 M2：$\mathbb{E}[\text{Perf}]$ over $t=0,\dots,T_0-1$
- **FR-H06**: 系统必须计算评估指标 M3：CVaR 激活率和影子价格 $\lambda_{\text{CVaR}}$

#### 模块 I：输入数据接口

- **FR-I01**: 系统必须支持加载时间参数：$\Delta t=1$月, $H=120$月, $T_0=24$月, $\gamma$（月折现因子）
- **FR-I02**: 系统必须支持加载球员属性数组 $O, I, P, D, R, A, B$ 及权重 $w_O, w_I, w_P, w_D, w_R, w_A, w_B$
- **FR-I03**: 系统必须支持加载潜力参数 $\lambda_i, \Delta_i$（clip 函数固定为 $\text{clip}_{[0,1]}$，无需额外定义）
- **FR-I04**: 系统必须支持加载化学反应参数 $\gamma_1, \gamma_2$ 和教练参数 $\text{CoachScore}, \alpha_s$
- **FR-I05**: 系统必须支持加载伤病模型：$g(L) = \exp(-\kappa \cdot L)$（指数衰减函数），参数 $\kappa$ 为输入，耐久性更新函数
- **FR-I06**: 系统必须支持加载宏观序列：$\text{DispIncome}_{NY,t}, \text{BaselineDI}, \text{Unemployment}_t, \text{Attn}_{\text{AltSports},t}, \delta$
- **FR-I07**: 系统必须支持加载 DRO 参数：$\hat{\mu}_t, \hat{\sigma}_t, \rho_{\mu,t}, \rho_{\sigma,t}$
- **FR-I08**: 系统必须支持加载胜场/饱和度参数：$a_0, a_1, K, r, W_0, S^{\min}=0.48$
- **FR-I09**: 系统必须支持加载收入函数：$f_{\text{gate}}, f_{\text{merc}}, \beta_\star, B_{\text{ref}}$, TV 路径
- **FR-I10**: 系统必须支持加载成本参数：$\text{LuxuryTax}(\cdot; \theta_{\text{tax}}), C_{\text{fixed},t}, C_{\min}, D_{\max}$
- **FR-I11**: 系统必须支持加载 CVaR 参数：$\alpha=0.95, \eta=0.25, \tau$（耐久性阈值）
- **FR-I12**: 系统必须支持加载终端价值参数：$r_{\text{WACC}}, g_{\text{growth}}, \text{FCF}_H$ 定义, $\text{NPV}_H(i)$ 定义
- **FR-I13**: 系统必须支持加载求解器参数：$K_{\max}, \epsilon, u$（proximal 权重）

#### 模块 J：验证与追溯

- **FR-J01**: 代码中每个公式实现必须添加注释，标注对应论文公式编号（如 `# Eq.(2): PPS formula`）
- **FR-J02**: 系统必须维护一个公式-代码映射文档，列出论文中所有公式（1-33）与代码位置的对应关系
- **FR-J03**: 对于论文中未明确参数化的函数（$f_{\text{gate}}, f_{\text{merc}}, f_{\text{perf}}, g$ 等），代码中必须添加"# 可修改：占位符实现"注释
- **FR-J04**: 系统必须包含单元测试，验证每个数学公式的实现正确性（输入→输出符合公式定义）
- **FR-J05**: 系统必须包含集成测试，验证：(1)约束满足 (2)决策变量在合理范围 (3)NYK-ADMS 优于至少一个基线

---

### Key Entities

- **Player（球员）**: 包含 $i \in \mathcal{I}_t$，属性集 $(O, I, P, D, R, A, B)$，PPS 分数，潜力 Pot，耐久性 Dur，薪资 Sal，剩余合同年限 Rem
- **State（状态）**: 完整状态向量 $S_t$，包含球员集合、财务状况、化学反应、市场参数、不确定性参数
- **Decision（决策）**: 6个决策模块 $\bm{x}_t = (\bm{x}_{\text{tick}}, \bm{x}_{\text{merc}}, \bm{x}_{\text{ven}}, \bm{x}_{\text{acq}}, \bm{x}_{\text{trade}}, \bm{x}_{\text{cont}})$
- **Scenario（场景）**: $\omega \in \Omega$，包含宏观不确定性和伤病事件的一个实现
- **AmbiguitySet（模糊集）**: $\mathcal{P}_t$，满足矩约束的概率分布集合
- **Bundle**: 求解算法中的切割平面集合 $\mathcal{B} = \{(g_k, e_k)\}$

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 系统能够在合理时间内（目标 < 1小时）完成单次月度优化求解
- **SC-002**: 决策引擎输出的 Year-1 Action Plan 包含所有6个模块的具体数值
- **SC-003**: CVaR 约束在 95% 置信水平下正确限制尾部风险敞口不超过工资帽的 25%
- **SC-004**: 竞争力约束 $S_{\text{sat}} \geq 0.48$ 在前 24 个月内始终满足
- **SC-005**: 在相同输入条件下，NYK-ADMS 在 M1（期望利润）或 M2（期望绩效）上优于至少一个基线
- **SC-006**: Proximal Bundle Method 在 $K_{\max}$ 次迭代内收敛（$\|\bm{d}_k\| < \epsilon$）
- **SC-007**: 所有 60+ 必需输入参数（论文 Table A1）都有对应的数据加载接口
- **SC-008**: 状态更新方程 (Eq. 5-12) 能够正确将 $S_t$ 转换为 $S_{t+1}$
- **SC-009**: DRO 最坏情况目标值与确定性消融（B3）有可测量的差异
- **SC-010**: 月度滚动执行能够连续运行至少 24 个月（$T_0$ 窗口）

---

## Assumptions

以下假设基于论文内容和行业标准做出：

1. **编程语言**: 使用 Python 实现，利用科学计算库（NumPy, SciPy, Pandas）和优化求解器（Gurobi/CPLEX/开源替代）
2. **时间单位**: 所有时间索引使用月为单位，$\Delta t = 1$ 月
3. **阵容规模**: 严格遵循 NBA 规则，$14 \leq |\mathcal{I}_t| \leq 15$
4. **数据格式**: 输入参数使用 JSON/YAML 配置文件或 CSV 数据文件
5. **场景数量**: $|\Omega|$ 可配置，默认100个场景，通过参数可扩展至更大规模
6. **函数形式**: $f_{\text{perf}}, f_{\text{gate}}, f_{\text{merc}}, g$ 等函数使用 def 定义为独立函数，默认采用标准形式（线性/logistic），参数可配置，代码中添加"可修改"注释标记为占位符
7. **求解器选择**: 使用开源组合 CVXPY + HiGHS 求解 QP 和 MIP 问题，无需商业许可证
8. **可行性泵**: 整数修复采用标准可行性泵启发式
9. **数据策略**: 核心NBA参数（工资帽、薪资等）优先使用公开可下载数据，其他参数使用合理范围内的随机模拟；不编写爬虫
10. **结果验证**: 论文规定的输入参数必须使用，但输出结果只要合理即可（论文结果可能有误）
11. **公式追溯**: 代码中每个公式实现需注释对应论文公式编号，建立完整映射表确保无遗漏
12. **测试策略**: 单元测试验证公式数学正确性 + 集成测试验证整体合理性（约束满足、方向正确）

---

## Clarifications

### Session 2026-02-01

- Q: 模拟数据生成策略（60+输入参数的来源） → A: 混合方式——核心参数（如工资帽$Cap_t$、薪资等）优先使用公开可获取的真实NBA数据，其他参数使用随机模拟生成；避免编写爬虫，优先使用可直接下载的数据源
- Q: 优化求解器选择（QP + MIP能力） → A: 开源组合 CVXPY + HiGHS，免费无需许可证
- Q: 场景集规模 $|\Omega|$ → A: 可配置，通过参数控制，默认100个场景，可扩展至更大规模
- Q: 未明确定义的函数形式（$f_{\text{gate}}, f_{\text{merc}}, f_{\text{perf}}, g$等） → A: 用 def 定义为真正的函数，默认使用标准形式（线性/logistic），参数可配置；添加"可修改"注释标记为占位符，便于后续替换
- Q: 结果验证标准（论文结果可能有误） → A: 组合验证：(1)单元测试验证每个公式的数学正确性 (2)集成测试验证约束满足、决策变量合理、NYK-ADMS优于至少一个基线；额外要求：建立论文公式到代码的映射表，确保无一遗漏

---

## Dependencies

- 论文 [T1_8.tex](doc/T1_8.tex) 中的所有数学公式和定义
- 外部优化求解器（MIP + QP 能力）
- 球员数据和财务数据源（需要用户提供或模拟）
