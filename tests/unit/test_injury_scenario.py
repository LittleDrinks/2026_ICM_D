"""
Task 5: 伤病场景单元测试

测试 InjuryScenario 类和调整函数
"""

import pytest
from src.scenarios.injury import (
    InjurySeverity,
    InjuryScenario,
    INJURY_PARAMS,
    LIGHT_INJURY,
    MODERATE_INJURY,
    SEVERE_INJURY,
)
from src.scenarios.adjustments import (
    PlayerInjuryState,
    update_pps_injury,
    update_potential_injury,
    compute_team_strength_adj,
    adjust_ticket_revenue,
    adjust_star_revenue,
    apply_all_injury_adjustments,
)


class TestInjuryScenarioCreation:
    """测试 InjuryScenario 创建"""
    
    def test_injury_scenario_light_creation(self):
        """T401: 测试轻伤场景创建 (delta=0.2, phi_PPS=0.9, recovery=1mo)"""
        scenario = InjuryScenario.light()
        
        assert scenario.severity == InjurySeverity.LIGHT
        assert scenario.delta == 0.2
        assert scenario.phi_PPS == 0.9
        assert scenario.phi_Pot == 1.0
        assert scenario.recovery_months == 1
        assert scenario.star_revenue_multiplier == 1.0
    
    def test_injury_scenario_moderate_creation(self):
        """测试中伤场景创建 (delta=0.5, phi_PPS=0.6, recovery=3mo)"""
        scenario = InjuryScenario.moderate()
        
        assert scenario.severity == InjurySeverity.MODERATE
        assert scenario.delta == 0.5
        assert scenario.phi_PPS == 0.6
        assert scenario.phi_Pot == 0.8
        assert scenario.recovery_months == 3
        assert scenario.star_revenue_multiplier == 0.5
    
    def test_injury_scenario_severe_creation(self):
        """测试重伤场景创建 (delta=0.8, phi_PPS=0.2, recovery=6mo)"""
        scenario = InjuryScenario.severe()
        
        assert scenario.severity == InjurySeverity.SEVERE
        assert scenario.delta == 0.8
        assert scenario.phi_PPS == 0.2
        assert scenario.phi_Pot == 0.3
        assert scenario.recovery_months == 6
        assert scenario.star_revenue_multiplier == 0.2
    
    def test_injury_scenario_from_severity(self):
        """测试从 severity 枚举创建场景"""
        for severity in InjurySeverity:
            scenario = InjuryScenario.from_severity(severity)
            assert scenario.severity == severity
    
    def test_injury_scenario_is_frozen(self):
        """测试场景参数不可变"""
        scenario = LIGHT_INJURY
        with pytest.raises(Exception):  # frozen dataclass raises
            scenario.delta = 0.5
    
    def test_is_in_recovery(self):
        """测试恢复期判断"""
        light = LIGHT_INJURY
        assert light.is_in_recovery(0) is True
        assert light.is_in_recovery(1) is False
        
        moderate = MODERATE_INJURY
        assert moderate.is_in_recovery(0) is True
        assert moderate.is_in_recovery(2) is True
        assert moderate.is_in_recovery(3) is False


class TestUpdatePpsLight:
    """测试 PPS 调整函数 (Eq. pps_inj)"""
    
    def test_update_pps_light(self):
        """T402: 轻伤 PPS 调整 (phi_PPS=0.9)"""
        original_pps = 100.0
        scenario = LIGHT_INJURY
        
        adjusted = update_pps_injury(original_pps, scenario)
        
        assert adjusted == 90.0  # 100 * 0.9
    
    def test_update_pps_light_zero(self):
        """边缘情况: PPS 为 0"""
        adjusted = update_pps_injury(0.0, LIGHT_INJURY)
        assert adjusted == 0.0
    
    def test_update_pps_light_negative_input(self):
        """边缘情况: 负 PPS (理论上不应该发生)"""
        adjusted = update_pps_injury(-10.0, LIGHT_INJURY)
        assert adjusted == -9.0  # 仍然乘以 0.9


class TestUpdatePotentialLight:
    """测试潜力调整函数 (Eq. pot_inj)"""
    
    def test_update_potential_light(self):
        """T403: 轻伤潜力不变 (phi_Pot=1.0)"""
        original_pot = 80.0
        scenario = LIGHT_INJURY
        
        adjusted = update_potential_injury(original_pot, scenario)
        
        assert adjusted == 80.0  # 1.0 * 80 = 80, 轻伤不影响潜力


class TestTeamStrengthLight:
    """测试团队实力调整 (Eq. ts_inj)"""
    
    def test_team_strength_light(self):
        """T404: 轻伤团队实力调整"""
        # TS_t^inj = TS_t - w_i*(1-phi_PPS)*PPS_i*,t
        # 100 - 0.3*(1-0.9)*100 = 100 - 0.3*0.1*100 = 100 - 3 = 97
        player = PlayerInjuryState(
            player_id="test",
            original_pps=100.0,
            original_pot=80.0,
            contribution_weight=0.3,
        )
        scenario = LIGHT_INJURY
        base_ts = 100.0
        
        adjusted_ts = compute_team_strength_adj(base_ts, player, scenario)
        
        assert adjusted_ts == pytest.approx(97.0)
    
    def test_team_strength_light_zero_weight(self):
        """边缘情况: 贡献权重为 0"""
        player = PlayerInjuryState(
            player_id="test",
            original_pps=100.0,
            original_pot=80.0,
            contribution_weight=0.0,
        )
        adjusted_ts = compute_team_strength_adj(100.0, player, LIGHT_INJURY)
        assert adjusted_ts == 100.0  # 无影响


class TestTicketRevenueLight:
    """测试门票收入调整 (Eq. ticket_rule)"""
    
    def test_ticket_revenue_light(self):
        """T405: 轻伤门票收入调整"""
        # R_ticket^inj = R_ticket * (WinProb^inj / WinProb)
        base_revenue = 50.0
        base_win_prob = 0.5
        injured_win_prob = 0.45  # 假设胜率下降 10%
        
        adjusted = adjust_ticket_revenue(base_revenue, base_win_prob, injured_win_prob)
        
        assert adjusted == pytest.approx(45.0)  # 50 * (0.45/0.5) = 45
    
    def test_ticket_revenue_strictly_less(self):
        """验证 Proposition 1: 门票收入严格小于基线"""
        base_revenue = 100.0
        base_win_prob = 0.6
        injured_win_prob = 0.55  # 任意低于基线的胜率
        
        adjusted = adjust_ticket_revenue(base_revenue, base_win_prob, injured_win_prob)
        
        assert adjusted < base_revenue
    
    def test_ticket_revenue_zero_base_prob_raises(self):
        """边缘情况: 基线胜率为 0 应该抛异常"""
        with pytest.raises(ValueError):
            adjust_ticket_revenue(50.0, 0.0, 0.0)


class TestStarRevenueLight:
    """测试星光收入调整 (Eq. star_rule)"""
    
    def test_star_revenue_light(self):
        """T406: 轻伤星光收入不变"""
        base_revenue = 20.0
        scenario = LIGHT_INJURY
        
        adjusted = adjust_star_revenue(base_revenue, scenario)
        
        assert adjusted == 20.0  # 轻伤不影响星光收入
    
    def test_star_revenue_moderate(self):
        """中伤星光收入降为 50%"""
        adjusted = adjust_star_revenue(100.0, MODERATE_INJURY)
        assert adjusted == 50.0
    
    def test_star_revenue_severe(self):
        """重伤星光收入降为 20%"""
        adjusted = adjust_star_revenue(100.0, SEVERE_INJURY)
        assert adjusted == 20.0


class TestApplyAllAdjustments:
    """测试综合调整函数"""
    
    def test_apply_all_light(self):
        """测试轻伤综合调整"""
        player = PlayerInjuryState(
            player_id="star",
            original_pps=100.0,
            original_pot=80.0,
            contribution_weight=0.3,
        )
        
        result = apply_all_injury_adjustments(
            player_state=player,
            scenario=LIGHT_INJURY,
            base_team_strength=100.0,
            base_win_prob=0.5,
            base_ticket_revenue=50.0,
            base_star_revenue=20.0,
            baseline_revenue=30.0,
        )
        
        # 验证 PPS 调整
        assert result.adjusted_pps == 90.0  # 100 * 0.9
        
        # 验证潜力不变
        assert result.adjusted_pot == 80.0
        
        # 验证团队实力: 100 - 0.3*0.1*100 = 97
        assert result.adjusted_team_strength == pytest.approx(97.0)
        
        # 验证星光收入不变
        assert result.adjusted_star_revenue == 20.0
        
        # 验证收入下降
        assert result.adjusted_total_revenue < result.baseline_total_revenue
    
    def test_revenue_change_pct(self):
        """测试收入变化百分比计算"""
        player = PlayerInjuryState(
            player_id="star",
            original_pps=100.0,
            original_pot=80.0,
            contribution_weight=0.3,
        )
        
        result = apply_all_injury_adjustments(
            player_state=player,
            scenario=LIGHT_INJURY,
            base_team_strength=100.0,
            base_win_prob=0.5,
            base_ticket_revenue=50.0,
            base_star_revenue=20.0,
            baseline_revenue=30.0,
        )
        
        # 收入变化百分比应该为负
        assert result.revenue_change_pct < 0


class TestInjuryScenarioDeferred:
    """测试延迟实现的场景"""
    
    @pytest.mark.skip(reason="Phase 2: 中伤场景完整实现延迟")
    def test_injury_scenario_moderate_full(self):
        """Phase 2: 中伤场景完整测试"""
        pass
    
    @pytest.mark.skip(reason="Phase 2: 重伤场景完整实现延迟")
    def test_injury_scenario_severe_full(self):
        """Phase 2: 重伤场景完整测试"""
        pass
