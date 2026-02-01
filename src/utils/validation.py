"""
输入验证工具

T004: 添加共享 CSV 模式验证器和错误帮助工具
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any, Set
import csv

from src.core.state import State, PlayerState
from src.core.types import Decision, Position


# ============================================================================
# T004: CSV 模式定义与验证器
# ============================================================================

@dataclass
class CSVFieldSchema:
    """CSV 字段模式"""
    name: str
    dtype: str  # 'str', 'int', 'float', 'enum'
    required: bool = True
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    enum_values: Optional[Set[str]] = None
    
    def validate(self, value: str) -> Tuple[bool, str]:
        """验证单个字段值"""
        if not value and not self.required:
            return True, ""
        
        if not value and self.required:
            return False, f"字段 '{self.name}' 为必填项"
        
        try:
            if self.dtype == 'int':
                val = int(value)
                if self.min_val is not None and val < self.min_val:
                    return False, f"字段 '{self.name}' 值 {val} 小于最小值 {self.min_val}"
                if self.max_val is not None and val > self.max_val:
                    return False, f"字段 '{self.name}' 值 {val} 大于最大值 {self.max_val}"
            elif self.dtype == 'float':
                val = float(value)
                if self.min_val is not None and val < self.min_val:
                    return False, f"字段 '{self.name}' 值 {val} 小于最小值 {self.min_val}"
                if self.max_val is not None and val > self.max_val:
                    return False, f"字段 '{self.name}' 值 {val} 大于最大值 {self.max_val}"
            elif self.dtype == 'enum':
                if self.enum_values and value not in self.enum_values:
                    return False, f"字段 '{self.name}' 值 '{value}' 不在有效值集合 {self.enum_values} 中"
            # str 类型不需要额外验证
        except ValueError as e:
            return False, f"字段 '{self.name}' 类型错误: 期望 {self.dtype}, 得到 '{value}'"
        
        return True, ""


@dataclass
class CSVSchema:
    """CSV 文件模式"""
    name: str  # 模式名称 (如 'roster', 'finance')
    fields: List[CSVFieldSchema] = field(default_factory=list)
    required_fields: List[str] = field(default_factory=list)
    
    def validate_headers(self, headers: List[str]) -> Tuple[bool, List[str]]:
        """验证 CSV 表头"""
        errors = []
        header_set = set(headers)
        
        # 检查必需字段
        for req_field in self.required_fields:
            if req_field not in header_set:
                errors.append(f"缺少必需字段: '{req_field}'")
        
        # 检查字段定义
        for field_schema in self.fields:
            if field_schema.required and field_schema.name not in header_set:
                errors.append(f"缺少必需字段: '{field_schema.name}'")
        
        return len(errors) == 0, errors
    
    def validate_row(self, row: Dict[str, str], row_num: int) -> Tuple[bool, List[str]]:
        """验证单行数据"""
        errors = []
        
        for field_schema in self.fields:
            if field_schema.name in row:
                valid, msg = field_schema.validate(row[field_schema.name])
                if not valid:
                    errors.append(f"行 {row_num}: {msg}")
        
        return len(errors) == 0, errors


# 预定义的 CSV 模式 (T004)
ROSTER_SCHEMA = CSVSchema(
    name="roster",
    fields=[
        CSVFieldSchema("player_id", "str", required=True),
        CSVFieldSchema("name", "str", required=True),
        CSVFieldSchema("position", "enum", required=True, enum_values={"PG", "SG", "SF", "PF", "C"}),
        CSVFieldSchema("age", "int", required=True, min_val=18, max_val=45),
        CSVFieldSchema("pps", "float", required=True, min_val=0, max_val=100),
        CSVFieldSchema("O", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("I", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("P", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("D", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("R", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("A", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("B", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("durability", "float", required=False, min_val=0, max_val=100),
        CSVFieldSchema("salary_m", "float", required=True, min_val=0),
        CSVFieldSchema("expected_minutes", "float", required=False, min_val=0, max_val=48),
    ],
    required_fields=["player_id", "name", "position", "age", "pps", "salary_m"],
)

FINANCE_SCHEMA = CSVSchema(
    name="finance",
    fields=[
        CSVFieldSchema("category", "enum", required=True, enum_values={"revenue", "cost", "finance"}),
        CSVFieldSchema("item", "str", required=True),
        CSVFieldSchema("base_value", "float", required=True),
        CSVFieldSchema("unit", "str", required=True),
    ],
    required_fields=["category", "item", "base_value", "unit"],
)

VENUE_SCHEMA = CSVSchema(
    name="venue",
    fields=[
        CSVFieldSchema("venue_name", "str", required=True),
        CSVFieldSchema("capacity", "int", required=True, min_val=0),
        CSVFieldSchema("base_ticket_price", "float", required=True, min_val=0),
        CSVFieldSchema("premium_seats", "int", required=False, min_val=0),
        CSVFieldSchema("ad_slots", "int", required=False, min_val=0),
        CSVFieldSchema("food_revenue_per_game_m", "float", required=False, min_val=0),
        CSVFieldSchema("maintenance_cost_m", "float", required=False, min_val=0),
    ],
    required_fields=["venue_name", "capacity", "base_ticket_price"],
)

COACH_SCHEMA = CSVSchema(
    name="coach",
    fields=[
        CSVFieldSchema("coach_id", "str", required=True),
        CSVFieldSchema("name", "str", required=True),
        CSVFieldSchema("score", "float", required=True, min_val=0, max_val=2),
        CSVFieldSchema("specialty", "str", required=False),
        CSVFieldSchema("years_experience", "int", required=False, min_val=0),
        CSVFieldSchema("win_rate_career", "float", required=False, min_val=0, max_val=1),
    ],
    required_fields=["coach_id", "name", "score"],
)

MACRO_SCHEMA = CSVSchema(
    name="macro",
    fields=[
        CSVFieldSchema("month", "int", required=True, min_val=1, max_val=12),
        CSVFieldSchema("disp_income", "float", required=True, min_val=0),
        CSVFieldSchema("unemployment", "float", required=True, min_val=0, max_val=1),
        CSVFieldSchema("alt_sports_attn", "float", required=False, min_val=0, max_val=1),
        CSVFieldSchema("tv_revenue_m", "float", required=False, min_val=0),
    ],
    required_fields=["month", "disp_income", "unemployment"],
)

SALARY_CAP_SCHEMA = CSVSchema(
    name="salary_cap",
    fields=[
        CSVFieldSchema("season", "str", required=True),
        CSVFieldSchema("salary_cap_m", "float", required=True, min_val=0),
        CSVFieldSchema("luxury_tax_m", "float", required=True, min_val=0),
        CSVFieldSchema("apron_1_m", "float", required=False, min_val=0),
        CSVFieldSchema("apron_2_m", "float", required=False, min_val=0),
        CSVFieldSchema("min_salary_m", "float", required=False, min_val=0),
        CSVFieldSchema("mle_m", "float", required=False, min_val=0),
    ],
    required_fields=["season", "salary_cap_m", "luxury_tax_m"],
)

# 模式注册表
CSV_SCHEMAS: Dict[str, CSVSchema] = {
    "roster": ROSTER_SCHEMA,
    "finance": FINANCE_SCHEMA,
    "venue": VENUE_SCHEMA,
    "coach": COACH_SCHEMA,
    "macro": MACRO_SCHEMA,
    "salary_cap": SALARY_CAP_SCHEMA,
}


def validate_csv_file(
    filepath: str,
    schema_name: str,
) -> Tuple[bool, List[str]]:
    """
    验证 CSV 文件格式 (T004)
    
    Args:
        filepath: CSV 文件路径
        schema_name: 模式名称 ('roster', 'finance', 'venue', 'coach', 'macro', 'salary_cap')
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    path = Path(filepath)
    
    # 检查文件存在
    if not path.exists():
        return False, [f"文件不存在: {filepath}"]
    
    # 获取模式
    if schema_name not in CSV_SCHEMAS:
        return False, [f"未知模式: {schema_name}, 有效模式: {list(CSV_SCHEMAS.keys())}"]
    
    schema = CSV_SCHEMAS[schema_name]
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            
            # 验证表头
            valid, header_errors = schema.validate_headers(headers)
            errors.extend(header_errors)
            
            # 验证每行数据
            for i, row in enumerate(reader, start=2):  # 从第2行开始（第1行是表头）
                valid, row_errors = schema.validate_row(row, i)
                errors.extend(row_errors)
                
                # 限制错误数量
                if len(errors) > 50:
                    errors.append("... 错误过多，已截断")
                    break
                    
    except Exception as e:
        errors.append(f"读取文件错误: {e}")
    
    return len(errors) == 0, errors


def validate_data_directory(
    data_dir: str,
    required_files: Optional[List[str]] = None,
) -> Tuple[bool, Dict[str, List[str]]]:
    """
    验证数据目录 (T004)
    
    Args:
        data_dir: 数据目录路径
        required_files: 必需的 CSV 文件列表（不含扩展名）
        
    Returns:
        Tuple[bool, Dict[str, List[str]]]: (是否全部有效, 文件错误字典)
    """
    if required_files is None:
        required_files = ["roster", "finance", "venue", "coach", "macro", "salary_cap"]
    
    dir_path = Path(data_dir)
    all_errors: Dict[str, List[str]] = {}
    
    if not dir_path.exists():
        return False, {"_directory": [f"目录不存在: {data_dir}"]}
    
    for schema_name in required_files:
        csv_path = dir_path / f"{schema_name}.csv"
        if not csv_path.exists():
            all_errors[schema_name] = [f"缺少必需文件: {schema_name}.csv"]
        else:
            valid, errors = validate_csv_file(str(csv_path), schema_name)
            if not valid:
                all_errors[schema_name] = errors
    
    return len(all_errors) == 0, all_errors


def format_validation_errors(
    errors: Dict[str, List[str]],
    title: str = "数据验证错误",
) -> str:
    """
    格式化验证错误输出 (T004)
    
    Args:
        errors: 文件错误字典
        title: 标题
        
    Returns:
        str: 格式化的错误信息
    """
    if not errors:
        return f"✓ {title}: 通过"
    
    lines = [f"✗ {title}:", ""]
    
    for filename, file_errors in errors.items():
        lines.append(f"  [{filename}]:")
        for err in file_errors[:5]:  # 每个文件最多显示5个错误
            lines.append(f"    - {err}")
        if len(file_errors) > 5:
            lines.append(f"    ... 还有 {len(file_errors) - 5} 个错误")
        lines.append("")
    
    return "\n".join(lines)


def validate_roster(
    roster: List[PlayerState],
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[bool, List[str]]:
    """
    验证阵容
    
    论文约束: 14 <= |I_t| <= 15
    
    Args:
        roster: 阵容
        min_size: 最小人数
        max_size: 最大人数
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    # 人数检查
    n = len(roster)
    if n < min_size:
        errors.append(f"阵容人数不足: {n} < {min_size}")
    if n > max_size:
        errors.append(f"阵容人数超限: {n} > {max_size}")
    
    # 位置检查
    positions = {p: 0 for p in Position}
    for player in roster:
        positions[player.position] += 1
    
    # 每个位置至少 1 人
    for pos, count in positions.items():
        if count == 0:
            errors.append(f"位置 {pos.value} 无球员")
    
    # 重复 ID 检查
    ids = [p.player_id for p in roster]
    if len(ids) != len(set(ids)):
        errors.append("存在重复球员 ID")
    
    # 薪资检查
    for player in roster:
        if player.salary < 0:
            errors.append(f"球员 {player.name} 薪资为负: {player.salary}")
        if player.pps < 0 or player.pps > 1:
            errors.append(f"球员 {player.name} PPS 越界: {player.pps}")
        if player.age < 18 or player.age > 45:
            errors.append(f"球员 {player.name} 年龄异常: {player.age}")
    
    return len(errors) == 0, errors


def validate_decision(
    decision: Decision,
    state: Optional[State] = None,
) -> Tuple[bool, List[str]]:
    """
    验证决策
    
    Args:
        decision: 决策
        state: 当前状态（可选）
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    # 票价验证
    if decision.ticketing.p_reg <= 0:
        errors.append(f"票价必须为正: p_reg={decision.ticketing.p_reg}")
    if decision.ticketing.discount < 0 or decision.ticketing.discount > 1:
        errors.append(f"折扣率越界: discount={decision.ticketing.discount}")
    
    # 商业决策验证
    if decision.merch.n_spon < 0:
        errors.append(f"赞助商数不能为负: n_spon={decision.merch.n_spon}")
    
    # 场馆决策验证
    if decision.venue.upgrade_level < 0:
        errors.append(f"升级等级不能为负: {decision.venue.upgrade_level}")
    if decision.venue.event_rate < 0 or decision.venue.event_rate > 1:
        errors.append(f"活动率越界: {decision.venue.event_rate}")
    
    return len(errors) == 0, errors


def validate_state(state: State) -> Tuple[bool, List[str]]:
    """
    验证状态
    
    Args:
        state: 状态
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    # 时间验证
    if state.t < 0:
        errors.append(f"时间步不能为负: t={state.t}")
    
    # 财务验证
    if state.financial.debt < 0:
        errors.append(f"债务不能为负: debt={state.financial.debt}")
    
    # 化学验证
    if state.chemistry.days_stable < 0:
        errors.append(f"稳定天数不能为负: {state.chemistry.days_stable}")
    
    # 阵容验证
    roster_valid, roster_errors = validate_roster(state.roster)
    if not roster_valid:
        errors.extend(roster_errors)
    
    return len(errors) == 0, errors


def validate_scenario_set(
    scenarios,
    expected_dim: int = 3,
) -> Tuple[bool, List[str]]:
    """
    验证场景集
    
    Args:
        scenarios: 场景集
        expected_dim: 期望维度
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    errors = []
    
    if scenarios.n_scenarios == 0:
        errors.append("场景集为空")
        return False, errors
    
    # 维度检查
    if scenarios.scenarios.shape[1] != expected_dim:
        errors.append(
            f"场景维度错误: {scenarios.scenarios.shape[1]} != {expected_dim}"
        )
    
    # 概率和检查
    import numpy as np
    prob_sum = np.sum(scenarios.probabilities)
    if not np.isclose(prob_sum, 1.0, atol=1e-6):
        errors.append(f"概率和不为 1: {prob_sum:.6f}")
    
    # 负概率检查
    if np.any(scenarios.probabilities < 0):
        errors.append("存在负概率")
    
    return len(errors) == 0, errors


def validate_parameters(params) -> Tuple[bool, List[str]]:
    """
    验证参数
    
    Args:
        params: 输入参数
        
    Returns:
        Tuple[bool, List[str]]: (是否有效, 错误列表)
    """
    return params.validate()
