"""
tests/unit/test_inputs.py

测试输入参数加载与验证 (T034 - User Story 8)
确保 Table A1 的 60+ 参数全部有对应加载接口
"""

import pytest
import tempfile
import os
import yaml
import json

from src.engine.inputs import (
    load_inputs,
    validate_inputs,
    load_initial_state,
    load_roster_from_file,
    generate_mock_roster,
    export_inputs_template,
)
from src.core.params import (
    InputParameters,
    FixedParameters,
    ConfigurableParameters,
    InitialStateParameters,
)
from src.core.types import Position, ContractType


class TestLoadInputs:
    """测试 load_inputs 函数"""
    
    def test_load_inputs_defaults(self):
        """测试加载默认参数"""
        params = load_inputs()
        
        assert params is not None
        assert isinstance(params, InputParameters)
        assert params.fixed.H == 120
        assert params.fixed.alpha == 0.95
        assert params.configurable.n_scenarios == 100
    
    def test_load_inputs_from_yaml(self, tmp_path):
        """测试从 YAML 文件加载参数"""
        config = {
            'fixed': {
                'H': 60,
                'delta_t': 2,
                'alpha': 0.90,
                'eta': 0.30,
            },
            'configurable': {
                'n_scenarios': 50,
                'random_seed': 123,
            },
            'initial': {
                'initial_cash': 100.0,
                'initial_debt': 50.0,
            },
        }
        config_file = tmp_path / "test_config.yaml"
        with open(config_file, 'w') as f:
            yaml.safe_dump(config, f)
        
        params = load_inputs(config_path=str(config_file))
        
        assert params.fixed.H == 60
        assert params.fixed.alpha == 0.90
        assert params.configurable.n_scenarios == 50
        assert params.initial.initial_cash == 100.0
    
    def test_load_inputs_with_overrides(self):
        """测试参数覆盖"""
        params = load_inputs(H=48, alpha=0.99, n_scenarios=200)
        
        assert params.fixed.H == 48
        assert params.fixed.alpha == 0.99
        assert params.configurable.n_scenarios == 200
    
    def test_load_inputs_yaml_with_overrides(self, tmp_path):
        """测试 YAML 加载后再覆盖"""
        config = {
            'fixed': {'H': 60},
            'configurable': {'n_scenarios': 50},
            'initial': {},
        }
        config_file = tmp_path / "test_config.yaml"
        with open(config_file, 'w') as f:
            yaml.safe_dump(config, f)
        
        params = load_inputs(config_path=str(config_file), H=72)
        
        # 覆盖应生效
        assert params.fixed.H == 72
        # 其他参数保持 YAML 值
        assert params.configurable.n_scenarios == 50


class TestValidateInputs:
    """测试输入参数验证"""
    
    def test_validate_valid_params(self):
        """测试有效参数验证通过"""
        params = InputParameters()
        errors = validate_inputs(params)
        assert errors == []
    
    def test_validate_invalid_alpha(self):
        """测试无效 alpha 被检测"""
        params = InputParameters()
        params.fixed.alpha = 1.5  # 无效：应在 (0, 1)
        
        errors = validate_inputs(params)
        assert len(errors) > 0
        assert any("alpha" in e for e in errors)
    
    def test_validate_invalid_eta(self):
        """测试无效 eta 被检测"""
        params = InputParameters()
        params.fixed.eta = -0.1  # 无效：应在 (0, 1)
        
        errors = validate_inputs(params)
        assert len(errors) > 0
        assert any("eta" in e for e in errors)
    
    def test_validate_invalid_n_scenarios(self):
        """测试无效场景数被检测"""
        params = InputParameters()
        params.configurable.n_scenarios = 0  # 无效：应 > 0
        
        errors = validate_inputs(params)
        assert len(errors) > 0
        assert any("n_scenarios" in e for e in errors)
    
    def test_validate_invalid_initial_cash(self):
        """测试无效初始现金被检测"""
        params = InputParameters()
        params.initial.initial_cash = -10.0  # 无效：应 >= 0
        
        errors = validate_inputs(params)
        assert len(errors) > 0
        assert any("initial_cash" in e for e in errors)


class TestLoadInitialState:
    """测试初始状态加载"""
    
    def test_load_initial_state_mock(self):
        """测试使用 mock 阵容加载初始状态"""
        params = InputParameters()
        state = load_initial_state(params)
        
        assert state is not None
        assert state.t == 0
        assert len(state.roster) > 0
        assert state.finance.cash == params.initial.initial_cash
        assert state.finance.debt == params.initial.initial_debt
    
    def test_load_initial_state_from_csv(self, tmp_path):
        """测试从 CSV 文件加载阵容"""
        import csv
        
        roster_file = tmp_path / "roster.csv"
        with open(roster_file, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'player_id', 'name', 'position', 'age', 'experience',
                'pps', 'potential', 'durability', 'salary', 'remaining_years',
                'contract_type'
            ])
            writer.writeheader()
            writer.writerow({
                'player_id': 'test_player_01',
                'name': 'Test Player',
                'position': 'PG',
                'age': 25,
                'experience': 3,
                'pps': 75.0,
                'potential': 1.1,
                'durability': 85.0,
                'salary': 15.0,
                'remaining_years': 3,
                'contract_type': 'STANDARD',
            })
        
        params = InputParameters()
        state = load_initial_state(params, roster_file=str(roster_file))
        
        assert len(state.roster) == 1
        player = state.roster['test_player_01']
        assert player.name == 'Test Player'
        assert player.pps == 75.0
        assert player.position == Position.PG
    
    def test_load_initial_state_from_json(self, tmp_path):
        """测试从 JSON 文件加载阵容"""
        roster_file = tmp_path / "roster.json"
        roster_data = [
            {
                'player_id': 'player_json_01',
                'name': 'JSON Player',
                'position': 'C',
                'age': 28,
                'experience': 6,
                'pps': 80.0,
                'potential': 0.9,
                'durability': 70.0,
                'salary': 25.0,
                'remaining_years': 2,
                'contract_type': 'MAX',
            }
        ]
        with open(roster_file, 'w') as f:
            json.dump(roster_data, f)
        
        params = InputParameters()
        state = load_initial_state(params, roster_file=str(roster_file))
        
        assert len(state.roster) == 1
        player = state.roster['player_json_01']
        assert player.name == 'JSON Player'
        assert player.position == Position.C
        assert player.contract_type == ContractType.MAX


class TestLoadRosterFromFile:
    """测试阵容文件加载"""
    
    def test_load_roster_yaml(self, tmp_path):
        """测试 YAML 格式阵容文件"""
        roster_file = tmp_path / "roster.yaml"
        roster_data = [
            {
                'player_id': 'yaml_player_01',
                'name': 'YAML Player',
                'position': 'SF',
                'age': 30,
                'experience': 8,
                'salary': 20.0,
            }
        ]
        with open(roster_file, 'w') as f:
            yaml.safe_dump(roster_data, f)
        
        roster = load_roster_from_file(str(roster_file))
        
        assert 'yaml_player_01' in roster
        assert roster['yaml_player_01'].position == Position.SF


class TestGenerateMockRoster:
    """测试模拟阵容生成"""
    
    def test_generate_default_roster(self):
        """测试默认 15 人阵容"""
        roster = generate_mock_roster()
        
        assert len(roster) == 15
        for player_id, player in roster.items():
            assert player.pps >= 20
            assert player.pps <= 95
            assert player.salary >= 1.0
    
    def test_generate_custom_size_roster(self):
        """测试自定义大小阵容"""
        roster = generate_mock_roster(n_players=10)
        assert len(roster) == 10
    
    def test_roster_position_distribution(self):
        """测试位置分布"""
        roster = generate_mock_roster(n_players=15)
        positions = [p.position for p in roster.values()]
        
        # 应该覆盖所有位置
        unique_positions = set(positions)
        assert len(unique_positions) == 5  # PG, SG, SF, PF, C


class TestExportInputsTemplate:
    """测试模板导出"""
    
    def test_export_template(self, tmp_path):
        """测试导出参数模板"""
        output_file = tmp_path / "template.yaml"
        export_inputs_template(str(output_file))
        
        assert output_file.exists()
        
        with open(output_file, 'r') as f:
            data = yaml.safe_load(f)
        
        assert 'fixed' in data
        assert 'configurable' in data
        assert 'initial' in data
        assert 'H' in data['fixed']


class TestTableA1Parameters:
    """测试论文 Table A1 中的所有必需参数"""
    
    def test_time_domain_parameters(self):
        """测试时间/时域参数: H, delta_t, T0, gamma"""
        params = InputParameters()
        
        # H: 规划期限
        assert hasattr(params.fixed, 'H')
        assert params.fixed.H > 0
        
        # delta_t: 时间步长
        assert hasattr(params.fixed, 'delta_t')
        assert params.fixed.delta_t > 0
        
        # T0: 竞争力窗口
        assert hasattr(params.fixed, 'T0')
        assert params.fixed.T0 > 0
    
    def test_risk_parameters(self):
        """测试风险参数: alpha, eta"""
        params = InputParameters()
        
        # alpha: CVaR 置信水平
        assert hasattr(params.fixed, 'alpha')
        assert 0 < params.fixed.alpha < 1
        
        # eta: 风险预算
        assert hasattr(params.fixed, 'eta')
        assert 0 < params.fixed.eta < 1
    
    def test_competitiveness_parameters(self):
        """测试竞争力参数: S_min"""
        params = InputParameters()
        
        # S_min: 最低竞争力阈值
        assert hasattr(params.fixed, 'S_min')
        assert 0 < params.fixed.S_min < 1
    
    def test_financial_constraint_parameters(self):
        """测试财务约束参数: r_debt, min_dscr, D_max"""
        params = InputParameters()
        
        # r_debt: 债务利率
        assert hasattr(params.fixed, 'r_debt')
        assert params.fixed.r_debt >= 0
        
        # min_dscr: 最低偿债覆盖率
        assert hasattr(params.fixed, 'min_dscr')
        assert params.fixed.min_dscr >= 1.0
        
        # D_max: 最大债务限额
        assert hasattr(params.fixed, 'D_max')
        assert params.fixed.D_max > 0
    
    def test_roster_constraint_parameters(self):
        """测试阵容约束参数: roster_min, roster_max"""
        params = InputParameters()
        
        # roster_min/max: 阵容人数范围
        assert hasattr(params.fixed, 'roster_min')
        assert hasattr(params.fixed, 'roster_max')
        assert 14 <= params.fixed.roster_min <= params.fixed.roster_max <= 15
    
    def test_performance_model_parameters(self):
        """测试绩效模型参数: a0, a1"""
        params = InputParameters()
        
        # a0, a1: 胜场映射参数 (Eq. 3)
        assert hasattr(params.configurable, 'a0')
        assert hasattr(params.configurable, 'a1')
    
    def test_chemistry_parameters(self):
        """测试化学反应参数: chem_base, chem_streak, chem_stability"""
        params = InputParameters()
        
        # 化学反应系数 (Eq. 5)
        assert hasattr(params.configurable, 'chem_base')
        assert hasattr(params.configurable, 'chem_streak')
        assert hasattr(params.configurable, 'chem_stability')
    
    def test_solver_parameters(self):
        """测试求解器参数"""
        params = InputParameters()
        
        # CVXPY 求解器配置
        assert hasattr(params.configurable, 'solver_backend')
        assert params.configurable.solver_backend in ['HIGHS', 'ECOS', 'SCS', 'OSQP', 'CLARABEL']
        
        assert hasattr(params.configurable, 'solver_timeout')
        assert params.configurable.solver_timeout > 0
        
        assert hasattr(params.configurable, 'mip_gap')
        assert params.configurable.mip_gap > 0
    
    def test_bundle_method_parameters(self):
        """测试 Bundle Method 参数 (Eq. 32)"""
        params = InputParameters()
        
        assert hasattr(params.configurable, 'bundle_max_iter')
        assert params.configurable.bundle_max_iter > 0
        
        assert hasattr(params.configurable, 'bundle_tol')
        assert params.configurable.bundle_tol > 0
        
        assert hasattr(params.configurable, 'bundle_mu')
        assert params.configurable.bundle_mu > 0
    
    def test_lagrangian_parameters(self):
        """测试 Lagrangian 松弛参数 (Eq. 31)"""
        params = InputParameters()
        
        assert hasattr(params.configurable, 'lagrangian_max_iter')
        assert params.configurable.lagrangian_max_iter > 0
        
        assert hasattr(params.configurable, 'lagrangian_step_init')
        assert params.configurable.lagrangian_step_init > 0
        
        assert hasattr(params.configurable, 'lagrangian_step_decay')
        assert 0 < params.configurable.lagrangian_step_decay <= 1
    
    def test_w_grid_search_parameters(self):
        """测试 w* 网格搜索参数"""
        params = InputParameters()
        
        assert hasattr(params.configurable, 'w_grid_min')
        assert hasattr(params.configurable, 'w_grid_max')
        assert hasattr(params.configurable, 'w_grid_step')
        
        assert 0 <= params.configurable.w_grid_min < params.configurable.w_grid_max <= 1
        assert params.configurable.w_grid_step > 0
    
    def test_initial_state_parameters(self):
        """测试初始状态参数"""
        params = InputParameters()
        
        # 财务初始状态
        assert hasattr(params.initial, 'initial_cash')
        assert params.initial.initial_cash >= 0
        
        assert hasattr(params.initial, 'initial_debt')
        assert params.initial.initial_debt >= 0
        
        # 联盟参数
        assert hasattr(params.initial, 'cap_2026')
        assert params.initial.cap_2026 > 0
        
        assert hasattr(params.initial, 'cap_growth')
        
        # 市场参数
        assert hasattr(params.initial, 'initial_fan_sat')
        assert 0 <= params.initial.initial_fan_sat <= 1
        
        assert hasattr(params.initial, 'initial_brand')
        assert params.initial.initial_brand > 0
    
    def test_scenario_generation_parameters(self):
        """测试场景生成参数"""
        params = InputParameters()
        
        assert hasattr(params.configurable, 'n_scenarios')
        assert params.configurable.n_scenarios > 0
        
        assert hasattr(params.configurable, 'random_seed')


class TestParameterRangeValidation:
    """测试参数范围边界情况"""
    
    def test_alpha_boundary(self):
        """测试 alpha 边界值"""
        # 接近边界但有效的值
        fixed = FixedParameters(alpha=0.01)
        assert fixed.alpha == 0.01
        
        fixed = FixedParameters(alpha=0.99)
        assert fixed.alpha == 0.99
        
        # 无效值应抛出异常
        with pytest.raises(AssertionError):
            FixedParameters(alpha=0.0)
        
        with pytest.raises(AssertionError):
            FixedParameters(alpha=1.0)
    
    def test_eta_boundary(self):
        """测试 eta 边界值"""
        fixed = FixedParameters(eta=0.01)
        assert fixed.eta == 0.01
        
        with pytest.raises(AssertionError):
            FixedParameters(eta=0.0)
    
    def test_H_boundary(self):
        """测试 H 边界值"""
        # 需要同时设置 T0 <= H
        fixed = FixedParameters(H=1, T0=1)
        assert fixed.H == 1
        
        with pytest.raises(AssertionError):
            FixedParameters(H=0)
        
        with pytest.raises(AssertionError):
            FixedParameters(H=-10)
    
    def test_solver_backend_validation(self):
        """测试求解器后端验证"""
        valid_backends = ['HIGHS', 'ECOS', 'SCS', 'OSQP', 'CLARABEL']
        
        for backend in valid_backends:
            cfg = ConfigurableParameters(solver_backend=backend)
            assert cfg.solver_backend == backend
        
        with pytest.raises(AssertionError):
            ConfigurableParameters(solver_backend='INVALID')


class TestInputParametersConsistency:
    """测试参数一致性"""
    
    def test_T0_le_H(self):
        """测试 T0 <= H 约束"""
        # 有效情况
        fixed = FixedParameters(H=120, T0=24)
        assert fixed.T0 <= fixed.H
        
        # 边界情况
        fixed = FixedParameters(H=24, T0=24)
        assert fixed.T0 == fixed.H
        
        # 无效情况
        with pytest.raises(AssertionError):
            FixedParameters(H=12, T0=24)  # T0 > H
    
    def test_roster_min_le_max(self):
        """测试 roster_min <= roster_max 约束"""
        fixed = FixedParameters(roster_min=14, roster_max=15)
        assert fixed.roster_min <= fixed.roster_max
    
    def test_w_grid_min_lt_max(self):
        """测试 w_grid_min < w_grid_max 约束"""
        cfg = ConfigurableParameters(w_grid_min=0.0, w_grid_max=1.0)
        assert cfg.w_grid_min < cfg.w_grid_max
        
        with pytest.raises(AssertionError):
            ConfigurableParameters(w_grid_min=0.5, w_grid_max=0.5)
