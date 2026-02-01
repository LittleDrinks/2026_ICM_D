"""
测试 Proximal Bundle Method 求解器

任务: T111
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock

from src.solver.bundle import (
    BundleConfig,
    BundleElement,
    ProximalBundleMethod,
    grid_search_w,
    pareto_frontier,
)
from src.core.state import State, ChemistryState, FinancialState, MarketState
from src.core.types import Decision, SolverStatus
from src.core.params import FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet
from src.solver.objective import SolverResult


class TestBundleConfig:
    """测试 BundleConfig"""
    
    def test_default_values(self):
        """测试默认配置"""
        config = BundleConfig()
        
        assert config.max_iter == 100
        assert config.tol == 1e-4
        assert config.mu == 1.0
        assert config.m_L == 0.1
        assert config.bundle_size == 20
        assert config.step_size_init == 0.1
    
    def test_custom_values(self):
        """测试自定义配置"""
        config = BundleConfig(
            max_iter=50,
            tol=1e-6,
            mu=2.0,
        )
        
        assert config.max_iter == 50
        assert config.tol == 1e-6
        assert config.mu == 2.0


class TestBundleElement:
    """测试 BundleElement"""
    
    def test_creation(self):
        """测试 Bundle 元素创建"""
        x = np.array([1.0, 2.0, 3.0])
        g = np.array([0.1, 0.2, 0.3])
        
        element = BundleElement(x=x, f=10.0, g=g, linearization_error=0.01)
        
        np.testing.assert_array_equal(element.x, x)
        assert element.f == 10.0
        np.testing.assert_array_equal(element.g, g)
        assert element.linearization_error == 0.01
    
    def test_default_linearization_error(self):
        """测试默认线性化误差"""
        element = BundleElement(
            x=np.array([1.0]),
            f=5.0,
            g=np.array([0.1]),
        )
        
        assert element.linearization_error == 0.0


class TestProximalBundleMethod:
    """测试 ProximalBundleMethod"""
    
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
    
    def test_initialization(self):
        """测试初始化"""
        solver = ProximalBundleMethod()
        
        assert solver.config is not None
        assert solver.bundle == []
        assert solver.history == []
    
    def test_custom_config(self):
        """测试自定义配置"""
        config = BundleConfig(max_iter=50)
        solver = ProximalBundleMethod(config=config)
        
        assert solver.config.max_iter == 50
    
    @patch('src.solver.bundle.compute_objective')
    @patch('src.solver.bundle.compute_subgradient')
    @patch('src.solver.bundle.build_decision_bounds')
    def test_solve_returns_result(
        self,
        mock_bounds,
        mock_subgradient,
        mock_objective,
        sample_state,
        mock_scenario_set,
    ):
        """测试 solve 返回 SolverResult"""
        # 配置 mocks
        mock_bounds.return_value = {
            f'x{i}': (0.0, 1.0) for i in range(17)
        }
        mock_objective.return_value = (100.0, {
            'expected_profit': 50.0,
            'cvar': 40.0,
            'worst_case_profit': 30.0,
        })
        mock_subgradient.return_value = np.zeros(17)
        
        # 配置低迭代次数
        config = BundleConfig(max_iter=2, tol=1e-10)
        solver = ProximalBundleMethod(config=config)
        
        params = FixedParameters()
        cfg = ConfigurableParameters()
        
        result = solver.solve(
            state=sample_state,
            scenario_set=mock_scenario_set,
            w=0.5,
            params=params,
            config=cfg,
        )
        
        # 验证返回类型
        assert isinstance(result, SolverResult)
        assert result.t == 0
        assert isinstance(result.decision, Decision)
        assert result.objective_value is not None
    
    @patch('src.solver.bundle.compute_objective')
    @patch('src.solver.bundle.compute_subgradient')
    @patch('src.solver.bundle.build_decision_bounds')
    def test_solve_updates_bundle(
        self,
        mock_bounds,
        mock_subgradient,
        mock_objective,
        sample_state,
        mock_scenario_set,
    ):
        """测试 solve 更新 bundle"""
        mock_bounds.return_value = {f'x{i}': (0.0, 1.0) for i in range(17)}
        mock_objective.return_value = (100.0, {
            'expected_profit': 50.0,
            'cvar': 40.0,
            'worst_case_profit': 30.0,
        })
        mock_subgradient.return_value = np.zeros(17)
        
        config = BundleConfig(max_iter=3)
        solver = ProximalBundleMethod(config=config)
        
        solver.solve(
            state=sample_state,
            scenario_set=mock_scenario_set,
            w=0.5,
            params=FixedParameters(),
            config=ConfigurableParameters(),
        )
        
        # Bundle 应该在迭代中被更新
        assert len(solver.bundle) >= 1
    
    @patch('src.solver.bundle.compute_objective')
    @patch('src.solver.bundle.compute_subgradient')
    @patch('src.solver.bundle.build_decision_bounds')
    def test_solve_records_history(
        self,
        mock_bounds,
        mock_subgradient,
        mock_objective,
        sample_state,
        mock_scenario_set,
    ):
        """测试 solve 记录历史"""
        mock_bounds.return_value = {f'x{i}': (0.0, 1.0) for i in range(17)}
        mock_objective.return_value = (100.0, {
            'expected_profit': 50.0,
            'cvar': 40.0,
            'worst_case_profit': 30.0,
        })
        mock_subgradient.return_value = np.zeros(17)
        
        config = BundleConfig(max_iter=5)
        solver = ProximalBundleMethod(config=config)
        
        solver.solve(
            state=sample_state,
            scenario_set=mock_scenario_set,
            w=0.5,
            params=FixedParameters(),
            config=ConfigurableParameters(),
        )
        
        # 历史应该被记录
        assert len(solver.history) > 0


class TestGridSearchW:
    """测试网格搜索"""
    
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
        return mock
    
    @patch.object(ProximalBundleMethod, 'solve')
    def test_grid_search_traverses_all_w(
        self,
        mock_solve,
        sample_state,
        mock_scenario_set,
    ):
        """测试网格搜索遍历所有 w 值"""
        # 模拟求解结果
        mock_result = Mock(spec=SolverResult)
        mock_result.objective_value = 100.0
        mock_result.expected_profit = 50.0
        mock_result.cvar_profit = 40.0
        mock_solve.return_value = mock_result
        
        params = FixedParameters()
        cfg = ConfigurableParameters()
        
        w_star, best_result = grid_search_w(
            state=sample_state,
            scenario_set=mock_scenario_set,
            params=params,
            config=cfg,
            w_min=0.0,
            w_max=1.0,
            w_step=0.25,
        )
        
        # 应该调用 5 次: w = 0.0, 0.25, 0.5, 0.75, 1.0
        assert mock_solve.call_count == 5
    
    @patch.object(ProximalBundleMethod, 'solve')
    def test_grid_search_returns_best(
        self,
        mock_solve,
        sample_state,
        mock_scenario_set,
    ):
        """测试网格搜索返回最优"""
        # 模拟不同 w 对应不同目标值
        objectives = {0.0: 80.0, 0.25: 90.0, 0.5: 100.0, 0.75: 95.0, 1.0: 85.0}
        
        def solve_side_effect(state, scenario_set, w, params, config):
            result = Mock(spec=SolverResult)
            result.objective_value = objectives.get(round(w, 2), 50.0)
            result.expected_profit = 50.0
            result.cvar_profit = 40.0
            return result
        
        mock_solve.side_effect = solve_side_effect
        
        params = FixedParameters()
        cfg = ConfigurableParameters()
        
        w_star, best_result = grid_search_w(
            state=sample_state,
            scenario_set=mock_scenario_set,
            params=params,
            config=cfg,
            w_min=0.0,
            w_max=1.0,
            w_step=0.25,
        )
        
        # 最优应该是 w=0.5，目标值=100
        assert w_star == pytest.approx(0.5, abs=0.01)


class TestParetoFrontier:
    """测试帕累托前沿"""
    
    def test_pareto_single_point(self):
        """测试单点情况"""
        result = Mock(spec=SolverResult)
        result.expected_profit = 100.0
        result.cvar_profit = 80.0
        
        results = [(0.5, result)]
        pareto = pareto_frontier(results)
        
        assert len(pareto) == 1
    
    def test_pareto_dominated_point(self):
        """测试被支配点被过滤"""
        result1 = Mock(spec=SolverResult)
        result1.expected_profit = 100.0
        result1.cvar_profit = 80.0
        
        result2 = Mock(spec=SolverResult)  # 被 result1 支配
        result2.expected_profit = 90.0
        result2.cvar_profit = 70.0
        
        results = [(0.5, result1), (0.3, result2)]
        pareto = pareto_frontier(results)
        
        # result2 被支配，只保留 result1
        assert len(pareto) == 1
        assert pareto[0][0] == 0.5
    
    def test_pareto_non_dominated(self):
        """测试非支配点保留"""
        result1 = Mock(spec=SolverResult)
        result1.expected_profit = 100.0
        result1.cvar_profit = 60.0
        
        result2 = Mock(spec=SolverResult)
        result2.expected_profit = 80.0
        result2.cvar_profit = 85.0
        
        results = [(0.7, result1), (0.3, result2)]
        pareto = pareto_frontier(results)
        
        # 两者互不支配，都保留
        assert len(pareto) == 2
