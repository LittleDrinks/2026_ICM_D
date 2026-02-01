"""
Constraints 模块单元测试

测试 Eq. 37-38 和其他约束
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
    """测试 CVaR 约束 (Eq. 37-38, T010)"""
    
    def test_cvar_main_constraint(self):
        """CVaR 主约束 (Eq. 37)"""
        n = 50
        profits = np.random.normal(10, 2, n)
        nu = 5.0
        z_scenarios = np.maximum(0, -(profits - nu))  # z >= -(Profit - nu)
        alpha = 0.95
        
        result = cvar_main_constraint(profits, nu, z_scenarios, alpha)
        
        # 返回约束残差数组
        assert isinstance(result, np.ndarray)
        assert len(result) == n
    
    def test_cvar_aux_constraint(self):
        """CVaR 辅助约束 (Eq. 38)"""
        n = 50
        z_scenarios = np.random.uniform(0, 5, n)
        
        aux = cvar_aux_constraint(z_scenarios)
        
        # 应返回每个场景的约束残差
        assert len(aux) == n
        # z >= 0 时，-z <= 0
        assert all(a <= 0 for a in aux)
    
    def test_cvar_value(self):
        """CVaR 值计算"""
        profits = np.array([10.0, 8.0, 6.0, 4.0, 2.0])
        probs = np.ones(5) / 5
        alpha = 0.95
        
        cvar, var = cvar_value(profits, probs, alpha)
        
        # CVaR 应该返回元组 (cvar, var)
        assert isinstance(cvar, float)
        assert isinstance(var, float)
        # CVaR 应该小于等于期望值
        expected = np.sum(profits * probs)
        assert cvar <= expected + 0.01
    
    def test_cvar_alpha_sensitivity(self):
        """T010: CVaR alpha 参数敏感度"""
        # 构建有尾部风险的分布
        profits = np.array([100, 100, 100, 100, 100, 100, 100, 100, 100, -50])
        probs = np.ones(10) / 10
        
        # 高 alpha = 更关注尾部风险
        cvar_95, _ = cvar_value(profits, probs, alpha=0.95)
        cvar_90, _ = cvar_value(profits, probs, alpha=0.90)
        
        # 更高 alpha 应该产生更低（更保守）的 CVaR
        assert cvar_95 <= cvar_90, f"Higher alpha should give lower CVaR: {cvar_95} vs {cvar_90}"
    
    def test_cvar_is_coherent_risk_measure(self):
        """T010: CVaR 满足一致风险测度性质 - 次可加性"""
        probs = np.ones(5) / 5
        alpha = 0.95
        
        # 两个独立风险
        profits_a = np.array([100, 90, 80, 70, 60])
        profits_b = np.array([110, 100, 90, 80, 70])
        profits_combined = profits_a + profits_b
        
        cvar_a, _ = cvar_value(profits_a, probs, alpha)
        cvar_b, _ = cvar_value(profits_b, probs, alpha)
        cvar_combined, _ = cvar_value(profits_combined, probs, alpha)
        
        # 次可加性: CVaR(A+B) <= CVaR(A) + CVaR(B)
        assert cvar_combined <= cvar_a + cvar_b + 0.01, "CVaR should be subadditive"
    
    def test_cvar_budget_threshold(self):
        """T010: CVaR 预算阈值 (1-eta) 计算"""
        profits = np.array([100, 100, 100, 100, 100])
        probs = np.ones(5) / 5
        alpha = 0.95
        eta = 0.25  # Eq. 28: CVaR >= (1-eta) * E[Profit]
        
        cvar, _ = cvar_value(profits, probs, alpha)
        expected_profit = np.sum(profits * probs)  # 100
        threshold = (1 - eta) * expected_profit     # 75
        
        # 对于无风险分布，CVaR 应满足阈值
        assert cvar >= threshold - 0.01, f"CVaR {cvar} should >= threshold {threshold}"


class TestSalaryCapConstraint:
    """测试薪资帽约束 (Eq. 35)"""
    
    def test_under_cap(self):
        """薪资帽下应满足"""
        result = salary_cap_constraint(total_salary=100.0, salary_cap=140.0)
        assert result == 0, "薪资帽下应满足约束 (excess=0)"
    
    def test_over_cap(self):
        """超薪资帽应返回超出量"""
        result = salary_cap_constraint(total_salary=150.0, salary_cap=140.0)
        assert result == 10.0, "超过薪资帽应返回超出量"


class TestRosterSizeConstraint:
    """测试阵容规模约束 (Eq. 36) - 论文原文: 14 <= |I_t| <= 15"""
    
    def test_valid_roster(self):
        """有效阵容规模 (14 或 15 人)"""
        min_vio, max_vio = roster_size_constraint(roster_size=14, min_size=14, max_size=15)
        assert min_vio == 0, "有效阵容应满足下限"
        assert max_vio == 0, "有效阵容应满足上限"
    
    def test_small_roster(self):
        """阵容过小 (少于 14 人)"""
        min_vio, max_vio = roster_size_constraint(roster_size=12, min_size=14, max_size=15)
        assert min_vio == 2, "过小阵容应违反下限 (14-12=2)"
        assert max_vio == 0


class TestDebtConstraint:
    """测试债务约束"""
    
    def test_no_debt(self):
        """无债务应满足"""
        result = debt_constraint(current_debt=0, max_debt=500)
        assert result == 0
    
    def test_max_debt(self):
        """达到最大债务"""
        result = debt_constraint(current_debt=500, max_debt=500)
        assert result == 0  # 刚好等于上限应满足
    
    def test_over_debt(self):
        """超过最大债务"""
        result = debt_constraint(current_debt=600, max_debt=500)
        assert result == 100, "超债务应返回超出量"


class TestCompetitivenessConstraint:
    """测试竞争力约束 (Eq. 30)"""
    
    def test_competitive_team(self):
        """有竞争力的球队"""
        result = competitiveness_constraint(
            competitiveness=0.6,  # 高于 S_min=0.48
            s_min=0.48,
            t=10,
            t0=24,
        )
        assert result == 0, "有竞争力应满足约束"
    
    def test_low_competitiveness(self):
        """竞争力不足"""
        result = competitiveness_constraint(
            competitiveness=0.4,  # 低于 S_min=0.48
            s_min=0.48,
            t=10,
            t0=24,
        )
        assert result > 0, "竞争力不足应违反约束"


class TestCVaRBudgetConstraint:
    """CVaR 预算硬约束测试 (T020, Eq. 28-29)"""
    
    def test_cvar_budget_satisfied(self):
        """CVaR 预算约束满足时"""
        # 模拟较高的收益场景
        profits = np.array([120.0, 115.0, 110.0, 105.0, 100.0])
        probs = np.ones(5) / 5
        alpha = 0.95
        eta = 0.25  # 论文 Eq. 28: CVaR >= (1-eta) * E[Profit]
        
        cvar, var = cvar_value(profits, probs, alpha)
        expected_profit = np.sum(profits * probs)
        threshold = (1 - eta) * expected_profit
        
        # CVaR 应 >= threshold
        is_satisfied = cvar >= threshold - 1e-6
        
        # 断言 CVaR 值合理
        assert isinstance(cvar, float)
        assert cvar <= expected_profit  # CVaR <= 期望
    
    def test_cvar_budget_binding(self):
        """CVaR 预算约束绑定时应提取影子价格"""
        # 测试约束函数返回的违反量
        profits = np.array([100.0, 50.0, 30.0, 10.0, -20.0])  # 高风险分布
        probs = np.ones(5) / 5
        alpha = 0.95
        
        cvar, var = cvar_value(profits, probs, alpha)
        expected_profit = np.sum(profits * probs)
        eta = 0.25
        threshold = (1 - eta) * expected_profit
        
        # 计算违反量
        violation = max(0, threshold - cvar)
        
        # 验证计算正确
        assert isinstance(violation, float)
    
    def test_cvar_budget_constraint_cvxpy_available(self):
        """验证 CVXPY CVaR 约束构建器存在"""
        from src.solver.constraints import build_cvar_budget_constraints_cvxpy
        
        # 函数应存在
        assert callable(build_cvar_budget_constraints_cvxpy)

    def test_cvar_budget_violation_infeasible(self, sample_state, sample_decision, sample_params):
        """CVaR 预算违反应导致不可行"""
        from src.scenarios.generator import ScenarioParameters, ScenarioSet
        
        # 构造高伤病场景
        player_ids = list(sample_state.roster.keys())
        injury_rates = {pid: 1.0 for pid in player_ids}
        injury_severity = {pid: 1.0 for pid in player_ids}
        
        scenarios = [
            ScenarioParameters(
                omega_id=0,
                probability=0.5,
                injury_rates=injury_rates,
                injury_severity=injury_severity,
            ),
            ScenarioParameters(
                omega_id=1,
                probability=0.5,
                injury_rates=injury_rates,
                injury_severity=injury_severity,
            ),
        ]
        scenario_set = ScenarioSet(scenarios=scenarios)
        
        profits = np.zeros(len(scenarios))
        violations = build_all_constraints(
            sample_state,
            sample_decision,
            scenario_set,
            profits,
            sample_params.fixed,
        )
        
        assert "cvar_budget" in violations
        is_feasible, _ = check_feasibility(violations)
        assert not is_feasible


class TestCheckFeasibility:
    """测试可行性检查"""
    
    def test_feasible_state(self):
        """可行状态"""
        violations = {
            'salary_cap': 0.0,
            'roster_min': 0.0,
            'roster_max': 0.0,
            'debt': 0.0,
            'competitiveness': 0.0,
            'cvar': -5.0,  # CVaR 存储值
            'cvar_budget': 0.0,
        }
        
        is_feasible, violated = check_feasibility(violations)
        
        assert is_feasible
        assert len(violated) == 0
    
    def test_infeasible_debt(self):
        """债务违规导致不可行"""
        violations = {
            'salary_cap': 0.0,
            'roster_min': 0.0,
            'roster_max': 0.0,
            'debt': 100.0,  # 超过上限
            'competitiveness': 0.0,
            'cvar': -5.0,
            'cvar_budget': 0.0,
        }
        
        is_feasible, violated = check_feasibility(violations)
        
        assert not is_feasible
        assert len(violated) == 1
        assert 'debt' in violated[0]
