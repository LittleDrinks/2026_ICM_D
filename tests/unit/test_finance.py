"""
Finance 模块单元测试

测试财务计算
"""

import pytest
import numpy as np

from src.models.finance import (
    compute_gate_revenue,
    compute_merch_revenue,
    compute_sponsor_revenue,
    compute_venue_revenue,
    compute_total_revenue,
    compute_salary_cost,
    compute_operating_cost,
    compute_luxury_tax,
    compute_total_cost,
    compute_profit,
    compute_terminal_value,
)
from src.core.types import Decision


class TestComputeGateRevenue:
    """测试门票收入"""
    
    def test_basic_gate(self, sample_state, sample_decision):
        """基础门票收入计算"""
        wins = 50
        revenue = compute_gate_revenue(
            ticketing=sample_decision.ticketing,
            market_saturation=sample_state.market.market_saturation,
            fan_satisfaction=sample_state.market.fan_satisfaction,
            wins=wins,
        )
        assert revenue > 0
    
    def test_gate_vs_wins(self, sample_state, sample_decision):
        """胜场影响门票收入"""
        rev_low = compute_gate_revenue(
            ticketing=sample_decision.ticketing,
            market_saturation=sample_state.market.market_saturation,
            fan_satisfaction=sample_state.market.fan_satisfaction,
            wins=20,
        )
        rev_high = compute_gate_revenue(
            ticketing=sample_decision.ticketing,
            market_saturation=sample_state.market.market_saturation,
            fan_satisfaction=sample_state.market.fan_satisfaction,
            wins=60,
        )
        
        assert rev_high > rev_low, "更多胜场应带来更高门票收入"
    
    def test_gate_vs_price(self, sample_state):
        """票价影响门票收入"""
        from src.core.types import TicketingDecision
        
        low_price = TicketingDecision(p_reg=0.5, m_prem=1.0, d_sea=0.1)
        high_price = TicketingDecision(p_reg=1.5, m_prem=2.0, d_sea=0.1)
        
        rev_low = compute_gate_revenue(
            ticketing=low_price,
            market_saturation=sample_state.market.market_saturation,
            fan_satisfaction=sample_state.market.fan_satisfaction,
            wins=50,
        )
        rev_high = compute_gate_revenue(
            ticketing=high_price,
            market_saturation=sample_state.market.market_saturation,
            fan_satisfaction=sample_state.market.fan_satisfaction,
            wins=50,
        )
        
        # 高票价应该带来更高收入（假设需求弹性较低）
        assert rev_high >= rev_low


class TestComputeMerchRevenue:
    """测试周边收入"""
    
    def test_basic_merch(self, sample_state, sample_decision):
        """基础周边收入"""
        revenue = compute_merch_revenue(
            merch=sample_decision.merch,
            market_saturation=sample_state.market.market_saturation,
            brand_value=sample_state.market.brand_value,
        )
        assert revenue >= 0


class TestComputeSponsorRevenue:
    """测试赞助收入"""
    
    def test_basic_sponsor(self, sample_state, sample_decision):
        """基础赞助收入"""
        revenue = compute_sponsor_revenue(
            merch=sample_decision.merch,
            tv_revenue=sample_state.market.tv_revenue,
            wins=50,
        )
        assert revenue >= 0
    
    def test_sponsor_vs_sponsors(self, sample_state):
        """赞助商数量影响收入"""
        from src.core.types import MerchDecision
        
        few = MerchDecision(n_spon=5, p_merc=1.0, r_stream=1.0)
        many = MerchDecision(n_spon=15, p_merc=1.0, r_stream=1.0)
        
        rev_few = compute_sponsor_revenue(
            merch=few,
            tv_revenue=sample_state.market.tv_revenue,
            wins=50,
        )
        rev_many = compute_sponsor_revenue(
            merch=many,
            tv_revenue=sample_state.market.tv_revenue,
            wins=50,
        )
        
        assert rev_many > rev_few


class TestComputeTotalRevenue:
    """测试总收入"""
    
    def test_total_positive(self, sample_state, sample_decision):
        """总收入应为正"""
        wins = 50
        total = compute_total_revenue(sample_state, sample_decision, wins)
        assert total > 0


class TestComputeSalaryCost:
    """测试薪资成本"""
    
    def test_salary_calculation(self, sample_state):
        """薪资成本计算"""
        cost = compute_salary_cost(sample_state.roster)
        
        # 应等于总薪资/12 (月度)
        expected = sample_state.total_salary / 12
        assert abs(cost - expected) < 0.01


class TestComputeLuxuryTax:
    """测试奢侈税"""
    
    def test_no_tax_under_threshold(self):
        """薪资帽下无奢侈税"""
        tax = compute_luxury_tax(total_salary=100.0, luxury_threshold=150.0, apron=175.0)
        assert tax == 0
    
    def test_tax_over_threshold(self):
        """超过奢侈税线有税"""
        tax = compute_luxury_tax(total_salary=160.0, luxury_threshold=140.0, apron=175.0)
        assert tax > 0


class TestComputeTotalCost:
    """测试总成本"""
    
    def test_cost_positive(self, sample_state, sample_decision):
        """总成本应为正"""
        cost = compute_total_cost(sample_state, sample_decision)
        assert cost > 0


class TestComputeProfit:
    """测试利润计算"""
    
    def test_profit_calculation(self, sample_state, sample_decision):
        """利润 = 收入 - 成本"""
        wins = 50
        profit = compute_profit(sample_state, sample_decision, wins)
        
        revenue = compute_total_revenue(sample_state, sample_decision, wins)
        cost = compute_total_cost(sample_state, sample_decision)
        
        assert abs(profit - (revenue - cost)) < 0.01


class TestComputeTerminalValue:
    """测试终端价值（FR-D11）"""
    
    def test_terminal_value(self, sample_state):
        """终端价值计算"""
        terminal = compute_terminal_value(sample_state)
        assert terminal > 0  # 应为正值
    
    def test_terminal_vs_brand_value(self, sample_state):
        """终端价值与品牌价值正相关"""
        import copy
        
        # 高品牌价值状态
        high_state = copy.deepcopy(sample_state)
        high_state.market.brand_value = 5000.0
        
        # 低品牌价值状态
        low_state = copy.deepcopy(sample_state)
        low_state.market.brand_value = 1000.0
        
        tv_high = compute_terminal_value(high_state)
        tv_low = compute_terminal_value(low_state)
        
        assert tv_high > tv_low
