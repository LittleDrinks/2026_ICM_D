# 代码审阅（以 T1_8 为主，题干为约束）

**范围**：全仓库快速扫描，重点：目标函数/约束、绩效与财务链路、输入与场景、入口逻辑。

**发现（按严重度排序）**

**严重（会改变算法含义或导致目标不一致）**
- 目标函数被加入非线性归一化与幂变换（`tanh`、`s**0.4`、`perf_scale`），这不在 T1_8 的 Eq.30 中，等价于改变权衡与优化几何形状，可能导致 `w*` 的含义漂移。[src/solver/objective.py](src/solver/objective.py) 对比 [doc/T1_8.tex](doc/T1_8.tex)
- CVXPY 目标构建仍把 `CVaR` 作为目标项，而 `compute_objective()` 使用 `Profit+Perf`，这会导致“求解目标”与“评估目标”不一致。[src/solver/objective.py](src/solver/objective.py)
- 多期目标函数 `compute_cumulative_objective()` 没有被主优化路径调用，当前实质上是单期目标，与 T1_8 的跨期折现求和不一致。[src/solver/objective.py](src/solver/objective.py) 对比 [doc/T1_8.tex](doc/T1_8.tex)

**高（业务/链路偏差）**
- PPS 尺度不一致：输入加载将 `pps` 归一化到 0–1，但 `PlayerState.pps` 约束为 0–100，且 `compute_ts_raw()` 直接使用 `pps`；这会系统性压低 `TS_raw→wins→S_sat`。[src/engine/inputs.py](src/engine/inputs.py), [src/core/state.py](src/core/state.py), [src/models/performance.py](src/models/performance.py)
- 需求冲击无效：`compute_scenario_profit()` 把 `market_saturation` 乘以 `demand_shock` 写回状态，但 `compute_total_revenue()` 内部用 `wins` 重新计算 `S_sat`，覆盖了该冲击。[src/solver/objective.py](src/solver/objective.py), [src/models/finance.py](src/models/finance.py)
- 宏观乘数链路未贯通：`compute_total_revenue()` 提供 `m_macro` 但主路径未传入，场景里仅有 `macro_shock` 的乘法调整，和 T1_8 的 `M_macro` 公式链路不一致。[src/models/finance.py](src/models/finance.py), [src/solver/objective.py](src/solver/objective.py), [doc/T1_8.tex](doc/T1_8.tex)
- 期望上场时间未使用：`compute_ts_raw()` 支持 `expected_minutes`，但调用路径未传入 `PlayerState.expected_minutes`，与 T1_8 的 Eq.15 不一致。[src/models/performance.py](src/models/performance.py), [src/core/state.py](src/core/state.py), [src/engine/inputs.py](src/engine/inputs.py)
- 教练/员工效应未成为决策变量：`e_staff` 在入口硬编码为常量，未与决策或输入绑定，与 T1_8 的 Eq.18 设定不一致。[run_engine.py](run_engine.py), [src/models/performance.py](src/models/performance.py), [doc/T1_8.tex](doc/T1_8.tex)

**中（实现偏差或潜在误用）**
- 终值函数 `compute_terminal_value_npv()` 在同一文件中重复定义，后者覆盖前者，实际使用逻辑不透明，容易偏离 T1_8 DCF 设定。[src/models/finance.py](src/models/finance.py)
- 阵容人数默认约束与论文不一致：入口配置是 13–18 人，但 T1_8 指定 14–15 人。[run_engine.py](run_engine.py), [doc/T1_8.tex](doc/T1_8.tex)
- 绩效定义被改为 `S_sat`（而非 `f_perf(TS_adj)` 的一般形式），这与论文描述不完全一致，可能影响“绩效”含义解释。[src/solver/objective.py](src/solver/objective.py), [doc/T1_8.tex](doc/T1_8.tex)

**低（解释或一致性风险）**
- `compute_scenario_profit()` 同时做 `market_saturation` 修正与 `macro_shock` 乘法，但这些变量在收入函数中并未全部被显式使用，容易导致“看似有场景冲击、实际影响有限”。[src/solver/objective.py](src/solver/objective.py), [src/models/finance.py](src/models/finance.py)

**可在不改变功能的情况下精简的点（仅重构/去重复）**
- 移除重复定义的 `compute_terminal_value_npv()`，保留当前实际生效的版本并加注释说明；这不改变运行结果，但降低歧义。[src/models/finance.py](src/models/finance.py)
- 抽取“绩效链路计算”公共函数（`TS_raw→C_chem→I_inj→E_effect→TS_adj→Wins→S_sat`），供 `objective.py` 与 `constraints.py` 共用，避免复制/漂移。[src/models/performance.py](src/models/performance.py), [src/solver/objective.py](src/solver/objective.py), [src/solver/constraints.py](src/solver/constraints.py)
- 约束构建中多次重复导入与计算，可集中到一个 helper 返回 `wins` 与 `S_sat`，减少重复调用路径。[src/solver/constraints.py](src/solver/constraints.py)

**开放问题 / 需要你确认的前提**
- `Perf` 的定义是否允许用 `S_sat` 替代 `f_perf(TS_adj)`？如果是刻意简化，我会把它标记为“与论文不同的实现选择”。
- `CVaR` 是严格约束还是允许在目标里有惩罚项？当前实现存在“双语义”，会影响求解与报告一致性。

**简短结论**
目前代码在目标函数、宏观/需求链路、PPS 量纲、员工效应与期望上场时间等关键点上，与 T1_8 模型存在多处偏差；这些属于算法或业务逻辑层面的偏离，不是单纯实现细节。若需对齐论文，需要优先解决“目标函数一致性”和“链路贯通（PPS/宏观/需求）”两类问题。
