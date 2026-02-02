"""
Task 3: Expansion Shock - Financial Module

Contains logic for:
1. Operational, Staff, Venue cost adjustments (Density, Travel)
2. Revenue adjustments (Dilution, Density, Saturation sensitivity)
3. Three expansion scenarios (BOS/NYC/MIN) with distinct parameters

Reference: T3.tex
"""

from dataclasses import dataclass
from typing import Dict
from src.core.params import ExpansionParameters
import numpy as np


@dataclass
class ExpansionScenario:
    """
    单个扩军场景的具体参数
    
    论文要求三个场景:
    - BOS: Boston 迁移到 Seattle/Vegas
    - NYC: NYC 共址（新球队进驻纽约区域）
    - MIN: Minnesota 转至东部分区
    """
    name: str                    # 场景名称
    description: str             # 场景描述
    delta_dist_km: float         # 差旅距离变化 (km/年)
    n_near_base: int             # 基线附近竞争球队数 (800km 半径)
    n_near_new: int              # 扩军后附近竞争球队数
    schedule_strength_adj: float # 日程强度调整 (对手强度修正)


# =============================================================================
# T3 论文要求的三个扩军场景
# =============================================================================
EXPANSION_SCENARIOS: Dict[str, ExpansionScenario] = {
    'BOS': ExpansionScenario(
        name='BOS',
        description='Boston 迁移至 Seattle (对 NYK 影响最小)',
        delta_dist_km=8000.0,      # 西部球队客场之旅
        n_near_base=5,             # 纽约区域基线: BOS/PHI/BKN/NJN/Knicks
        n_near_new=5,              # 无新球队进入 (Seattle/Vegas 都在西部)
        schedule_strength_adj=-0.02,  # 对手略弱 (西部客场变远但换来弱队)
    ),
    'NYC': ExpansionScenario(
        name='NYC',
        description='Vegas/Seattle 共址 NYC 区域 (竞争密度最高)',
        delta_dist_km=4000.0,      # 差旅变化较小
        n_near_base=5,             # 纽约区域基线
        n_near_new=6,              # 假设一支新队进入东部 (最坏情况)
        schedule_strength_adj=0.00,  # 日程强度不变
    ),
    'MIN': ExpansionScenario(
        name='MIN',
        description='Minnesota 转至东部分区 (日程结构变化)',
        delta_dist_km=10000.0,     # MIN 变为同分区对手，增加中西部差旅
        n_near_base=5,             # 纽约区域基线
        n_near_new=5,              # 附近竞争不变
        schedule_strength_adj=0.03,  # 增加同分区强队
    ),
}


def get_expansion_context_for_scenario(
    scenario_name: str,
    params: ExpansionParameters,
    current_year: int = 2026,
) -> Dict[str, float]:
    """
    根据场景名称生成完整的扩军上下文
    
    Args:
        scenario_name: 'BOS', 'NYC', 或 'MIN'
        params: 扩军参数
        current_year: 当前年份 (用于 delta_y 计算)
        
    Returns:
        Dict: 完整的扩军上下文
    """
    if scenario_name not in EXPANSION_SCENARIOS:
        # 默认场景
        scenario = ExpansionScenario(
            name='DEFAULT',
            description='默认扩军场景',
            delta_dist_km=12000.0,
            n_near_base=5,
            n_near_new=5,
            schedule_strength_adj=0.0,
        )
    else:
        scenario = EXPANSION_SCENARIOS[scenario_name]
    
    # 计算竞争密度乘数 phi_comp
    phi_comp = compute_competition_density_multiplier(
        n_near_base=scenario.n_near_base,
        n_near_scenario=scenario.n_near_new,
        params=params,
    )
    
    return {
        'scenario': scenario.name,
        'description': scenario.description,
        'delta_dist_km': scenario.delta_dist_km,
        'n_near_old': scenario.n_near_base,
        'n_near_new': scenario.n_near_new,
        'phi_comp': phi_comp,
        'schedule_strength_adj': scenario.schedule_strength_adj,
        'current_year': current_year,
        'n_current': params.N_0 + params.NEW_TEAMS_COUNT,
    }

def compute_travel_cost_increase(
    base_dist_km: float,
    scenario_dist_km: float,
    params: ExpansionParameters
) -> float:
    """
    Compute increase in travel costs.
    
    Cost_travel = c_D * (D(C) - D_0)
    """
    if not params.ENABLED:
        return 0.0
    
    delta_dist_k = (scenario_dist_km - base_dist_km) / 1000.0
    return params.CD_TRAVEL * delta_dist_k

def compute_competition_density_multiplier(
    n_near_base: int,
    n_near_scenario: int,
    params: ExpansionParameters
) -> float:
    """
    Compute competition density multiplier Phi^comp.
    
    Phi^comp = 1 + lambda_comp * (N_near(C) - N_near_0) / N_near_0
    """
    if not params.ENABLED or n_near_base == 0:
        return 1.0
        
    growth = (n_near_scenario - n_near_base) / n_near_base
    return 1.0 + params.LAMBDA_COMP * growth

def apply_revenue_adjustments(
    base_revenues: dict,
    phi_comp: float,
    delta_sat: float,
    n_current: int,
    params: ExpansionParameters
) -> dict:
    """
    Apply T3 revenue formulas to base revenues.
    
    Args:
        base_revenues: { 'national_tv': ..., 'rsn': ..., 'streaming': ..., 'gate': ..., 'merch': ..., 'spon': ... }
        phi_comp: Competition density multiplier
        delta_sat: Change in saturation (Sat_t - Sat_0)??? No, it says Delta S_sat, implicitly S_sat itself if baseline is 0? 
                   T3 says "1 + xi * Delta S_sat". Assuming S_sat IS the delta or effect. 
                   Actually spec says "1 + xi * Delta S_sat". 
                   Let's assume the input is just S_sat from win calc, and baseline S_sat is parameter or previous?
                   Equation usually implies modulation of BASE.
                   
                   Let's re-read T3: 
                   Gate = Gate0 * (1 + xi * Delta S_sat) * (1 - psi * (Phi - 1))
                   Where Delta S_sat might be S_sat(Current) - S_sat(Base)? 
                   Or does it mean S_sat factor itself?
                   
                   Wait, logic: "S_sat(Wins)" is a function [0,1].
                   If `Delta S_sat` is used, it implies deviation from some norm.
                   However, standard revenue model `Gate = Base * S_sat * ...`.
                   T3 says `Gate = Gate0 * (1 + xi * Delta S_sat)`.
                   If Gate0 ALREADY includes S_sat in the standard model (Eq 23: Gate = Base * Sat...),
                   then this is double counting if we are not careful.
                   
                   Standard Model (Eq 23): Gate_t = base * sat * ...
                   Expansion Model (T3): Gate_t = Gate^0_t * (...)
                   
                   So Gate^0_t is the Standard Model result.
                   And we apply multipliers.
                   But what is "Delta S_sat"?
                   Using `S_sat` itself as the factor makes sense if we want to accentuate win-sensitivity.
                   T3 says "xi * Delta S_sat".
                   Perhaps it means `S_sat_expansion - S_sat_baseline`?
                   But we only satisfy ONE model.
                   
                   Let's assume Delta S_sat = S_sat_current - S_sat_average (~0.5?).
                   Or maybe simply `S_sat` (the saturation score).
                   
                   Re-reading T3 snippet: "1 + xi_gate * Delta S_sat". 
                   Context: "Strategy shifts... toward protected assets... under higher competition."
                   
                   Let's look at the formula: `TV_rsn = TV_rsn0 * (1 + xi * Delta S_sat - psi * (Phi - 1))`.
                   If I win MORE, RSN goes up.
                   So Delta S_sat is likely `S_sat(W) - S_sat(W_avg)`.
                   I will assume W_avg -> S_sat ~ 0.5.
                   
    """
    if not params.ENABLED:
        return base_revenues
        
    # Dilution for National TV
    # T3: TV_nat = TV_nat0 * (1 + xi * (N - N0)/N0)
    # But wait, expansion logic says share DROPS.
    # If xi=0.06 and (N-N0)/N0 = 2/30 = 0.066. 1.06 vs 1.066 growth.
    # The PER TEAM share is Total / N.
    # TV_nat0 is likely PER TEAM.
    # If Total Pot T0 becomes T1 = T0 * (1.06).
    # New Per Team = T1 / 32 = T0 * 1.06 / 32.
    # Old Per Team = T0 / 30.
    # Ratio = (1.06 / 32) / (1 / 30) = 1.06 * 30 / 32 = 1.06 * 0.9375 = 0.99375.
    # So it is slightly diluted.
    # Formula in T3: TV_nat = TV_nat0 * (1 + xi_nat * (N - N0)/N0).
    # This formula APPLIES TO THE TEAM REVENUE directly.
    # Wait, if xi is positive, revenue INCREASES?
    # "Diluted national TV share": If the formula results in > 1, it increases.
    # Let's check the spec clarification: "The total revenue pot remains fixed (or grows slower than N)".
    # If the formula in T3 `TV_nat = TV_nat0 * (1 + ...)` is for the TEAM share, then 1 + positive means increase.
    # THAT CONTRADICTS DILUTION.
    # Unless `(N - N0)/N0` is interpreted differently or `xi` is negative?
    # T3.tex says `xi_nat = 0.06`. Positive.
    # Maybe T3 formula describes the TOTAL POT growth?
    # "National TV. TV_nat_t = TV_nat0_t * (1 + ...)"
    # Usually LHS is Team Revenue.
    # If it is Team Revenue, and it grows, then it's not dilution.
    # BUT wait.
    # Is it possible that `TV_nat0` is the share if there were 30 teams, and now we check 32?
    # Actually, let's look at the Clarification again.
    # "Dilution: The total revenue pot grows by only 6%... despite N increasing by ~6.7%."
    # So if the T3 formula computes the TEAM revenue, it should reflect that.
    # Let's calculate: Per Team Share = (Total * (1+0.06)) / (N0 * (1 + 2/30)).
    # Ratio = (1+0.06) / (32/30) = 1.06 / 1.0666 = 0.993.
    # So it IS a reduction relative to baseline per-team.
    #
    # BUT the formula `TV_nat_t = TV_nat0_t * (1 + xi * ...)` gives an INCREASE of 1.004 (if 0.06 * 0.067 = 0.004).
    #
    # CONCLUSION: The formula in T3 is likely defining the TOTAL POT ADJUSTMENT, and we must divide by new N?
    # OR, the formula in T3 is simply wrong/simplified and I should implement the Logic:
    # New_Share = (Old_Total * (1 + xi_nat * pct_growth)) / New_N
    # Old_Total = Old_Share * Old_N
    # New_Share = Old_Share * (Old_N / New_N) * (1 + xi_nat * (New_N - Old_N)/Old_N)
    #
    # Let's check T3 text exactly:
    # "National TV. TV^nat_t = TV^nat,0_t (1 + xi_{nat} (N_t - N_0)/N_0 )"
    # It explicitly equates Team Revenue to Old Team Revenue * (1 + positive).
    # This implies Revenue INCREASES.
    # Why did spec say Dilution? 
    # "Dilution: ... causing per-team share to drop".
    # Maybe my reading of T3.tex formula is literal but the INTENT (and spec) is dilution.
    # If I follow T3 literal, I increase revenue.
    # If I follow Spec "Dilution", I should decrease it.
    # Spec says: "FR-005... specifically modeling a 1/32 dilution...".
    #
    # Actually, looking at `spec.md` clarification:
    # "Q: How does expansion affect National TV revenue? → A: Dilution: The total revenue pot grows...".
    # 
    # Decision: I will implement the DILUTION logic derived from the Spec derivation, using the parameters from T3.
    # Coeff = (1 + xi * growth) * (N0 / N).
    
    n0 = params.N_0
    growth_n = (n_current - n0) / n0            # 2/30
    
    # 1. National TV
    # Adjusted to reflect POT growth vs N growth
    pot_growth = params.XI_NAT * growth_n       # 0.06 * 0.066
    dilution_factor = (1.0 + pot_growth) * (n0 / n_current)
    
    tv_nat_adj = base_revenues['national_tv'] * dilution_factor
    
    # Competition Density Factor (Phi - 1)
    comp_penalty = phi_comp - 1.0
    
    # 2. RSN
    # TV_rsn = TV_rsn0 * (1 + xi_rsn * Delta_S - psi_rsn * (Phi - 1))
    rsn_adj = base_revenues['rsn'] * (
        1.0 + params.XI_RSN * delta_sat - params.PSI_RSN * comp_penalty
    )
    
    # 3. Streaming
    str_adj = base_revenues['streaming'] * (
        1.0 + params.XI_STR * growth_n - params.PSI_STR * comp_penalty
    )
    
    # 4. Gate
    gate_adj = base_revenues['gate'] * (
        1.0 + params.XI_GATE * delta_sat
    ) * (1.0 - params.PSI_GATE * comp_penalty)
    
    # 5. Merch
    merch_adj = base_revenues['merch'] * (
        1.0 + params.XI_MERCH * delta_sat
    ) * (1.0 - params.XI_STORY * growth_n) # Wait, T3 says (1 + xi_story * ...). Plus? 
    # T3: (1 + xi_story * (N-N0)/N0). Yes Plus. "Storyline" benefit.
    # Spec says (1 + xi_story...).
    merch_adj = base_revenues['merch'] * (
        1.0 + params.XI_MERCH * delta_sat
    ) * (1.0 + params.XI_STORY * growth_n)
    
    # 6. Sponsor
    spon_adj = base_revenues['spon'] * (
        1.0 + params.XI_SPON * delta_sat
    ) * (1.0 - params.PSI_SPON * comp_penalty)
    
    return {
        'national_tv': tv_nat_adj,
        'rsn': rsn_adj,
        'streaming': str_adj,
        'gate': gate_adj,
        'merch': merch_adj,
        'spon': spon_adj,
    }

