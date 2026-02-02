import math
from src.core.params import ExpansionParameters, FixedParameters, ConfigurableParameters, InputParameters
from src.core.state import State, MarketState
from src.core.types import Decision
from src.models.finance.expansion import (
    compute_travel_cost_increase,
    compute_competition_density_multiplier
)
from src.models.finance import compute_total_revenue, compute_total_cost

def test_expansion_params_defaults():
    p = ExpansionParameters()
    assert p.ENABLED is False
    assert p.N_0 == 30
    assert p.NEW_TEAMS_COUNT == 2

def test_travel_cost():
    p = ExpansionParameters(ENABLED=True, CD_TRAVEL=0.012)
    # Delta = 1000 km -> Cost = 0.012 * 1 = 0.012M
    cost = compute_travel_cost_increase(0, 1000.0, p)
    assert math.isclose(cost, 0.012, rel_tol=1e-5)
    
def test_density_multiplier():
    p = ExpansionParameters(ENABLED=True, LAMBDA_COMP=0.2)
    # N0=30, N1=32 -> growth = 2/30
    # Phi = 1 + 0.2 * (2/30) = 1 + 0.0133
    phi = compute_competition_density_multiplier(30, 32, p)
    expected = 1.0 + 0.2 * (2/30)
    assert math.isclose(phi, expected, rel_tol=1e-5)

def test_revenue_integration():
    state = State()
    state.market.tv_revenue = 100.0  # National
    state.market.rsn_revenue = 50.0 
    
    decision = Decision()
    wins = 41.0
    
    # Baseline
    rev_base = compute_total_revenue(state, decision, wins)
    
    # Expansion (Enabled)
    p = ExpansionParameters(ENABLED=True, XI_NAT=0.06)
    ctx = {'n_near_base': 30, 'n_near_new': 32, 'delta_dist_km': 1000.0}
    
    rev_exp = compute_total_revenue(state, decision, wins, expansion_params=p, expansion_context=ctx)
    
    # N0=30, N1=32
    # TV Nat Factor: (1 + 0.06*2/30) * (30/32) 
    # = (1 + 0.004) * 0.9375 = 0.94125
    # So TV Revenue should DROP.
    
    # Verify explicitly that it ran
    assert rev_exp != rev_base
    
    # Disabled check
    p_disabled = ExpansionParameters(ENABLED=False)
    rev_dis = compute_total_revenue(state, decision, wins, expansion_params=p_disabled, expansion_context=ctx)
    assert math.isclose(rev_dis, rev_base, rel_tol=1e-9)

def test_cost_integration():
    state = State()
    decision = Decision()
    
    # Baseline
    cost_base = compute_total_cost(state, decision)
    
    # Expansion
    p = ExpansionParameters(ENABLED=True, CD_TRAVEL=0.012, LAMBDA_COMP=0.2)
    ctx = {'n_near_base': 30, 'n_near_new': 32, 'delta_dist_km': 10000.0}
    
    cost_exp = compute_total_cost(state, decision, expansion_params=p, expansion_context=ctx)
    
    # Expect Cost Increase
    # Travel: 10000 km -> 10 * 0.012 = 0.12M / year -> 0.01M / month. Small.
    # Density: Phi > 1 -> Opex increases.
    
    assert cost_exp > cost_base
