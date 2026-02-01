"""
Performance 模块单元测试

测试公式 Eq. 3, 13-17, 19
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
    """测试 Eq. 13: PPS 计算"""
    
    def test_basic_pps(self, sample_player):
        """基础 PPS 计算"""
        pps = compute_pps(sample_player)
        assert 0 <= pps <= 100, f"PPS 应在 [0,100]: {pps}"
    
    def test_pps_with_custom_attributes(self, sample_player):
        """使用自定义属性计算 PPS"""
        attrs = {'O': 80, 'I': 75, 'P': 70, 'D': 65, 'R': 85, 'A': 60, 'B': 90}
        weights = {'w_O': 0.20, 'w_I': 0.15, 'w_P': 0.15, 'w_D': 0.15, 'w_R': 0.10, 'w_A': 0.10, 'w_B': 0.15}
        pps = compute_pps(sample_player, attributes=attrs, weights=weights)
        expected = sum(weights[f'w_{k}'] * attrs[k] for k in attrs)
        assert abs(pps - expected) < 0.01, f"PPS 计算不正确: {pps} vs {expected}"


class TestComputePotential:
    """测试 Eq. 14: 潜力计算"""
    
    def test_potential_range(self, sample_player):
        """潜力值应在合理范围内"""
        pot = compute_potential(
            pps=sample_player.pps,
            lambda_i=0.3,
            delta_i=15.0,
            i_dur=0.92
        )
        assert 0 <= pot <= 150, f"Pot 应在 [0,150]: {pot}"
    
    def test_potential_durability_effect(self, sample_player):
        """耐久性影响潜力"""
        pot_healthy = compute_potential(pps=80, lambda_i=0.3, delta_i=15.0, i_dur=1.0)
        pot_injured = compute_potential(pps=80, lambda_i=0.3, delta_i=15.0, i_dur=0.5)
        
        assert pot_healthy > pot_injured, "高耐久性应有更高潜力"


class TestComputeTSRaw:
    """测试 Eq. 15: 原始球队实力"""
    
    def test_roster_strength(self, sample_roster):
        """阵容实力计算"""
        ts = compute_ts_raw(sample_roster)
        # TS_raw 是分钟加权 PPS 求和，不是归一化值
        # 例如：8 名球员，平均 PPS=75，每人约 20 分钟 → TS ≈ 8 * (20/48) * 75 ≈ 250
        assert ts > 0, f"TS 应大于 0: {ts}"
    
    def test_empty_roster(self):
        """空阵容"""
        ts = compute_ts_raw({})
        assert ts == 0, "空阵容 TS=0"


class TestComputeChemistry:
    """测试 Eq. 16: 化学反应"""
    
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
    """测试 Eq. 17: DRO 伤病调整"""
    
    def test_injury_factor(self, sample_roster):
        """伤病因子计算"""
        # compute_injury_dro 接受 roster 和可选的 scenario_injury_rates
        factor = compute_injury_dro(sample_roster)
        assert 0 < factor <= 1, f"伤病因子应在 (0,1]: {factor}"
    
    def test_healthy_roster(self, sample_roster):
        """健康阵容应有接近 1.0 的因子"""
        # 无额外伤病率时，因子应接近 1.0
        factor = compute_injury_dro(sample_roster, scenario_injury_rates={})
        assert factor > 0.8, f"健康阵容因子应接近 1.0: {factor}"
    
    def test_dro_produces_conservative_result(self, sample_roster):
        """
        SC-003: DRO 保守性测试
        
        验证使用 DRO 模糊集时，伤病系数比不使用 DRO 更保守（更低）
        """
        import numpy as np
        from src.scenarios.ambiguity import MomentAmbiguitySet
        
        n_players = len(sample_roster)
        
        # 创建模糊集（伤病率有不确定性）
        ambiguity_set = MomentAmbiguitySet(
            mu_hat=np.full(n_players, 0.1),      # 10% 伤病率均值
            sigma_hat=np.full(n_players, 0.05),  # 5% 标准差
            rho_mu=np.full(n_players, 0.03),     # 3% 均值不确定性
            rho_sigma=np.full(n_players, 0.02),  # 2% 标准差不确定性
        )
        
        # 场景伤病率
        injury_rates = {pid: 0.1 for pid in sample_roster.keys()}
        
        # 不使用 DRO
        factor_no_dro = compute_injury_dro(
            sample_roster,
            scenario_injury_rates=injury_rates,
            ambiguity_set=None,
        )
        
        # 使用 DRO
        factor_dro = compute_injury_dro(
            sample_roster,
            scenario_injury_rates=injury_rates,
            ambiguity_set=ambiguity_set,
        )
        
        # DRO 应产生更保守（更低）的因子
        assert factor_dro <= factor_no_dro, (
            f"DRO should produce more conservative result: "
            f"DRO={factor_dro:.4f} vs no-DRO={factor_no_dro:.4f}"
        )


class TestComputeTSAdj:
    """测试 Eq. 19: 调整后球队实力"""
    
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
    """测试 Eq. 3: 实力转胜场"""
    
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
    
    def test_competitiveness(self):
        """竞争力计算 - 使用胜场数直接调用"""
        # compute_competitiveness 现在只接受 wins 参数
        comp = compute_competitiveness(wins=41.0)  # 中等胜场
        assert isinstance(comp, float)
        assert 0 < comp <= 1, f"竞争力应在 (0,1]: {comp}"
    
    def test_competitiveness_monotonic(self):
        """竞争力应随胜场数单调递增"""
        comp_low = compute_competitiveness(wins=25.0)
        comp_mid = compute_competitiveness(wins=41.0)
        comp_high = compute_competitiveness(wins=60.0)
        
        assert comp_low < comp_mid < comp_high, "竞争力应随胜场递增"
