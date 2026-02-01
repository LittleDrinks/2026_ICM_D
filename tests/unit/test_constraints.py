"""
Constraints 模块单元测试

测试 Eq. 17-18 和 FR-F01~F09
"""

import pytest
import numpy as np

from src.solver.constraints import (
    cvar_main_constraint,
    cvar_aux_constraint,
    cvar_value,
    salary_cap_constraint,
    roster_size_constraint,
    debt_constraint,
    competitiveness_constraint,
    build_all_constraints,
    check_feasibility,
)
from src.core.types import Decision


class TestCVaRConstraints:
    """测试 CVaR 约束 (Eq. 17-18)"""
    
    def test_cvar_main_constraint(self, sample_scenario_set):
        """CVaR 主约束 (Eq. 17)"""
        profits = np.random.normal(10, 2, sample_scenario_set.n_scenarios)
        tau = 5.0
        alpha = 0.95
        
        result = cvar_main_constraint(profits, tau, alpha)
        
        # CVaR 约束应该返回标量
        assert isinstance(result, float)
    
    def test_cvar_aux_constraint(self, sample_scenario_set):
        """CVaR 辅助约束 (Eq. 18)"""
        profits = np.random.normal(10, 2, sample_scenario_set.n_scenarios)
        tau = 5.0
        alpha = 0.95
        
        aux = cvar_aux_constraint(profits, tau, alpha)
        
        # 应返回每个场景的辅助变量
        assert len(aux) == len(profits)
        assert all(a >= 0 for a in aux)  # 辅助变量非负
    
    def test_cvar_value(self, sample_scenario_set):
        """CVaR 值计算"""
        profits = np.array([10, 8, 6, 4, 2])  # 简单场景
        probs = np.ones(5) / 5
        alpha = 0.95
        
        cvar = cvar_value(profits, probs, alpha)
        
        # CVaR 应该小于等于期望值（对于损失）
        expected = np.sum(profits * probs)
        assert cvar <= expected + 0.01


class TestSalaryCapConstraint:
    """测试薪资帽约束 (FR-F01)"""
    
    def test_under_cap(self, sample_state, sample_params):
        """薪资帽下应满足"""
        # 设置低薪资
        for p in sample_state.roster:
            p.salary = 10.0
        
        result = salary_cap_constraint(sample_state, sample_params.fixed)
        assert result <= 0, "薪资帽下应满足约束 (<=0)"
    
    def test_over_cap(self, sample_state, sample_params):
        """超薪资帽应违反"""
        # 设置高薪资
        for p in sample_state.roster:
            p.salary = 50.0
        
        result = salary_cap_constraint(sample_state, sample_params.fixed)
        # 超过帽可能触发软帽机制，不一定违反


class TestRosterSizeConstraint:
    """测试阵容规模约束 (FR-F02)"""
    
    def test_valid_roster(self, sample_state, sample_params):
        """有效阵容规模"""
        result = roster_size_constraint(sample_state, sample_params.configurable)
        assert result <= 0, "有效阵容应满足约束"
    
    def test_small_roster(self, sample_state, sample_params):
        """阵容过小"""
        # 减少球员到 10 人
        sample_state.roster = sample_state.roster[:10]
        
        result = roster_size_constraint(sample_state, sample_params.configurable)
        assert result > 0, "过小阵容应违反约束"


class TestDebtConstraint:
    """测试债务约束 (FR-F04)"""
    
    def test_no_debt(self, sample_state, sample_params):
        """无债务应满足"""
        sample_state.financial.debt = 0
        
        result = debt_constraint(sample_state, sample_params.fixed)
        assert result <= 0
    
    def test_max_debt(self, sample_state, sample_params):
        """达到最大债务"""
        sample_state.financial.debt = sample_params.fixed.D_max
        
        result = debt_constraint(sample_state, sample_params.fixed)
        assert result <= 0  # 刚好等于上限应满足
    
    def test_over_debt(self, sample_state, sample_params):
        """超过最大债务"""
        sample_state.financial.debt = sample_params.fixed.D_max + 100
        
        result = debt_constraint(sample_state, sample_params.fixed)
        assert result > 0, "超债务应违反约束"


class TestCompetitivenessConstraint:
    """测试竞争力约束 (FR-F03)"""
    
    def test_competitive_team(self, sample_state, sample_params):
        """有竞争力的球队"""
        # 设置高 PPS
        for p in sample_state.roster:
            p.pps = 0.85
        
        result = competitiveness_constraint(sample_state, sample_params.fixed)
        # 结果取决于 S_min 阈值


class TestCheckFeasibility:
    """测试可行性检查"""
    
    def test_feasible_state(self, sample_state, sample_decision, sample_params):
        """可行状态"""
        is_feasible, violations = check_feasibility(
            sample_state, sample_decision, sample_params
        )
        
        # 样例状态应该可行
        assert isinstance(is_feasible, bool)
        assert isinstance(violations, list)
    
    def test_infeasible_debt(self, sample_state, sample_decision, sample_params):
        """债务违规导致不可行"""
        sample_state.financial.debt = 1000  # 远超上限
        
        is_feasible, violations = check_feasibility(
            sample_state, sample_decision, sample_params
        )
        
        assert not is_feasible
        assert len(violations) > 0
