"""
测试 w* 校准模块

任务: T131-T132
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock

from src.solver.calibration import (
    WStarSearch,
    WStarSearchConfig,
    CalibrationResult,
    calibrate_w,
)
from src.core.state import State, ChemistryState, FinancialState, MarketState
from src.core.types import Decision, SolverStatus
from src.core.params import InputParameters, FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet
from src.solver.objective import SolverResult


class TestWStarSearchConfig:
    """测试 WStarSearchConfig"""
    
    def test_default_values(self):
        """测试默认配置值"""
        config = WStarSearchConfig()
        
        assert config.w_min == 0.0
        assert config.w_max == 1.0
        assert config.w_step == 0.05
        assert config.s_sat_threshold == 0.48
        assert config.horizon_months == 24
        assert config.verbose is True
    
    def test_custom_values(self):
        """测试自定义配置"""
        config = WStarSearchConfig(
            w_min=0.2,
            w_max=0.8,
            w_step=0.1,
            s_sat_threshold=0.5,
            horizon_months=12,
            verbose=False,
        )
        
        assert config.w_min == 0.2
        assert config.w_max == 0.8
        assert config.w_step == 0.1
        assert config.s_sat_threshold == 0.5
        assert config.horizon_months == 12
        assert config.verbose is False


class TestCalibrationResult:
    """测试 CalibrationResult"""
    
    def test_creation(self):
        """测试结果创建"""
        result = CalibrationResult(
            w_star=0.35,
            is_feasible=True,
            evaluations=[(0.3, False, 100.0, 0.45), (0.35, True, 110.0, 0.50)],
            total_time=5.0,
        )
        
        assert result.w_star == 0.35
        assert result.is_feasible is True
        assert len(result.evaluations) == 2
        assert result.total_time == 5.0


class TestWStarSearch:
    """测试 WStarSearch 类"""
    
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
    
    def test_initialization(self, sample_params):
        """测试初始化"""
        searcher = WStarSearch(params=sample_params)
        
        assert searcher.params == sample_params
        assert searcher.config is not None
        assert searcher.solver is not None
        assert searcher.evaluations == []
    
    def test_custom_config(self, sample_params):
        """测试自定义配置"""
        config = WStarSearchConfig(w_step=0.1)
        searcher = WStarSearch(params=sample_params, config=config)
        
        assert searcher.config.w_step == 0.1
    
    @patch.object(WStarSearch, 'evaluate_w')
    def test_grid_search_all_candidates(self, mock_evaluate, sample_params, sample_state, mock_scenario_set):
        """测试网格搜索遍历所有候选 w (T131)"""
        # 配置：w ∈ {0.0, 0.2, 0.4, 0.6, 0.8, 1.0}
        config = WStarSearchConfig(
            w_min=0.0,
            w_max=1.0,
            w_step=0.2,
            verbose=False,
        )
        searcher = WStarSearch(params=sample_params, config=config)
        
        # 模拟评估结果：只有 w >= 0.4 可行
        def evaluate_side_effect(w, initial_state, scenario_set):
            is_feasible = w >= 0.4
            objective = 100.0 + w * 50
            s_sat = 0.45 if w < 0.4 else 0.50
            return is_feasible, objective, [s_sat] * 24
        
        mock_evaluate.side_effect = evaluate_side_effect
        
        # 执行网格搜索
        w_star, found_feasible = searcher.grid_search(
            initial_state=sample_state,
            scenario_set=mock_scenario_set,
        )
        
        # 验证遍历了所有候选 w
        assert mock_evaluate.call_count == 6  # 0.0, 0.2, 0.4, 0.6, 0.8, 1.0
        
        # 验证返回最小可行 w*
        assert found_feasible is True
        assert w_star == pytest.approx(0.4, abs=0.01)
        
        # 验证评估记录
        assert len(searcher.evaluations) == 6
        
        # 验证调用的 w 值
        called_w_values = [call.kwargs['w'] for call in mock_evaluate.call_args_list]
        expected_w_values = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
        for expected, actual in zip(expected_w_values, called_w_values):
            assert actual == pytest.approx(expected, abs=0.01)
    
    @patch.object(WStarSearch, 'evaluate_w')
    def test_grid_search_no_feasible(self, mock_evaluate, sample_params, sample_state, mock_scenario_set):
        """测试无可行解的情况"""
        config = WStarSearchConfig(
            w_min=0.0,
            w_max=1.0,
            w_step=0.5,
            verbose=False,
        )
        searcher = WStarSearch(params=sample_params, config=config)
        
        # 所有 w 都不可行
        mock_evaluate.return_value = (False, 50.0, [0.30] * 24)
        
        w_star, found_feasible = searcher.grid_search(
            initial_state=sample_state,
            scenario_set=mock_scenario_set,
        )
        
        assert found_feasible is False
        assert w_star == 1.0  # 返回最大值
    
    @patch.object(WStarSearch, 'evaluate_w')
    def test_grid_search_returns_minimum_feasible(self, mock_evaluate, sample_params, sample_state, mock_scenario_set):
        """测试返回最小可行 w*"""
        config = WStarSearchConfig(
            w_min=0.0,
            w_max=1.0,
            w_step=0.25,
            verbose=False,
        )
        searcher = WStarSearch(params=sample_params, config=config)
        
        # w=0.25 是第一个可行的
        def evaluate_side_effect(w, initial_state, scenario_set):
            is_feasible = w >= 0.25
            return is_feasible, 100.0, [0.50 if is_feasible else 0.40] * 24
        
        mock_evaluate.side_effect = evaluate_side_effect
        
        w_star, found_feasible = searcher.grid_search(
            initial_state=sample_state,
            scenario_set=mock_scenario_set,
        )
        
        assert found_feasible is True
        assert w_star == pytest.approx(0.25, abs=0.01)


class TestEvaluateW:
    """测试 evaluate_w 方法"""
    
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
    
    @patch('src.models.dynamics.step_state')
    @patch('src.models.performance.compute_competitiveness')
    def test_evaluate_w_uses_full_solver(
        self,
        mock_competitiveness,
        mock_step_state,
        sample_params,
        sample_state,
        mock_scenario_set,
    ):
        """测试 evaluate_w 使用完整求解器 (T132)"""
        # 配置 mocks
        mock_competitiveness.return_value = 45  # wins
        mock_step_state.return_value = sample_state.copy()
        
        # 创建搜索器
        config = WStarSearchConfig(horizon_months=3, verbose=False)
        searcher = WStarSearch(params=sample_params, config=config)
        
        # 创建 mock solver
        mock_solver = Mock()
        mock_result = Mock(spec=SolverResult)
        mock_result.is_feasible = True
        mock_result.objective_value = 100.0
        mock_result.decision = Decision()
        mock_solver.solve.return_value = mock_result
        
        # 替换 solver
        searcher.solver = mock_solver
        
        # 执行评估
        is_feasible, objective, s_sat_history = searcher.evaluate_w(
            w=0.5,
            initial_state=sample_state,
            scenario_set=mock_scenario_set,
        )
        
        # 验证调用了完整求解器 (solve 方法)
        assert mock_solver.solve.call_count == 3  # horizon_months = 3
        
        # 验证求解器调用参数
        call_args = mock_solver.solve.call_args_list[0]
        assert call_args.kwargs['w'] == 0.5
        assert call_args.kwargs['scenario_set'] == mock_scenario_set


class TestCalibrateW:
    """测试便捷函数 calibrate_w"""
    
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
    
    @patch.object(WStarSearch, 'run')
    def test_calibrate_w_function(self, mock_run, sample_params, sample_state, mock_scenario_set):
        """测试 calibrate_w 便捷函数"""
        expected_result = CalibrationResult(
            w_star=0.35,
            is_feasible=True,
        )
        mock_run.return_value = expected_result
        
        result = calibrate_w(
            initial_state=sample_state,
            scenario_set=mock_scenario_set,
            params=sample_params,
            w_min=0.1,
            w_max=0.9,
            w_step=0.1,
            verbose=False,
        )
        
        assert result == expected_result
        mock_run.assert_called_once()
