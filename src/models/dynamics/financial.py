"""
财务状态转移: Eq. 5-6

论文章节: Section 3.2 (State Dynamics - Financial)

公式映射:
- Eq. 5: update_cash() - 现金更新
- Eq. 6: update_debt() - 债务更新
"""


# @formula: Eq.5 - Cash Balance Update
def update_cash(
    current_cash: float,
    revenue: float,
    cost: float,
    borrowing: float = 0.0,
    repayment: float = 0.0,
) -> float:
    """
    现金更新 (Eq. 5)
    
    Cash_{t+1} = Cash_t + Revenue_t - Cost_t + Borrowing_t - Repayment_t
    
    Args:
        current_cash: 当前现金 Cash_t
        revenue: 本期收入 Revenue_t
        cost: 本期成本 Cost_t
        borrowing: 本期借款 Borrowing_t
        repayment: 本期还款 Repayment_t
        
    Returns:
        Cash_{t+1}: 下一期现金
    """
    return current_cash + revenue - cost + borrowing - repayment


# @formula: Eq.6 - Debt Balance Update
def update_debt(
    current_debt: float,
    borrowing: float = 0.0,
    repayment: float = 0.0,
    interest_rate: float = 0.05,
    delta_t_months: int = 1,
) -> float:
    """
    债务更新 (Eq. 6)
    
    Debt_{t+1} = Debt_t * (1 + r * delta_t/12) + Borrowing_t - Repayment_t
    
    Args:
        current_debt: 当前债务 Debt_t
        borrowing: 本期借款 Borrowing_t
        repayment: 本期还款 Repayment_t
        interest_rate: 年化利率 r
        delta_t_months: 时间步长（月）
        
    Returns:
        Debt_{t+1}: 下一期债务
    """
    monthly_rate = interest_rate * delta_t_months / 12
    return current_debt * (1 + monthly_rate) + borrowing - repayment


# @formula: Policy - Salary Cap Projection
def update_salary_cap(
    current_cap: float,
    growth_rate: float = 0.05,
    delta_t_months: int = 12,
) -> float:
    """
    工资帽更新（联盟参数）
    
    Cap_{t+1} = Cap_t * (1 + growth_rate * delta_t/12)
    
    Args:
        current_cap: 当前工资帽
        growth_rate: 年增长率
        delta_t_months: 时间步长（月）
        
    Returns:
        Cap_{t+1}: 下一期工资帽
    """
    return current_cap * (1 + growth_rate * delta_t_months / 12)
