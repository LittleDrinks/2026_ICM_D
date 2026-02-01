"""
Dynamics 模块单元测试

测试公式 Eq. 8-15
"""

import pytest
import numpy as np

from src.models.dynamics import (
    update_cash,
    update_debt,
    update_days_stable,
    update_streak,
    update_pps,
    update_potential,
    update_durability,
    update_remaining,
    step_state,
)
from src.core.types import Decision


class TestUpdateCash:
    """测试 Eq. 8: 现金更新"""
    
    def test_cash_increase(self):
        """收入大于成本时现金增加"""
        new_cash = update_cash(cash=100.0, revenue=50.0, cost=30.0)
        assert new_cash == 120.0
    
    def test_cash_decrease(self):
        """成本大于收入时现金减少"""
        new_cash = update_cash(cash=100.0, revenue=30.0, cost=50.0)
        assert new_cash == 80.0
    
    def test_cash_with_debt(self):
        """考虑还债"""
        new_cash = update_cash(cash=100.0, revenue=50.0, cost=30.0, debt_payment=10.0)
        assert new_cash == 110.0


class TestUpdateDebt:
    """测试 Eq. 9: 债务更新"""
    
    def test_debt_interest(self):
        """债务利息累积"""
        new_debt = update_debt(debt=100.0, r_d=0.05, delta_t=1)
        # 月利率 = 0.05/12
        expected = 100.0 * (1 + 0.05 / 12)
        assert abs(new_debt - expected) < 0.01
    
    def test_debt_repayment(self):
        """债务偿还"""
        new_debt = update_debt(debt=100.0, r_d=0.05, delta_t=1, payment=50.0)
        expected = 100.0 * (1 + 0.05 / 12) - 50.0
        assert abs(new_debt - expected) < 0.01
    
    def test_debt_no_negative(self):
        """债务不能为负"""
        new_debt = update_debt(debt=10.0, r_d=0.05, delta_t=1, payment=100.0)
        assert new_debt >= 0


class TestUpdateDaysStable:
    """测试 Eq. 10: 稳定天数更新"""
    
    def test_stable_no_change(self):
        """无阵容变动时增加"""
        new_days = update_days_stable(days_stable=30, roster_changed=False, delta_t=1)
        assert new_days == 60  # +30 天
    
    def test_stable_reset(self):
        """阵容变动时重置"""
        new_days = update_days_stable(days_stable=90, roster_changed=True, delta_t=1)
        assert new_days == 0


class TestUpdateStreak:
    """测试 Eq. 11: 连胜/连败更新"""
    
    def test_win_streak(self):
        """连胜增加"""
        new_streak = update_streak(streak=3, games_won=5, games_lost=2)
        assert new_streak > 0
    
    def test_lose_streak(self):
        """连败增加"""
        new_streak = update_streak(streak=-2, games_won=2, games_lost=6)
        assert new_streak < 0
    
    def test_streak_break(self):
        """连胜/连败中断"""
        # 从连胜到连败
        new_streak = update_streak(streak=5, games_won=1, games_lost=5)
        assert new_streak <= 0


class TestUpdatePPS:
    """测试 Eq. 12: PPS 更新"""
    
    def test_pps_development(self, sample_player):
        """球员发展"""
        new_pps = update_pps(
            player=sample_player,
            training_intensity=1.0,
            minutes_played=30,
            delta_t=1,
        )
        # PPS 应该有变化（可能增加或减少）
        assert 0 <= new_pps <= 1


class TestUpdatePotential:
    """测试 Eq. 13: 潜力更新"""
    
    def test_potential_decay(self, sample_player):
        """潜力自然衰减"""
        new_pot = update_potential(
            player=sample_player,
            delta_t=1,
        )
        # 对于老球员，潜力应该略有下降
        if sample_player.age > 28:
            assert new_pot <= sample_player.potential


class TestUpdateDurability:
    """测试 Eq. 14: 耐久性更新"""
    
    def test_durability_aging(self, sample_player):
        """耐久性随年龄下降"""
        new_dur = update_durability(
            player=sample_player,
            injury_occurred=False,
            recovery_status=1.0,
            delta_t=1,
        )
        assert 0 <= new_dur <= 1
    
    def test_durability_after_injury(self, sample_player):
        """受伤后耐久性下降"""
        new_dur = update_durability(
            player=sample_player,
            injury_occurred=True,
            recovery_status=0.8,
            delta_t=1,
        )
        assert new_dur < sample_player.durability


class TestUpdateRemaining:
    """测试 Eq. 15: 合同剩余年数更新"""
    
    def test_contract_countdown(self):
        """合同年数倒计时"""
        new_remaining = update_remaining(years=3, delta_t=12)  # 1年
        assert new_remaining == 2
    
    def test_contract_expiry(self):
        """合同到期"""
        new_remaining = update_remaining(years=1, delta_t=12)
        assert new_remaining == 0


class TestStepState:
    """测试综合状态更新"""
    
    def test_full_step(self, sample_state, sample_decision, sample_params):
        """完整状态更新"""
        new_state = step_state(
            state=sample_state,
            decision=sample_decision,
            revenue=100.0,
            cost=80.0,
            games_won=5,
            games_lost=3,
        )
        
        # 时间步应该增加
        assert new_state.t == sample_state.t + 1
        
        # 现金应该更新
        expected_cash = sample_state.financial.cash + 100.0 - 80.0
        assert abs(new_state.financial.cash - expected_cash) < 1
