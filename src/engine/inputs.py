"""
输入加载和验证

论文章节: Table 1 (Input Parameters) / Table A1 (Appendix)

本模块确保论文 Table A1 中定义的所有 60+ 必需输入参数
都有对应的数据加载接口 (User Story 8)。

T006: 连接获取输入基础路径和演示选择
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
import yaml
import json
import logging
import csv

from src.core.params import InputParameters, FixedParameters, ConfigurableParameters, InitialStateParameters
from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
from src.core.types import Position, ContractType
import numpy as np

logger = logging.getLogger(__name__)


# ============================================================================
# T006: 获取策略输入数据类
# ============================================================================

@dataclass
class RosterPlayer:
    """阵容球员 (T006)"""
    player_id: str
    name: str
    position: str
    age: int
    pps: float
    O: float = 0.0
    I: float = 0.0
    P: float = 0.0
    D: float = 0.0
    R: float = 0.0
    A: float = 0.0
    B: float = 0.0
    durability: float = 80.0
    salary_m: float = 0.0
    expected_minutes: float = 20.0
    remaining_years: int = 2
    
    @classmethod
    def from_csv_row(cls, row: Dict[str, str]) -> 'RosterPlayer':
        """从 CSV 行构建"""
        return cls(
            player_id=row['player_id'],
            name=row['name'],
            position=row['position'],
            age=int(row['age']),
            pps=float(row['pps']),
            O=float(row.get('O', 0)),
            I=float(row.get('I', 0)),
            P=float(row.get('P', 0)),
            D=float(row.get('D', 0)),
            R=float(row.get('R', 0)),
            A=float(row.get('A', 0)),
            B=float(row.get('B', 0)),
            durability=float(row.get('durability', 80)),
            salary_m=float(row['salary_m']),
            expected_minutes=float(row.get('expected_minutes', 20)),
            remaining_years=int(row.get('remaining_years', 2)),
        )
    
    def to_player_state(self) -> PlayerState:
        """转换为 PlayerState"""
        return PlayerState(
            player_id=self.player_id,
            name=self.name,
            position=Position[self.position],
            age=self.age,
            experience=max(0, self.age - 19),
            pps=self.pps / 100.0,  # 归一化到 0-1
            potential=max(0.5, 1.2 - (self.age - 22) * 0.02),
            durability=self.durability,
            salary=self.salary_m,
            remaining_years=self.remaining_years,
            contract_type=ContractType.STANDARD,
        )


@dataclass
class FinanceData:
    """财务数据 (T006)"""
    gate_base: float = 80.0
    merch_base: float = 30.0
    sponsor_per: float = 3.0
    tv_base: float = 100.0
    fixed_ops: float = 50.0
    staff_base: float = 10.0
    initial_cash: float = 50.0
    initial_debt: float = 100.0
    wacc: float = 0.08
    growth_rate: float = 0.03
    
    @classmethod
    def from_csv(cls, filepath: Union[str, Path]) -> 'FinanceData':
        """从 CSV 加载"""
        data = {}
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = row['item']
                data[key] = float(row['base_value'])
        
        return cls(
            gate_base=data.get('gate_base', 80.0),
            merch_base=data.get('merch_base', 30.0),
            sponsor_per=data.get('sponsor_per', 3.0),
            tv_base=data.get('tv_base', 100.0),
            fixed_ops=data.get('fixed_ops', 50.0),
            staff_base=data.get('staff_base', 10.0),
            initial_cash=data.get('initial_cash', 50.0),
            initial_debt=data.get('initial_debt', 100.0),
            wacc=data.get('wacc', 0.08),
            growth_rate=data.get('growth_rate', 0.03),
        )


@dataclass
class VenueData:
    """场馆数据 (T006)"""
    venue_name: str = "Madison Square Garden"
    capacity: int = 19812
    base_ticket_price: float = 150.0
    premium_seats: int = 4500
    ad_slots: int = 45
    food_revenue_per_game_m: float = 0.8
    maintenance_cost_m: float = 2.5
    
    @classmethod
    def from_csv(cls, filepath: Union[str, Path]) -> 'VenueData':
        """从 CSV 加载"""
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            row = next(reader)  # 只读取第一行
        
        return cls(
            venue_name=row['venue_name'],
            capacity=int(row['capacity']),
            base_ticket_price=float(row['base_ticket_price']),
            premium_seats=int(row.get('premium_seats', 4500)),
            ad_slots=int(row.get('ad_slots', 45)),
            food_revenue_per_game_m=float(row.get('food_revenue_per_game_m', 0.8)),
            maintenance_cost_m=float(row.get('maintenance_cost_m', 2.5)),
        )


@dataclass
class CoachData:
    """教练数据 (T006)"""
    coach_id: str = "C01"
    name: str = "Head Coach"
    score: float = 1.0
    specialty: str = "balanced"
    years_experience: int = 10
    win_rate_career: float = 0.5
    
    @classmethod
    def from_csv(cls, filepath: Union[str, Path]) -> 'CoachData':
        """从 CSV 加载"""
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            row = next(reader)  # 只读取第一行（主教练）
        
        return cls(
            coach_id=row['coach_id'],
            name=row['name'],
            score=float(row['score']),
            specialty=row.get('specialty', 'balanced'),
            years_experience=int(row.get('years_experience', 10)),
            win_rate_career=float(row.get('win_rate_career', 0.5)),
        )


@dataclass
class MacroData:
    """宏观经济数据 (T006)"""
    monthly_data: List[Dict[str, float]] = field(default_factory=list)
    
    @classmethod
    def from_csv(cls, filepath: Union[str, Path]) -> 'MacroData':
        """从 CSV 加载"""
        data = []
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append({
                    'month': int(row['month']),
                    'disp_income': float(row['disp_income']),
                    'unemployment': float(row['unemployment']),
                    'alt_sports_attn': float(row.get('alt_sports_attn', 0.1)),
                    'tv_revenue_m': float(row.get('tv_revenue_m', 8.5)),
                })
        return cls(monthly_data=data)
    
    def get_month(self, month: int) -> Dict[str, float]:
        """获取指定月份的数据"""
        for m in self.monthly_data:
            if m['month'] == month:
                return m
        return self.monthly_data[0] if self.monthly_data else {}


@dataclass
class SalaryCapData:
    """工资帽数据 (T006)"""
    seasons: Dict[str, Dict[str, float]] = field(default_factory=dict)
    
    @classmethod
    def from_csv(cls, filepath: Union[str, Path]) -> 'SalaryCapData':
        """从 CSV 加载"""
        data = {}
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                season = row['season']
                data[season] = {
                    'salary_cap_m': float(row['salary_cap_m']),
                    'luxury_tax_m': float(row['luxury_tax_m']),
                    'apron_1_m': float(row.get('apron_1_m', 0)),
                    'apron_2_m': float(row.get('apron_2_m', 0)),
                    'min_salary_m': float(row.get('min_salary_m', 1.0)),
                    'mle_m': float(row.get('mle_m', 10.0)),
                }
        return cls(seasons=data)
    
    def get_season(self, season: str) -> Dict[str, float]:
        """获取指定赛季的工资帽数据"""
        return self.seasons.get(season, {})


@dataclass
class AcquisitionInputs:
    """
    获取策略引擎输入 (T006)
    
    包含运行获取策略决策引擎所需的所有输入数据。
    """
    roster: List[RosterPlayer]
    finance: FinanceData
    venue: VenueData
    coach: CoachData
    macro: MacroData
    salary_cap: SalaryCapData
    w_star: float = 0.5  # 利润-绩效权衡参数
    target_season: str = "2026-27"
    
    @property
    def roster_dict(self) -> Dict[str, PlayerState]:
        """转换阵容为 PlayerState 字典"""
        return {p.player_id: p.to_player_state() for p in self.roster}
    
    @property
    def total_salary(self) -> float:
        """总薪资"""
        return sum(p.salary_m for p in self.roster)
    
    @property
    def current_cap(self) -> float:
        """当前赛季工资帽"""
        cap_data = self.salary_cap.get_season(self.target_season)
        return cap_data.get('salary_cap_m', 140.0)
    
    @property
    def cap_space(self) -> float:
        """工资帽空间"""
        return self.current_cap - self.total_salary


def load_acquisition_inputs(
    data_dir: Union[str, Path],
    w_override: Optional[float] = None,
    target_season: str = "2026-27",
) -> AcquisitionInputs:
    """
    加载获取策略输入 (T006)
    
    Args:
        data_dir: 数据目录（包含 roster.csv, finance.csv 等）
        w_override: 覆盖 w* 权重
        target_season: 目标赛季
        
    Returns:
        AcquisitionInputs: 加载的输入数据
        
    Raises:
        FileNotFoundError: 如果必需文件不存在
        ValueError: 如果数据验证失败
    """
    from src.utils.validation import validate_data_directory, format_validation_errors
    
    dir_path = Path(data_dir)
    
    # 验证数据目录
    valid, errors = validate_data_directory(str(dir_path))
    if not valid:
        error_msg = format_validation_errors(errors)
        raise ValueError(f"数据目录验证失败:\n{error_msg}")
    
    # 加载阵容
    roster = []
    roster_path = dir_path / "roster.csv"
    with open(roster_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            roster.append(RosterPlayer.from_csv_row(row))
    
    # 加载财务数据
    finance = FinanceData.from_csv(dir_path / "finance.csv")
    
    # 加载场馆数据
    venue = VenueData.from_csv(dir_path / "venue.csv")
    
    # 加载教练数据
    coach = CoachData.from_csv(dir_path / "coach.csv")
    
    # 加载宏观数据
    macro = MacroData.from_csv(dir_path / "macro.csv")
    
    # 加载工资帽数据
    salary_cap = SalaryCapData.from_csv(dir_path / "salary_cap.csv")
    
    # 确定 w*
    w_star = w_override if w_override is not None else 0.5
    
    logger.info(f"已加载获取策略输入: {len(roster)} 名球员, w*={w_star}")
    
    return AcquisitionInputs(
        roster=roster,
        finance=finance,
        venue=venue,
        coach=coach,
        macro=macro,
        salary_cap=salary_cap,
        w_star=w_star,
        target_season=target_season,
    )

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
