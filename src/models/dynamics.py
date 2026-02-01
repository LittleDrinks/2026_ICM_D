"""
状态动力学模型: Eq. 5-12

论文章节: Section 3.2 (State Dynamics)

公式映射:
- Eq. 5: update_cash() - 现金更新
- Eq. 6: update_debt() - 债务更新
- Eq. 7: update_days_stable() - 阵容稳定天数更新
- Eq. 8: update_streak() - 连胜/连败更新
- Eq. 9: update_pps() - PPS 更新
- Eq. 10: update_potential() - 潜力更新
- Eq. 11: update_durability() - 耐久性更新
- Eq. 12: update_remaining() - 剩余合同年限更新
"""

from typing import Dict, Optional, Tuple, Callable
import numpy as np

from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState
from src.core.types import Decision

# @formula: Eq.5 - Cash Balance Update
# @var: Cash_{t+1} (float) - 下一期现金余额
def update_cash(
    current_cash: float,
    revenue: float,
    cost: float,
    borrowing: float = 0.0,
    repayment: float = 0.0,
) -> float:
    """
    现金更新 (Eq. 5)
    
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

# @formula: Eq.6 - Debt Balance Update
# @var: Debt_{t+1} (float) - 下一期债务余额
def update_debt(
    current_debt: float,
    borrowing: float = 0.0,
    repayment: float = 0.0,
    interest_rate: float = 0.05,
    delta_t_months: int = 1,
) -> float:
    """
    债务更新 (Eq. 6)
    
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

# @formula: Eq.7 - Roster Stability Days
# @var: DaysStable_{t+1} (int) - 下一期稳定天数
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
# @var: Streak_{t+1} (int) - 下一期连胜/连败值
def update_streak(
    current_streak: int,
    games_won: int,
    games_lost: int,
) -> int:
    """
    连胜/连败更新 (Eq. 8)
    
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

# @formula: Eq.9 - PPS Transition
# @var: PPS_{i,t+1} (float) - 球员绩效分更新值
def update_pps(
    player: PlayerState,
    delta_pps: float = 0.0,
    injury_effect: float = 0.0,
) -> float:
    """
    PPS 更新 (Eq. 9) - 修复 I6
    
    LaTeX notation:
      PPS_{i,t+1} = PPS_{i,t} + \Delta PPS_{i,t}
    
    符号定义:
      - PPS_{i,t}: 球员 i 在月 t 的绩效分
      - \Delta PPS_{i,t}: 外生输入或场景驱动的 PPS 变化
    
    论文要求 (修复 I6):
      "\Delta PPS_{i,t} is an input or scenario draw"
      不使用启发式计算（如年龄衰减/训练增益），而是从外部提供
    
    Args:
        player: 球员状态
        delta_pps: 外生 PPS 变化 \Delta PPS_{i,t} (从 Table 1 输入或场景生成器)
        injury_effect: 伤病影响 (场景驱动)
        
    Returns:
        PPS_{t+1}: 更新后的 PPS
    """
    # Eq. 9: PPS_{i,t+1} = PPS_{i,t} + \Delta PPS_{i,t}
    new_pps = player.pps + delta_pps - injury_effect
    
    return float(np.clip(new_pps, 0.0, 100.0))

# @formula: Eq.10 - Potential Transition
# @var: Pot_{i,t+1} (float) - 球员潜力更新值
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
      Pot_{i,t+1} = \text{PotUpdate}(PPS_{i,t+1}, \lambda_i, \Delta_i, I_{dur,i,t+1})
    
    具体公式 (Eq. 14):
      Pot_{i,t} = 100 \cdot \Big[(1-\lambda_i) \cdot PPS_{i,t}
                  + \lambda_i \cdot \text{clip}\big(PPS_{i,t} + \frac{\Delta_i}{99}\big)\Big]
                  \cdot I_{dur,i,t}
    
    符号定义:
      - \lambda_i: 混合参数 (当前能力与潜力上限的权重)
      - \Delta_i: 成长潜力代理值
      - I_{dur,i,t}: 耐久性乘数 [0, 1]
      - clip(): 限制在 [0, 1] 范围内
    
    Args:
        player: 球员状态
        pps_next: 下一期 PPS_{i,t+1} (已更新)
        lambda_i: 混合参数 (Table 1 输入)
        delta_i: 成长潜力代理值 (Table 1 输入)
        i_dur_next: 耐久性乘数 I_{dur,i,t+1}
        
    Returns:
        Pot_{t+1}: 更新后的潜力
    """
    # Eq. 14: 论文公式 (使用归一化 PPS)
    pps_norm = pps_next / 100.0  # 归一化到 [0, 1]
    
    # 当前能力部分
    current_ability = (1 - lambda_i) * pps_norm
    
    # 潜力上限部分: clip(PPS + Delta/99) 限制在 [0, 1]
    potential_ceiling = lambda_i * np.clip(pps_norm + delta_i / 99, 0.0, 1.0)
    
    # 综合计算: 归一化到 [0.5, 1.5] 倍数范围
    # 公式: Pot_{i,t+1} = 0.5 + 1.0 * (...) * I_dur
    # 这确保输出在 [0.5, 1.5] 范围内
    normalized_pot = (current_ability + potential_ceiling) * i_dur_next
    new_pot = 0.5 + 1.0 * normalized_pot  # 映射到 [0.5, 1.5]
    
    return float(np.clip(new_pot, 0.5, 1.5))

# @formula: Eq.11 - Durability Transition
# @var: Dur_{i,t+1} (float) - 球员耐久度更新值
def update_durability(
    player: PlayerState,
    injury_event: bool = False,
    *,
    dur_update_func: Optional[callable] = None,
) -> float:
    """
    耐久性更新 (Eq. 11) - 修复 I6
    
    LaTeX notation:
      Dur_{i,t+1} = \text{DurUpdate}(Dur_{i,t}, \text{InjuryEvents}_{i,t})
    
    符号定义:
      - Dur_{i,t}: 球员 i 在月 t 的耐久性
      - InjuryEvents_{i,t}: 场景驱动的伤病事件 (Table 1 输入或场景生成器)
      - DurUpdate(): 用户可插入的更新函数
    
    论文要求 (修复 I6):
      "伤病事件是场景驱动的随机变量"
      不使用固定的启发式参数
    
    Args:
        player: 球员状态
        injury_event: 场景伤病事件 InjuryEvents_{i,t} (外生输入)
        dur_update_func: 可选的自定义更新函数 (Table 1 提供)
        
    Returns:
        Dur_{t+1}: 更新后的耐久性
    """
    # 如果提供了自定义更新函数，使用它
    if dur_update_func is not None:
        return float(np.clip(dur_update_func(player.durability, injury_event), 0.0, 100.0))
    
    # 默认更新逻辑 (简化版本，应用 Table 1 参数覆盖)
    if injury_event:
        # 伤病发生: 耐久性下降 (幅度应从 Table 1 输入)
        new_dur = player.durability * 0.9  # 默认下降 10%
    else:
        # 无伤病: 耐久性续渐恢复 (恢复率应从 Table 1 输入)
        new_dur = min(player.durability * 1.02, 100.0)  # 默认恢复 2%
    
    return float(np.clip(new_dur, 0.0, 100.0))

# @formula: Eq.12 - Contract Term Transition
# @var: Rem_{i,t+1} (int) - 剩余合同月数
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
    # 减少剩余年限
    years_passed = months_passed / 12.0
    new_remaining = player.remaining_years - years_passed + extended_years
    
    return max(0, int(np.floor(new_remaining)))

# @formula: Policy - Salary Cap Projection
# @var: Cap_{t+1} (float) - 下一期工资帽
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
    scenario_delta_pps: Optional[Dict[str, float]] = None,
    delta_t_months: int = 1,
    interest_rate: float = 0.05,
) -> State:
    """
    完整状态更新 (Eq. 5-12 组合) - 修复 I6
    
    执行一个时间步的状态更新。
    
    论文要求 (修复 I6):
      - \Delta PPS_{i,t} 和 InjuryEvents_{i,t} 应为外生输入或场景驱动
      - 不使用启发式计算
    
    Args:
        state: 当前状态 S_t
        decision: 本期决策 x_t
        revenue: 本期收入
        cost: 本期成本
        games_won: 本期胜场
        games_lost: 本期负场
        roster_changed: 是否有阵容变动
        scenario_injuries: 场景伤病事件 {player_id: True/False} (外生输入)
        scenario_delta_pps: 场景 PPS 变化 {player_id: delta} (外生输入)
        delta_t_months: 时间步长（月）
        interest_rate: 债务利率
        
    Returns:
        State: 下一期状态 S_{t+1}
    """
    if scenario_injuries is None:
        scenario_injuries = {}
    if scenario_delta_pps is None:
        scenario_delta_pps = {}
    
    # 创建新状态（深拷贝）
    new_state = state.copy()
    
    # 更新时间
    new_state.t = state.t + delta_t_months
    
    # 更新财务 (Eq. 5-6)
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

    # 更新裁员死钱（按月递减）
    updated_dead_money = []
    for item in new_state.finance.dead_money:
        item.months_remaining = max(0, item.months_remaining - delta_t_months)
        if item.months_remaining > 0:
            updated_dead_money.append(item)
    new_state.finance.dead_money = updated_dead_money
    
    # 更新化学反应 (Eq. 7-8)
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
    
    # 更新赛季累计胜负场数
    new_state.chemistry.season_wins = state.chemistry.season_wins + games_won
    new_state.chemistry.season_losses = state.chemistry.season_losses + games_lost
    
    # 更新胜率
    total_games = games_won + games_lost
    if total_games > 0:
        # 滑动平均更新
        alpha = 0.3
        new_win_rate = games_won / total_games
        new_state.chemistry.win_rate_recent = (
            alpha * new_win_rate + (1 - alpha) * state.chemistry.win_rate_recent
        )
    
    # 更新市场饱和度 (基于赛季累计胜场)
    # 使用 performance.py 中的 compute_saturation 计算新的市场饱和度
    from src.models.performance import compute_saturation
    new_state.market.market_saturation = compute_saturation(wins=float(new_state.chemistry.season_wins))
    
    # 更新球迷满意度 (基于胜率)
    if total_games > 0:
        win_rate = games_won / total_games
        # 满意度受胜率影响，使用 sigmoid 转换
        satisfaction_delta = (win_rate - 0.5) * 0.1  # -0.05 到 +0.05
        new_state.market.fan_satisfaction = float(np.clip(
            state.market.fan_satisfaction + satisfaction_delta,
            0.0, 1.0
        ))
    
    # 更新球员属性 (Eq. 9-12) - 修复 I6: 使用外生输入
    for player_id, player in new_state.roster.items():
        # 伤病事件 (场景驱动)
        injury_event = scenario_injuries.get(player_id, False)
        
        # PPS 变化 (外生输入，非启发式)
        delta_pps = scenario_delta_pps.get(player_id, 0.0)
        
        # PPS 更新 (Eq. 9)
        new_pps = update_pps(
            player=player,
            delta_pps=delta_pps,
            injury_effect=5.0 if injury_event else 0.0,
        )
        
        # 耐久性更新 (Eq. 11) - 先于潜力计算
        new_durability = update_durability(
            player=player,
            injury_event=injury_event,
        )
        
        # 耐久性乘数 I_{dur,i,t+1}
        i_dur_next = new_durability / 100.0
        
        # 潜力更新 (Eq. 10)
        new_potential = update_potential(
            player=player,
            pps_next=new_pps,
            i_dur_next=i_dur_next,
        )
        
        # 剩余年限更新 (Eq. 12) - FR-C05: 使用 extension_targets
        extension_targets = decision.contract.extension_targets or []
        extended_years = decision.contract.y_ext if player_id in extension_targets else 0
        new_remaining = update_remaining(
            player=player,
            months_passed=delta_t_months,
            extended_years=extended_years,
        )
        
        # 更新状态
        new_state.roster[player_id].pps = new_pps
        new_state.roster[player_id].potential = new_potential
        new_state.roster[player_id].durability = new_durability
        new_state.roster[player_id].remaining_years = new_remaining
        new_state.roster[player_id].is_injured = injury_event
        new_state.roster[player_id].injury_severity = 0.5 if injury_event else 0.0
    
    return new_state
