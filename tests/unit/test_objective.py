"""
Objective 模块单元测试

测试目标函数和累积计算 (Eq. 30)
"""

import pytest
import numpy as np

from src.solver.objective import (
    compute_cumulative_objective,
    compute_scenario_objectives,
    compute_objective,
)
from src.models.finance import compute_terminal_value_npv


class TestComputeCumulativeObjective:
    """测试多期累积目标函数 (FR-A03, Eq. 30, T009)"""
    
    def test_single_period(self):
        """单期累积等于加权值"""
        profit_seq = [100.0]
        perf_seq = [0.8]  # 绩效值 [0, 1]
        w = 0.7
        perf_scale = 100.0  # 使 0.8 -> 80.0
        
        J = compute_cumulative_objective(profit_seq, perf_seq, w, gamma=0.95, perf_scale=perf_scale)
        expected = 0.7 * 100.0 + 0.3 * (0.8 * perf_scale)
        
        assert abs(J - expected) < 0.01
    
    def test_multi_period_discounting(self):
        """SC-002: 多期累积正确折现"""
        profit_seq = [100.0, 100.0, 100.0]
        perf_seq = [0.8, 0.8, 0.8]
        w = 1.0  # 只考虑利润
        gamma = 0.95
        
        J = compute_cumulative_objective(profit_seq, perf_seq, w, gamma)
        
        # 手动计算: 100 + 0.95*100 + 0.95^2*100
        expected = 100 + 0.95 * 100 + (0.95 ** 2) * 100
        
        assert abs(J - expected) < 0.01, f"Expected {expected}, got {J}"
    
    def test_terminal_value_discounting(self):
        """SC-002: 终端价值正确折现"""
        profit_seq = [100.0] * 12  # 12 个月
        perf_seq = [0.8] * 12
        w = 1.0
        gamma = 0.95
        terminal_value = 500.0
        
        J = compute_cumulative_objective(
            profit_seq, perf_seq, w, gamma, terminal_value
        )
        
        # 终端价值折现: γ^12 * 500
        terminal_discount = gamma ** 12
        expected_terminal = terminal_discount * terminal_value
        
        # 累积利润折现和
        expected_profit = sum(gamma ** t * 100 for t in range(12))
        expected = expected_profit + expected_terminal
        
        assert abs(J - expected) < 0.01
    
    def test_length_mismatch_raises(self):
        """序列长度不匹配应抛出错误"""
        with pytest.raises(ValueError):
            compute_cumulative_objective(
                [100, 100], [0.8], w=0.5
            )
    
    def test_weight_bounds(self):
        """权重 w 影响利润和绩效的相对权重"""
        profit_seq = [100.0]
        perf_seq = [0.5]  # 绩效 0.5
        perf_scale = 100.0  # 缩放后 50.0
        
        # w=1 时只考虑利润
        J_profit = compute_cumulative_objective(profit_seq, perf_seq, w=1.0, perf_scale=perf_scale)
        assert abs(J_profit - 100.0) < 0.01
        
        # w=0 时只考虑绩效 (缩放后)
        J_perf = compute_cumulative_objective(profit_seq, perf_seq, w=0.0, perf_scale=perf_scale)
        assert abs(J_perf - 50.0) < 0.01
    
    def test_discount_rate_sensitivity(self):
        """T009: 折现率敏感度测试"""
        profit_seq = [100.0] * 5
        perf_seq = [0.8] * 5
        w = 1.0
        
        # 高折现率（更低折现因子）
        J_low_gamma = compute_cumulative_objective(profit_seq, perf_seq, w, gamma=0.90)
        
        # 低折现率（更高折现因子）
        J_high_gamma = compute_cumulative_objective(profit_seq, perf_seq, w, gamma=0.99)
        
        # 更高 gamma 应产生更高累积值
        assert J_high_gamma > J_low_gamma, f"Higher gamma should give higher J: {J_high_gamma} vs {J_low_gamma}"
    
    def test_discount_convergence(self):
        """T009: 长期序列折现收敛"""
        # 无限期等价公式: sum(gamma^t * profit) = profit / (1 - gamma)
        profit = 100.0
        gamma = 0.95
        
        # 使用足够长的序列接近无限和
        long_seq = [profit] * 100
        perf_seq = [0.8] * 100
        w = 1.0
        
        J = compute_cumulative_objective(long_seq, perf_seq, w, gamma)
        theoretical_infinite = profit / (1 - gamma)  # 2000
        
        # 100期应该接近理论极限（约 99.4%）
        ratio = J / theoretical_infinite
        assert ratio > 0.99, f"Long sequence should approach infinite sum: ratio={ratio:.4f}"
    
    def test_objective_monotonicity(self):
        """T009: 目标函数单调性 - 更高利润更高目标"""
        perf_seq = [0.8] * 5
        w = 0.7
        gamma = 0.95
        
        J_low = compute_cumulative_objective([50.0] * 5, perf_seq, w, gamma)
        J_mid = compute_cumulative_objective([100.0] * 5, perf_seq, w, gamma)
        J_high = compute_cumulative_objective([150.0] * 5, perf_seq, w, gamma)
        
        assert J_low < J_mid < J_high, "Higher profits should give higher objective"


class TestComputeTerminalValueNPV:
    """测试球员 NPV 终端价值计算 (FR-A04, FR-B05)"""
    
    def test_empty_roster(self):
        """空阵容返回 0"""
        npv = compute_terminal_value_npv({})
        assert npv == 0.0
    
    def test_single_player(self, sample_player):
        """单球员 NPV 计算"""
        roster = {"p1": sample_player}
        npv = compute_terminal_value_npv(roster)
        
        # 根据公式计算预期值
        # annual_value = pps * 0.5 * potential
        # NPV = annual_value * discount_sum - salary * discount_sum
        assert npv >= 0  # 可能为 0 如果薪资超过产出
    
    def test_npv_increases_with_pps(self, sample_player):
        """高 PPS 球员有更高 NPV"""
        import copy
        
        low_pps = copy.deepcopy(sample_player)
        low_pps.pps = 40.0
        
        high_pps = copy.deepcopy(sample_player)
        high_pps.pps = 80.0
        
        npv_low = compute_terminal_value_npv({"p1": low_pps})
        npv_high = compute_terminal_value_npv({"p1": high_pps})
        
        # 不能保证都为正，但高 PPS 应该有更高价值
        assert npv_high >= npv_low


@pytest.fixture
def sample_player():
    """创建样本球员"""
    from src.core.state import PlayerState
    from src.core.types import Position
    
    return PlayerState(
        player_id="test_player",
        name="Test Player",
        position=Position.SG,
        age=25,
        experience=3,
        pps=65.0,
        potential=1.2,
        durability=80.0,
        salary=15.0,
        remaining_years=3,
    )
