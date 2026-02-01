# 数据模型 (Phase 1)

## 实体

### PlayerState
- 字段:
  - player_id: string
  - name: string
  - position: string (PG/SG/SF/PF/C)
  - pps: float
  - O, I, P, D, R, A, B: float
  - potential: float
  - durability: float
  - salary: float
  - remaining_years: int
  - expected_minutes: float
- 校验:
  - position 必须为合法枚举
  - expected_minutes >= 0
  - salary >= 0

### AcquisitionDecision
- 字段:
  - y_star: float (0/0.5/1)
  - r_rookie: float
- 校验:
  - y_star 取值仅允许 {0, 0.5, 1}
  - r_rookie in [0, 1]

### TradeDecision
- 字段:
  - n_st: int
  - n_pick_keep: int
  - n_pick_up: int
- 校验:
  - n_st >= 0
  - n_pick_keep >= 0
  - n_pick_up >= 0

### ContractDecision
- 字段:
  - y_ext: int
  - n_min: int
  - r_bonus: float
- 校验:
  - y_ext >= 0
  - n_min >= 0
  - r_bonus in [0, 1]

### Decision
- 字段:
  - x_acq: AcquisitionDecision
  - x_trade: TradeDecision
  - x_cont: ContractDecision
- 关系:
  - 由求解器输出

### StrategyReport
- 字段:
  - decisions: Decision
  - player_rankings: list[PlayerState]
  - roster_changes: {trades_out: list, trades_in: list, extensions: list}
  - financial_impact: {profit_delta: float, cap_usage: float}
  - competitiveness_impact: {wins_delta: float, s_sat_delta: float}

### VariableChainEntry
- 字段:
  - variable_name: string
  - data_source: string
  - upstream_formulas: list[string]
  - downstream_formulas: list[string]
  - code_location: string
  - chain_status: string (✅/⚠️/❌)

## 关系与状态变化

- Decision 由求解器产生，作用于 PlayerState 更新（续约导致 remaining_years 更新）。
- StrategyReport 由 Decision 和模型输出汇总生成。
