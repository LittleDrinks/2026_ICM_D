"""
Dynamics 模块单元测试

测试公式 Eq. 5-12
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
    """测试 Eq. 5: 现金更新"""
    
    def test_cash_increase(self):
        """收入大于成本时现金增加"""
        new_cash = update_cash(current_cash=100.0, revenue=50.0, cost=30.0)
        assert new_cash == 120.0
    
    def test_cash_decrease(self):
        """成本大于收入时现金减少"""
        new_cash = update_cash(current_cash=100.0, revenue=30.0, cost=50.0)
        assert new_cash == 80.0
    
    def test_cash_with_repayment(self):
        """考虑还债"""
        new_cash = update_cash(current_cash=100.0, revenue=50.0, cost=30.0, repayment=10.0)
        assert new_cash == 110.0


class TestUpdateDebt:
    """测试 Eq. 6: 债务更新"""
    
    def test_debt_interest(self):
        """债务利息累积"""
        new_debt = update_debt(current_debt=100.0, interest_rate=0.05, delta_t_months=1)
        # 月利率 = 0.05 * 1/12
        expected = 100.0 * (1 + 0.05 / 12)
        assert abs(new_debt - expected) < 0.01
    
    def test_debt_repayment(self):
        """债务偿还"""
        new_debt = update_debt(current_debt=100.0, interest_rate=0.05, delta_t_months=1, repayment=50.0)
        expected = 100.0 * (1 + 0.05 / 12) - 50.0
        assert abs(new_debt - expected) < 0.01
    
    def test_debt_borrowing(self):
        """借款增加债务"""
        new_debt = update_debt(current_debt=100.0, interest_rate=0.05, delta_t_months=1, borrowing=50.0)
        expected = 100.0 * (1 + 0.05 / 12) + 50.0
        assert abs(new_debt - expected) < 0.01


class TestUpdateDaysStable:
    """测试 Eq. 7: 稳定天数更新"""
    
    def test_stable_no_change(self):
        """无阵容变动时增加"""
        new_days = update_days_stable(current_days=30, roster_changed=False, delta_t_days=30)
        assert new_days == 60  # +30 天
    
    def test_stable_reset(self):
        """阵容变动时重置"""
        new_days = update_days_stable(current_days=90, roster_changed=True, delta_t_days=30)
        assert new_days == 0


class TestUpdateStreak:
    """测试 Eq. 8: 连胜/连败更新"""
    
    def test_win_streak(self):
        """连胜增加"""
        new_streak = update_streak(current_streak=3, games_won=5, games_lost=2)
        assert new_streak > 0
    
    def test_lose_streak(self):
        """连败增加"""
        new_streak = update_streak(current_streak=-2, games_won=2, games_lost=6)
        assert new_streak < 0
    
    def test_streak_break(self):
        """连胜/连败中断"""
        # 从连胜到连败
        new_streak = update_streak(current_streak=5, games_won=1, games_lost=5)
        assert new_streak <= 0


class TestUpdatePPS:
    """测试 Eq. 9: PPS 更新 (修复 I6: 外生输入驱动)"""
    
    def test_pps_development(self, sample_player):
        """球员发展 - 使用外生 delta_pps"""
        new_pps = update_pps(
            player=sample_player,
            delta_pps=1.0,  # 外生 PPS 变化
            injury_effect=0.0,
        )
        # 应该增加 1.0
        assert 0 <= new_pps <= 100
        assert abs(new_pps - (sample_player.pps + 1.0)) < 0.01


class TestUpdatePotential:
    """测试 Eq. 10: 潜力更新 (修复 I6: 使用论文 Eq. 14 公式)"""
    
    def test_potential_decay(self, sample_player):
        """潜力更新使用论文公式"""
        new_pot = update_potential(
            player=sample_player,
            pps_next=sample_player.pps,  # 使用当前 PPS
            i_dur_next=0.9,  # 耐久性乘数
        )
        # 潜力应在合理范围内
        assert 0 <= new_pot <= 150


class TestUpdateDurability:
    """测试 Eq. 11: 耐久性更新 (修复 I6: 场景驱动)"""
    
    def test_durability_recovery(self, sample_player):
        """健康时耐久性恢复"""
        new_dur = update_durability(player=sample_player, injury_event=False)
        assert new_dur >= sample_player.durability or new_dur >= 99.5  # 接近上限时可能不变
    
    def test_durability_after_injury(self, sample_player):
        """受伤后耐久性下降"""
        new_dur = update_durability(player=sample_player, injury_event=True)
        assert new_dur < sample_player.durability


class TestUpdateRemaining:
    """测试 Eq. 12: 合同剩余年数更新"""
    
    def test_contract_countdown(self, sample_player):
        """合同年数倒计时"""
        new_remaining = update_remaining(player=sample_player, months_passed=12)  # 1年
        assert new_remaining == sample_player.remaining_years - 1
    
    def test_contract_extension(self, sample_player):
        """合同续约"""
        new_remaining = update_remaining(player=sample_player, months_passed=12, extended_years=3)
        assert new_remaining == sample_player.remaining_years - 1 + 3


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
        expected_cash = sample_state.finance.cash + 100.0 - 80.0
        assert abs(new_state.finance.cash - expected_cash) < 1


class TestRosterTransition:
    """测试阵容变更与裁员死钱"""
    
    def test_apply_waive_creates_dead_money(self, sample_player):
        """裁员应减少阵容并产生 dead money"""
        from src.utils.roster_transition import apply_all_roster_changes
        from src.core.state import PlayerState
        from src.core.types import Decision, ContractDecision, Position, ContractType
        
        # 构造 15 人阵容
        roster = {}
        for i in range(15):
            roster[f"p{i}"] = PlayerState(
                player_id=f"p{i}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=3,
                salary=10.0,
                remaining_years=2,
                pps=60.0,
                potential=1.1,
                durability=80.0,
                contract_type=ContractType.STANDARD,
            )
        
        decision = Decision(contract=ContractDecision(n_waive=2, n_min=0))
        new_roster, _, dead_money_items = apply_all_roster_changes(
            roster=roster,
            decision=decision,
            timestamp=0,
        )
        
        # 最小阵容 14 人，最多裁 1 人
        assert len(new_roster) == 14
        assert len(dead_money_items) == 1


class TestDROInjuryDynamics:
    """T011: 测试 DRO 伤病系数对动力学的影响"""
    
    def test_dro_injury_factor_basic(self, sample_roster):
        """T011: DRO 伤病因子基础计算"""
        from src.models.performance import compute_injury_dro
        
        factor = compute_injury_dro(sample_roster)
        
        # 因子应在 (0, 1] 范围内
        assert 0 < factor <= 1.0, f"Injury factor should be in (0, 1]: {factor}"
    
    def test_dro_produces_conservative_factor(self, sample_roster):
        """T011: DRO 应产生更保守的伤病系数 (SC-003)"""
        from src.models.performance import compute_injury_dro
        from src.scenarios.ambiguity import MomentAmbiguitySet
        
        n_players = len(sample_roster)
        
        # 创建模糊集
        ambiguity_set = MomentAmbiguitySet(
            mu_hat=np.full(n_players, 0.15),      # 15% 伤病率均值
            sigma_hat=np.full(n_players, 0.08),   # 8% 标准差
            rho_mu=np.full(n_players, 0.05),      # 5% 均值不确定性
            rho_sigma=np.full(n_players, 0.03),   # 3% 标准差不确定性
        )
        
        injury_rates = {pid: 0.15 for pid in sample_roster.keys()}
        
        # 不使用 DRO
        factor_no_dro = compute_injury_dro(
            sample_roster,
            scenario_injury_rates=injury_rates,
            ambiguity_set=None,
        )
        
        # 使用 DRO
        factor_dro = compute_injury_dro(
            sample_roster,
            scenario_injury_rates=injury_rates,
            ambiguity_set=ambiguity_set,
        )
        
        # DRO 应产生更保守（更低）的因子
        assert factor_dro <= factor_no_dro + 0.01, (
            f"DRO should be more conservative: DRO={factor_dro:.4f} vs no-DRO={factor_no_dro:.4f}"
        )
    
    def test_dro_ambiguity_set_scaling(self, sample_roster):
        """T011: 更大的模糊集应产生更保守结果"""
        from src.models.performance import compute_injury_dro
        from src.scenarios.ambiguity import MomentAmbiguitySet
        
        n_players = len(sample_roster)
        injury_rates = {pid: 0.10 for pid in sample_roster.keys()}
        
        # 小模糊集
        small_ambiguity = MomentAmbiguitySet(
            mu_hat=np.full(n_players, 0.10),
            sigma_hat=np.full(n_players, 0.05),
            rho_mu=np.full(n_players, 0.01),      # 小不确定性
            rho_sigma=np.full(n_players, 0.01),
        )
        
        # 大模糊集
        large_ambiguity = MomentAmbiguitySet(
            mu_hat=np.full(n_players, 0.10),
            sigma_hat=np.full(n_players, 0.05),
            rho_mu=np.full(n_players, 0.10),      # 大不确定性
            rho_sigma=np.full(n_players, 0.10),
        )
        
        factor_small = compute_injury_dro(
            sample_roster,
            scenario_injury_rates=injury_rates,
            ambiguity_set=small_ambiguity,
        )
        
        factor_large = compute_injury_dro(
            sample_roster,
            scenario_injury_rates=injury_rates,
            ambiguity_set=large_ambiguity,
        )
        
        # 更大不确定性 → 更保守结果
        assert factor_large <= factor_small + 0.01, (
            f"Larger ambiguity should give lower factor: {factor_large:.4f} vs {factor_small:.4f}"
        )
    
    def test_dro_injury_dynamics_integration(self, sample_player):
        """T011: DRO 伤病动态集成测试"""
        from src.core.state import PlayerState
        from src.core.types import Position, ContractType
        
        # 创建易受伤球员 (低耐久性)
        injury_prone = PlayerState(
            player_id="injury_prone",
            name="Injury Prone",
            position=Position.PG,
            age=30,
            experience=8,
            pps=70.0,
            potential=0.9,
            durability=50.0,  # 低耐久性
            salary=20.0,
            remaining_years=2,
            contract_type=ContractType.STANDARD,
        )
        
        # 创建健康球员 (高耐久性)
        durable = PlayerState(
            player_id="durable",
            name="Durable",
            position=Position.PG,
            age=25,
            experience=3,
            pps=70.0,
            potential=1.2,
            durability=95.0,  # 高耐久性
            salary=20.0,
            remaining_years=4,
            contract_type=ContractType.STANDARD,
        )
        
        roster_injury = {"p1": injury_prone}
        roster_durable = {"p1": durable}
        
        from src.models.performance import compute_injury_dro
        
        factor_injury = compute_injury_dro(roster_injury)
        factor_durable = compute_injury_dro(roster_durable)
        
        # 低耐久性阵容应有更低的因子
        assert factor_injury <= factor_durable, (
            f"Low durability roster should have lower factor: {factor_injury:.4f} vs {factor_durable:.4f}"
        )


@pytest.fixture
def sample_roster():
    """创建样本阵容用于 DRO 测试"""
    from src.core.state import PlayerState
    from src.core.types import Position, ContractType
    
    roster = {}
    for i in range(8):
        roster[f"p{i}"] = PlayerState(
            player_id=f"p{i}",
            name=f"Player {i}",
            position=Position(i % 5 + 1),
            age=25 + i % 5,
            experience=i % 8,
            pps=60.0 + i * 3,
            potential=1.0 + i * 0.05,
            durability=75.0 + i * 2,
            salary=5.0 + i * 2,
            remaining_years=2 + (i % 3),
            contract_type=ContractType.STANDARD,
        )
    return roster
