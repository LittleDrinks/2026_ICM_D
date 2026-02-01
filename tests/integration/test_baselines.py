"""
Baselines 集成测试

测试基线策略对比
"""

import pytest
import numpy as np

from src.baselines import (
    GreedyWinBaseline,
    ProfitFirstBaseline,
    DeterministicBaseline,
    compute_m1_expected_profit,
    compute_m2_win_probability,
    compute_m3_cvar_ratio,
    compare_baselines,
)


class TestGreedyWinBaseline:
    """测试 B1: Greedy Win (w=0)"""
    
    @pytest.fixture
    def baseline(self, sample_params):
        return GreedyWinBaseline(sample_params)
    
    def test_w_value(self, baseline):
        """w 应为 0"""
        assert baseline.w == 0.0
    
    def test_name(self, baseline):
        """名称正确"""
        assert "B1" in baseline.name
        assert "w=0" in baseline.name


class TestProfitFirstBaseline:
    """测试 B2: Profit First (w=1)"""
    
    @pytest.fixture
    def baseline(self, sample_params):
        return ProfitFirstBaseline(sample_params)
    
    def test_w_value(self, baseline):
        """w 应为 1"""
        assert baseline.w == 1.0
    
    def test_name(self, baseline):
        """名称正确"""
        assert "B2" in baseline.name
        assert "w=1" in baseline.name


class TestDeterministicBaseline:
    """测试 B3: Deterministic"""
    
    @pytest.fixture
    def baseline(self, sample_params):
        return DeterministicBaseline(sample_params)
    
    def test_name(self, baseline):
        """名称正确"""
        assert "B3" in baseline.name
        assert "Deterministic" in baseline.name
    
    def test_solve_no_scenarios(self, baseline, sample_state):
        """不使用场景集求解"""
        result = baseline.solve(sample_state, scenario_set=None)
        
        assert result is not None
        assert result.decision is not None


class TestMetrics:
    """测试评估指标 M1, M2, M3"""
    
    @pytest.fixture
    def mock_results(self):
        """模拟结果"""
        from src.solver.objective import SolverResult
        from src.core.types import Decision, SolverStatus
        
        results = []
        for i in range(12):
            results.append(SolverResult(
                t=i,
                status=SolverStatus.OPTIMAL,
                decision=Decision(),
                objective_value=100.0 - i * 2,
                iterations=10,
                solve_time=0.5,
                expected_profit=10.0 + i,
                cvar_profit=8.0 + i * 0.5,
                worst_case_profit=5.0,
            ))
        return results
    
    def test_m1_expected_profit(self, mock_results):
        """M1: 期望累计利润"""
        m1 = compute_m1_expected_profit(mock_results)
        
        # 应为所有期的期望利润之和
        expected = sum(r.expected_profit for r in mock_results)
        assert abs(m1 - expected) < 0.01
    
    def test_m2_win_probability(self, mock_results):
        """M2: 盈利概率"""
        m2 = compute_m2_win_probability(mock_results)
        
        assert 0 <= m2 <= 1, f"M2 应在 [0,1]: {m2}"
    
    def test_m3_cvar_ratio(self, mock_results):
        """M3: CVaR/期望比率"""
        m3 = compute_m3_cvar_ratio(mock_results)
        
        # CVaR <= 期望，所以比率 <= 1
        assert m3 <= 1.0, f"M3 应 <= 1: {m3}"


class TestCompareBaselines:
    """测试基线对比"""
    
    def test_comparison_structure(self):
        """对比结果结构"""
        from src.solver.objective import SolverResult
        from src.core.types import Decision, SolverStatus
        
        # 创建简单的结果
        def make_results(expected_base):
            return [SolverResult(
                t=i,
                status=SolverStatus.OPTIMAL,
                decision=Decision(),
                objective_value=expected_base,
                iterations=10,
                solve_time=0.5,
                expected_profit=expected_base,
                cvar_profit=expected_base * 0.8,
                worst_case_profit=expected_base * 0.5,
            ) for i in range(3)]
        
        comparison = compare_baselines(
            nyk_results=make_results(100),
            b1_results=make_results(80),
            b2_results=make_results(110),
            b3_results=make_results(90),
        )
        
        # 检查结构
        assert 'NYK-ADMS' in comparison
        assert 'B1: Greedy Win' in comparison
        assert 'B2: Profit First' in comparison
        assert 'B3: Deterministic' in comparison
        
        # 检查指标存在
        for strategy in comparison.values():
            assert 'M1_expected_profit' in strategy
            assert 'M2_win_probability' in strategy
            assert 'M3_cvar_ratio' in strategy
