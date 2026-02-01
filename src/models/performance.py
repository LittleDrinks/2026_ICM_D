"""
绩效模型: Eq. 3, 13-17, 19

论文章节: Section 3.2 (Performance Metrics)

公式映射:
- Eq. 3: wins_from_strength() - 胜场映射
- Eq. 13: compute_pps() - Player Performance Score
- Eq. 14: compute_potential() - 潜力系数
- Eq. 15: compute_ts_raw() - 团队原始强度
- Eq. 16: compute_chemistry() - 化学反应系数
- Eq. 17: compute_injury_dro() - DRO 伤病系数
- Eq. 19: compute_staff_effect(), compute_ts_adj() - 教练效应与调整强度
"""

from typing import Dict, List, Optional
import numpy as np

from src.core.state import State, PlayerState, ChemistryState
from src.core.types import Decision

# @formula: Eq.13 - Player Performance Score (PPS)
# @var: PPS_{i,t} (float) - 球员 i 在 t 期的表现得分
def compute_pps(
    player: PlayerState,
    *,
    attributes: Optional[Dict[str, float]] = None,
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算 Player Performance Score (Eq. 13)
    
    论文公式: PPS_i,t = w_O * O_i,t + w_I * I_i,t + w_P * P_i,t + w_D * D_i,t
                      + w_R * R_i,t + w_A * A_i,t + w_B * B_i,t
    
    其中:
        O = Offensive rating (进攻评分)
        I = Impact rating (影响力评分)
        P = Playmaking rating (组织评分)
        D = Defensive rating (防守评分)
        R = Rebounding rating (篮板评分)
        A = Athleticism rating (运动能力评分)
        B = Brand/popularity rating (品牌/人气评分)
    
    Args:
        player: 球员状态
        attributes: 7 个属性值 {O, I, P, D, R, A, B}，默认从 player 属性推断
        weights: 7 个权重 {w_O, w_I, w_P, w_D, w_R, w_A, w_B}
        
    Returns:
        PPS: Player Performance Score [0, 100]
    """
    # 默认权重（可通过 Table 1 输入覆盖）
    if weights is None:
        weights = {
            'w_O': 0.20,  # 进攻
            'w_I': 0.15,  # 影响力
            'w_P': 0.15,  # 组织
            'w_D': 0.15,  # 防守
            'w_R': 0.10,  # 篮板
            'w_A': 0.10,  # 运动能力
            'w_B': 0.15,  # 品牌
        }
    
    # 默认属性（从 player 状态推断或使用默认值）
    if attributes is None:
        # 使用 player.pps 作为基础，生成合理的属性分布
        base = player.pps
        attributes = {
            'O': base * 1.0,
            'I': base * 0.9,
            'P': base * 0.85,
            'D': base * 0.8,
            'R': base * 0.75,
            'A': max(50, 100 - player.age * 1.5),  # 年龄影响运动能力
            'B': base * 0.7 + player.experience * 2,  # 经验增加品牌价值
        }
    
    # Eq. 13: 加权求和
    pps = (
        weights['w_O'] * attributes.get('O', 50) +
        weights['w_I'] * attributes.get('I', 50) +
        weights['w_P'] * attributes.get('P', 50) +
        weights['w_D'] * attributes.get('D', 50) +
        weights['w_R'] * attributes.get('R', 50) +
        weights['w_A'] * attributes.get('A', 50) +
        weights['w_B'] * attributes.get('B', 50)
    )
    
    # 限制范围 [0, 100]
    return float(np.clip(pps, 0.0, 100.0))

# @formula: Eq.14 - Potential Projection
# @var: Pot_{i,t} (float) - 球员 i 在 t 期的潜力值
def compute_potential(
    pps: float,
    *,
    lambda_i: float = 0.3,
    delta_i: float = 10.0,
    i_dur: float = 1.0,
    pps_max: float = 100.0,
) -> float:
    """
    计算潜力系数 (Eq. 14)
    
    论文公式: Pot_i,t = 100 * [(1 - lambda_i) * PPS_i,t 
                              + lambda_i * clip(PPS_i,t + Delta_i / 99)] * I_dur,i,t
    
    注意：论文公式期望 PPS 是归一化的 [0, 1]，而我们的 PPS 是 [0, 100]。
    因此内部先归一化再应用公式。
    
    其中:
        lambda_i: 混合参数，控制当前能力与潜力上限的权重 [0, 1]
        Delta_i: 成长潜力代理值（通常 < 100）
        I_dur,i,t: 耐久性乘数，从 Dur 计算 [0, 1]
        clip(): 限制函数，保证值在 [0, 1] 范围内
    
    Args:
        pps: 当前 PPS 值 [0, 100]
        lambda_i: 混合参数 (Table 1 输入)
        delta_i: 成长潜力代理值 (Table 1 输入)
        i_dur: 耐久性乘数 I_dur,i,t [0, 1]
        pps_max: PPS 最大值（用于归一化）
        
    Returns:
        Pot: 潜力值 [0, 150]
    """
    # 归一化 PPS 到 [0, 1]
    pps_norm = pps / pps_max
    
    # Eq. 14: 论文公式（使用归一化的 PPS）
    # 当前能力部分
    current_ability = (1 - lambda_i) * pps_norm
    
    # 潜力上限部分：clip(PPS + Delta/99) 限制在 [0, 1]
    potential_ceiling = lambda_i * np.clip(pps_norm + delta_i / 99, 0.0, 1.0)
    
    # 综合计算：100 * (...) * I_dur
    pot = 100 * (current_ability + potential_ceiling) * i_dur
    
    # 限制最终范围 [0, 150]（允许超过 100 因为成长潜力）
    return float(np.clip(pot, 0.0, 150.0))

# @formula: Eq.15 - Raw Team Strength
# @var: TS_{raw,t} (float) - 第 t 期原始球队实力
def compute_ts_raw(
    roster: Dict[str, PlayerState],
    expected_minutes: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算团队原始强度 (Eq. 15)
    
    论文公式: TS_raw,t = sum_i (E[Min_i,t] / 48) * PPS_i,t
    
    其中:
        E[Min_i,t]: 球员 i 在月份 t 的预期上场时间（分钟/场）
        48: 每场比赛总时间（分钟）
        PPS_i,t: 球员绩效评分
    
    Args:
        roster: 阵容字典 {player_id: PlayerState}
        expected_minutes: 预期上场时间 {player_id: minutes_per_game}
                         如果未提供，使用基于薪资/经验的默认估计
        
    Returns:
        TS_raw: 团队原始强度（加权 PPS 总和）
    """
    if not roster:
        return 0.0
    
    # 默认预期上场时间估计
    if expected_minutes is None:
        expected_minutes = {}
        # 按薪资排序，高薪球员获得更多上场时间
        sorted_players = sorted(
            roster.values(),
            key=lambda p: (p.salary, p.pps),
            reverse=True
        )
        # 分配上场时间：主力 ~32-36 分钟，轮换 ~18-28 分钟，替补 ~8-15 分钟
        minutes_allocation = [36, 34, 32, 30, 28, 24, 20, 16, 14, 12, 10, 8, 6, 4, 2]
        for i, player in enumerate(sorted_players):
            if i < len(minutes_allocation):
                expected_minutes[player.player_id] = minutes_allocation[i]
            else:
                expected_minutes[player.player_id] = 0
    
    # Eq. 15: 分钟加权 PPS 求和
    ts_raw = 0.0
    for player_id, player in roster.items():
        minutes = expected_minutes.get(player_id, 20.0)  # 默认 20 分钟
        weight = minutes / 48.0  # 归一化到 [0, 1]
        ts_raw += weight * player.pps
    
    return ts_raw

# @formula: Eq.16 - Chemistry Multiplier
# @var: C_{chem,t} (float) - 第 t 期化学反应系数
def compute_chemistry(
    chemistry: ChemistryState,
    *,
    gamma_1: float = 0.02,
    gamma_2: float = 0.05,
) -> float:
    """
    计算化学反应系数 (Eq. 16)
    
    论文公式: C_chem,t = 1 + gamma_1 * Streak_t + gamma_2 * ln(DaysStable_t + e)
    
    其中:
        gamma_1: 连胜/连败效应系数 (Table 1 输入)
        gamma_2: 阵容稳定效应系数 (Table 1 输入)
        Streak_t: 当前连胜(+)或连败(-)
        DaysStable_t: 阵容稳定天数
        e: 自然常数 (≈2.718)，避免 ln(0)
    
    Args:
        chemistry: 化学反应状态
        gamma_1: 连胜效应系数
        gamma_2: 稳定性效应系数
        
    Returns:
        C_chem: 化学反应系数
    """
    # Eq. 16: 论文公式
    # 连胜/连败效应
    streak_effect = gamma_1 * chemistry.streak
    
    # 稳定性效应（使用自然对数，+e 避免 ln(0)）
    stability_effect = gamma_2 * np.log(chemistry.days_stable + np.e)
    
    # 综合化学反应系数
    c_chem = 1.0 + streak_effect + stability_effect
    
    # 返回结果（不做硬限制，让模型自然调节）
    return float(c_chem)

# @formula: Eq.17 - DRO Injury Multiplier
# @var: I_{inj,t}^{DRO} (float) - 第 t 期鲁棒伤病乘数
def compute_injury_dro(
    roster: Dict[str, PlayerState],
    scenario_injury_rates: Optional[Dict[str, float]] = None,
    *,
    kappa: float = 0.1,
    ambiguity_set: Optional['MomentAmbiguitySet'] = None,
) -> float:
    """
    计算 DRO 伤病系数 (Eq. 17, T018)
    
    L_inj,t = sum_i (injury_rate_i * injury_severity_i * importance_i)
    DRO_inj = g(L_inj,t) = exp(-kappa * L_inj,t)
    
    当提供 ambiguity_set 时，使用 DRO 最坏情况期望：
    DRO_inj = E^*[g(L_inj,t)] = min_{P ∈ P_t} E_P[exp(-kappa * L_inj,t)]
    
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
    
    # 计算基础伤病损失
    total_loss = 0.0
    player_losses = []
    
    for player_id, player in roster.items():
        # 伤病概率（来自场景或当前状态）
        injury_rate = scenario_injury_rates.get(player_id, 0.1 if player.is_injured else 0.02)
        
        # 伤病严重程度
        severity = player.injury_severity if player.is_injured else 0.3
        
        # 重要性（基于薪资/PPS）
        importance = player.pps / 100.0
        
        loss = injury_rate * severity * importance
        total_loss += loss
        player_losses.append(loss)
    
    # 如果提供模糊集，使用 DRO 最坏情况 (T018)
    if ambiguity_set is not None:
        try:
            # 定义损失函数: g(ξ) = exp(-kappa * L(ξ))
            def loss_function(xi):
                perturbed_losses = np.array(player_losses) * (1 + xi[:len(player_losses)])
                perturbed_total = np.sum(perturbed_losses)
                return np.exp(-kappa * perturbed_total)
            
            # 计算最坏情况期望
            worst_exp, _, _ = ambiguity_set.worst_case_expectation(
                g=loss_function,
                n_samples=500,
                maximize=False,
            )
            return float(np.clip(worst_exp, 0.01, 1.0))
        except Exception:
            pass
    
    # g(L) = exp(-kappa * L)
    return float(np.exp(-kappa * total_loss))

# @formula: Eq.18-19 - Staff Effect Adjustment
# @var: E_{effect,t} (float) - 第 t 期教练组效应乘数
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
    
    其中:
        CoachScore: 教练评分 (Table 1 输入)
        WinRate_recent,t: 近期胜率，属于状态 S_t
        alpha_s: 员工效应系数 (Table 1 输入)
        E_staff,t: 员工支出，是决策变量
    
    Args:
        coach_score: 教练评分
        win_rate_recent: 近期胜率 [0, 1]
        alpha_s: 员工效应系数
        e_staff: 员工支出 ($M)，决策变量
        
    Returns:
        E_effect: 员工效应
    """
    # Eq. 19: 论文公式
    # 教练贡献（教练质量 × 近期胜率）
    coach_contribution = coach_score * win_rate_recent
    
    # 员工支出贡献（对数效应，边际递减）
    # 确保 e_staff > 0 避免 ln(0)
    staff_contribution = alpha_s * np.log(max(e_staff, 0.1))
    
    # 综合员工效应
    e_effect = coach_contribution + staff_contribution
    
    return float(e_effect)

# @formula: Eq.19 - Adjusted Team Strength
# @var: TS_{adj,t} (float) - 第 t 期调整后球队实力
def compute_ts_adj(
    ts_raw: float,
    chemistry: float,
    injury_dro: float,
    staff_effect: float,
) -> float:
    """
    计算调整后团队强度 (Eq. 19)
    
    TS_adj,t = TS_raw,t * Chem_t * DRO_inj,t * Staff_t
    
    Args:
        ts_raw: 团队原始强度 (Eq. 15)
        chemistry: 化学反应系数 (Eq. 16)
        injury_dro: DRO 伤病系数 (Eq. 17)
        staff_effect: 员工效应乘数 (Eq. 19 部分)
        
    Returns:
        TS_adj: 调整后团队强度
    """
    return ts_raw * chemistry * injury_dro * staff_effect

# @formula: Eq.3 - Wins Projection
# @var: Wins_t (float) - 第 t 期预期胜场
def wins_from_strength(
    ts_adj: float,
    *,
    a0: float = 0.0,
    a1: float = 0.82,
    games_per_season: int = 82,
) -> float:
    """
    胜场映射 (Eq. 3)
    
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

# @formula: Eq.22 - Market Saturation
# @var: S_{sat}(Wins_t) (float) - 市场饱和度
def compute_saturation(
    wins: float,
    *,
    K: float = 1.0,
    r: float = 0.15,
    W_0: float = 41.0,
) -> float:
    """
    计算饱和度 S_sat (Eq. 饱和度)
    
    论文公式: S_sat(Wins_t) = K / (1 + exp(-r * (Wins_t - W_0)))
    
    这是一个 logistic 函数，将胜场数映射到饱和度 [0, K]。
    
    其中:
        K: 最大饱和度 (通常为 1.0)
        r: logistic 曲线斜率
        W_0: 中点胜场数 (41 场 = 0.5 胜率)
    
    Args:
        wins: 胜场数
        K: 最大饱和度
        r: 斜率参数
        W_0: 中点参数
        
    Returns:
        S_sat: 饱和度 [0, K]
    """
    # Eq. 饱和度: logistic 函数
    s_sat = K / (1 + np.exp(-r * (wins - W_0)))
    return float(s_sat)

# @formula: Eq.2 - Competitiveness Floor
# @var: S_{sat}(Wins_t) (float) - 竞争力饱和度检查值
def compute_competitiveness(
    wins: float,
    *,
    K: float = 1.0,
    r: float = 0.15,
    W_0: float = 41.0,
    S_min: float = 0.48,
) -> float:
    """
    计算竞争力得分并检查约束 (用于约束 S_sat >= S_min)
    
    论文要求: S_sat(Wins_t) >= S_min = 0.48，对 t = 0, ..., T_0-1
    
    Args:
        wins: 胜场数
        K: 最大饱和度
        r: 斜率参数
        W_0: 中点参数
        S_min: 最低竞争力要求 (固定: 0.48)
        
    Returns:
        S_sat: 饱和度得分 [0, 1]
    """
    return compute_saturation(wins, K=K, r=r, W_0=W_0)
