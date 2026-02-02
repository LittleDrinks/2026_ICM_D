# Data Model: Task 5 - Player Injury Impact Quantification

**Version**: 1.0  
**Date**: 2026-02-02  
**Reference**: T5.tex

## Overview

本文档定义 Task 5 伤病影响分析模块的数据模型，包括类结构、函数定义和方程映射。

## Core Entities

### 1. InjuryScenario (伤病场景)

**文件**: `src/scenarios/injury.py`

```python
@dataclass(frozen=True)
class InjuryScenario:
    severity: InjurySeverity  # LIGHT | MODERATE | SEVERE
    delta: float              # 严重度系数 [0, 1]
    phi_PPS: float            # PPS 调整系数
    phi_Pot: float            # 潜力调整系数
    recovery_months: int      # 恢复时长 (月)
    star_revenue_multiplier: float  # 星光收入乘数
```

**T5.tex Table 参数**:

| Severity | delta | φ_PPS | φ_Pot | Recovery | Star Rev |
|----------|-------|-------|-------|----------|----------|
| Light    | 0.2   | 0.9   | 1.0   | 1 月     | 1.0      |
| Moderate | 0.5   | 0.6   | 0.8   | 3 月     | 0.5      |
| Severe   | 0.8   | 0.2   | 0.3   | 6 月     | 0.2      |

### 2. PlayerInjuryState (受伤球员状态)

**文件**: `src/scenarios/adjustments.py`

```python
@dataclass
class PlayerInjuryState:
    player_id: str             # 球员 ID
    original_pps: float        # 原始 PPS 值
    original_pot: float        # 原始潜力值
    contribution_weight: float # 贡献权重 w_i*
```

### 3. InjuryAdjustmentResult (调整结果)

**文件**: `src/scenarios/adjustments.py`

```python
@dataclass
class InjuryAdjustmentResult:
    scenario: InjuryScenario
    adjusted_pps: float           # 调整后 PPS
    adjusted_pot: float           # 调整后潜力
    adjusted_team_strength: float # 调整后团队实力
    adjusted_win_prob: float      # 调整后胜率
    adjusted_ticket_revenue: float
    adjusted_star_revenue: float
    adjusted_total_revenue: float
    # 基线比较
    baseline_team_strength: float
    baseline_win_prob: float
    baseline_ticket_revenue: float
    baseline_star_revenue: float
    baseline_total_revenue: float
```

## Adjustment Functions (T5.tex Equations)

### Eq. pps_inj: PPS 调整

```python
def update_pps_injury(original_pps: float, scenario: InjuryScenario) -> float:
    """
    PPS_i*,t^inj = φ_PPS(δ) × PPS_i*,t
    """
    return scenario.phi_PPS * original_pps
```

### Eq. pot_inj: 潜力调整

```python
def update_potential_injury(original_pot: float, scenario: InjuryScenario) -> float:
    """
    Pot_i*,t^inj = φ_Pot(δ) × Pot_i*,t
    """
    return scenario.phi_Pot * original_pot
```

### Eq. ts_inj: 团队实力调整

```python
def compute_team_strength_adj(
    base_team_strength: float,
    player_state: PlayerInjuryState,
    scenario: InjuryScenario,
) -> float:
    """
    TS_t^inj = TS_t - w_i* × (1 - φ_PPS(δ)) × PPS_i*,t
    
    团队实力减少量 = 球员贡献权重 × (1 - PPS保留率) × 原始PPS
    """
    pps_reduction_rate = 1.0 - scenario.phi_PPS
    strength_reduction = (
        player_state.contribution_weight 
        * pps_reduction_rate 
        * player_state.original_pps
    )
    return base_team_strength - strength_reduction
```

### Eq. ticket_rule: 门票收入调整

```python
def adjust_ticket_revenue(
    base_ticket_revenue: float,
    base_win_prob: float,
    injured_win_prob: float,
) -> float:
    """
    R_t^ticket(δ) = R_t^ticket × (WinProb_t^inj / WinProb_t)
    
    门票收入与胜率成比例变化
    """
    ratio = injured_win_prob / base_win_prob
    return base_ticket_revenue * ratio
```

### Eq. star_rule: 星光收入调整

```python
def adjust_star_revenue(
    base_star_revenue: float,
    scenario: InjuryScenario,
) -> float:
    """
    规则:
    - 轻伤 (δ=0.2): 星光收入不变
    - 中伤 (δ=0.5): 星光收入 × (1-0.5) = 50%
    - 重伤 (δ=0.8): 星光收入 × (1-0.8) = 20%
    """
    return base_star_revenue * scenario.star_revenue_multiplier
```

## Baseline Manager

**文件**: `src/modules/baseline_manager.py`

### BaselineResult

```python
@dataclass
class BaselineResult:
    baseline_type: str        # "no_injury" | "current_state"
    monthly_decisions: List[Any]
    monthly_revenues: List[float]
    monthly_win_probs: List[float]
    total_revenue: float
    expected_profit: float
    computation_time_sec: float
    horizon_months: int
```

### DualBaselineComparison

T5.tex 要求双基线比较 (Q5 clarification):

1. **no_injury vs injury**: 量化绝对影响
2. **current_state vs injury**: 量化相对运营调整

```python
@dataclass
class DualBaselineComparison:
    no_injury_baseline: BaselineResult
    current_state_baseline: BaselineResult
    injury_result: BaselineResult
    
    @property
    def absolute_revenue_impact(self) -> float:
        """injury - no_injury"""
    
    @property
    def relative_revenue_impact(self) -> float:
        """injury - current_state"""
```

## Output Formatter

**文件**: `src/modules/output_formatter.py`

### ExecutiveSummary (管理层摘要)

```python
@dataclass
class ExecutiveSummary:
    scenario_name: str
    injured_player: str
    recovery_period: str
    revenue_impact_summary: str
    revenue_impact_pct: float
    win_prob_impact: float
    key_recommendations: List[str]
    action_items: List[str]
```

### TechnicalDetail (技术细节)

```python
@dataclass
class TechnicalDetail:
    scenario: InjuryScenario
    monthly_decisions: List[Dict[str, Any]]
    monthly_revenues: List[float]
    monthly_win_probs: List[float]
    baseline_comparison: Dict[str, float]
    optimization_metadata: Dict[str, Any]
```

## Entity Relationships

```
InjuryAnalysisInput
    │
    ├── player_id, severity, onset_month
    │
    └── InjuryAnalysisEngine.analyze()
            │
            ├── InjuryScenario.from_severity()
            │
            ├── PlayerInjuryState
            │       │
            │       └── apply_all_injury_adjustments()
            │               │
            │               └── InjuryAdjustmentResult
            │
            ├── BaselineManager
            │       │
            │       ├── compute_no_injury_baseline()
            │       └── compute_current_state_baseline()
            │
            └── OutputFormatter
                    │
                    ├── render_executive_summary()
                    └── render_technical_detail()
                            │
                            └── InjuryAnalysisOutput
```

## Validation Rules

1. **delta**: 必须为 {0.2, 0.5, 0.8} 之一
2. **phi_PPS**: 范围 [0, 1]
3. **contribution_weight**: 范围 [0, 1]
4. **base_win_prob**: 必须 > 0 (用于门票收入计算)
5. **recovery_months**: 轻伤=1, 中伤=3, 重伤=6 (固定)

## Phase 2+ Extensions

以下实体在 Phase 1 MVP 中为骨架:

- `MODERATE_INJURY` 完整计算
- `SEVERE_INJURY` 完整计算
- 优化引擎重求解集成
- 多月恢复期状态转换
