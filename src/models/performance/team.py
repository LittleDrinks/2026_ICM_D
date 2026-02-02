"""
球队整体绩效指标: Eq. 3, 15-17, 19, 22

论文章节: Section 3.2 (Performance Metrics - Team)

公式映射:
- Eq. 3: wins_from_strength() - 胜场映射 (T1 线性 / T3 Logistic)
- Eq. 15: compute_ts_raw() - 团队原始强度
- Eq. 16: compute_chemistry() - 化学反应系数
- Eq. 17: compute_injury_dro() - DRO 伤病系数
- Eq. 19: compute_staff_effect(), compute_ts_adj() - 教练效应与调整强度
- Eq. 22: compute_saturation() - 市场饱和度

Task 3 扩展:
- Logistic 胜率模型 (T3.tex Section 5.3)
- 扩军球队弱队假设 (Weak-Team Assumption)
"""

from typing import Dict, Optional, TYPE_CHECKING
import numpy as np

from src.core.state import PlayerState, ChemistryState
from src.core.params import ExpansionParameters

if TYPE_CHECKING:
    from src.scenarios.ambiguity import MomentAmbiguitySet

# Task 3: 导入扩军相关函数
from src.models.performance.expansion import (
    compute_expansion_opponent_strength,
    compute_win_prob_logistic,
)


# @formula: Eq.15 - Raw Team Strength
def compute_ts_raw(
    roster: Dict[str, PlayerState],
    expected_minutes: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算团队原始强度 (Eq. 15)
    
    论文公式: TS_raw,t = sum_i (E[Min_i,t] / 48) * PPS_i,t
    
    Args:
        roster: 阵容字典 {player_id: PlayerState}
        expected_minutes: 预期上场时间 {player_id: minutes_per_game}
        
    Returns:
        TS_raw: 团队原始强度
    """
    if not roster:
        return 0.0
    
    if expected_minutes is None:
        expected_minutes = {}
        sorted_players = sorted(
            roster.values(),
            key=lambda p: (p.salary, p.pps),
            reverse=True
        )
        minutes_allocation = [36, 34, 32, 30, 28, 24, 20, 16, 14, 12, 10, 8, 6, 4, 2]
        for i, player in enumerate(sorted_players):
            if i < len(minutes_allocation):
                expected_minutes[player.player_id] = minutes_allocation[i]
            else:
                expected_minutes[player.player_id] = 0
    
    ts_raw = 0.0
    for player_id, player in roster.items():
        minutes = expected_minutes.get(player_id, 20.0)
        weight = minutes / 48.0
        ts_raw += weight * player.pps
    
    return ts_raw


# @formula: Eq.16 - Chemistry Multiplier
def compute_chemistry(
    chemistry: ChemistryState,
    *,
    gamma_1: float = 0.02,
    gamma_2: float = 0.05,
) -> float:
    """
    计算化学反应系数 (Eq. 16)
    
    论文公式: C_chem,t = 1 + gamma_1 * Streak_t + gamma_2 * ln(DaysStable_t + e)
    
    Args:
        chemistry: 化学反应状态
        gamma_1: 连胜效应系数
        gamma_2: 稳定性效应系数
        
    Returns:
        C_chem: 化学反应系数
    """
    streak_effect = gamma_1 * chemistry.streak
    stability_effect = gamma_2 * np.log(chemistry.days_stable + np.e)
    c_chem = 1.0 + streak_effect + stability_effect
    
    return float(c_chem)


# @formula: Eq.17 - DRO Injury Multiplier
def compute_injury_dro(
    roster: Dict[str, PlayerState],
    scenario_injury_rates: Optional[Dict[str, float]] = None,
    *,
    kappa: float = 0.1,
    ambiguity_set: Optional['MomentAmbiguitySet'] = None,
) -> float:
    """
    计算 DRO 伤病系数 (Eq. 17, T018)
    
    DRO_inj = g(L_inj,t) = exp(-kappa * L_inj,t)
    
    Args:
        roster: 阵容字典
        scenario_injury_rates: 场景伤病概率 {player_id: rate}
        kappa: 衰减参数
        ambiguity_set: 矩基模糊集（可选，启用 DRO）
        
    Returns:
        DRO_inj: DRO 伤病乘数 (0, 1]
    """
    if not roster:
        return 1.0
    
    if scenario_injury_rates is None:
        scenario_injury_rates = {}
    
    total_loss = 0.0
    player_losses = []
    
    for player_id, player in roster.items():
        injury_rate = scenario_injury_rates.get(player_id, 0.1 if player.is_injured else 0.02)
        severity = player.injury_severity if player.is_injured else 0.3
        importance = player.pps / 100.0
        
        loss = injury_rate * severity * importance
        total_loss += loss
        player_losses.append(loss)
    
    if ambiguity_set is not None:
        try:
            def loss_function(xi):
                perturbed_losses = np.array(player_losses) * (1 + xi[:len(player_losses)])
                perturbed_total = np.sum(perturbed_losses)
                return np.exp(-kappa * perturbed_total)
            
            worst_exp, _, _ = ambiguity_set.worst_case_expectation(
                g=loss_function,
                n_samples=500,
                maximize=False,
            )
            return float(np.clip(worst_exp, 0.01, 1.0))
        except Exception:
            pass
    
    return float(np.exp(-kappa * total_loss))


# @formula: Eq.18-19 - Staff Effect Adjustment
def compute_staff_effect(
    *,
    coach_score: float = 1.0,
    win_rate_recent: float = 0.5,
    alpha_s: float = 0.1,
    e_staff: float = 10.0,
) -> float:
    """
    计算教练/员工效应 (Eq. 19)
    
    论文公式: E_effect,t = (CoachScore * WinRate_recent,t) + alpha_s * ln(E_staff,t)
    
    Args:
        coach_score: 教练评分
        win_rate_recent: 近期胜率 [0, 1]
        alpha_s: 员工效应系数
        e_staff: 员工支出 ($M)
        
    Returns:
        E_effect: 员工效应
    """
    coach_contribution = coach_score * win_rate_recent
    staff_contribution = alpha_s * np.log(max(e_staff, 0.1))
    e_effect = coach_contribution + staff_contribution
    
    return float(e_effect)


# @formula: Eq.19 - Adjusted Team Strength
def compute_ts_adj(
    ts_raw: float,
    chemistry: float,
    injury_dro: float,
    staff_effect: float,
) -> float:
    """
    计算调整后团队强度 (Eq. 19)
    
    TS_adj,t = TS_raw,t * Chem_t * DRO_inj,t * Staff_t
    """
    return ts_raw * chemistry * injury_dro * staff_effect


# @formula: Eq.3 - Wins Projection (T1 Linear) / T3 Logistic
def wins_from_strength(
    ts_adj: float,
    *,
    a0: float = 0.0,
    a1: float = 0.82,
    games_per_season: int = 82,
    expansion_params: Optional[ExpansionParameters] = None,
    current_year: int = 2026,
    base_opponent_strength: float = 0.5,
) -> float:
    """
    胜场映射 (Eq. 3 / T3 Logistic)
    
    Task 1 模式 (默认):
        Wins_t = a_0 + a_1 * TS_adj,t  (线性回归)
    
    Task 3 模式 (expansion_params.ENABLED=True):
        使用 Logistic 胜率模型 (T3.tex Section 5.3)
        p_win = σ(β0 + β1(TS_NYK - TS_opp_adj) + β2 * H)
        Wins = 82 * E[p_win]
        
        其中 TS_opp_adj 考虑扩军球队的弱队假设。
    
    Args:
        ts_adj: 调整后团队强度 TS_adj (normalized, ~0.4-0.8)
        a0: 胜场映射截距 (T1 mode)
        a1: 胜场映射斜率 (T1 mode)
        games_per_season: 赛季总场数
        expansion_params: 扩军参数 (Task 3)
        current_year: 当前年份 (用于计算扩军球队弱化系数)
        base_opponent_strength: 基准对手强度 (全联盟平均)
        
    Returns:
        wins: 预期胜场数 [0, 82]
    """
    # === Task 3: 扩军 Logistic 模型 ===
    if expansion_params is not None and expansion_params.ENABLED:
        # 1. 计算调整后的对手强度 (考虑扩军弱队)
        ts_opp_adj = compute_expansion_opponent_strength(
            base_opponent_strength, 
            current_year, 
            expansion_params
        )
        
        # 2. 使用 Logistic 模型计算胜率
        # 假设赛季一半主场 (41场)，一半客场 (41场)
        p_win_home = compute_win_prob_logistic(ts_adj, ts_opp_adj, is_home=True)
        p_win_away = compute_win_prob_logistic(ts_adj, ts_opp_adj, is_home=False)
        
        # 混合胜率: 50% 主场 + 50% 客场
        p_win = 0.5 * p_win_home + 0.5 * p_win_away
        
        wins = p_win * games_per_season
        return float(np.clip(wins, 0, games_per_season))
    
    # === Task 1 默认: 线性回归模型 ===
    wins = a0 + a1 * ts_adj
    return float(np.clip(wins, 0, games_per_season))


# @formula: Eq.22 - Market Saturation
def compute_saturation(
    wins: float,
    *,
    K: float = 1.0,
    r: float = 0.15,
    W_0: float = 41.0,
) -> float:
    """
    计算饱和度 S_sat (Eq. 22)
    
    论文公式: S_sat(Wins_t) = K / (1 + exp(-r * (Wins_t - W_0)))
    
    Args:
        wins: 胜场数
        K: 最大饱和度
        r: 斜率参数
        W_0: 中点参数
        
    Returns:
        S_sat: 饱和度 [0, K]
    """
    s_sat = K / (1 + np.exp(-r * (wins - W_0)))
    return float(s_sat)


# @formula: Eq.2 - Competitiveness Floor
def compute_competitiveness(
    wins: float,
    *,
    K: float = 1.0,
    r: float = 0.15,
    W_0: float = 41.0,
    S_min: float = 0.48,
) -> float:
    """
    计算竞争力得分 (用于约束 S_sat >= S_min)
    
    Args:
        wins: 胜场数
        K: 最大饱和度
        r: 斜率参数
        W_0: 中点参数
        S_min: 最低竞争力要求
        
    Returns:
        S_sat: 饱和度得分 [0, 1]
    """
    return compute_saturation(wins, K=K, r=r, W_0=W_0)
