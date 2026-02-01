"""
输入加载和验证

论文章节: Table 1 (Input Parameters)
"""

from pathlib import Path
from typing import Dict, List, Optional, Union
import yaml
import json

from src.core.params import InputParameters, FixedParameters, ConfigurableParameters, InitialStateParameters
from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
from src.core.types import Position, ContractType
import numpy as np


def load_inputs(
    config_path: Optional[Union[str, Path]] = None,
    **overrides,
) -> InputParameters:
    """
    加载输入参数
    
    Args:
        config_path: 配置文件路径（YAML）
        **overrides: 参数覆盖
        
    Returns:
        InputParameters: 加载的输入参数
    """
    if config_path is not None:
        params = InputParameters.from_yaml(str(config_path))
    else:
        params = InputParameters()
    
    # 应用覆盖
    for key, value in overrides.items():
        if hasattr(params.fixed, key):
            setattr(params.fixed, key, value)
        elif hasattr(params.configurable, key):
            setattr(params.configurable, key, value)
        elif hasattr(params.initial, key):
            setattr(params.initial, key, value)
    
    return params


def validate_inputs(params: InputParameters) -> List[str]:
    """
    验证输入参数完整性
    
    Args:
        params: 输入参数
        
    Returns:
        List[str]: 错误列表（空列表表示验证通过）
    """
    return params.validate()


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
