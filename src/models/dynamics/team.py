"""
球队状态转移: Eq. 7-8

论文章节: Section 3.2 (State Dynamics - Team)

公式映射:
- Eq. 7: update_days_stable() - 阵容稳定天数更新
- Eq. 8: update_streak() - 连胜/连败更新
"""

import numpy as np


# @formula: Eq.7 - Roster Stability Days
def update_days_stable(
    current_days: int,
    roster_changed: bool,
    delta_t_days: int = 30,
) -> int:
    """
    阵容稳定天数更新 (Eq. 7)
    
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


# @formula: Eq.8 - Win/Loss Streak Update
def update_streak(
    current_streak: int,
    games_won: int,
    games_lost: int,
) -> int:
    """
    连胜/连败更新 (Eq. 8)
    
    Streak_{t+1} = f_streak(Streak_t, games_won, games_lost)
    
    Args:
        current_streak: 当前连胜(+)/连败(-) Streak_t
        games_won: 本期胜场
        games_lost: 本期负场
        
    Returns:
        Streak_{t+1}: 下一期连胜/连败
    """
    net_wins = games_won - games_lost
    
    if net_wins > 0:
        if current_streak > 0:
            return current_streak + net_wins
        else:
            return net_wins
    elif net_wins < 0:
        if current_streak < 0:
            return current_streak + net_wins
        else:
            return net_wins
    else:
        if abs(current_streak) > 1:
            return int(np.sign(current_streak) * (abs(current_streak) - 1))
        return 0
