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
    """测试多期累积目标函数 (FR-A03, Eq. 30)"""
    
    def test_single_period(self):
        """单期累积等于加权值"""
        profit_seq = [100.0]
        cvar_seq = [80.0]
        w = 0.7
        
        J = compute_cumulative_objective(profit_seq, cvar_seq, w, gamma=0.95)
        expected = 0.7 * 100.0 + 0.3 * 80.0
        
        assert abs(J - expected) < 0.01
    
    def test_multi_period_discounting(self):
        """SC-002: 多期累积正确折现"""
        profit_seq = [100.0, 100.0, 100.0]
        cvar_seq = [80.0, 80.0, 80.0]
        w = 1.0  # 只考虑利润
        gamma = 0.95
        
        J = compute_cumulative_objective(profit_seq, cvar_seq, w, gamma)
        
        # 手动计算: 100 + 0.95*100 + 0.95^2*100
        expected = 100 + 0.95 * 100 + (0.95 ** 2) * 100
        
        assert abs(J - expected) < 0.01, f"Expected {expected}, got {J}"
    
    def test_terminal_value_discounting(self):
        """SC-002: 终端价值正确折现"""
        profit_seq = [100.0] * 12  # 12 个月
        cvar_seq = [80.0] * 12
        w = 1.0
        gamma = 0.95
        terminal_value = 500.0
        
        J = compute_cumulative_objective(
            profit_seq, cvar_seq, w, gamma, terminal_value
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
                [100, 100], [80.0], w=0.5
            )
    
    def test_weight_bounds(self):
        """权重 w 影响利润和绩效的相对权重"""
        profit_seq = [100.0]
        cvar_seq = [50.0]  # 使用相同量级以便比较
        
        # w=1 时只考虑利润
        J_profit = compute_cumulative_objective(profit_seq, cvar_seq, w=1.0)
        assert abs(J_profit - 100.0) < 0.01
        
        # w=0 时只考虑 CVaR
        J_cvar = compute_cumulative_objective(profit_seq, cvar_seq, w=0.0)
        assert abs(J_cvar - 50.0) < 0.01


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
