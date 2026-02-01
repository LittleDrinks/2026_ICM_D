"""
单元测试：Mock 数据字段一致性校验 (T026)
验证 demo 数据的字段与真实数据格式一致
"""
import pytest
import pandas as pd
from pathlib import Path


# Mock 数据预期字段定义
EXPECTED_ROSTER_FIELDS = [
    "player_id",
    "name",
    "position",
    "pps",
    "O", "I", "P", "D", "R", "A", "B",  # PPS 属性
    "potential",
    "durability",
    "salary",
    "remaining_years",
    "expected_minutes",
]

EXPECTED_FINANCE_FIELDS = [
    "month",
    "tv_revenue",
    "gate_revenue",
    "merch_revenue",
    "op_cost_fixed",
    "luxury_tax_threshold",
    "salary_cap",
]

EXPECTED_MACRO_FIELDS = [
    "month",
    "disp_income_ny",
    "unemployment",
    "alt_sports_attn",
]

EXPECTED_COACH_FIELDS = [
    "month",
    "coach_score",
    "win_rate_recent",
]

EXPECTED_VENUE_FIELDS = [
    "month",
    "maintenance_budget",
    "ads_count",
]


def test_demo_roster_csv_fields():
    """测试 demo/roster.csv 包含预期字段"""
    csv_path = Path("data/demo/roster.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    actual_fields = set(df.columns)
    expected_fields = set(EXPECTED_ROSTER_FIELDS)
    
    # 检查缺失字段
    missing = expected_fields - actual_fields
    assert not missing, f"roster.csv 缺少字段: {missing}"
    
    # 检查额外字段（警告）
    extra = actual_fields - expected_fields
    if extra:
        print(f"[WARNING] roster.csv 包含额外字段: {extra}")


def test_demo_finance_csv_fields():
    """测试 demo/finance.csv 包含预期字段"""
    csv_path = Path("data/demo/finance.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    actual_fields = set(df.columns)
    expected_fields = set(EXPECTED_FINANCE_FIELDS)
    
    missing = expected_fields - actual_fields
    assert not missing, f"finance.csv 缺少字段: {missing}"
    
    extra = actual_fields - expected_fields
    if extra:
        print(f"[WARNING] finance.csv 包含额外字段: {extra}")


def test_demo_macro_csv_fields():
    """测试 demo/macro.csv 包含预期字段"""
    csv_path = Path("data/demo/macro.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    actual_fields = set(df.columns)
    expected_fields = set(EXPECTED_MACRO_FIELDS)
    
    missing = expected_fields - actual_fields
    assert not missing, f"macro.csv 缺少字段: {missing}"
    
    extra = actual_fields - expected_fields
    if extra:
        print(f"[WARNING] macro.csv 包含额外字段: {extra}")


def test_demo_coach_csv_fields():
    """测试 demo/coach.csv 包含预期字段"""
    csv_path = Path("data/demo/coach.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    actual_fields = set(df.columns)
    expected_fields = set(EXPECTED_COACH_FIELDS)
    
    missing = expected_fields - actual_fields
    assert not missing, f"coach.csv 缺少字段: {missing}"
    
    extra = actual_fields - expected_fields
    if extra:
        print(f"[WARNING] coach.csv 包含额外字段: {extra}")


def test_demo_venue_csv_fields():
    """测试 demo/venue.csv 包含预期字段"""
    csv_path = Path("data/demo/venue.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    actual_fields = set(df.columns)
    expected_fields = set(EXPECTED_VENUE_FIELDS)
    
    missing = expected_fields - actual_fields
    assert not missing, f"venue.csv 缺少字段: {missing}"
    
    extra = actual_fields - expected_fields
    if extra:
        print(f"[WARNING] venue.csv 包含额外字段: {extra}")


def test_demo_roster_csv_data_types():
    """测试 demo/roster.csv 数据类型正确"""
    csv_path = Path("data/demo/roster.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    
    # 检查数值字段
    numeric_fields = ["pps", "O", "I", "P", "D", "R", "A", "B", 
                      "potential", "durability", "salary", 
                      "remaining_years", "expected_minutes"]
    
    for field in numeric_fields:
        if field in df.columns:
            assert pd.api.types.is_numeric_dtype(df[field]), \
                f"{field} 应为数值类型，实际为 {df[field].dtype}"


def test_demo_roster_csv_value_ranges():
    """测试 demo/roster.csv 数值在合理范围内"""
    csv_path = Path("data/demo/roster.csv")
    
    if not csv_path.exists():
        pytest.skip(f"{csv_path} 不存在，跳过测试")
    
    df = pd.read_csv(csv_path)
    
    # 检查 PPS 和属性在 0-100 范围
    for field in ["pps", "O", "I", "P", "D", "R", "A", "B", "potential"]:
        if field in df.columns:
            assert (df[field] >= 0).all() and (df[field] <= 100).all(), \
                f"{field} 应在 0-100 范围内"
    
    # 检查 durability 在 0-100
    if "durability" in df.columns:
        assert (df["durability"] >= 0).all() and (df["durability"] <= 100).all(), \
            "durability 应在 0-100 范围内"
    
    # 检查 salary >= 0
    if "salary" in df.columns:
        assert (df["salary"] >= 0).all(), "salary 应为非负数"
    
    # 检查 expected_minutes >= 0
    if "expected_minutes" in df.columns:
        assert (df["expected_minutes"] >= 0).all(), "expected_minutes 应为非负数"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
