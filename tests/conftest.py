"""
Pytest 配置和共享 fixtures
"""

import pytest
import numpy as np
from typing import List

from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
from src.core.types import Position, ContractType, Decision
from src.core.params import InputParameters, FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet


@pytest.fixture
def sample_player() -> PlayerState:
    """样例球员"""
    return PlayerState(
        player_id="NYK_BRU",
        name="Jalen Brunson",
        position=Position.PG,
        age=28,
        experience=5,
        salary=26.3,
        remaining_years=3,
        pps=85.0,
        potential=1.2,
        durability=92.0,
        contract_type=ContractType.MAX,
    )


@pytest.fixture
def sample_roster(sample_player) -> dict:
    """样例阵容（8人）- Dict 格式"""
    roster = {sample_player.player_id: sample_player}
    
    # 添加更多球员
    roster_data = [
        ("NYK_HAR", "Josh Hart", Position.SG, 29, 6, 18.0, 3, 72.0),
        ("NYK_ANU", "OG Anunoby", Position.SF, 27, 5, 38.0, 4, 80.0),
        ("NYK_RAN", "Julius Randle", Position.PF, 29, 7, 28.9, 2, 78.0),
        ("NYK_ROB", "Mitchell Robinson", Position.C, 26, 4, 14.4, 2, 70.0),
        ("NYK_DIV", "Donte DiVincenzo", Position.SG, 27, 4, 11.3, 3, 71.0),
        ("NYK_MCB", "Miles McBride", Position.PG, 23, 2, 4.8, 4, 62.0),
        ("NYK_ACH", "Precious Achiuwa", Position.PF, 24, 3, 6.0, 1, 58.0),
    ]
    
    for pid, name, pos, age, exp, sal, yrs, pps in roster_data:
        player = PlayerState(
            player_id=pid,
            name=name,
            position=pos,
            age=age,
            experience=exp,
            salary=sal,
            remaining_years=yrs,
            pps=pps,
            potential=1.0 + (pps - 70) / 100,
            durability=85.0,
            contract_type=ContractType.STANDARD,
        )
        roster[pid] = player
    
    return roster


@pytest.fixture
def sample_state(sample_roster) -> State:
    """样例状态"""
    return State(
        t=0,
        roster=sample_roster,
        chemistry=ChemistryState(
            days_stable=30,
            streak=0,
            win_rate_recent=0.5,
        ),
        finance=FinancialState(
            cash=50.0,
            debt=0.0,
        ),
        market=MarketState(
            tv_revenue=100.0,
            fan_satisfaction=0.7,
            market_saturation=0.6,
            brand_value=3000.0,
        ),
        uncertainty=UncertaintyEstimates(),
    )


@pytest.fixture
def sample_params() -> InputParameters:
    """样例参数"""
    return InputParameters(
        fixed=FixedParameters(
            H=120,
            delta_t=1,
            alpha=0.95,
            eta=0.25,
            T0=24,
            S_min=0.48,
            D_max=500,
            r_debt=0.05,
        ),
        configurable=ConfigurableParameters(
            n_scenarios=50,  # 测试用较少场景
        ),
    )


@pytest.fixture
def sample_scenario_set() -> ScenarioSet:
    """样例场景集"""
    from src.scenarios.generator import ScenarioParameters
    np.random.seed(42)
    n = 50
    
    scenarios = []
    for i in range(n):
        sp = ScenarioParameters(
            omega_id=i,
            probability=1.0 / n,
            macro_shock=np.random.normal(0.0, 0.1),
            demand_shock=np.clip(np.random.normal(1.0, 0.1), 0.5, 1.5),
        )
        scenarios.append(sp)
    
    return ScenarioSet(scenarios=scenarios)


@pytest.fixture
def sample_decision() -> Decision:
    """样例决策"""
    return Decision()  # 使用默认值


# 容差设置
TOLERANCE = 1e-6
FLOAT_TOLERANCE = 1e-4


def assert_approx_equal(actual, expected, tol=FLOAT_TOLERANCE):
    """浮点数近似相等"""
    assert abs(actual - expected) < tol, f"{actual} != {expected} (tolerance={tol})"


def assert_in_range(value, min_val, max_val, name="value"):
    """值在范围内"""
    assert min_val <= value <= max_val, f"{name}={value} not in [{min_val}, {max_val}]"
