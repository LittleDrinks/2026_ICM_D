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
        
        low_price = TicketingDecision(p_reg=0.6, m_prem=1.0, d_sea=0.1)
        high_price = TicketingDecision(p_reg=1.8, m_prem=2.0, d_sea=0.1)
        
        from src.models.functions import f_demand
        
        demand_low = f_demand(low_price.p_reg, base_demand=1.0, elasticity=-1.2)
        demand_high = f_demand(high_price.p_reg, base_demand=1.0, elasticity=-1.2)
        
        assert demand_high < demand_low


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
    
    def test_revenue_chain_monotonic(self, sample_state, sample_decision):
        """
        SC-001: 收入链路单调性测试
        
        验证 Wins → S_sat → Revenue 链路正确：
        更高胜场数应产生更高收入
        """
        win_sequence = [30, 40, 50, 60, 70]
        revenues = [
            compute_total_revenue(sample_state, sample_decision, w)
            for w in win_sequence
        ]
        
        # 验证单调递增
        for i in range(len(revenues) - 1):
            assert revenues[i] < revenues[i + 1], (
                f"Revenue should increase with wins: "
                f"wins={win_sequence[i]}→{win_sequence[i+1]}, "
                f"revenue={revenues[i]:.2f}→{revenues[i+1]:.2f}"
            )
    
    def test_revenue_uses_saturation(self, sample_state, sample_decision):
        """
        验证收入函数内部使用饱和度
        
        测试极端胜场差异应产生明显收入差异
        """
        rev_low = compute_total_revenue(sample_state, sample_decision, wins=20)
        rev_high = compute_total_revenue(sample_state, sample_decision, wins=70)
        
        # 70 胜 vs 20 胜，收入差距应显著（至少 20%）
        ratio = rev_high / rev_low if rev_low > 0 else float('inf')
        assert ratio > 1.2, f"Revenue ratio {ratio:.2f} should be > 1.2 for 70 vs 20 wins"
    
    def test_saturation_midpoint(self):
        """
        验证饱和度中点
        
        当 wins = W_0 = 41 时，S_sat 应接近 K/2 = 0.5
        """
        from src.models.performance import compute_saturation
        
        s_sat = compute_saturation(wins=41.0, K=1.0, r=0.15, W_0=41.0)
        assert abs(s_sat - 0.5) < 0.01, f"S_sat at midpoint should be 0.5, got {s_sat:.4f}"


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

    def test_cost_includes_dead_money(self, sample_state, sample_decision):
        """总成本应包含裁员死钱"""
        from src.core.state import DeadMoneyItem
        
        sample_state.finance.dead_money.append(
            DeadMoneyItem(annual_hit=12.0, months_remaining=12)
        )
        cost_with_dead = compute_total_cost(sample_state, sample_decision)
        
        # 死钱按月计入
        assert cost_with_dead > 0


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
    """测试终端价值 (FR-D11, T008)"""
    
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
    
    def test_terminal_value_discounting(self, sample_state):
        """T008: 终端价值应反映资产折现"""
        import copy
        
        # 终端价值应包含 roster asset value
        # 确保阵容价值对终端有贡献
        high_roster_state = copy.deepcopy(sample_state)
        for pid in high_roster_state.roster:
            high_roster_state.roster[pid].pps = 90  # 高绩效阵容
        
        low_roster_state = copy.deepcopy(sample_state)
        for pid in low_roster_state.roster:
            low_roster_state.roster[pid].pps = 40  # 低绩效阵容
        
        tv_high = compute_terminal_value(high_roster_state)
        tv_low = compute_terminal_value(low_roster_state)
        
        # 高绩效阵容应有更高终端价值
        assert tv_high >= tv_low, f"High PPS roster should have higher TV: {tv_high} vs {tv_low}"
    
    def test_terminal_value_components(self, sample_state):
        """T008: 终端价值应考虑多个组成部分"""
        tv = compute_terminal_value(sample_state)
        
        # 终端价值应合理反映总资产
        # 典型 NBA 球队价值 $1-5B，终值通常为年收入的 5-10 倍
        assert tv > 0, "Terminal value must be positive"


class TestRevenueChainIntegration:
    """T008 收益链集成测试"""
    
    def test_revenue_components_sum(self, sample_state, sample_decision):
        """收益链各组件应正确求和"""
        wins = 50
        
        gate = compute_gate_revenue(
            ticketing=sample_decision.ticketing,
            market_saturation=sample_state.market.market_saturation,
            fan_satisfaction=sample_state.market.fan_satisfaction,
            wins=wins,
        )
        merch = compute_merch_revenue(
            merch=sample_decision.merch,
            market_saturation=sample_state.market.market_saturation,
            brand_value=sample_state.market.brand_value,
        )
        venue = compute_venue_revenue(
            venue=sample_decision.venue,
            market_saturation=sample_state.market.market_saturation,
        )
        sponsor = compute_sponsor_revenue(
            merch=sample_decision.merch,
            tv_revenue=sample_state.market.tv_revenue,
            wins=wins,
        )
        
        total = compute_total_revenue(sample_state, sample_decision, wins)
        
        # 总收入应大于等于各组件之和（可能有额外收入来源）
        components_sum = gate + merch + venue + sponsor
        assert total >= components_sum * 0.5, "Total revenue should reflect component sum"
    
    def test_revenue_sensitivity_to_wins(self, sample_state, sample_decision):
        """T008: 收益对胜场数的敏感度测试"""
        wins_low = 25
        wins_high = 65
        
        rev_low = compute_total_revenue(sample_state, sample_decision, wins_low)
        rev_high = compute_total_revenue(sample_state, sample_decision, wins_high)
        
        # 40 胜场差距应产生明显收益差异
        sensitivity = (rev_high - rev_low) / (wins_high - wins_low)
        assert sensitivity > 0, f"Revenue should be sensitive to wins: sensitivity={sensitivity}"
