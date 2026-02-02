"""
Task 3: Expansion Shock - Performance Module

Contains logic for:
1. Expansion team strength (weak team assumption)
2. Adjusted opponent strength
3. Logistic win probability model (T3.tex Section Section 5.3)
"""

import numpy as np
from src.core.params import ExpansionParameters

def get_expansion_weakness_factor(
    year: int,
    start_year: int = 2026,
    params: ExpansionParameters = ExpansionParameters()
) -> float:
    """
    Get the weakness factor delta_y for expansion teams.
    
    delta_{26/27} = 0.30
    delta_{27/28} = 0.20
    """
    if not params.ENABLED:
        return 0.0
        
    season_idx = year - start_year
    if season_idx == 0: # 2026-27
        return params.DELTA_26_27
    elif season_idx == 1: # 2027-28
        return params.DELTA_27_28
    else:
        return 0.0 # Teams normalize after 2 years

def compute_expansion_opponent_strength(
    base_opp_strength: float,
    current_year: int,
    params: ExpansionParameters
) -> float:
    """
    Adjust average opponent strength for the presence of weak expansion teams.
    
    TS_opp_new = (N_0 * TS_opp_old + 2 * TS_ex) / (N_0 + 2)
    where TS_ex = (1 - delta) * TS_opp_old (assuming base opp matches avg)
    
    So:
    TS_opp_new = TS_opp_old * (N_0 + 2*(1-delta)) / (N_0 + 2)
    """
    if not params.ENABLED:
        return base_opp_strength
        
    delta = get_expansion_weakness_factor(current_year, params=params)
    n0 = params.N_0
    new_teams = params.NEW_TEAMS_COUNT
    
    numerator = n0 + new_teams * (1.0 - delta)
    denominator = n0 + new_teams
    
    factor = numerator / denominator
    return base_opp_strength * factor

def compute_win_prob_logistic(
    ts_nyk: float,
    ts_opp: float,
    is_home: bool = False,
    beta0: float = 0.0,
    beta1: float = 0.12,
    beta2: float = 0.15
) -> float:
    """
    Logistic Win Probability Model (T3.tex Section 5.3)
    
    p_win = sigma(beta0 + beta1 * (TS_NYK - TS_opp) + beta2 * H)
    """
    h_val = 1.0 if is_home else 0.0
    logit = beta0 + beta1 * (ts_nyk - ts_opp) + beta2 * h_val
    return 1.0 / (1.0 + np.exp(-logit))
