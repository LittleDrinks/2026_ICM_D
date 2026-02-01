"""
状态动力学模型: Eq. 8-15

论文章节: Section 3.2 (State Dynamics)

公式映射:
- Eq. 8: update_cash() - 现金更新
- Eq. 9: update_debt() - 债务更新
- Eq. 10: update_days_stable() - 阵容稳定天数更新
- Eq. 11: update_streak() - 连胜/连败更新
- Eq. 12: update_pps() - PPS 更新
- Eq. 13: update_potential() - 潜力更新
- Eq. 14: update_durability() - 耐久性更新
- Eq. 15: update_remaining() - 剩余合同年限更新
"""

from typing import Dict, Optional, Tuple
import numpy as np

from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState
from src.core.types import Decision


def update_cash(
    current_cash: float,
    revenue: float,
    cost: float,
    borrowing: float = 0.0,
    repayment: float = 0.0,
) -> float:
    """
    现金更新 (Eq. 8)
    
    Cash_{t+1} = Cash_t + Revenue_t - Cost_t + Borrowing_t - Repayment_t
    
    Args:
        current_cash: 当前现金 Cash_t
        revenue: 本期收入 Revenue_t
        cost: 本期成本 Cost_t
        borrowing: 本期借款 Borrowing_t
        repayment: 本期还款 Repayment_t
        
    Returns:
        Cash_{t+1}: 下一期现金
    """
    return current_cash + revenue - cost + borrowing - repayment


def update_debt(
    current_debt: float,
    borrowing: float = 0.0,
    repayment: float = 0.0,
    interest_rate: float = 0.05,
    delta_t_months: int = 1,
) -> float:
    """
    债务更新 (Eq. 9)
    
    Debt_{t+1} = Debt_t * (1 + r * delta_t/12) + Borrowing_t - Repayment_t
    
    Args:
        current_debt: 当前债务 Debt_t
        borrowing: 本期借款 Borrowing_t
        repayment: 本期还款 Repayment_t
        interest_rate: 年化利率 r
        delta_t_months: 时间步长（月）
        
    Returns:
        Debt_{t+1}: 下一期债务
    """
    # 月化利率
    monthly_rate = interest_rate * delta_t_months / 12
    
    return current_debt * (1 + monthly_rate) + borrowing - repayment


def update_days_stable(
    current_days: int,
    roster_changed: bool,
    delta_t_days: int = 30,
) -> int:
    """
    阵容稳定天数更新 (Eq. 10)
    
    DaysStable_{t+1} = 0               if roster_changed
                     = DaysStable_t + delta_t  otherwise
    
    Args:
        current_days: 当前稳定天数 DaysStable_t
        roster_changed: 本期是否有阵容变动
        delta_t_days: 时间步长（天）
        
    Returns:
        DaysStable_{t+1}: 下一期稳定天数
    """
    if roster_changed:
        return 0
    return current_days + delta_t_days


def update_streak(
    current_streak: int,
    games_won: int,
    games_lost: int,
) -> int:
    """
    连胜/连败更新 (Eq. 11)
    
    Streak_{t+1} = f_streak(Streak_t, games_won, games_lost)
    
    # 可修改：占位符实现
    # 简化：只考虑本期胜负差
    
    Args:
        current_streak: 当前连胜(+)/连败(-) Streak_t
        games_won: 本期胜场
        games_lost: 本期负场
        
    Returns:
        Streak_{t+1}: 下一期连胜/连败
    """
    net_wins = games_won - games_lost
    
    if net_wins > 0:
        # 连胜
        if current_streak > 0:
            return current_streak + net_wins
        else:
            return net_wins
    elif net_wins < 0:
        # 连败
        if current_streak < 0:
            return current_streak + net_wins  # 更负
        else:
            return net_wins
    else:
        # 持平，保持当前趋势但衰减
        if abs(current_streak) > 1:
            return int(np.sign(current_streak) * (abs(current_streak) - 1))
        return 0


def update_pps(
    player: PlayerState,
    training_effect: float = 0.0,
    injury_effect: float = 0.0,
    age_decay_rate: float = 0.1,
) -> float:
    """
    PPS 更新 (Eq. 12)
    
    PPS_{i,t+1} = PPS_{i,t} + training_effect - injury_effect - age_decay
    
    # 可修改：占位符实现
    # 训练增益、伤病影响、年龄衰减
    
    Args:
        player: 球员状态
        training_effect: 训练增益
        injury_effect: 伤病影响
        age_decay_rate: 年龄衰减率（每年）
        
    Returns:
        PPS_{t+1}: 更新后的 PPS
    """
    # 月度衰减（年化率转月度）
    monthly_decay = age_decay_rate / 12
    
    # 年龄超过 30 岁开始衰减
    if player.age > 30:
        age_decay = monthly_decay * (player.age - 30)
    else:
        age_decay = 0.0
    
    new_pps = player.pps + training_effect - injury_effect - age_decay
    
    return float(np.clip(new_pps, 0.0, 100.0))


def update_potential(
    player: PlayerState,
    development_bonus: float = 0.0,
    decay_rate: float = 0.02,
) -> float:
    """
    潜力更新 (Eq. 13)
    
    Pot_{i,t+1} = Pot_{i,t} * (1 - decay) + development_bonus
    
    # 可修改：占位符实现
    # 潜力随年龄衰减，但发展可增益
    
    Args:
        player: 球员状态
        development_bonus: 发展加成
        decay_rate: 衰减率（每年）
        
    Returns:
        Pot_{t+1}: 更新后的潜力
    """
    # 月度衰减
    monthly_decay = decay_rate / 12
    
    # 年轻球员衰减慢
    if player.age < 25:
        effective_decay = monthly_decay * 0.5
    else:
        effective_decay = monthly_decay
    
    new_pot = player.potential * (1 - effective_decay) + development_bonus
    
    return float(np.clip(new_pot, 0.5, 1.5))


def update_durability(
    player: PlayerState,
    injury_occurred: bool = False,
    recovery_rate: float = 0.5,
    injury_penalty: float = 5.0,
) -> float:
    """
    耐久性更新 (Eq. 14)
    
    Dur_{i,t+1} = Dur_{i,t} - injury_penalty    if injury_occurred
                = min(Dur_{i,t} + recovery, 100)  otherwise
    
    Args:
        player: 球员状态
        injury_occurred: 本期是否受伤
        recovery_rate: 恢复率
        injury_penalty: 受伤惩罚
        
    Returns:
        Dur_{t+1}: 更新后的耐久性
    """
    if injury_occurred:
        new_dur = player.durability - injury_penalty
    else:
        new_dur = player.durability + recovery_rate
    
    return float(np.clip(new_dur, 0.0, 100.0))


def update_remaining(
    player: PlayerState,
    months_passed: int = 1,
    extended_years: int = 0,
) -> int:
    """
    剩余合同年限更新 (Eq. 15)
    
    Rem_{i,t+1} = max(0, Rem_{i,t} - delta_t/12) + extended_years
    
    Args:
        player: 球员状态
        months_passed: 经过的月数
        extended_years: 续约年数
        
    Returns:
        Rem_{t+1}: 更新后的剩余年限
    """
    # 减少剩余年限
    years_passed = months_passed / 12.0
    new_remaining = player.remaining_years - years_passed + extended_years
    
    return max(0, int(np.floor(new_remaining)))


def update_salary_cap(
    current_cap: float,
    growth_rate: float = 0.05,
    delta_t_months: int = 12,
) -> float:
    """
    工资帽更新（联盟参数）
    
    Cap_{t+1} = Cap_t * (1 + growth_rate * delta_t/12)
    
    Args:
        current_cap: 当前工资帽
        growth_rate: 年增长率
        delta_t_months: 时间步长（月）
        
    Returns:
        Cap_{t+1}: 下一期工资帽
    """
    return current_cap * (1 + growth_rate * delta_t_months / 12)


def step_state(
    state: State,
    decision: Decision,
    revenue: float,
    cost: float,
    games_won: int,
    games_lost: int,
    roster_changed: bool = False,
    scenario_injuries: Optional[Dict[str, bool]] = None,
    delta_t_months: int = 1,
    interest_rate: float = 0.05,
) -> State:
    """
    完整状态更新 (Eq. 8-15 组合)
    
    执行一个时间步的状态更新。
    
    Args:
        state: 当前状态 S_t
        decision: 本期决策 x_t
        revenue: 本期收入
        cost: 本期成本
        games_won: 本期胜场
        games_lost: 本期负场
        roster_changed: 是否有阵容变动
        scenario_injuries: 场景伤病事件 {player_id: True/False}
        delta_t_months: 时间步长（月）
        interest_rate: 债务利率
        
    Returns:
        State: 下一期状态 S_{t+1}
    """
    if scenario_injuries is None:
        scenario_injuries = {}
    
    # 创建新状态（深拷贝）
    new_state = state.copy()
    
    # 更新时间
    new_state.t = state.t + delta_t_months
    
    # 更新财务 (Eq. 8-9)
    new_state.finance.cash = update_cash(
        current_cash=state.finance.cash,
        revenue=revenue,
        cost=cost,
    )
    new_state.finance.debt = update_debt(
        current_debt=state.finance.debt,
        interest_rate=interest_rate,
        delta_t_months=delta_t_months,
    )
    new_state.finance.cumulative_profit += (revenue - cost)
    
    # 更新化学反应 (Eq. 10-11)
    new_state.chemistry.days_stable = update_days_stable(
        current_days=state.chemistry.days_stable,
        roster_changed=roster_changed,
        delta_t_days=delta_t_months * 30,
    )
    new_state.chemistry.streak = update_streak(
        current_streak=state.chemistry.streak,
        games_won=games_won,
        games_lost=games_lost,
    )
    if roster_changed:
        new_state.chemistry.roster_changes += 1
    
    # 更新胜率
    total_games = games_won + games_lost
    if total_games > 0:
        # 滑动平均更新
        alpha = 0.3
        new_win_rate = games_won / total_games
        new_state.chemistry.win_rate_recent = (
            alpha * new_win_rate + (1 - alpha) * state.chemistry.win_rate_recent
        )
    
    # 更新球员属性 (Eq. 12-15)
    for player_id, player in new_state.roster.items():
        injury_occurred = scenario_injuries.get(player_id, False)
        
        # PPS 更新 (Eq. 12)
        new_pps = update_pps(
            player=player,
            injury_effect=5.0 if injury_occurred else 0.0,
        )
        
        # 潜力更新 (Eq. 13)
        new_potential = update_potential(player=player)
        
        # 耐久性更新 (Eq. 14)
        new_durability = update_durability(
            player=player,
            injury_occurred=injury_occurred,
        )
        
        # 剩余年限更新 (Eq. 15)
        new_remaining = update_remaining(
            player=player,
            months_passed=delta_t_months,
            extended_years=decision.contract.y_ext if player_id in [] else 0,  # TODO: 具体续约逻辑
        )
        
        # 更新状态
        new_state.roster[player_id].pps = new_pps
        new_state.roster[player_id].potential = new_potential
        new_state.roster[player_id].durability = new_durability
        new_state.roster[player_id].remaining_years = new_remaining
        new_state.roster[player_id].is_injured = injury_occurred
        new_state.roster[player_id].injury_severity = 0.5 if injury_occurred else 0.0
    
    return new_state
