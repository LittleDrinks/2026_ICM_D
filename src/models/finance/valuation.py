"""
估值模型: Eq. 29

论文章节: Section 4 (Financial Model - Valuation)

公式映射:
- DCF (Eq. 29): compute_terminal_value() - 终端价值 (FR-D11)
- NPV: compute_terminal_value_npv() - 阵容净现值
- Profit_t: compute_profit() - 利润
"""

from typing import Dict, Optional
import numpy as np
import logging

from src.core.state import State, PlayerState
from src.core.types import Decision
from src.core.params import ExpansionParameters
from src.models.finance.revenue import compute_total_revenue
from src.models.finance.cost import compute_total_cost

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


# @formula: Profit Definition
def compute_profit(
    state: State,
    decision: Decision,
    wins: float,
    expansion_params: Optional[ExpansionParameters] = None,
    expansion_context: Optional[dict] = None,
) -> float:
    """
    利润计算 (支持扩军参数)
    
    Profit_t = Revenue_t - Cost_t
    """
    revenue = compute_total_revenue(state, decision, wins, expansion_params, expansion_context)
    cost = compute_total_cost(state, decision, expansion_params, expansion_context)
    profit = revenue - cost
    
    # 增加详细日志以调试扩军影响
    if expansion_params:
         logger.debug(f"[Profit+Exp] Rev={revenue:.2f}M Cost={cost:.2f}M => Profit={profit:.2f}M")
    else:
         logger.info(f"[Profit] 利润={profit:.2f}M")
         
    if profit < 0:
        logger.warning(f"[Profit] ⚠️ 亏损 {abs(profit):.2f}M")
    return profit


# @formula: FR-006 - Expansion Draft Risk
def apply_expansion_draft_penalty(
    roster_values: Dict[str, float],
    params: ExpansionParameters,
    protected_count: int = 8,
) -> Dict[str, float]:
    """
    Expose Valuation to Expansion Draft Risk.
    
    Logic:
    1. Protect top-k valuable players.
    2. Penalize others by p_pick (Expected Value Loss).
    
    V_adjusted = V_original * (1 - p_pick) if unprotected.
    """
    if not params.ENABLED:
        return roster_values
        
    # Sort by value DESC
    s_ids = sorted(roster_values.keys(), key=lambda k: roster_values[k], reverse=True)
    protected = set(s_ids[:protected_count])
    
    new_values = {}
    for pid, val in roster_values.items():
        if pid in protected:
            new_values[pid] = val
        else:
            # Expected Value after risk
            new_values[pid] = val * (1.0 - params.PROB_PICK)
            
    return new_values



# @formula: Eq.29 - Terminal Value (DCF)
def compute_terminal_value(
    final_state: State,
    *,
    discount_rate: float = 0.10,
    terminal_growth_rate: float = 0.03,
    fcf_multiple: float = 15.0,
) -> float:
    """
    终端价值计算 (FR-D11, DCF Gordon Growth Model)
    
    V_T = FCF_T * (1 + g) / (r - g)
    """
    estimated_fcf = final_state.market.brand_value * 0.05
    
    if discount_rate > terminal_growth_rate:
        terminal_value = estimated_fcf * (1 + terminal_growth_rate) / (discount_rate - terminal_growth_rate)
    else:
        terminal_value = estimated_fcf * fcf_multiple
    
    return terminal_value


# @formula: Eq.29 - Terminal Value via NPV
def compute_terminal_value_npv(
    roster: Dict[str, PlayerState],
    *,
    discount_rate: float = 0.10,
    years_ahead: int = 5,
    expansion_params: Optional[ExpansionParameters] = None,
) -> float:
    """
    终端价值计算 - 球员 NPV 求和 (FR-A04, FR-B05, Eq. 29)
    
    Val_{long,H} = Σ_{i ∈ I_H} NPV(Player_i)
    
    Task 3: Apply Expansion Draft Risk (FR-006)
    """
    if not roster:
        return 0.0
    
    # 1. Calculate NPV for each player
    player_values = {}
    
    for pid, player in roster.values():
        annual_value = player.pps * 0.5 * player.potential
        contract_years = min(player.remaining_years, years_ahead)
        
        discount_factors = [(1 / (1 + discount_rate)) ** t for t in range(1, contract_years + 1)]
        discount_sum = sum(discount_factors) if discount_factors else 0.0
        
        output_npv = annual_value * discount_sum
        salary_npv = player.salary * discount_sum
        player_npv = output_npv - salary_npv
        
        if player_npv > 0:
            player_values[pid] = player_npv
        else:
            player_values[pid] = 0.0 # Floor at 0 for value summation
            
    # 2. Apply Expansion Risk if enabled (FR-006)
    if expansion_params and expansion_params.ENABLED:
        # Sort by value
        s_items = sorted(player_values.items(), key=lambda x: x[1], reverse=True)
        # Protect top K
        k = expansion_params.PROTECTED_COUNT
        prob_pick = expansion_params.PICK_PROB
        
        adjusted_sum = 0.0
        for idx, (pid, val) in enumerate(s_items):
            if idx < k:
                # Protected
                adjusted_sum += val
            else:
                # At risk
                adjusted_sum += val * (1.0 - prob_pick)
        return adjusted_sum
    else:
        return sum(player_values.values())
