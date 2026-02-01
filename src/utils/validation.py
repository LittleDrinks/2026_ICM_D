"""
输入验证工具
"""

from typing import List, Tuple, Optional
from src.core.state import State, PlayerState
from src.core.types import Decision, Position


def validate_roster(
    roster: List[PlayerState],
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[bool, List[str]]:
    """
    验证阵容
    
    论文约束: 14 <= |I_t| <= 15
    
    Args:
        roster: 阵容
        min_size: 最小人数
        max_size: 最大人数
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    # 人数检查
    n = len(roster)
    if n < min_size:
        errors.append(f"阵容人数不足: {n} < {min_size}")
    if n > max_size:
        errors.append(f"阵容人数超限: {n} > {max_size}")
    
    # 位置检查
    positions = {p: 0 for p in Position}
    for player in roster:
        positions[player.position] += 1
    
    # 每个位置至少 1 人
    for pos, count in positions.items():
        if count == 0:
            errors.append(f"位置 {pos.value} 无球员")
    
    # 重复 ID 检查
    ids = [p.player_id for p in roster]
    if len(ids) != len(set(ids)):
        errors.append("存在重复球员 ID")
    
    # 薪资检查
    for player in roster:
        if player.salary < 0:
            errors.append(f"球员 {player.name} 薪资为负: {player.salary}")
        if player.pps < 0 or player.pps > 1:
            errors.append(f"球员 {player.name} PPS 越界: {player.pps}")
        if player.age < 18 or player.age > 45:
            errors.append(f"球员 {player.name} 年龄异常: {player.age}")
    
    return len(errors) == 0, errors


def validate_decision(
    decision: Decision,
    state: Optional[State] = None,
) -> Tuple[bool, List[str]]:
    """
    验证决策
    
    Args:
        decision: 决策
        state: 当前状态（可选）
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    # 票价验证
    if decision.ticketing.p_reg <= 0:
        errors.append(f"票价必须为正: p_reg={decision.ticketing.p_reg}")
    if decision.ticketing.discount < 0 or decision.ticketing.discount > 1:
        errors.append(f"折扣率越界: discount={decision.ticketing.discount}")
    
    # 商业决策验证
    if decision.merch.n_spon < 0:
        errors.append(f"赞助商数不能为负: n_spon={decision.merch.n_spon}")
    
    # 场馆决策验证
    if decision.venue.upgrade_level < 0:
        errors.append(f"升级等级不能为负: {decision.venue.upgrade_level}")
    if decision.venue.event_rate < 0 or decision.venue.event_rate > 1:
        errors.append(f"活动率越界: {decision.venue.event_rate}")
    
    return len(errors) == 0, errors


def validate_state(state: State) -> Tuple[bool, List[str]]:
    """
    验证状态
    
    Args:
        state: 状态
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    # 时间验证
    if state.t < 0:
        errors.append(f"时间步不能为负: t={state.t}")
    
    # 财务验证
    if state.financial.debt < 0:
        errors.append(f"债务不能为负: debt={state.financial.debt}")
    
    # 化学验证
    if state.chemistry.days_stable < 0:
        errors.append(f"稳定天数不能为负: {state.chemistry.days_stable}")
    
    # 阵容验证
    roster_valid, roster_errors = validate_roster(state.roster)
    if not roster_valid:
        errors.extend(roster_errors)
    
    return len(errors) == 0, errors


def validate_scenario_set(
    scenarios,
    expected_dim: int = 3,
) -> Tuple[bool, List[str]]:
    """
    验证场景集
    
    Args:
        scenarios: 场景集
        expected_dim: 期望维度
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    if scenarios.n_scenarios == 0:
        errors.append("场景集为空")
        return False, errors
    
    # 维度检查
    if scenarios.scenarios.shape[1] != expected_dim:
        errors.append(
            f"场景维度错误: {scenarios.scenarios.shape[1]} != {expected_dim}"
        )
    
    # 概率和检查
    import numpy as np
    prob_sum = np.sum(scenarios.probabilities)
    if not np.isclose(prob_sum, 1.0, atol=1e-6):
        errors.append(f"概率和不为 1: {prob_sum:.6f}")
    
    # 负概率检查
    if np.any(scenarios.probabilities < 0):
        errors.append("存在负概率")
    
    return len(errors) == 0, errors


def validate_parameters(params) -> Tuple[bool, List[str]]:
    """
    验证参数
    
    Args:
        params: 输入参数
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    return params.validate()
