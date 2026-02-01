"""
输入加载和验证

论文章节: Table 1 (Input Parameters) / Table A1 (Appendix)

本模块确保论文 Table A1 中定义的所有 60+ 必需输入参数
都有对应的数据加载接口 (User Story 8)。
"""

from pathlib import Path
from typing import Dict, List, Optional, Union, Any
import yaml
import json
import logging

from src.core.params import InputParameters, FixedParameters, ConfigurableParameters, InitialStateParameters
from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
from src.core.types import Position, ContractType
import numpy as np

logger = logging.getLogger(__name__)

# Table A1 必需参数列表 (User Story 8)
TABLE_A1_FIXED_PARAMS = [
    'H', 'delta_t', 'T0', 'alpha', 'eta', 'S_min',
    'r_debt', 'min_dscr', 'D_max', 'roster_min', 'roster_max'
]

TABLE_A1_CONFIGURABLE_PARAMS = [
    'a0', 'a1', 'chem_base', 'chem_streak', 'chem_stability',
    'coach_effect', 'sat_alpha', 'sat_beta', 'n_scenarios', 'random_seed',
    'solver_backend', 'solver_verbose', 'solver_timeout', 'mip_gap',
    'bundle_max_iter', 'bundle_tol', 'bundle_step', 'bundle_mu', 'bundle_m_L', 'bundle_size',
    'lagrangian_max_iter', 'lagrangian_step_init', 'lagrangian_step_decay',
    'w_grid_min', 'w_grid_max', 'w_grid_step'
]

TABLE_A1_INITIAL_PARAMS = [
    'initial_cash', 'initial_debt', 'cap_2026', 'cap_growth',
    'roster_file', 'initial_fan_sat', 'initial_brand'
]


def load_inputs(
    config_path: Optional[Union[str, Path]] = None,
    validate: bool = True,
    **overrides,
) -> InputParameters:
    """
    加载输入参数
    
    Args:
        config_path: 配置文件路径（YAML）
        validate: 是否验证参数完整性（默认 True）
        **overrides: 参数覆盖
        
    Returns:
        InputParameters: 加载的输入参数
        
    Raises:
        ValueError: 如果 validate=True 且参数验证失败
    """
    if config_path is not None:
        params = InputParameters.from_yaml(str(config_path))
        logger.info(f"从 {config_path} 加载输入参数")
    else:
        params = InputParameters()
        logger.info("使用默认输入参数")
    
    # 应用覆盖
    for key, value in overrides.items():
        if hasattr(params.fixed, key):
            setattr(params.fixed, key, value)
            logger.debug(f"覆盖固定参数 {key} = {value}")
        elif hasattr(params.configurable, key):
            setattr(params.configurable, key, value)
            logger.debug(f"覆盖可配置参数 {key} = {value}")
        elif hasattr(params.initial, key):
            setattr(params.initial, key, value)
            logger.debug(f"覆盖初始参数 {key} = {value}")
        else:
            logger.warning(f"未知参数覆盖: {key}")
    
    # 验证参数
    if validate:
        errors = validate_inputs(params)
        if errors:
            error_msg = "参数验证失败:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)
    
    return params


def validate_inputs(params: InputParameters) -> List[str]:
    """
    验证输入参数完整性
    
    检查论文 Table A1 中定义的所有必需参数是否存在且在有效范围内。
    
    Args:
        params: 输入参数
        
    Returns:
        List[str]: 错误列表（空列表表示验证通过）
    """
    errors = params.validate()
    
    # 额外的 Table A1 完整性检查
    errors.extend(_validate_table_a1_completeness(params))
    
    # 参数一致性检查
    errors.extend(_validate_parameter_consistency(params))
    
    return errors


def _validate_table_a1_completeness(params: InputParameters) -> List[str]:
    """
    检查 Table A1 参数完整性
    
    Args:
        params: 输入参数
        
    Returns:
        List[str]: 缺失参数错误列表
    """
    errors = []
    
    # 检查固定参数
    for param in TABLE_A1_FIXED_PARAMS:
        if not hasattr(params.fixed, param):
            errors.append(f"缺少固定参数: {param}")
    
    # 检查可配置参数
    for param in TABLE_A1_CONFIGURABLE_PARAMS:
        if not hasattr(params.configurable, param):
            errors.append(f"缺少可配置参数: {param}")
    
    # 检查初始状态参数
    for param in TABLE_A1_INITIAL_PARAMS:
        if not hasattr(params.initial, param):
            errors.append(f"缺少初始状态参数: {param}")
    
    return errors


def _validate_parameter_consistency(params: InputParameters) -> List[str]:
    """
    检查参数一致性约束
    
    Args:
        params: 输入参数
        
    Returns:
        List[str]: 一致性错误列表
    """
    errors = []
    
    # T0 <= H
    if params.fixed.T0 > params.fixed.H:
        errors.append(f"T0 ({params.fixed.T0}) 必须 <= H ({params.fixed.H})")
    
    # roster_min <= roster_max
    if params.fixed.roster_min > params.fixed.roster_max:
        errors.append(f"roster_min ({params.fixed.roster_min}) 必须 <= roster_max ({params.fixed.roster_max})")
    
    # w_grid_min < w_grid_max
    if params.configurable.w_grid_min >= params.configurable.w_grid_max:
        errors.append(f"w_grid_min ({params.configurable.w_grid_min}) 必须 < w_grid_max ({params.configurable.w_grid_max})")
    
    # solver_backend 有效性
    valid_backends = {'HIGHS', 'ECOS', 'SCS', 'OSQP', 'CLARABEL'}
    if params.configurable.solver_backend not in valid_backends:
        errors.append(f"无效的 solver_backend: {params.configurable.solver_backend}，有效值: {valid_backends}")
    
    return errors


def get_table_a1_summary(params: InputParameters) -> Dict[str, Any]:
    """
    生成 Table A1 参数摘要
    
    Args:
        params: 输入参数
        
    Returns:
        Dict: 参数摘要字典
    """
    return {
        'time_domain': {
            'H (months)': params.fixed.H,
            'delta_t (months)': params.fixed.delta_t,
            'T0 (months)': params.fixed.T0,
        },
        'risk_parameters': {
            'alpha (CVaR level)': params.fixed.alpha,
            'eta (risk budget)': params.fixed.eta,
        },
        'competitiveness': {
            'S_min': params.fixed.S_min,
        },
        'financial_constraints': {
            'r_debt': params.fixed.r_debt,
            'min_dscr': params.fixed.min_dscr,
            'D_max ($M)': params.fixed.D_max,
        },
        'roster_constraints': {
            'roster_min': params.fixed.roster_min,
            'roster_max': params.fixed.roster_max,
        },
        'solver_config': {
            'backend': params.configurable.solver_backend,
            'timeout (s)': params.configurable.solver_timeout,
            'mip_gap': params.configurable.mip_gap,
        },
        'scenario_generation': {
            'n_scenarios': params.configurable.n_scenarios,
            'random_seed': params.configurable.random_seed,
        },
        'initial_state': {
            'cash ($M)': params.initial.initial_cash,
            'debt ($M)': params.initial.initial_debt,
            'cap_2026 ($M)': params.initial.cap_2026,
        },
    }


def load_initial_state(
    params: InputParameters,
    roster_file: Optional[str] = None,
) -> State:
    """
    加载初始状态
    
    Args:
        params: 输入参数
        roster_file: 阵容文件路径（可选）
        
    Returns:
        State: 初始状态 S_0
    """
    # 加载阵容
    if roster_file is not None:
        roster = load_roster_from_file(roster_file)
    elif params.initial.roster_file is not None:
        roster = load_roster_from_file(params.initial.roster_file)
    else:
        # 使用模拟阵容
        roster = generate_mock_roster()
    
    # 构建初始状态
    return State(
        t=0,
        roster=roster,
        chemistry=ChemistryState(
            streak=0,
            days_stable=90,  # 假设阵容稳定了 3 个月
            win_rate_recent=0.5,
            roster_changes=0,
        ),
        finance=FinancialState(
            cash=params.initial.initial_cash,
            debt=params.initial.initial_debt,
            cumulative_profit=0.0,
            salary_cap=params.initial.cap_2026,
            luxury_tax_threshold=params.initial.cap_2026 * 1.21,  # 约 121% of cap
            apron=params.initial.cap_2026 * 1.35,  # 约 135% of cap
        ),
        market=MarketState(
            tv_revenue=100.0,  # 假设 $100M/年
            fan_satisfaction=params.initial.initial_fan_sat,
            market_saturation=0.6,
            brand_value=params.initial.initial_brand,
        ),
        uncertainty=UncertaintyEstimates(),
    )


def load_roster_from_file(filepath: str) -> Dict[str, PlayerState]:
    """
    从文件加载阵容
    
    Args:
        filepath: CSV 或 JSON 文件路径
        
    Returns:
        Dict[str, PlayerState]: 阵容字典
    """
    path = Path(filepath)
    
    if path.suffix == '.json':
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    elif path.suffix in ['.yaml', '.yml']:
        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
    else:
        # CSV
        import csv
        data = []
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
    
    roster = {}
    for player_data in data:
        player = PlayerState(
            player_id=player_data['player_id'],
            name=player_data['name'],
            position=Position[player_data['position']],
            age=int(player_data['age']),
            experience=int(player_data['experience']),
            pps=float(player_data.get('pps', 50.0)),
            potential=float(player_data.get('potential', 1.0)),
            durability=float(player_data.get('durability', 80.0)),
            salary=float(player_data['salary']),
            remaining_years=int(player_data.get('remaining_years', 2)),
            contract_type=ContractType[player_data.get('contract_type', 'STANDARD')],
        )
        roster[player.player_id] = player
    
    return roster


def generate_mock_roster(n_players: int = 15) -> Dict[str, PlayerState]:
    """
    生成模拟阵容
    
    Args:
        n_players: 球员数量
        
    Returns:
        Dict[str, PlayerState]: 模拟阵容
    """
    np.random.seed(42)
    
    positions = list(Position)
    roster = {}
    
    for i in range(n_players):
        player_id = f"player_{i:02d}"
        position = positions[i % len(positions)]
        age = np.random.randint(19, 38)
        experience = min(age - 19, np.random.randint(0, 15))
        
        # PPS 基于年龄分布
        if 25 <= age <= 30:
            base_pps = 60
        elif age < 25:
            base_pps = 45
        else:
            base_pps = 55 - (age - 30) * 2
        
        pps = np.clip(base_pps + np.random.normal(0, 10), 20, 95)
        
        # 薪资基于 PPS
        salary = max(1.0, pps / 100 * 40 + np.random.normal(0, 5))
        
        player = PlayerState(
            player_id=player_id,
            name=f"Mock Player {i+1}",
            position=position,
            age=age,
            experience=experience,
            pps=pps,
            potential=np.clip(1.2 - (age - 22) * 0.02 + np.random.normal(0, 0.1), 0.5, 1.5),
            durability=np.clip(80 + np.random.normal(0, 10), 50, 100),
            salary=salary,
            remaining_years=np.random.randint(0, 5),
            contract_type=ContractType.STANDARD,
        )
        roster[player_id] = player
    
    return roster


def export_inputs_template(output_path: str) -> None:
    """
    导出输入参数模板
    
    Args:
        output_path: 输出文件路径
    """
    template = InputParameters()
    template.to_yaml(output_path)
    print(f"模板已导出到: {output_path}")
