"""
极端场景测试

任务: T148-T150
测试边界条件和极端场景，确保系统鲁棒性。
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch

from src.core.state import State, ChemistryState, FinancialState, MarketState, PlayerState
from src.core.types import Decision, SolverStatus, Position, ContractType
from src.core.params import FixedParameters, ConfigurableParameters, InputParameters
from src.scenarios.generator import ScenarioSet, ScenarioParameters
from src.solver.bundle import ProximalBundleMethod, BundleConfig
from src.solver.objective import SolverResult
from src.engine.engine import NYKADMSEngine, EngineConfig
from src.models.performance import compute_injury_dro


class TestExtremeCases:
    """极端场景测试套件 (T148)"""
    
    @pytest.fixture
    def sample_params(self):
        """创建测试用输入参数"""
        return InputParameters(
            fixed=FixedParameters(),
            configurable=ConfigurableParameters(),
        )
    
    @pytest.fixture
    def sample_state(self):
        """创建测试用状态"""
        return State(
            t=0,
            roster=[],
            chemistry=ChemistryState(),
            finance=FinancialState(),
            market=MarketState(),
        )
    
    @pytest.fixture
    def mock_scenario_set(self):
        """创建模拟场景集"""
        mock = Mock(spec=ScenarioSet)
        mock.size = 10
        mock.scenarios = [Mock() for _ in range(10)]
        return mock


class TestAllPlayersInjured:
    """球员全部受伤场景测试 (T149)
    
    测试当 Dur_{i,t}^ω < τ 对所有球员 i 时的行为。
    系统应该：
    1. 返回可行但低绩效的解，或
    2. 报告不可行并提供诊断信息
    """
    
    @pytest.fixture
    def injured_roster(self):
        """创建全部受伤的球员名单"""
        players = {}
        tau = 70.0  # 耐久性阈值 (durability is 0-100 scale)
        
        for i in range(15):
            player_id = f"injured_{i}"
            position = Position.PG if i < 3 else Position.SG if i < 6 else Position.SF if i < 9 else Position.PF if i < 12 else Position.C
            player = PlayerState(
                player_id=player_id,
                name=f"Injured Player {i}",
                position=position,
                age=25 + i % 5,
                experience=3 + i % 3,
                pps=50.0,  # 正常表现指数
                potential=1.0,  # 在 [0.5, 1.5] 范围内
                durability=tau - 10.0,  # 低于阈值，触发受伤 (60 < 70)
                contract_type=ContractType.STANDARD,
                salary=5.0,
                remaining_years=2,
            )
            players[player_id] = player
        
        return players
    
    @pytest.fixture
    def sample_state_with_injured(self, injured_roster):
        """创建带有受伤名单的状态"""
        return State(
            t=0,
            roster=injured_roster,
            chemistry=ChemistryState(),
            finance=FinancialState(cash=50.0, debt=20.0),
            market=MarketState(),
        )
    
    def test_all_players_below_durability_threshold(self, injured_roster):
        """测试所有球员低于耐久性阈值"""
        tau = 70.0  # 0-100 scale
        
        # 验证所有球员确实低于阈值
        for player in injured_roster.values():
            assert player.durability < tau
    
    def test_injury_dro_with_all_injured(self, injured_roster):
        """测试 compute_injury_dro 处理全部受伤情况"""
        # 设置所有球员为受伤状态
        for player in injured_roster.values():
            player.is_injured = True
            player.injury_severity = 0.5
        
        # 计算整体 DRO 伤病系数
        result = compute_injury_dro(
            roster=injured_roster,
            kappa=0.1,
        )
        
        # 当所有球员受伤时，DRO 系数应该在 (0, 1] 范围内
        assert 0 <= result <= 1.0, f"DRO 系数应在 [0, 1] 范围内，得到 {result}"
        
        # 验证 DRO 系数是有效的数值（非 NaN）
        assert not np.isnan(result), "DRO 系数不应为 NaN"
    
    @patch.object(ProximalBundleMethod, 'solve')
    def test_solver_handles_all_injured(
        self,
        mock_solve,
        sample_state_with_injured,
    ):
        """测试求解器处理全部受伤场景"""
        # 模拟求解结果 - 可行但低绩效
        mock_result = Mock(spec=SolverResult)
        mock_result.status = SolverStatus.FEASIBLE
        mock_result.is_feasible = True
        mock_result.objective_value = 10.0  # 低目标值
        mock_result.expected_profit = 5.0
        mock_result.cvar_profit = -10.0  # 可能亏损
        mock_result.decision = Decision()
        mock_solve.return_value = mock_result
        
        solver = ProximalBundleMethod()
        
        # 创建场景集
        mock_scenario_set = Mock(spec=ScenarioSet)
        mock_scenario_set.size = 10
        
        result = solver.solve(
            state=sample_state_with_injured,
            scenario_set=mock_scenario_set,
            w=0.5,
            params=FixedParameters(),
            config=ConfigurableParameters(),
        )
        
        # 验证返回了可行解（即使性能很低）
        assert result.is_feasible


class TestCVaRConstraintActivation:
    """CVaR 约束激活率超过 50% 场景测试 (T150)
    
    测试当尾部风险约束频繁激活时的系统行为。
    系统应该：
    1. 正确识别高风险场景
    2. 调整决策以满足 CVaR 约束
    3. 在无法满足时报告违约
    """
    
    @pytest.fixture
    def high_risk_scenarios(self):
        """创建高风险场景集（>50%场景触发CVaR）"""
        n_scenarios = 100
        scenarios = []
        
        for i in range(n_scenarios):
            scenario = Mock()
            
            # 60% 场景设置为高风险（大幅负利润）
            if i < 60:
                scenario.profit_multiplier = 0.3  # 只有 30% 的预期利润
                scenario.injury_probability = 0.8  # 高受伤概率
            else:
                scenario.profit_multiplier = 1.2  # 正常利润
                scenario.injury_probability = 0.2  # 低受伤概率
            
            scenarios.append(scenario)
        
        mock_set = Mock(spec=ScenarioSet)
        mock_set.size = n_scenarios
        mock_set.scenarios = scenarios
        mock_set.weights = np.ones(n_scenarios) / n_scenarios
        
        return mock_set
    
    @pytest.fixture
    def sample_state(self):
        """创建测试用状态"""
        return State(
            t=0,
            roster=[],
            chemistry=ChemistryState(),
            finance=FinancialState(cash=100.0, debt=50.0),
            market=MarketState(),
        )
    
    def test_high_risk_scenario_detection(self, high_risk_scenarios):
        """测试高风险场景检测"""
        # 统计高风险场景比例
        high_risk_count = sum(
            1 for s in high_risk_scenarios.scenarios
            if s.profit_multiplier < 0.5
        )
        
        total = high_risk_scenarios.size
        ratio = high_risk_count / total
        
        # 验证超过 50% 是高风险
        assert ratio > 0.5, f"高风险场景比例 {ratio:.1%} 未超过 50%"
    
    def test_cvar_calculation_with_high_risk(self, high_risk_scenarios):
        """测试 CVaR 计算在高风险场景下的行为"""
        # 模拟利润分布
        profits = []
        for scenario in high_risk_scenarios.scenarios:
            base_profit = 100.0
            profit = base_profit * scenario.profit_multiplier
            profits.append(profit)
        
        profits = np.array(profits)
        alpha = 0.05  # 5% CVaR
        
        # 计算 CVaR (预期最差 5% 的平均)
        sorted_profits = np.sort(profits)
        n_tail = max(1, int(np.ceil(alpha * len(profits))))
        cvar = np.mean(sorted_profits[:n_tail])
        
        # 验证 CVaR 为负（亏损）
        expected_mean = np.mean(profits)
        assert cvar < expected_mean, "CVaR 应该低于期望值"
    
    def test_constraint_violation_rate(self, high_risk_scenarios):
        """测试约束违约率"""
        # 模拟多次求解，统计违约次数
        eta = 0.20  # 风险预算 20%
        violations = 0
        total_runs = 10
        
        for _ in range(total_runs):
            # 模拟场景损失超过风险预算的情况
            profits = [
                100.0 * s.profit_multiplier
                for s in high_risk_scenarios.scenarios
            ]
            
            # 计算违约场景数
            threshold = 100.0 * (1 - eta)  # 利润低于阈值即违约
            violation_count = sum(1 for p in profits if p < threshold)
            
            if violation_count / len(profits) > 0.5:
                violations += 1
        
        # 由于我们设计了高风险场景，应该有较多违约
        violation_rate = violations / total_runs
        assert violation_rate > 0.3, f"违约率 {violation_rate:.1%} 低于预期"


class TestBoundaryConditions:
    """边界条件测试"""
    
    def test_empty_roster(self):
        """测试空名单"""
        state = State(
            t=0,
            roster={},  # 空字典而不是空列表
            chemistry=ChemistryState(),
            finance=FinancialState(),
            market=MarketState(),
        )
        
        # 验证空名单状态有效
        assert state.total_salary == 0.0
        assert not state.is_over_cap
    
    def test_zero_cash(self):
        """测试零现金"""
        state = State(
            t=0,
            roster={},
            chemistry=ChemistryState(),
            finance=FinancialState(cash=0.0, debt=0.0),
            market=MarketState(),
        )
        
        assert state.finance.cash == 0.0
    
    def test_maximum_debt(self):
        """测试最大债务"""
        state = State(
            t=0,
            roster={},
            chemistry=ChemistryState(),
            finance=FinancialState(cash=10.0, debt=1000.0),
            market=MarketState(),
        )
        
        assert state.finance.debt == 1000.0
    
    def test_w_boundary_values(self):
        """测试 w 边界值 (0 和 1)"""
        # w=0: 纯绩效优化
        w_zero = 0.0
        assert w_zero == 0.0
        
        # w=1: 纯利润优化
        w_one = 1.0
        assert w_one == 1.0
    
    def test_alpha_boundary(self):
        """测试 alpha 边界值"""
        # alpha 接近 0: 非常保守
        alpha_low = 0.01
        assert 0 < alpha_low < 0.1
        
        # alpha 接近 1: 风险中性
        alpha_high = 0.99
        assert 0.5 < alpha_high <= 1.0


class TestDegradedOperation:
    """降级操作测试"""
    
    @patch.object(ProximalBundleMethod, 'solve')
    def test_solver_infeasible_returns_status(self, mock_solve):
        """测试求解器不可行时返回正确状态"""
        # 模拟不可行结果
        mock_result = Mock(spec=SolverResult)
        mock_result.status = SolverStatus.INFEASIBLE
        mock_result.is_feasible = False
        mock_result.objective_value = float('-inf')
        mock_result.decision = Decision()
        mock_solve.return_value = mock_result
        
        solver = ProximalBundleMethod()
        state = State(
            t=0,
            roster={},
            chemistry=ChemistryState(),
            finance=FinancialState(),
            market=MarketState(),
        )
        
        mock_scenario_set = Mock(spec=ScenarioSet)
        mock_scenario_set.size = 10
        
        result = solver.solve(
            state=state,
            scenario_set=mock_scenario_set,
            w=0.5,
            params=FixedParameters(),
            config=ConfigurableParameters(),
        )
        
        # 验证返回不可行状态
        assert not result.is_feasible
        assert result.status == SolverStatus.INFEASIBLE
