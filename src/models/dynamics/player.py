"""
球员状态转移: Eq. 9-12

论文章节: Section 3.2 (State Dynamics - Player)

公式映射:
- Eq. 9: update_pps() - PPS 更新
- Eq. 10: update_potential() - 潜力更新
- Eq. 11: update_durability() - 耐久性更新
- Eq. 12: update_remaining() - 剩余合同年限更新
"""

from typing import Optional, Callable
import numpy as np

from src.core.state import PlayerState


# @formula: Eq.9 - PPS Transition
def update_pps(
    player: PlayerState,
    delta_pps: float = 0.0,
    injury_effect: float = 0.0,
) -> float:
    """
    PPS 更新 (Eq. 9) - 修复 I6
    
    LaTeX notation:
      PPS_{i,t+1} = PPS_{i,t} + \\Delta PPS_{i,t}
    
    Args:
        player: 球员状态
        delta_pps: 外生 PPS 变化 (场景驱动)
        injury_effect: 伤病影响 (场景驱动)
        
    Returns:
        PPS_{t+1}: 更新后的 PPS
    """
    new_pps = player.pps + delta_pps - injury_effect
    return float(np.clip(new_pps, 0.0, 100.0))


# @formula: Eq.10 - Potential Transition
def update_potential(
    player: PlayerState,
    pps_next: float,
    *,
    lambda_i: float = 0.3,
    delta_i: float = 10.0,
    i_dur_next: float = 1.0,
) -> float:
    """
    潜力更新 (Eq. 10) - 修复 I6
    
    LaTeX notation:
      Pot_{i,t+1} = PotUpdate(PPS_{i,t+1}, \\lambda_i, \\Delta_i, I_{dur,i,t+1})
    
    Args:
        player: 球员状态
        pps_next: 下一期 PPS_{i,t+1}
        lambda_i: 混合参数
        delta_i: 成长潜力代理值
        i_dur_next: 耐久性乘数
        
    Returns:
        Pot_{t+1}: 更新后的潜力
    """
    pps_norm = pps_next / 100.0
    
    current_ability = (1 - lambda_i) * pps_norm
    potential_ceiling = lambda_i * np.clip(pps_norm + delta_i / 99, 0.0, 1.0)
    
    normalized_pot = (current_ability + potential_ceiling) * i_dur_next
    new_pot = 0.5 + 1.0 * normalized_pot
    
    return float(np.clip(new_pot, 0.5, 1.5))


# @formula: Eq.11 - Durability Transition
def update_durability(
    player: PlayerState,
    injury_event: bool = False,
    *,
    dur_update_func: Optional[Callable] = None,
) -> float:
    """
    耐久性更新 (Eq. 11) - 修复 I6
    
    LaTeX notation:
      Dur_{i,t+1} = DurUpdate(Dur_{i,t}, InjuryEvents_{i,t})
    
    Args:
        player: 球员状态
        injury_event: 场景伤病事件 (外生输入)
        dur_update_func: 可选的自定义更新函数
        
    Returns:
        Dur_{t+1}: 更新后的耐久性
    """
    if dur_update_func is not None:
        return float(np.clip(dur_update_func(player.durability, injury_event), 0.0, 100.0))
    
    if injury_event:
        new_dur = player.durability * 0.9
    else:
        new_dur = min(player.durability * 1.02, 100.0)
    
    return float(np.clip(new_dur, 0.0, 100.0))


# @formula: Eq.12 - Contract Term Transition
def update_remaining(
    player: PlayerState,
    months_passed: int = 1,
    extended_years: int = 0,
) -> int:
    """
    剩余合同年限更新 (Eq. 12)
    
    Rem_{i,t+1} = max(0, Rem_{i,t} - delta_t/12) + extended_years
    
    Args:
        player: 球员状态
        months_passed: 经过的月数
        extended_years: 续约年数
        
    Returns:
        Rem_{t+1}: 更新后的剩余年限
    """
    years_passed = months_passed / 12.0
    new_remaining = player.remaining_years - years_passed + extended_years
    
    return max(0, int(np.floor(new_remaining)))
