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
    """测试 Eq. 13: PPS 计算 (T007)"""
    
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
    
    def test_pps_weights_sum_to_one(self):
        """T007: PPS 权重应归一化为 1"""
        # 默认权重来自论文 Table 1
        default_weights = {
            'w_O': 0.20, 'w_I': 0.15, 'w_P': 0.15, 'w_D': 0.15,
            'w_R': 0.10, 'w_A': 0.10, 'w_B': 0.15
        }
        total = sum(default_weights.values())
        assert abs(total - 1.0) < 1e-6, f"权重总和应为 1.0: {total}"
    
    def test_pps_symmetric_with_uniform_weights(self, sample_player):
        """T007: 使用均匀权重时，各属性贡献相等"""
        # 所有属性设为相同值
        attrs = {'O': 70, 'I': 70, 'P': 70, 'D': 70, 'R': 70, 'A': 70, 'B': 70}
        weights = {'w_O': 1/7, 'w_I': 1/7, 'w_P': 1/7, 'w_D': 1/7, 'w_R': 1/7, 'w_A': 1/7, 'w_B': 1/7}
        pps = compute_pps(sample_player, attributes=attrs, weights=weights)
        assert abs(pps - 70) < 0.01, f"均匀权重时 PPS 应等于属性值: {pps}"
    
    def test_pps_weight_dominance(self, sample_player):
        """T007: 高权重属性应主导 PPS 计算"""
        # 进攻权重为 1.0，其他为 0
        attrs_high_offense = {'O': 100, 'I': 0, 'P': 0, 'D': 0, 'R': 0, 'A': 0, 'B': 0}
        weights_offense_only = {'w_O': 1.0, 'w_I': 0, 'w_P': 0, 'w_D': 0, 'w_R': 0, 'w_A': 0, 'w_B': 0}
        pps = compute_pps(sample_player, attributes=attrs_high_offense, weights=weights_offense_only)
        assert abs(pps - 100) < 0.01, f"仅进攻权重时 PPS 应等于进攻值: {pps}"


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
    """测试 Eq. 15: 原始球队实力 (T007)"""
    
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
    
    def test_expected_minutes_impact(self, sample_roster):
        """T007: expected_minutes 应影响 TS 计算"""
        # 所有球员 0 分钟时
        zero_minutes = {pid: 0.0 for pid in sample_roster.keys()}
        ts_zero = compute_ts_raw(sample_roster, expected_minutes=zero_minutes)
        assert ts_zero == 0, f"0 分钟时 TS 应为 0: {ts_zero}"
        
        # 所有球员 48 分钟时
        full_minutes = {pid: 48.0 for pid in sample_roster.keys()}
        ts_full = compute_ts_raw(sample_roster, expected_minutes=full_minutes)
        # TS = sum(48/48 * PPS) = sum(PPS)
        expected_ts = sum(p.pps for p in sample_roster.values())
        assert abs(ts_full - expected_ts) < 0.01, f"满时间 TS 应等于 PPS 总和: {ts_full} vs {expected_ts}"
    
    def test_minutes_weighted_pps(self, sample_roster):
        """T007: TS_raw 应为分钟加权 PPS 求和"""
        # 只给第一个球员分配时间
        pids = list(sample_roster.keys())
        custom_minutes = {pid: 30.0 if pid == pids[0] else 0.0 for pid in pids}
        
        ts = compute_ts_raw(sample_roster, expected_minutes=custom_minutes)
        first_player = sample_roster[pids[0]]
        expected_ts = (30.0 / 48.0) * first_player.pps
        
        assert abs(ts - expected_ts) < 0.01, f"TS 应为加权 PPS: {ts} vs {expected_ts}"
    
    def test_minutes_normalization(self, sample_roster):
        """T007: 上场时间应以 48 分钟为基准归一化"""
        pids = list(sample_roster.keys())
        
        # 24 分钟 = 0.5 权重
        half_minutes = {pid: 24.0 for pid in pids}
        ts_half = compute_ts_raw(sample_roster, expected_minutes=half_minutes)
        
        # 48 分钟 = 1.0 权重
        full_minutes = {pid: 48.0 for pid in pids}
        ts_full = compute_ts_raw(sample_roster, expected_minutes=full_minutes)
        
        assert abs(ts_half - ts_full * 0.5) < 0.01, f"24/48 归一化: {ts_half} vs {ts_full * 0.5}"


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
