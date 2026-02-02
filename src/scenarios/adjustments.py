"""
Task 5: 伤病状态调整函数

论文章节: T5.tex Equations
- Eq. pps_inj: PPS_i*,t^inj = phi_PPS(delta) * PPS_i*,t
- Eq. pot_inj: Pot_i*,t^inj = phi_Pot(delta) * Pot_i*,t
- Eq. ts_inj: TS_t^inj = TS_t - w_i*(1-phi_PPS(delta))*PPS_i*,t
- Eq. ticket_rule: R_t^ticket(delta) = R_t^ticket * (WinProb_t^inj / WinProb_t)
- Eq. star_rule: 轻伤不变，中/重伤乘以 (1-delta)
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
import numpy as np

from .injury import InjuryScenario, InjurySeverity


@dataclass
class PlayerInjuryState:
    """
    受伤球员状态
    
    Attributes:
        player_id: 球员 ID
        original_pps: 原始 PPS 值
        original_pot: 原始潜力值
        contribution_weight: 贡献权重 w_i*
    """
    player_id: str
    original_pps: float
    original_pot: float
    contribution_weight: float = 0.0


def update_pps_injury(
    original_pps: float,
    scenario: InjuryScenario,
) -> float:
    """
    计算伤病调整后的 PPS (Eq. pps_inj)
    
    PPS_i*,t^inj = phi_PPS(delta) * PPS_i*,t
    
    Args:
        original_pps: 原始 PPS 值
        scenario: 伤病场景
        
    Returns:
        float: 调整后的 PPS
    """
    return scenario.phi_PPS * original_pps


def update_potential_injury(
    original_pot: float,
    scenario: InjuryScenario,
) -> float:
    """
    计算伤病调整后的潜力值 (Eq. pot_inj)
    
    Pot_i*,t^inj = phi_Pot(delta) * Pot_i*,t
    
    Args:
        original_pot: 原始潜力值
        scenario: 伤病场景
        
    Returns:
        float: 调整后的潜力值
        
    Note:
        轻伤 (delta=0.2) 时 phi_Pot=1.0，潜力不变
        中度/重度伤病有效实现延迟到 Phase 2
    """
    if scenario.severity != InjurySeverity.LIGHT and scenario.phi_Pot < 1.0:
        # Phase 2+ TODO: 实现中/重伤潜力调整
        # 当前仅返回调整值用于测试骨架
        pass
    return scenario.phi_Pot * original_pot


def compute_team_strength_adj(
    base_team_strength: float,
    player_state: PlayerInjuryState,
    scenario: InjuryScenario,
) -> float:
    """
    计算伤病调整后的团队实力 (Eq. ts_inj)
    
    TS_t^inj = TS_t - w_i*(1 - phi_PPS(delta)) * PPS_i*,t
    
    团队实力减少量 = 球员贡献权重 × (1 - PPS保留率) × 原始PPS
    
    Args:
        base_team_strength: 基线团队实力 TS_t
        player_state: 受伤球员状态
        scenario: 伤病场景
        
    Returns:
        float: 调整后的团队实力 TS_t^inj
    """
    pps_reduction_rate = 1.0 - scenario.phi_PPS
    strength_reduction = (
        player_state.contribution_weight 
        * pps_reduction_rate 
        * player_state.original_pps
    )
    return base_team_strength - strength_reduction


def adjust_ticket_revenue(
    base_ticket_revenue: float,
    base_win_prob: float,
    injured_win_prob: float,
) -> float:
    """
    计算伤病调整后的门票收入 (Eq. ticket_rule)
    
    R_t^ticket(delta) = R_t^ticket * (WinProb_t^inj / WinProb_t)
    
    门票收入与胜率成比例变化
    
    Args:
        base_ticket_revenue: 基线门票收入
        base_win_prob: 基线胜率
        injured_win_prob: 伤后胜率
        
    Returns:
        float: 调整后的门票收入
        
    Raises:
        ValueError: 如果基线胜率为0
    """
    if base_win_prob <= 0:
        raise ValueError("基线胜率必须大于0")
    
    if injured_win_prob < 0:
        injured_win_prob = 0.0
    
    ratio = injured_win_prob / base_win_prob
    return base_ticket_revenue * ratio


def adjust_star_revenue(
    base_star_revenue: float,
    scenario: InjuryScenario,
) -> float:
    """
    计算伤病调整后的星光收入 (Eq. star_rule)
    
    规则:
    - 轻伤 (delta=0.2): 星光收入不变
    - 中伤 (delta=0.5): 星光收入 × (1-0.5) = 50%
    - 重伤 (delta=0.8): 星光收入 × (1-0.8) = 20%
    
    Args:
        base_star_revenue: 基线星光收入
        scenario: 伤病场景
        
    Returns:
        float: 调整后的星光收入
    """
    return base_star_revenue * scenario.star_revenue_multiplier


@dataclass
class InjuryAdjustmentResult:
    """
    伤病调整结果汇总
    
    Attributes:
        scenario: 应用的伤病场景
        adjusted_pps: 调整后的 PPS
        adjusted_pot: 调整后的潜力
        adjusted_team_strength: 调整后的团队实力
        adjusted_win_prob: 调整后的胜率
        adjusted_ticket_revenue: 调整后的门票收入
        adjusted_star_revenue: 调整后的星光收入
        adjusted_total_revenue: 调整后的总收入
    """
    scenario: InjuryScenario
    adjusted_pps: float
    adjusted_pot: float
    adjusted_team_strength: float
    adjusted_win_prob: float
    adjusted_ticket_revenue: float
    adjusted_star_revenue: float
    adjusted_total_revenue: float
    
    # 基线比较
    baseline_team_strength: float = 0.0
    baseline_win_prob: float = 0.0
    baseline_ticket_revenue: float = 0.0
    baseline_star_revenue: float = 0.0
    baseline_total_revenue: float = 0.0
    
    @property
    def strength_change_pct(self) -> float:
        """团队实力变化百分比"""
        if self.baseline_team_strength == 0:
            return 0.0
        return (self.adjusted_team_strength - self.baseline_team_strength) / self.baseline_team_strength * 100
    
    @property
    def revenue_change_pct(self) -> float:
        """总收入变化百分比"""
        if self.baseline_total_revenue == 0:
            return 0.0
        return (self.adjusted_total_revenue - self.baseline_total_revenue) / self.baseline_total_revenue * 100


def apply_injury_to_state(
    state: 'State',
    player_id: str,
    scenario: InjuryScenario,
) -> 'State':
    """
    将伤病应用到 State 对象，返回修改后的新状态（用于重新求解优化问题）
    
    T5.tex: "For each injury scenario...re-solve the **same rolling-horizon optimization problem**"
    
    这个函数创建 State 的副本，并修改指定球员的状态，用于传入 engine.solve() 重新求解。
    
    Args:
        state: 原始状态 S_t
        player_id: 受伤球员 ID
        scenario: 伤病场景
        
    Returns:
        State: 伤病调整后的新状态，可传入 engine.solve() 重新求解
    """
    # 深拷贝状态
    injured_state = state.copy()
    
    # 找到受伤球员
    if player_id not in injured_state.roster:
        raise ValueError(f"球员 {player_id} 不在阵容中")
    
    player = injured_state.roster[player_id]
    
    # 应用 T5.tex 伤病调整
    # Eq. pps_inj: PPS_i*^inj = phi_PPS(delta) * PPS_i*
    adjusted_pps = scenario.phi_PPS * player.pps
    
    # Eq. pot_inj: Pot^inj = phi_Pot(delta) * Pot (限制在有效范围内)
    adjusted_pot = max(0.5, min(1.5, scenario.phi_Pot * player.potential))
    
    # 更新球员状态
    from src.core.state import PlayerState
    injured_player = PlayerState(
        player_id=player.player_id,
        name=player.name,
        position=player.position,
        age=player.age,
        experience=player.experience,
        pps=adjusted_pps,  # 应用 PPS 调整
        potential=adjusted_pot,  # 应用潜力调整（已限制范围）
        durability=player.durability,
        salary=player.salary,
        remaining_years=player.remaining_years,
        contract_type=player.contract_type,
        is_injured=True,  # 标记为受伤
        injury_severity=scenario.delta,  # 设置伤病严重程度
        offense=player.offense,
        impact=player.impact,
        playmaking=player.playmaking,
        defense=player.defense,
        rebounding=player.rebounding,
        athleticism=player.athleticism,
        brand=player.brand,
        expected_minutes=player.expected_minutes * scenario.phi_PPS if player.expected_minutes else None,
    )
    
    injured_state.roster[player_id] = injured_player
    
    return injured_state


def apply_all_injury_adjustments(
    player_state: PlayerInjuryState,
    scenario: InjuryScenario,
    base_team_strength: float,
    base_win_prob: float,
    base_ticket_revenue: float,
    base_star_revenue: float,
    baseline_revenue: float,
    win_prob_func: Optional[callable] = None,
) -> InjuryAdjustmentResult:
    """
    应用所有伤病调整并返回结果
    
    综合应用 T5.tex 中定义的所有调整公式
    
    Args:
        player_state: 受伤球员状态
        scenario: 伤病场景
        base_team_strength: 基线团队实力
        base_win_prob: 基线胜率
        base_ticket_revenue: 基线门票收入
        base_star_revenue: 基线星光收入
        baseline_revenue: 其他基线收入（不受伤病影响）
        win_prob_func: 胜率计算函数 f_win(team_strength) -> win_prob
        
    Returns:
        InjuryAdjustmentResult: 完整的调整结果
    """
    # Step 1: 调整 PPS 和潜力 (Eq. pps_inj, pot_inj)
    adj_pps = update_pps_injury(player_state.original_pps, scenario)
    adj_pot = update_potential_injury(player_state.original_pot, scenario)
    
    # Step 2: 调整团队实力 (Eq. ts_inj)
    adj_ts = compute_team_strength_adj(base_team_strength, player_state, scenario)
    
    # Step 3: 计算新胜率
    if win_prob_func is not None:
        adj_win_prob = win_prob_func(adj_ts)
    else:
        # 默认: 假设线性关系用于测试
        if base_team_strength > 0:
            ratio = adj_ts / base_team_strength
            adj_win_prob = base_win_prob * ratio
        else:
            adj_win_prob = base_win_prob
    
    adj_win_prob = max(0.0, min(1.0, adj_win_prob))  # 限制在 [0, 1]
    
    # Step 4: 调整门票收入 (Eq. ticket_rule)
    adj_ticket = adjust_ticket_revenue(base_ticket_revenue, base_win_prob, adj_win_prob)
    
    # Step 5: 调整星光收入 (Eq. star_rule)
    adj_star = adjust_star_revenue(base_star_revenue, scenario)
    
    # Step 6: 计算总收入
    adj_total = adj_ticket + adj_star + baseline_revenue
    base_total = base_ticket_revenue + base_star_revenue + baseline_revenue
    
    return InjuryAdjustmentResult(
        scenario=scenario,
        adjusted_pps=adj_pps,
        adjusted_pot=adj_pot,
        adjusted_team_strength=adj_ts,
        adjusted_win_prob=adj_win_prob,
        adjusted_ticket_revenue=adj_ticket,
        adjusted_star_revenue=adj_star,
        adjusted_total_revenue=adj_total,
        baseline_team_strength=base_team_strength,
        baseline_win_prob=base_win_prob,
        baseline_ticket_revenue=base_ticket_revenue,
        baseline_star_revenue=base_star_revenue,
        baseline_total_revenue=base_total,
    )
