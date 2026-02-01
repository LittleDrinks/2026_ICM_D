"""
CSV 数据加载器

从 CSV 文件加载阵容、财务、宏观等数据。
"""

from typing import Dict, Optional, Any
from pathlib import Path
import pandas as pd

from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState
from src.core.types import Position


# 位置映射
POS_MAP = {
    'PG': Position.PG,
    'SG': Position.SG,
    'SF': Position.SF,
    'PF': Position.PF,
    'C': Position.C,
}


def load_roster(csv_path: str) -> Dict[str, PlayerState]:
    """
    从 CSV 加载球员阵容
    
    CSV 必需列:
        player_id, name, position, age, pps, durability, salary_m, expected_minutes
    
    CSV 可选列 (七属性):
        O, I, P, D, R, A, B
    
    Args:
        csv_path: CSV 文件路径
        
    Returns:
        Dict[str, PlayerState]: 阵容字典 {player_id: PlayerState}
    """
    df = pd.read_csv(csv_path)
    roster = {}
    
    for _, row in df.iterrows():
        player_id = str(row['player_id'])
        age = int(row['age'])
        
        # 潜力：从 CSV 读取或根据年龄估算
        if 'potential' in row and pd.notna(row['potential']):
            potential = float(row['potential'])
            # 确保在有效范围内
            potential = max(0.5, min(1.5, potential))
        else:
            # 根据年龄估算
            if age <= 23:
                potential = 1.3
            elif age <= 26:
                potential = 1.1
            elif age <= 29:
                potential = 0.9
            else:
                potential = 0.7
        
        # 七属性 (O, I, P, D, R, A, B)
        offense = float(row['O']) if 'O' in row and pd.notna(row['O']) else None
        impact = float(row['I']) if 'I' in row and pd.notna(row['I']) else None
        playmaking = float(row['P']) if 'P' in row and pd.notna(row['P']) else None
        defense = float(row['D']) if 'D' in row and pd.notna(row['D']) else None
        rebounding = float(row['R']) if 'R' in row and pd.notna(row['R']) else None
        athleticism = float(row['A']) if 'A' in row and pd.notna(row['A']) else None
        brand = float(row['B']) if 'B' in row and pd.notna(row['B']) else None
        
        # expected_minutes
        expected_minutes = float(row['expected_minutes']) if 'expected_minutes' in row and pd.notna(row['expected_minutes']) else None
        
        # 剩余合同年限
        remaining_years = int(row['remaining_years']) if 'remaining_years' in row and pd.notna(row['remaining_years']) else 2
        
        player = PlayerState(
            player_id=player_id,
            name=str(row['name']),
            position=POS_MAP[row['position']],
            age=age,
            experience=max(1, age - 19),
            pps=float(row['pps']),
            potential=potential,
            durability=float(row['durability']),
            salary=float(row['salary_m']),
            remaining_years=remaining_years,
            # 七属性
            offense=offense,
            impact=impact,
            playmaking=playmaking,
            defense=defense,
            rebounding=rebounding,
            athleticism=athleticism,
            brand=brand,
            expected_minutes=expected_minutes,
        )
        roster[player_id] = player
    
    return roster


def load_finance(csv_path: str) -> Dict[str, float]:
    """
    从 CSV 加载财务参数
    
    Args:
        csv_path: CSV 文件路径
        
    Returns:
        Dict[str, float]: 财务参数字典
    """
    df = pd.read_csv(csv_path)
    params = {}
    
    for _, row in df.iterrows():
        key = f"{row['category']}_{row['item']}"
        params[key] = float(row['base_value'])
    
    return params


def load_coach(csv_path: str) -> Dict[str, Any]:
    """
    从 CSV 加载教练数据
    
    Args:
        csv_path: CSV 文件路径
        
    Returns:
        Dict: 教练数据
    """
    df = pd.read_csv(csv_path)
    if len(df) == 0:
        return {'score': 1.0, 'win_rate_career': 0.5}
    
    row = df.iloc[0]
    return {
        'coach_id': row['coach_id'],
        'name': row['name'],
        'score': float(row['score']),
        'specialty': row['specialty'],
        'years_experience': int(row['years_experience']),
        'win_rate_career': float(row['win_rate_career']),
    }


def load_macro(csv_path: str) -> pd.DataFrame:
    """
    从 CSV 加载宏观经济数据
    
    Args:
        csv_path: CSV 文件路径
        
    Returns:
        pd.DataFrame: 月度宏观数据
    """
    return pd.read_csv(csv_path)


def load_salary_cap(csv_path: str) -> pd.DataFrame:
    """
    从 CSV 加载工资帽预测
    
    Args:
        csv_path: CSV 文件路径
        
    Returns:
        pd.DataFrame: 工资帽数据
    """
    return pd.read_csv(csv_path)


def load_venue(csv_path: str) -> Dict[str, Any]:
    """
    从 CSV 加载场馆数据
    
    Args:
        csv_path: CSV 文件路径
        
    Returns:
        Dict: 场馆数据
    """
    df = pd.read_csv(csv_path)
    if len(df) == 0:
        return {'capacity': 19000, 'base_ticket_price': 100}
    
    row = df.iloc[0]
    return {
        'venue_name': row['venue_name'],
        'capacity': int(row['capacity']),
        'base_ticket_price': float(row['base_ticket_price']),
        'premium_seats': int(row['premium_seats']),
        'ad_slots': int(row['ad_slots']),
        'food_revenue_per_game_m': float(row['food_revenue_per_game_m']),
        'maintenance_cost_m': float(row['maintenance_cost_m']),
    }


def load_demo_data(data_dir: str) -> Dict[str, Any]:
    """
    加载 demo 目录下的所有数据
    
    Args:
        data_dir: demo 数据目录路径
        
    Returns:
        Dict: 包含所有数据的字典
    """
    data_path = Path(data_dir)
    
    data = {}
    
    # 加载阵容
    roster_path = data_path / "roster.csv"
    if roster_path.exists():
        data['roster'] = load_roster(str(roster_path))
    
    # 加载财务
    finance_path = data_path / "finance.csv"
    if finance_path.exists():
        data['finance'] = load_finance(str(finance_path))
    
    # 加载教练
    coach_path = data_path / "coach.csv"
    if coach_path.exists():
        data['coach'] = load_coach(str(coach_path))
    
    # 加载宏观
    macro_path = data_path / "macro.csv"
    if macro_path.exists():
        data['macro'] = load_macro(str(macro_path))
    
    # 加载工资帽
    cap_path = data_path / "salary_cap.csv"
    if cap_path.exists():
        data['salary_cap'] = load_salary_cap(str(cap_path))
    
    # 加载场馆
    venue_path = data_path / "venue.csv"
    if venue_path.exists():
        data['venue'] = load_venue(str(venue_path))
    
    return data


def create_initial_state(
    roster: Dict[str, PlayerState],
    finance: Optional[Dict[str, float]] = None,
    coach: Optional[Dict[str, Any]] = None,
) -> State:
    """
    从加载的数据创建初始状态
    
    Args:
        roster: 阵容数据
        finance: 财务参数
        coach: 教练数据
        
    Returns:
        State: 初始状态
    """
    finance = finance or {}
    coach = coach or {}
    
    initial_cash = finance.get('finance_initial_cash', 50.0)
    initial_debt = finance.get('finance_initial_debt', 100.0)
    win_rate = coach.get('win_rate_career', 0.5)
    
    return State(
        t=0,
        roster=roster,
        chemistry=ChemistryState(
            days_stable=90,
            streak=0,
            win_rate_recent=win_rate,
            roster_changes=0,
        ),
        finance=FinancialState(
            cash=initial_cash,
            debt=initial_debt,
            cumulative_profit=0.0,
            salary_cap=140.6,
            luxury_tax_threshold=170.8,
            apron=178.1,
        ),
        market=MarketState(
            tv_revenue=100.0,
            fan_satisfaction=0.7,
            market_saturation=0.6,
            brand_value=3000.0,
        ),
    )
