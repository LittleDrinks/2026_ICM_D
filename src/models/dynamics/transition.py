"""
状态转移编排: step_state

论文章节: Section 3.2 (State Dynamics)

整合 Eq. 5-12 的状态更新逻辑。
"""

from typing import Dict, Optional
import numpy as np

from src.core.state import State
from src.core.types import Decision

from src.models.dynamics.player import (
    update_pps,
    update_potential,
    update_durability,
    update_remaining,
)
from src.models.dynamics.financial import update_cash, update_debt
from src.models.dynamics.team import update_days_stable, update_streak


def step_state(
    state: State,
    decision: Decision,
    revenue: float,
    cost: float,
    games_won: int,
    games_lost: int,
    roster_changed: bool = False,
    scenario_injuries: Optional[Dict[str, bool]] = None,
    scenario_delta_pps: Optional[Dict[str, float]] = None,
    delta_t_months: int = 1,
    interest_rate: float = 0.05,
    media_lift_gamma: float = 0.05,
) -> State:
    """
    完整状态更新 (Eq. 5-12 组合) - 修复 I6 + Task 4 媒体扩展
    
    执行一个时间步的状态更新。
    
    Args:
        state: 当前状态 S_t
        decision: 本期决策 x_t
        revenue: 本期收入
        cost: 本期成本
        games_won: 本期胜场
        games_lost: 本期负场
        roster_changed: 是否有阵容变动
        scenario_injuries: 场景伤病事件 {player_id: bool}
        scenario_delta_pps: 场景 PPS 变化 {player_id: delta}
        delta_t_months: 时间步长（月）
        interest_rate: 债务利率
        media_lift_gamma: 媒体对 FanBase 的边际影响 (γ, Task 4)
        
    Returns:
        State: 下一期状态 S_{t+1}
    """
    if scenario_injuries is None:
        scenario_injuries = {}
    if scenario_delta_pps is None:
        scenario_delta_pps = {}
    
    new_state = state.copy()
    new_state.t = state.t + delta_t_months
    
    # 财务更新 (Eq. 5-6)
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

    # 裁员死钱更新
    updated_dead_money = []
    for item in new_state.finance.dead_money:
        item.months_remaining = max(0, item.months_remaining - delta_t_months)
        if item.months_remaining > 0:
            updated_dead_money.append(item)
    new_state.finance.dead_money = updated_dead_money
    
    # 化学反应更新 (Eq. 7-8)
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
    
    # 累计胜负场
    new_state.chemistry.season_wins = state.chemistry.season_wins + games_won
    new_state.chemistry.season_losses = state.chemistry.season_losses + games_lost
    
    # 胜率更新
    total_games = games_won + games_lost
    if total_games > 0:
        alpha = 0.3
        new_win_rate = games_won / total_games
        new_state.chemistry.win_rate_recent = (
            alpha * new_win_rate + (1 - alpha) * state.chemistry.win_rate_recent
        )
    
    # 市场饱和度更新
    from src.models.performance import compute_saturation
    new_state.market.market_saturation = compute_saturation(
        wins=float(new_state.chemistry.season_wins)
    )
    
    # 球迷满意度更新 (含 Task 4 媒体提升)
    # 公式: S_{sat,t+1} = Decay(S_sat) + Perf(W) + γ * (r_stream - 1.0)
    if total_games > 0:
        win_rate = games_won / total_games
        satisfaction_delta = (win_rate - 0.5) * 0.1
        
        # Task 4: 媒体提升效应 (当 r_stream > 1.0 时增加正向提升)
        r_stream = decision.merch.r_stream
        media_lift = media_lift_gamma * (r_stream - 1.0)
        
        new_state.market.fan_satisfaction = float(np.clip(
            state.market.fan_satisfaction + satisfaction_delta + media_lift,
            0.0, 1.0
        ))
    
    # 球员属性更新 (Eq. 9-12)
    for player_id, player in new_state.roster.items():
        injury_event = scenario_injuries.get(player_id, False)
        delta_pps = scenario_delta_pps.get(player_id, 0.0)
        
        new_pps = update_pps(
            player=player,
            delta_pps=delta_pps,
            injury_effect=5.0 if injury_event else 0.0,
        )
        
        new_durability = update_durability(
            player=player,
            injury_event=injury_event,
        )
        
        i_dur_next = new_durability / 100.0
        
        new_potential = update_potential(
            player=player,
            pps_next=new_pps,
            i_dur_next=i_dur_next,
        )
        
        extension_targets = decision.contract.extension_targets or []
        extended_years = decision.contract.y_ext if player_id in extension_targets else 0
        new_remaining = update_remaining(
            player=player,
            months_passed=delta_t_months,
            extended_years=extended_years,
        )
        
        new_state.roster[player_id].pps = new_pps
        new_state.roster[player_id].potential = new_potential
        new_state.roster[player_id].durability = new_durability
        new_state.roster[player_id].remaining_years = new_remaining
        new_state.roster[player_id].is_injured = injury_event
        new_state.roster[player_id].injury_severity = 0.5 if injury_event else 0.0
    
    return new_state
