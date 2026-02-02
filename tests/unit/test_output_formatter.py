"""
Task 5: 输出格式化器单元测试
"""

import pytest
import json
from src.modules.output_formatter import (
    OutputFormatter,
    ExecutiveSummary,
    TechnicalDetail,
    InjuryAnalysisReport,
    OutputLevel,
)
from src.scenarios.injury import LIGHT_INJURY, MODERATE_INJURY


class TestExecutiveSummary:
    """测试管理层摘要"""
    
    def test_executive_summary_creation(self):
        """测试摘要创建"""
        summary = ExecutiveSummary(
            scenario_name="轻伤场景",
            injured_player="Test Player",
            recovery_period="1 个月",
            revenue_impact_summary="预计损失 $5.0M",
            revenue_impact_pct=-5.0,
            win_prob_impact=-3.0,
            key_recommendations=["维持运营策略"],
        )
        
        assert summary.scenario_name == "轻伤场景"
        assert summary.revenue_impact_pct == -5.0
    
    def test_executive_summary_to_text_light(self):
        """T410: 测试轻伤摘要文本格式"""
        summary = ExecutiveSummary(
            scenario_name="轻伤场景",
            injured_player="Jalen Brunson",
            recovery_period="1 个月",
            revenue_impact_summary="预计损失 $5.0M",
            revenue_impact_pct=-5.0,
            win_prob_impact=-3.0,
            key_recommendations=["维持当前运营策略"],
            action_items=["监控恢复进度"],
        )
        
        text = summary.to_text()
        
        assert "轻伤场景" in text
        assert "Jalen Brunson" in text
        assert "1 个月" in text
        assert "-5.0%" in text
    
    def test_executive_summary_to_dict(self):
        """测试摘要转字典"""
        summary = ExecutiveSummary(
            scenario_name="轻伤场景",
            injured_player="Test",
            recovery_period="1 个月",
            revenue_impact_summary="损失",
            revenue_impact_pct=-5.0,
            win_prob_impact=-3.0,
        )
        
        data = summary.to_dict()
        
        assert data["scenario_name"] == "轻伤场景"
        assert data["revenue_impact_pct"] == -5.0


class TestTechnicalDetail:
    """测试技术细节"""
    
    def test_technical_detail_creation(self):
        """测试技术细节创建"""
        detail = TechnicalDetail(
            scenario=LIGHT_INJURY,
            monthly_revenues=[85.0, 86.0, 90.0],
            monthly_win_probs=[0.45, 0.46, 0.48],
        )
        
        assert len(detail.monthly_revenues) == 3
    
    def test_technical_detail_to_json_light(self):
        """T411: 测试轻伤技术细节 JSON 格式"""
        detail = TechnicalDetail(
            scenario=LIGHT_INJURY,
            monthly_revenues=[85.0],
            monthly_win_probs=[0.45],
            baseline_comparison={
                "baseline_revenue": 100.0,
                "injury_revenue": 85.0,
            },
        )
        
        json_str = detail.to_json()
        data = json.loads(json_str)
        
        assert data["scenario"]["severity"] == "light"
        assert data["scenario"]["delta"] == 0.2
        assert data["monthly_revenues"] == [85.0]
    
    def test_technical_detail_to_table(self):
        """测试技术细节表格格式"""
        detail = TechnicalDetail(
            scenario=LIGHT_INJURY,
            monthly_revenues=[85.0, 86.0],
            monthly_win_probs=[0.45, 0.46],
        )
        
        table = detail.to_table()
        
        assert "月份" in table
        assert "收入" in table
        assert "胜率" in table


class TestOutputFormatter:
    """测试 OutputFormatter 类"""
    
    def test_formatter_creation(self):
        """测试格式化器创建"""
        formatter = OutputFormatter()
        assert formatter.config == {}
    
    def test_render_executive_summary_light(self):
        """测试渲染轻伤管理层摘要"""
        formatter = OutputFormatter()
        
        summary = formatter.render_executive_summary(
            scenario=LIGHT_INJURY,
            injured_player_name="Jalen Brunson",
            revenue_impact_pct=-5.0,
            win_prob_impact=-3.0,
            baseline_revenue=100.0,
            adjusted_revenue=95.0,
        )
        
        assert summary.scenario_name == "轻伤场景"
        assert summary.injured_player == "Jalen Brunson"
        assert summary.recovery_period == "1 个月"
        assert len(summary.key_recommendations) > 0
    
    def test_render_technical_detail_light(self):
        """测试渲染轻伤技术细节"""
        formatter = OutputFormatter()
        
        detail = formatter.render_technical_detail(
            scenario=LIGHT_INJURY,
            monthly_decisions=[{"action": "continue"}],
            monthly_revenues=[95.0],
            monthly_win_probs=[0.48],
        )
        
        assert detail.scenario == LIGHT_INJURY
        assert detail.monthly_revenues == [95.0]
    
    def test_format_comparison(self):
        """测试基线比较格式化"""
        formatter = OutputFormatter()
        
        comparison = formatter.format_comparison(
            no_injury_revenue=100.0,
            current_state_revenue=95.0,
            injury_revenue=85.0,
        )
        
        assert comparison["absolute_impact"]["difference"] == -15.0
        assert comparison["relative_impact"]["difference"] == -10.0


class TestInjuryAnalysisReport:
    """测试完整报告"""
    
    def test_report_render_executive(self):
        """测试只渲染摘要"""
        summary = ExecutiveSummary(
            scenario_name="轻伤",
            injured_player="Test",
            recovery_period="1mo",
            revenue_impact_summary="loss",
            revenue_impact_pct=-5.0,
            win_prob_impact=-3.0,
        )
        detail = TechnicalDetail(
            scenario=LIGHT_INJURY,
            monthly_revenues=[95.0],
            monthly_win_probs=[0.48],
        )
        
        report = InjuryAnalysisReport(
            executive_summary=summary,
            technical_detail=detail,
        )
        
        output = report.render(OutputLevel.EXECUTIVE)
        assert "轻伤" in output
    
    def test_report_render_technical(self):
        """测试只渲染技术细节"""
        summary = ExecutiveSummary(
            scenario_name="轻伤",
            injured_player="Test",
            recovery_period="1mo",
            revenue_impact_summary="loss",
            revenue_impact_pct=-5.0,
            win_prob_impact=-3.0,
        )
        detail = TechnicalDetail(
            scenario=LIGHT_INJURY,
            monthly_revenues=[95.0],
            monthly_win_probs=[0.48],
        )
        
        report = InjuryAnalysisReport(
            executive_summary=summary,
            technical_detail=detail,
        )
        
        output = report.render(OutputLevel.TECHNICAL)
        # 应该是 JSON 格式
        data = json.loads(output)
        assert "scenario" in data
