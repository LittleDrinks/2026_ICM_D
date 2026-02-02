"""
Task 5: 全场景集成测试

验证:
1. 轻伤场景完全运行
2. 中伤/重伤场景返回延迟实现标记
"""

import pytest
from src.scenarios.injury import InjurySeverity
from src.modules.injury_analysis import (
    InjuryAnalysisEngine,
    InjuryAnalysisInput,
    InjuryAnalysisConfig,
)


class TestAllScenariosE2E:
    """全场景端到端测试"""
    
    @pytest.fixture
    def engine(self):
        """创建测试引擎"""
        config = InjuryAnalysisConfig(verbose=False)
        return InjuryAnalysisEngine(config=config)
    
    @pytest.fixture
    def base_input(self):
        """基础输入配置"""
        return {
            "player_id": "test_player",
            "player_name": "Test Player",
            "original_pps": 100.0,
            "original_pot": 80.0,
            "contribution_weight": 0.3,
        }
    
    def test_light_scenario_runs_fully(self, engine, base_input):
        """轻伤场景完全运行"""
        input_data = InjuryAnalysisInput(
            severity=InjurySeverity.LIGHT,
            **base_input,
        )
        
        output = engine.analyze(input_data)
        
        # 验证完整输出
        assert output.scenario.delta == 0.2
        assert output.adjustment_result is not None
        assert output.executive_summary is not None
        assert output.technical_detail is not None
        
        # 验证计算结果
        assert output.adjustment_result.adjusted_pps == 90.0
        assert output.adjustment_result.adjusted_star_revenue == 20.0  # 不变
    
    def test_moderate_scenario_deferred(self, engine, base_input):
        """中伤场景返回延迟标记"""
        input_data = InjuryAnalysisInput(
            severity=InjurySeverity.MODERATE,
            **base_input,
        )
        
        output = engine.analyze(input_data)
        
        # 验证场景参数正确
        assert output.scenario.delta == 0.5
        assert output.scenario.phi_PPS == 0.6
        
        # 验证延迟实现标记
        assert output.executive_summary is not None
        if isinstance(output.executive_summary, dict):
            assert output.executive_summary.get("error") == "NotImplemented"
            assert "Phase 2" in output.executive_summary.get("message", "")
    
    def test_severe_scenario_deferred(self, engine, base_input):
        """重伤场景返回延迟标记"""
        input_data = InjuryAnalysisInput(
            severity=InjurySeverity.SEVERE,
            **base_input,
        )
        
        output = engine.analyze(input_data)
        
        # 验证场景参数正确
        assert output.scenario.delta == 0.8
        assert output.scenario.phi_PPS == 0.2
        
        # 验证延迟实现标记
        assert output.executive_summary is not None
        if isinstance(output.executive_summary, dict):
            assert output.executive_summary.get("error") == "NotImplemented"
            assert "Phase 2" in output.executive_summary.get("message", "")
    
    def test_analyze_all_scenarios(self, engine):
        """分析所有场景"""
        results = engine.analyze_all_scenarios(
            player_id="test_player",
            player_name="Test Player",
            original_pps=100.0,
            original_pot=80.0,
            contribution_weight=0.3,
        )
        
        # 验证返回所有三种场景
        assert InjurySeverity.LIGHT in results
        assert InjurySeverity.MODERATE in results
        assert InjurySeverity.SEVERE in results
        
        # 验证轻伤有完整结果
        light_result = results[InjurySeverity.LIGHT]
        assert light_result.adjustment_result is not None
