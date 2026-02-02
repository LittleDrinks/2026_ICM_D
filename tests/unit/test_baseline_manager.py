"""
Task 5: 基线管理器单元测试
"""

import pytest
from src.modules.baseline_manager import (
    BaselineManager,
    BaselineResult,
    DualBaselineComparison,
)
from src.modules.injury_analysis import InjuryAnalysisConfig


class TestBaselineResult:
    """测试 BaselineResult 数据类"""
    
    def test_baseline_result_creation(self):
        """测试基线结果创建"""
        result = BaselineResult(
            baseline_type="no_injury",
            horizon_months=12,
        )
        
        assert result.baseline_type == "no_injury"
        assert result.horizon_months == 12
        assert result.total_revenue == 0.0


class TestDualBaselineComparison:
    """测试双基线比较"""
    
    def test_absolute_revenue_impact(self):
        """测试绝对收入影响计算"""
        no_injury = BaselineResult(
            baseline_type="no_injury",
            total_revenue=100.0,
        )
        current_state = BaselineResult(
            baseline_type="current_state",
            total_revenue=95.0,
        )
        injury = BaselineResult(
            baseline_type="injury",
            total_revenue=85.0,
        )
        
        comparison = DualBaselineComparison(
            no_injury_baseline=no_injury,
            current_state_baseline=current_state,
            injury_result=injury,
        )
        
        # 绝对影响: 85 - 100 = -15
        assert comparison.absolute_revenue_impact == -15.0
        assert comparison.absolute_revenue_impact_pct == -15.0
    
    def test_relative_revenue_impact(self):
        """测试相对收入影响计算"""
        no_injury = BaselineResult(
            baseline_type="no_injury",
            total_revenue=100.0,
        )
        current_state = BaselineResult(
            baseline_type="current_state",
            total_revenue=95.0,
        )
        injury = BaselineResult(
            baseline_type="injury",
            total_revenue=85.0,
        )
        
        comparison = DualBaselineComparison(
            no_injury_baseline=no_injury,
            current_state_baseline=current_state,
            injury_result=injury,
        )
        
        # 相对影响: 85 - 95 = -10
        assert comparison.relative_revenue_impact == -10.0


class TestBaselineManager:
    """测试 BaselineManager 类"""
    
    def test_manager_creation(self):
        """测试管理器创建"""
        manager = BaselineManager()
        assert manager.engine is None
        assert manager.config is not None
    
    def test_compute_no_injury_baseline_light(self):
        """T407: 无引擎时的无伤病基线计算"""
        manager = BaselineManager()
        
        # 无引擎时应返回空结果
        result = manager.compute_no_injury_baseline(
            initial_state=None,
            horizon_months=12,
        )
        
        assert result.baseline_type == "no_injury"
        assert result.horizon_months == 12
        assert len(result.monthly_revenues) == 12
    
    def test_compute_current_state_baseline_light(self):
        """T408: 当前状态基线计算"""
        manager = BaselineManager()
        
        result = manager.compute_current_state_baseline(
            initial_state=None,
            horizon_months=12,
        )
        
        assert result.baseline_type == "current_state"
    
    def test_dual_baseline_comparison_light(self):
        """测试双基线比较"""
        manager = BaselineManager()
        
        injury_result = BaselineResult(
            baseline_type="injury",
            total_revenue=85.0,
        )
        
        comparison = manager.compute_dual_baseline_comparison(
            initial_state=None,
            injury_result=injury_result,
            horizon_months=12,
        )
        
        assert comparison.injury_result.total_revenue == 85.0
    
    def test_cache_functionality(self):
        """测试缓存功能"""
        manager = BaselineManager()
        
        # 第一次调用
        result1 = manager.compute_no_injury_baseline(None, 12)
        
        # 第二次调用应该使用缓存
        result2 = manager.compute_no_injury_baseline(None, 12)
        
        # 清除缓存
        manager.clear_cache()
        assert len(manager._cache) == 0
