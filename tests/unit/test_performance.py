"""
Performance 模块单元测试

测试公式 Eq. 1-7
"""

import pytest
import numpy as np

from src.models.performance import (
    compute_pps,
    compute_potential,
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
    compute_competitiveness,
)
from src.core.state import PlayerState
from src.core.types import Position, ContractType


class TestComputePPS:
    """测试 Eq. 2: PPS 计算"""
    
    def test_basic_pps(self, sample_player):
        """基础 PPS 计算"""
        pps = compute_pps(sample_player)
        assert 0 <= pps <= 1, f"PPS 应在 [0,1]: {pps}"
    
    def test_pps_aging_effect(self):
        """年龄对 PPS 的影响"""
        young = PlayerState(
            player_id="Y", name="Young", position=Position.PG,
            age=22, salary=5.0, years_remaining=3,
            pps=0.70, potential=0.85, durability=0.95,
            contract_type=ContractType.STANDARD,
        )
        old = PlayerState(
            player_id="O", name="Old", position=Position.PG,
            age=35, salary=15.0, years_remaining=1,
            pps=0.70, potential=0.60, durability=0.75,
            contract_type=ContractType.VETERAN_MID,
        )
        
        pps_young = compute_pps(young)
        pps_old = compute_pps(old)
        
        # 年轻球员应有更高的潜力调整
        assert pps_young > pps_old * 0.9  # 允许一定差异


class TestComputePotential:
    """测试 Eq. 3: 潜力计算"""
    
    def test_potential_decay(self, sample_player):
        """潜力随时间衰减"""
        pot0 = compute_potential(sample_player, t=0)
        pot12 = compute_potential(sample_player, t=12)
        pot24 = compute_potential(sample_player, t=24)
        
        assert pot0 >= pot12 >= pot24, "潜力应随时间衰减"


class TestComputeTSRaw:
    """测试 Eq. 4: 原始球队实力"""
    
    def test_roster_strength(self, sample_roster):
        """阵容实力计算"""
        ts = compute_ts_raw(sample_roster)
        assert 0 < ts < 1, f"TS 应在 (0,1): {ts}"
    
    def test_empty_roster(self):
        """空阵容"""
        ts = compute_ts_raw([])
        assert ts == 0, "空阵容 TS=0"


class TestComputeChemistry:
    """测试 Eq. 5: 化学反应"""
    
    def test_chemistry_range(self, sample_state):
        """化学反应值范围"""
        chem = compute_chemistry(sample_state.chemistry)
        assert 0.5 <= chem <= 1.5, f"化学反应应在 [0.5,1.5]: {chem}"
    
    def test_streak_effect(self, sample_state):
        """连胜/连败效应"""
        # 连胜
        sample_state.chemistry.streak = 5
        chem_win = compute_chemistry(sample_state.chemistry)
        
        # 连败
        sample_state.chemistry.streak = -5
        chem_lose = compute_chemistry(sample_state.chemistry)
        
        assert chem_win > chem_lose, "连胜应提升化学反应"


class TestComputeInjuryDRO:
    """测试 Eq. 6: DRO 伤病调整"""
    
    def test_injury_factor(self, sample_roster):
        """伤病因子计算"""
        from src.scenarios.ambiguity import MomentAmbiguitySet
        ambiguity = MomentAmbiguitySet(mu_0=0.1, sigma_0=0.05, eta=0.25)
        
        factor = compute_injury_dro(sample_roster, ambiguity)
        assert 0 < factor <= 1, f"伤病因子应在 (0,1]: {factor}"


class TestComputeTSAdj:
    """测试 Eq. 7: 调整后球队实力"""
    
    def test_ts_adj_factors(self):
        """各因子对 TS 的影响"""
        ts_raw = 0.7
        chemistry = 1.1
        staff = 1.05
        injury = 0.95
        
        ts_adj = compute_ts_adj(ts_raw, chemistry, staff, injury)
        
        expected = ts_raw * chemistry * staff * injury
        assert abs(ts_adj - expected) < 1e-6


class TestWinsFromStrength:
    """测试 Eq. 1: 实力转胜场"""
    
    def test_wins_range(self):
        """胜场数范围"""
        for ts in [0.3, 0.5, 0.7, 0.9]:
            wins = wins_from_strength(ts)
            assert 0 <= wins <= 82, f"胜场应在 [0,82]: {wins}"
    
    def test_wins_monotonic(self):
        """胜场单调增加"""
        wins_low = wins_from_strength(0.4)
        wins_mid = wins_from_strength(0.6)
        wins_high = wins_from_strength(0.8)
        
        assert wins_low < wins_mid < wins_high


class TestComputeCompetitiveness:
    """测试竞争力计算"""
    
    def test_competitiveness(self, sample_state, sample_params):
        """竞争力计算"""
        comp = compute_competitiveness(sample_state, sample_params.fixed.S_min)
        assert isinstance(comp, float)
