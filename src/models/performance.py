"""
绩效模型: Eq. 1-7

论文章节: Section 3.1 (Performance Metrics)

公式映射:
- Eq. 1: wins_from_strength() - 胜场映射
- Eq. 2: compute_pps() - Player Performance Score
- Eq. 3: compute_potential() - 潜力系数
- Eq. 4: compute_ts_raw() - 团队原始强度
- Eq. 5: compute_chemistry() - 化学反应系数
- Eq. 6: compute_injury_dro() - DRO 伤病系数
- Eq. 7: compute_staff_effect(), compute_ts_adj() - 教练效应与调整强度
"""

from typing import Dict, List, Optional
import numpy as np

from src.core.state import State, PlayerState, ChemistryState
from src.core.types import Decision


def compute_pps(
    player: PlayerState,
    *,
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算 Player Performance Score (Eq. 2)
    
    PPS_i = f_pps(age, experience, stats, ...)
    
    # 可修改：占位符实现
    # 默认使用简化公式，基于年龄和经验
    
    Args:
        player: 球员状态
        weights: 权重参数（可选）
        
    Returns:
        PPS: Player Performance Score [0, 100]
    """
    if weights is None:
        weights = {
            'base': 50.0,
            'age_peak': 27.0,
            'age_decay': 0.5,
            'exp_bonus': 2.0,
            'exp_cap': 10,
        }
    
    # 基础值
    base = weights['base']
    
    # 年龄效应：27 岁达到巅峰，之后衰减
    age_effect = -weights['age_decay'] * (player.age - weights['age_peak']) ** 2
    
    # 经验加成：前 10 年经验有加成
    exp_effect = weights['exp_bonus'] * min(player.experience, weights['exp_cap'])
    
    # 综合计算
    pps = base + age_effect + exp_effect
    
    # 限制范围 [0, 100]
    return float(np.clip(pps, 0.0, 100.0))


def compute_potential(
    player: PlayerState,
    *,
    age_threshold: int = 25,
    decay_rate: float = 0.02,
) -> float:
    """
    计算潜力系数 (Eq. 3)
    
    Pot_i = f_pot(age, development_curve, ...)
    
    # 可修改：占位符实现
    # 年轻球员潜力高，年龄增长后潜力下降
    
    Args:
        player: 球员状态
        age_threshold: 潜力开始下降的年龄阈值
        decay_rate: 潜力衰减率
        
    Returns:
        Pot: 潜力系数 [0.5, 1.5]
    """
    if player.age <= age_threshold:
        # 年轻球员：潜力较高
        pot = 1.2 + 0.1 * (age_threshold - player.age) / age_threshold
    else:
        # 年长球员：潜力衰减
        years_over = player.age - age_threshold
        pot = 1.0 - decay_rate * years_over
    
    # 限制范围 [0.5, 1.5]
    return float(np.clip(pot, 0.5, 1.5))


def compute_ts_raw(
    roster: Dict[str, PlayerState],
    *,
    position_weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算团队原始强度 (Eq. 4)
    
    TS_raw,t = sum_i (w_pos_i * PPS_i * Pot_i) / N_roster
    
    Args:
        roster: 阵容字典 {player_id: PlayerState}
        position_weights: 位置权重（可选）
        
    Returns:
        TS_raw: 团队原始强度 [0, 150]
    """
    if not roster:
        return 0.0
    
    if position_weights is None:
        # 默认各位置等权重
        position_weights = {
            'PG': 1.0,
            'SG': 1.0,
            'SF': 1.0,
            'PF': 1.0,
            'C': 1.0,
        }
    
    total_weighted_score = 0.0
    total_weight = 0.0
    
    for player in roster.values():
        pos_name = player.position.name
        w = position_weights.get(pos_name, 1.0)
        score = player.pps * player.potential
        total_weighted_score += w * score
        total_weight += w
    
    if total_weight == 0:
        return 0.0
    
    return total_weighted_score / total_weight


def compute_chemistry(
    chemistry: ChemistryState,
    *,
    base: float = 1.0,
    streak_coef: float = 0.05,
    stability_coef: float = 0.02,
    max_streak_effect: float = 0.3,
    stability_half_life: int = 30,
) -> float:
    """
    计算化学反应系数 (Eq. 5)
    
    Chem_t = f_chem(Streak_t, DaysStable_t, roster_changes, ...)
    
    # 可修改：占位符实现
    # 连胜增加化学反应，阵容稳定也增加
    
    Args:
        chemistry: 化学反应状态
        base: 基础系数
        streak_coef: 连胜增益系数
        stability_coef: 稳定性增益系数
        max_streak_effect: 最大连胜效应
        stability_half_life: 稳定性半衰期（天）
        
    Returns:
        Chem: 化学反应系数 [0.5, 1.5]
    """
    # 连胜/连败效应（限制最大值）
    streak_effect = np.clip(
        streak_coef * chemistry.streak,
        -max_streak_effect,
        max_streak_effect
    )
    
    # 稳定性效应（指数增长，半衰期为 stability_half_life 天）
    stability_effect = stability_coef * (1 - np.exp(-chemistry.days_stable / stability_half_life))
    
    # 交易惩罚
    trade_penalty = 0.05 * chemistry.roster_changes
    
    chem = base + streak_effect + stability_effect - trade_penalty
    
    # 限制范围 [0.5, 1.5]
    return float(np.clip(chem, 0.5, 1.5))


def compute_injury_dro(
    roster: Dict[str, PlayerState],
    scenario_injury_rates: Optional[Dict[str, float]] = None,
    *,
    kappa: float = 0.1,
) -> float:
    """
    计算 DRO 伤病系数 (Eq. 6)
    
    L_inj,t = sum_i (injury_rate_i * injury_severity_i * importance_i)
    DRO_inj = g(L_inj,t) = exp(-kappa * L_inj,t)
    
    # 可修改：占位符实现
    # 使用指数衰减模型
    
    Args:
        roster: 阵容字典
        scenario_injury_rates: 场景伤病概率 {player_id: rate}
        kappa: 衰减参数
        
    Returns:
        DRO_inj: DRO 伤病乘数 (0, 1]
    """
    if not roster:
        return 1.0
    
    if scenario_injury_rates is None:
        scenario_injury_rates = {}
    
    total_loss = 0.0
    
    for player_id, player in roster.items():
        # 伤病概率（来自场景或当前状态）
        injury_rate = scenario_injury_rates.get(player_id, 0.1 if player.is_injured else 0.02)
        
        # 伤病严重程度
        severity = player.injury_severity if player.is_injured else 0.3
        
        # 重要性（基于薪资/PPS）
        importance = player.pps / 100.0
        
        total_loss += injury_rate * severity * importance
    
    # g(L) = exp(-kappa * L)
    return float(np.exp(-kappa * total_loss))


def compute_staff_effect(
    *,
    coach_quality: float = 1.0,
    staff_quality: float = 1.0,
) -> float:
    """
    计算教练/员工效应 (Eq. 7 的一部分)
    
    Staff_t = f_staff(coach_quality, staff_quality, ...)
    
    # 可修改：占位符实现
    # 简单线性组合
    
    Args:
        coach_quality: 教练质量 [0.5, 1.5]
        staff_quality: 员工质量 [0.5, 1.5]
        
    Returns:
        Staff: 员工效应乘数 [0.5, 1.5]
    """
    staff = 0.7 * coach_quality + 0.3 * staff_quality
    return float(np.clip(staff, 0.5, 1.5))


def compute_ts_adj(
    ts_raw: float,
    chemistry: float,
    injury_dro: float,
    staff_effect: float,
) -> float:
    """
    计算调整后团队强度 (Eq. 7)
    
    TS_adj,t = TS_raw,t * Chem_t * DRO_inj,t * Staff_t
    
    Args:
        ts_raw: 团队原始强度 (Eq. 4)
        chemistry: 化学反应系数 (Eq. 5)
        injury_dro: DRO 伤病系数 (Eq. 6)
        staff_effect: 员工效应乘数 (Eq. 7 部分)
        
    Returns:
        TS_adj: 调整后团队强度
    """
    return ts_raw * chemistry * injury_dro * staff_effect


def wins_from_strength(
    ts_adj: float,
    *,
    a0: float = 0.0,
    a1: float = 0.82,
    games_per_season: int = 82,
) -> float:
    """
    胜场映射 (Eq. 1)
    
    Wins_t = a_0 + a_1 * TS_adj,t
    
    Args:
        ts_adj: 调整后团队强度
        a0: 截距参数
        a1: 斜率参数
        games_per_season: 赛季比赛场次
        
    Returns:
        Wins: 预期胜场数 [0, games_per_season]
    """
    wins = a0 + a1 * ts_adj
    return float(np.clip(wins, 0, games_per_season))


def compute_competitiveness(
    ts_adj: float,
    league_avg_ts: float = 50.0,
) -> float:
    """
    计算竞争力得分 S_t (用于约束 S_t >= S_min)
    
    S_t = TS_adj,t / (TS_adj,t + league_avg_ts)
    
    # 可修改：占位符实现
    # 使用相对强度模型
    
    Args:
        ts_adj: 调整后团队强度
        league_avg_ts: 联盟平均强度
        
    Returns:
        S: 竞争力得分 [0, 1]
    """
    if ts_adj + league_avg_ts == 0:
        return 0.5
    return ts_adj / (ts_adj + league_avg_ts)
