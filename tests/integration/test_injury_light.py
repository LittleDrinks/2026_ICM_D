"""
Task 5: 轻伤场景端到端集成测试

测试流程:
1. 加载基线 NYK-ADMS 状态 (Task 1 数据)
2. 选择关键球员进行伤病模拟
3. 调用 InjuryAnalysisEngine (delta=0.2, onset_month=current)
4. 验证无伤病基线生成
5. 验证轻伤决策生成
6. 验证当前状态基线生成
7. 验证管理层摘要输出
8. 验证技术细节输出
9. 验证 Proposition 1: 门票收入严格下降
10. 验证星光收入不变
"""

import pytest
from src.scenarios.injury import InjurySeverity, LIGHT_INJURY
from src.modules.injury_analysis import (
    InjuryAnalysisEngine,
    InjuryAnalysisInput,
    InjuryAnalysisConfig,
)


class TestInjuryLightE2E:
    """轻伤场景端到端测试"""
    
    @pytest.fixture
    def engine(self):
        """创建测试引擎"""
        config = InjuryAnalysisConfig(
            verbose=False,
            use_dual_baseline=True,
        )
        return InjuryAnalysisEngine(config=config)
    
    @pytest.fixture
    def sample_input(self):
        """创建示例输入"""
        return InjuryAnalysisInput(
            player_id="jalen_brunson",
            player_name="Jalen Brunson",
            severity=InjurySeverity.LIGHT,
            onset_month=0,
            original_pps=100.0,
            original_pot=80.0,
            contribution_weight=0.3,
        )
    
    def test_step_1_2_3_load_and_invoke(self, engine, sample_input):
        """步骤 1-3: 加载基线、选择球员、调用引擎"""
        output = engine.analyze(sample_input)
        
        assert output is not None
        assert output.scenario.severity == InjurySeverity.LIGHT
    
    def test_step_4_no_injury_baseline(self, engine, sample_input):
        """步骤 4: 验证无伤病基线生成"""
        output = engine.analyze(sample_input)
        
        # 通过 adjustment_result 验证基线数据
        assert output.adjustment_result is not None
        assert output.adjustment_result.baseline_total_revenue > 0
    
    def test_step_5_light_injury_decisions(self, engine, sample_input):
        """步骤 5: 验证轻伤决策生成"""
        output = engine.analyze(sample_input)
        
        # 验证输出包含调整结果
        assert output.adjustment_result is not None
        assert output.adjustment_result.adjusted_pps == 90.0  # 100 * 0.9
    
    def test_step_6_current_state_baseline(self, engine, sample_input):
        """步骤 6: 验证当前状态基线"""
        # 通过 baseline_manager 验证
        output = engine.analyze(sample_input)
        
        # 当前实现中，基线比较通过 adjustment_result 获取
        assert output.adjustment_result.baseline_team_strength == 100.0
    
    def test_step_7_executive_summary(self, engine, sample_input):
        """步骤 7: 验证管理层摘要输出"""
        output = engine.analyze(sample_input)
        
        assert output.executive_summary is not None
        assert hasattr(output.executive_summary, 'scenario_name')
        assert "轻伤" in output.executive_summary.scenario_name
    
    def test_step_8_technical_detail(self, engine, sample_input):
        """步骤 8: 验证技术细节输出"""
        output = engine.analyze(sample_input)
        
        assert output.technical_detail is not None
        assert output.technical_detail.scenario == LIGHT_INJURY
    
    def test_step_9_proposition_1_ticket_revenue_decreases(self, engine, sample_input):
        """步骤 9: 验证 Proposition 1 - 门票收入严格下降"""
        output = engine.analyze(sample_input)
        
        result = output.adjustment_result
        # 伤后门票收入 < 基线门票收入
        assert result.adjusted_ticket_revenue < result.baseline_ticket_revenue
    
    def test_step_10_star_revenue_unchanged(self, engine, sample_input):
        """步骤 10: 验证星光收入不变 (轻伤场景)"""
        output = engine.analyze(sample_input)
        
        result = output.adjustment_result
        # 轻伤时星光收入不变
        assert result.adjusted_star_revenue == result.baseline_star_revenue
    
    def test_full_e2e_light_scenario(self, engine, sample_input):
        """完整端到端测试: 轻伤场景"""
        output = engine.analyze(sample_input)
        
        # 1. 场景正确
        assert output.scenario.delta == 0.2
        assert output.scenario.phi_PPS == 0.9
        
        # 2. 调整结果正确
        result = output.adjustment_result
        assert result.adjusted_pps == 90.0
        assert result.adjusted_pot == 80.0  # phi_Pot = 1.0 for light
        assert result.adjusted_team_strength == pytest.approx(97.0)
        
        # 3. 收入影响正确
        assert result.adjusted_total_revenue < result.baseline_total_revenue
        assert result.revenue_change_pct < 0
        
        # 4. 输出报告正确
        assert output.executive_summary is not None
        assert output.technical_detail is not None
        
        # 5. 计算时间合理
        assert output.computation_time_sec >= 0


class TestInjuryModerateDeferred:
    """中度伤病场景 (延迟到 Phase 2)"""
    
    @pytest.mark.skip(reason="Phase 2: 中度伤病完整实现延迟")
    def test_moderate_injury_e2e(self):
        """Phase 2: 中度伤病端到端测试"""
        pass


class TestInjurySevereDeferred:
    """重度伤病场景 (延迟到 Phase 2)"""
    
    @pytest.mark.skip(reason="Phase 2: 重度伤病完整实现延迟")
    def test_severe_injury_e2e(self):
        """Phase 2: 重度伤病端到端测试"""
        pass
