# Feature Specification: Player Acquisition Strategy

**Feature Branch**: `003-player-acquisition-strategy`
**Created**: 2026-02-01
**Status**: Draft
**Input**: 完成第一小问：制定球员获取策略（draft/free agency/trades），输出决策报告HTML，使用mock数据接口，1:1复刻论文模型

## Context & Problem Statement

ICM D 问题第一小问要求：

> Based on the needs of the team and your model, develop a strategy to acquire players for next season using the standard practice for your team's league such as a draft, free agency, trades, transfer fees, or other standard practices. You may want to consider how to value a player or the team dynamics in terms of the profit for the team owners. Using the outcomes of your model, discuss the strengths and weaknesses of your strategy on the team.

**核心交付物**：

1. 可运行的决策引擎，1:1 复刻论文模型（修复现有12个审计问题）
2. HTML 格式的决策报告，展示关键决策量和建议
3. Mock 数据接口（.example.csv 格式）支持真实数据接入
4. Formula-mapping.md 中的“变量—代码”对应表（防止有遗漏的功能）

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 运行决策引擎生成球员获取策略 (Priority: P1)

作为球队经理，我希望运行决策引擎，输入当前球队状态和市场数据，获得下赛季的球员获取策略建议（交易谁、引进谁、续约谁），以便做出利润与竞争力平衡的决策。

**Why this priority**: 这是核心功能，没有它无法完成 ICM D 第一小问

**Independent Test**: 运行 `python run_acquisition.py --demo` 命令，使用 mock 数据，输出包含决策建议的 JSON 文件

**Acceptance Scenarios**:

1. **Given** data/demo/ 目录下存在完整的示例数据文件，**When** 用户运行 `python run_acquisition.py --demo`，**Then** 系统输出包含 `y_star`, `n_st`, `y_ext` 等决策变量值的 JSON 结果
2. **Given** 决策引擎运行完成，**When** 查看输出结果，**Then** 结果包含每个决策的期望利润影响和竞争力影响
3. **Given** 输入数据包含15名球员，**When** 引擎计算完成，**Then** 输出的阵容操作建议明确指出哪些球员交易/保留/续约

---

### User Story 2 - 查看决策报告HTML (Priority: P2)

作为球队老板，我希望看到一份可视化的决策报告，用清晰的表格和图表展示关键决策量和建议，以便快速理解决策依据。

**Why this priority**: HTML 报告是验收指标的核心交付物

**Independent Test**: 打开 `outputs/reports/acquisition_strategy.html`，页面正确渲染所有决策数据

**Acceptance Scenarios**:

1. **Given** 决策引擎已运行完成，**When** 用户打开 HTML 报告，**Then** 报告显示以下板块：
   - 决策摘要表（y_star, n_st, n_pick_keep, n_pick_up, y_ext, n_min 等）
   - 球员价值排名（按 NPV 或收益/风险比）
   - 阵容变动建议（交易进/出列表）
   - 财务影响预测（利润变化、工资帽使用率）
   - 竞争力影响预测（预期胜场变化）
2. **Given** 报告中有球员列表，**When** 用户点击某球员，**Then** 显示该球员的详细价值分析（PPS、潜力、耐久性、薪资）

---

### User Story 3 - 使用真实数据替换 Mock 数据 (Priority: P3)

作为研究人员，我希望能用真实 NBA 数据替换 mock 数据，验证模型在真实场景下的表现。

**Why this priority**: 确保模型可扩展到真实数据

**Independent Test**: 将真实数据填入 `data/real/` 目录的 csv 文件，运行引擎无报错

**Acceptance Scenarios**:

1. **Given** 用户准备了真实球员数据 csv，**When** 按照 `roster.example.csv` 格式填入 `data/real/roster.csv`，**Then** 引擎能正确解析并运行
2. **Given** 真实数据包含缺失值，**When** 运行引擎，**Then** 系统给出明确的错误提示，指出哪个字段缺失

---

### Edge Cases

- 阵容人数到达上限（15人）时，如何处理 y_star=1 的引援决策？→ **先出后进约束：需同时 n_st≥1**
- 工资帽约束、续约优先级、伤病风险权衡 → **由优化器自动处理**：工资帽硬约束 $\sum Sal_i \leq Cap_t$、目标函数 NPV 比较、DRO 伤病系数 $I_{inj}^{DRO}$ (Eq.17) 已内嵌于模型，无需额外规则

## Requirements *(mandatory)*

### Functional Requirements

**数据接口层**:

- **FR-001**: 系统 MUST 从 csv 文件加载球员数据（player_id, name, position, pps, O, I, P, D, R, A, B, potential, durability, salary, remaining_years, expected_minutes）
- **FR-002**: 系统 MUST 从 csv 文件加载财务参数（salary_cap, luxury_tax_threshold, min_salary, max_salary, revenue_share_rate）
- **FR-003**: 系统 MUST 从 csv 文件加载市场数据（brand_value, market_saturation, disp_income, unemployment, alt_sports_factor）
- **FR-004**: 系统 MUST 从 csv 文件加载教练/员工数据（coach_score, win_rate, e_staff）
- **FR-005**: 系统 MUST 从 csv 文件加载场馆数据（capacity, fixed_cost, maintenance_budget）

**论文模型复刻（修复链路断裂）**:

- **FR-006**: 系统 MUST 实现完整的 Eq.22-25 收入链：Wins → S_sat → Revenue（修复 I1）
- **FR-007**: 系统 MUST 使用从 csv 加载的 O/I/P/D/R/A/B 权重计算 PPS（修复 I2）
- **FR-008**: 系统 MUST 使用从 csv 加载的 expected_minutes 而非启发式分配（修复 I3）
- **FR-009**: 系统 MUST 实现目标函数的时域累积 Σγ^t（修复 I4）
- **FR-010**: 系统 MUST 使用 DCF 公式计算终端价值（修复 I5）
- **FR-011**: 系统 MUST 完整计算竞争力链路：TS_raw → C_chem → I_inj^DRO → E_effect → TS_adj → Wins → S_sat（修复 I6）

**DRO/CVaR 接入**:

- **FR-012**: 系统 MUST 将 CVaR 预算约束接入求解器（修复 II1）
- **FR-013**: 系统 MUST 将 DRO 模糊集传入伤病系数计算（修复 II2）

**阵容动态实现**:

- **FR-014**: 系统 MUST 实现续约逻辑，y_ext > 0 时更新目标球员的 remaining_years（修复 II3）
- **FR-015**: 系统 MUST 实现明星球员判定流程：(1) 用Eq.13计算PPS≥85阈值；(2) 用Eq.21+25计算营收贡献≥5%；(3) 交叉判定y_star∈{0, 0.5, 1}（修复 III2）
- **FR-016**: 系统 MUST 在 state 更新后正确反映 roster 变化（球员增删、薪资变化）

**决策输出**:

- **FR-017**: 系统 MUST 输出以下决策变量的最优值：y_star, r_rookie, n_st, n_pick_keep, n_pick_up, y_ext, n_min, r_bonus
- **FR-018**: 系统 MUST 输出每个决策的期望利润贡献和竞争力贡献
- **FR-019**: 系统 MUST 生成 HTML 格式的决策报告

**报告生成**:

- **FR-020**: 报告 MUST 包含决策摘要表格（所有决策变量及其值）
- **FR-021**: 报告 MUST 包含球员价值排名（按 NPV 或综合评分）
- **FR-022**: 报告 MUST 包含阵容变动建议（交易进/出列表，续约列表）
- **FR-023**: 报告 MUST 包含财务影响分析（预期利润变化、工资帽使用率）
- **FR-024**: 报告 MUST 包含竞争力影响分析（预期胜场变化、S_sat 变化）

**变量全链路映射 (formula-mapping 扩展)**:

- **FR-025**: formula-mapping.md MUST 包含论文中所有变量（非公式的符号），每个变量需注明：
  - 数据来源（输入csv字段 / 计算公式编号）
  - 全链路（从哪些数据/公式计算得到，被用于哪些公式）
  - 代码位置（文件+行号）
  - 链路状态（✅ 已打通 / ❌ 断裂 / ⚠️ 部分）
- **FR-026**: formula-mapping.md MUST 补充论文 Table 3 (Year-1 Action Plan) 中的决策变量映射：
  - x_tick: p_reg, d_sea, m_prem
  - x_merc: p_merc, n_spon, r_stream
  - x_ven: n_ads, b_maint, p_food
  - x_acq: y_star, r_rookie
  - x_trade: n_st, n_pick_keep, n_pick_up
  - x_cont: y_ext, n_min, r_bonus
- **FR-027**: formula-mapping.md 中的每个决策变量 MUST 有对应的代码位置和触发逻辑（Trigger/KPI）
- **FR-028**: 代码中 MUST 在变量使用/定义处添加标记注释（格式：`@var:变量名` 或 `@formula:Eq.X`），防止幻觉引用
- **FR-029**: 系统 MUST 提供变量链路验证脚本 `scripts/check_formula_mapping.py`，功能包括：
  - 读取 formula-mapping.md 中的变量-代码映射表
  - 验证每个代码引用（文件+行号）是否存在
  - 检查对应行附近（±5行）是否有匹配的标记注释
  - 输出验证报告：通过的变量、断裂的变量、缺失标记的变量
  - 退出码：0=全部通过，1=存在问题

### Key Entities

- **PlayerState**: 球员状态（player_id, name, position, pps, O/I/P/D/R/A/B, potential, durability, salary, remaining_years, expected_minutes）
- **Decision**: 决策向量（x_acq, x_trade, x_contract）
- **AcquisitionDecision**: 引援决策（y_star: 是否引进明星, r_rookie: 新秀投入比例）
- **TradeDecision**: 交易决策（n_st: 交易数量, n_pick_keep: 保留选秀权数, n_pick_up: 获取选秀权数）
- **ContractDecision**: 合同决策（y_ext: 续约年数, n_min: 底薪合同数, r_bonus: 奖金比例）
- **StrategyReport**: 策略报告（decisions, player_rankings, roster_changes, financial_impact, competitiveness_impact）
- **VariableChainEntry**: 变量链路条目（variable_name, data_source, upstream_formulas, downstream_formulas, code_location, chain_status）

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 用户运行 `python run_acquisition.py --demo` 后，在 30 秒内生成决策 JSON 和 HTML 报告
- **SC-002**: 决策引擎计算的目标函数值与论文公式 Eq.30 定义一致（时域累积 + 终端价值）
- **SC-003**: HTML 报告包含至少 5 个可视化板块（决策摘要、球员排名、阵容变动、财务影响、竞争力影响）
- **SC-004**: 系统能处理阵容规模从 10 到 15 人的不同输入数据
- **SC-005**: 所有 12 个审计问题（I1-I6, II1-II4, III1-III2）均已修复，通过对应单元测试
- **SC-006**: Mock 数据接口文档完整，每个 csv 字段都有说明
- **SC-007**: formula-mapping.md 中所有变量的"链路状态"列均为 ✅（全链路打通），无 ❌ 或 ⚠️
- **SC-008**: formula-mapping.md 中所有变量的"代码位置"列均已填写，无留空（强验收指标）
- **SC-009**: 代码中所有映射的行号附近（±5行）均有对应的 `@var:变量名` 或 `@formula:Eq.X` 标记注释
- **SC-010**: 运行 `python scripts/check_formula_mapping.py` 输出 "All variables validated: X/X passed" 且退出码为 0

## Assumptions

1. **球员市场模型简化**: 假设自由市场上有无限供给的明星球员和底薪球员可供引进，价格由薪资规则决定
2. **交易对手简化**: 假设交易总能成功，不考虑交易对手的决策博弈
3. **新秀选秀简化**: 假设新秀的 PPS 和潜力可从历史数据估算
4. **权重校准**: 默认使用论文Eq.1的网格搜索动态校准w*，用户可通过 `--w`参数覆盖
5. **时间步长**: 按月度滚动决策，每月更新一次状态

## Out of Scope

- 多队博弈模型（本功能仅针对单队决策）
- 实时数据获取（使用静态 csv 输入）
- 赛程优化（不涉及比赛安排）
- UI 交互（仅生成静态 HTML 报告）

## Clarifications

### Session 2026-02-01

- Q: 明星球员(y_star)的判定标准和引进规则是什么？ → A: 模型内嵌量化流程，基于论文Section 6算法1和Section 8：
  1. 用Eq.13计算PPS，判断是否≥联盟前20%阈值（如85）
  2. 用Eq.21计算R_star,i，再用Eq.25计算其占总营收Rev_t的比例，判断是否≥5%
  3. 交叉判定：两项均满足→y_star=1（明星），仅一项→y_star=0.5（准明星），均不满足→y_star=0（非明星）
- Q: 利润-竞争力权衡参数w的确定方式？ → A: 默认使用论文Eq.1的网格搜索动态校准w*，同时允许用户通过命令行参数 `--w`覆盖
- Q: 阵容满员(15人)时如何处理y_star=1引援？ → A: 先出后进约束：y_star=1需同时n_st≥1（先交易出去再引进），否则约束违反使该决策不可行
- Q: formula-mapping需要包含哪些内容？ → A: 扩展为完整变量链路映射表：
  1. 所有论文变量（非公式符号）需注明数据来源、全链路、代码位置、链路状态
  2. 补充Table 3 Year-1 Action Plan的18个决策变量（x_tick/x_merc/x_ven/x_acq/x_trade/x_cont）
  3. 每个决策变量需有代码位置和触发逻辑(Trigger/KPI)
  4. 提供链路验证脚本，验收标准为所有变量链路状态为✅
- Q: 如何防止 formula-mapping 中代码引用出现幻觉？ → A: 强制要求：
  1. 代码中必须在变量使用/定义处添加标记注释（格式：`@var:变量名` 或 `@formula:Eq.X`）
  2. 验证脚本检查映射表中的行号附近（±5行）是否有匹配标记
  3. formula-mapping.md 的"代码位置"列不允许留空，所有变量必须指向真实代码或标记为"待输入数据"
  4. 验收标准升级为 SC-008/SC-009/SC-010：表无留空 + 标记齐全 + 脚本通过
