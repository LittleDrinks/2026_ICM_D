"""
T012: 阵容更新和续约逻辑的单元测试

测试 src/utils/roster_transition.py 中的阵容转移逻辑
"""

import pytest
import numpy as np
from typing import Dict

from src.utils.roster_transition import (
    RosterTransition,
    PlayerGenerator,
    apply_acquisition,
    apply_trade,
    apply_contract_extension,
    apply_minimum_signing,
    apply_waive,
    apply_all_roster_changes,
    validate_roster,
)
from src.core.state import PlayerState
from src.core.types import Decision, AcquisitionDecision, TradeDecision, ContractDecision, Position, ContractType


class TestPlayerGenerator:
    """测试球员生成器"""
    
    def test_generate_player_basic(self):
        """基础球员生成"""
        gen = PlayerGenerator(seed=42)
        player = gen.generate_player(salary=10.0)
        
        assert player is not None
        assert player.player_id.startswith("gen_")
        assert 0 < player.salary <= 10.0 * 1.5  # 薪资在合理范围
        assert 0 < player.pps <= 100
        assert player.age >= 18
    
    def test_generate_star_player(self):
        """明星球员生成"""
        gen = PlayerGenerator(seed=42)
        star = gen.generate_star_player()
        
        assert star.salary >= 30.0, "明星球员应薪资 >= $30M"
        assert star.pps >= 75, "明星球员应 PPS >= 75"
    
    def test_generate_minimum_player(self):
        """底薪球员生成"""
        gen = PlayerGenerator(seed=42)
        min_player = gen.generate_minimum_player()
        
        assert min_player.salary <= 2.0, "底薪球员应薪资 <= $2M"
    
    def test_generator_reproducibility(self):
        """生成器可重复性"""
        gen1 = PlayerGenerator(seed=123)
        gen2 = PlayerGenerator(seed=123)
        
        p1 = gen1.generate_player(salary=15.0)
        p2 = gen2.generate_player(salary=15.0)
        
        # 相同种子应生成相同属性（除了 ID）
        assert p1.pps == p2.pps
        assert p1.age == p2.age
        assert p1.position == p2.position


class TestApplyAcquisition:
    """测试引援操作"""
    
    @pytest.fixture
    def sample_roster(self) -> Dict[str, PlayerState]:
        """创建测试阵容"""
        roster = {}
        for i in range(12):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG if i < 3 else (Position.C if i >= 10 else Position.SF),
                age=25 + i % 5,
                experience=i % 10,
                pps=60 + i * 2,
                potential=1.0,
                durability=80.0,
                salary=5.0 + i * 2,
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        return roster
    
    def test_acquisition_with_y_star_1(self, sample_roster):
        """y_star=1 应添加明星球员"""
        decision = Decision(
            acquisition=AcquisitionDecision(y_star=1.0, r_rookie=0.2),
        )
        gen = PlayerGenerator(seed=42)
        
        # apron 需要足够高以便有 30M 空间引入明星
        # sample_roster 总薪资约 192M，需要 apron >= 222M
        new_roster, transition = apply_acquisition(
            sample_roster, decision, gen, apron=230.0
        )
        
        assert len(new_roster) == len(sample_roster) + 1
        assert transition.operation == "acquisition"
        assert len(transition.players_added) == 1
    
    def test_acquisition_with_y_star_0(self, sample_roster):
        """y_star=0 不应添加球员"""
        decision = Decision(
            acquisition=AcquisitionDecision(y_star=0.0, r_rookie=0.2),
        )
        gen = PlayerGenerator(seed=42)
        
        new_roster, transition = apply_acquisition(
            sample_roster, decision, gen, apron=200.0
        )
        
        assert len(new_roster) == len(sample_roster)
        assert len(transition.players_added) == 0
    
    def test_acquisition_respects_apron(self, sample_roster):
        """引援应遵守薪资硬上限"""
        decision = Decision(
            acquisition=AcquisitionDecision(y_star=1.0, r_rookie=0.2),
        )
        gen = PlayerGenerator(seed=42)
        
        # 设置低硬上限使得无法引进明星
        new_roster, transition = apply_acquisition(
            sample_roster, decision, gen, apron=50.0
        )
        
        # 如果当前薪资已经接近上限，则不应添加
        current_salary = sum(p.salary for p in sample_roster.values())
        if current_salary > 20.0:  # 50 - 30 = 20
            assert len(transition.players_added) == 0


class TestApplyTrade:
    """测试交易操作"""
    
    @pytest.fixture
    def sample_roster(self) -> Dict[str, PlayerState]:
        """创建测试阵容"""
        roster = {}
        for i in range(15):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG if i < 3 else (Position.C if i >= 10 else Position.SF),
                age=25 + i % 5,
                experience=i % 10,
                pps=30 + i * 4,  # PPS 从 30 到 86
                potential=1.0,
                durability=80.0,
                salary=3.0 + i * 2,  # 薪资从 3 到 31
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        return roster
    
    def test_trade_n_st_2(self, sample_roster):
        """n_st=2 应交易 2 名球员"""
        decision = Decision(
            trade=TradeDecision(n_st=2, n_pick_keep=2, n_pick_up=0),
        )
        gen = PlayerGenerator(seed=42)
        
        new_roster, transition = apply_trade(sample_roster, decision, gen)
        
        assert len(new_roster) == len(sample_roster)  # 总人数不变
        assert len(transition.players_removed) == 2
        assert len(transition.players_added) == 2
    
    def test_trade_removes_low_value_players(self, sample_roster):
        """交易应移除低价值球员"""
        decision = Decision(
            trade=TradeDecision(n_st=3, n_pick_keep=2, n_pick_up=0),
        )
        gen = PlayerGenerator(seed=42)
        
        # 计算原始低价值球员
        sorted_players = sorted(
            sample_roster.values(),
            key=lambda p: p.pps / max(p.salary, 0.1),
        )
        low_value_ids = {p.player_id for p in sorted_players[:3]}
        
        new_roster, transition = apply_trade(sample_roster, decision, gen)
        
        # 验证移除的是低价值球员
        removed_set = set(transition.players_removed)
        assert removed_set == low_value_ids


class TestApplyContractExtension:
    """测试续约操作"""
    
    @pytest.fixture
    def sample_roster(self) -> Dict[str, PlayerState]:
        """创建测试阵容（含到期合同）"""
        roster = {}
        for i in range(10):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25 + i,
                experience=i,
                pps=50 + i * 5,  # PPS: 50-95
                potential=1.0,
                durability=80.0,
                salary=5.0 + i * 3,
                remaining_years=1 if i < 3 else 3,  # 前 3 人即将到期
                contract_type=ContractType.STANDARD,
            )
        return roster
    
    def test_extension_increases_remaining_years(self, sample_roster):
        """续约应增加合同年数"""
        decision = Decision(
            contract=ContractDecision(y_ext=2, n_min=0, r_bonus=0.1),
        )
        
        new_roster, transition = apply_contract_extension(sample_roster, decision)
        
        # 应有 2 名球员被续约
        assert len(transition.players_added) == 2
        
        # 验证续约球员的合同年数增加
        for pid in transition.players_added:
            old_years = sample_roster[pid].remaining_years
            new_years = new_roster[pid].remaining_years
            assert new_years > old_years
    
    def test_extension_with_targets(self, sample_roster):
        """指定目标续约"""
        targets = ["P01", "P02"]
        decision = Decision(
            contract=ContractDecision(
                y_ext=2, n_min=0, r_bonus=0.1,
                extension_targets=targets,
            ),
        )
        
        new_roster, transition = apply_contract_extension(sample_roster, decision)
        
        # 验证续约的是指定目标
        assert set(transition.players_added) == set(targets)


class TestApplyMinimumSigning:
    """测试底薪签约"""
    
    @pytest.fixture
    def small_roster(self) -> Dict[str, PlayerState]:
        """创建小规模阵容"""
        roster = {}
        for i in range(12):  # 只有 12 人
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=2,
                pps=60.0,
                potential=1.0,
                durability=80.0,
                salary=5.0,
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        return roster
    
    def test_minimum_signing_adds_players(self, small_roster):
        """底薪签约应添加球员"""
        decision = Decision(
            contract=ContractDecision(y_ext=0, n_min=3, r_bonus=0.0),
        )
        gen = PlayerGenerator(seed=42)
        
        new_roster, transition = apply_minimum_signing(small_roster, decision, gen)
        
        assert len(new_roster) == len(small_roster) + 3
        assert len(transition.players_added) == 3
    
    def test_minimum_signing_respects_max_size(self, small_roster):
        """底薪签约应遵守最大阵容限制"""
        decision = Decision(
            contract=ContractDecision(y_ext=0, n_min=10, r_bonus=0.0),  # 请求 10 人
        )
        gen = PlayerGenerator(seed=42)
        
        new_roster, transition = apply_minimum_signing(small_roster, decision, gen)
        
        # 最多签到 15 人
        assert len(new_roster) <= 15
        assert len(transition.players_added) == 3  # 12 + 3 = 15


class TestApplyWaive:
    """测试裁员操作"""
    
    @pytest.fixture
    def full_roster(self) -> Dict[str, PlayerState]:
        """创建满员阵容"""
        roster = {}
        for i in range(15):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=2,
                pps=30 + i * 4,
                potential=1.0,
                durability=80.0,
                salary=2.0 + i,
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        return roster
    
    def test_waive_removes_players(self, full_roster):
        """裁员应移除球员"""
        decision = Decision(
            contract=ContractDecision(y_ext=0, n_min=0, r_bonus=0.0, n_waive=2),
        )
        
        # 传递 min_size=13 允许从 15 人阵容移除 2 人
        new_roster, transition, dead_money = apply_waive(full_roster, decision, min_size=13)
        
        assert len(new_roster) == len(full_roster) - 2
        assert len(transition.players_removed) == 2
    
    def test_waive_creates_dead_money(self, full_roster):
        """裁员应产生死钱"""
        decision = Decision(
            contract=ContractDecision(y_ext=0, n_min=0, r_bonus=0.0, n_waive=1),
        )
        
        new_roster, transition, dead_money = apply_waive(full_roster, decision)
        
        assert len(dead_money) == 1
        assert dead_money[0].annual_hit > 0
    
    def test_waive_respects_min_size(self, full_roster):
        """裁员应遵守最小阵容限制"""
        decision = Decision(
            contract=ContractDecision(y_ext=0, n_min=0, r_bonus=0.0, n_waive=5),
        )
        
        # 最小阵容 14 人
        new_roster, transition, dead_money = apply_waive(full_roster, decision, min_size=14)
        
        assert len(new_roster) >= 14


class TestApplyAllRosterChanges:
    """测试综合阵容变更"""
    
    @pytest.fixture
    def sample_roster(self) -> Dict[str, PlayerState]:
        """创建测试阵容"""
        roster = {}
        for i in range(12):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=2,
                pps=50 + i * 3,
                potential=1.0,
                durability=80.0,
                salary=5.0 + i,
                remaining_years=1 if i < 2 else 3,
                contract_type=ContractType.STANDARD,
            )
        return roster
    
    def test_all_changes_applied(self, sample_roster):
        """所有变更应按顺序应用"""
        decision = Decision(
            acquisition=AcquisitionDecision(y_star=0.0, r_rookie=0.2),
            trade=TradeDecision(n_st=1, n_pick_keep=2, n_pick_up=0),
            contract=ContractDecision(y_ext=1, n_min=2, r_bonus=0.1),
        )
        gen = PlayerGenerator(seed=42)
        
        new_roster, transitions, dead_money = apply_all_roster_changes(
            sample_roster, decision, gen, apron=200.0
        )
        
        # 验证有多个转移记录
        assert len(transitions) >= 1
        
        # 验证阵容人数在限制内
        assert 14 <= len(new_roster) <= 15


class TestValidateRoster:
    """测试阵容验证"""
    
    def test_valid_roster(self):
        """有效阵容通过验证"""
        roster = {}
        for i in range(15):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=2,
                pps=60.0,
                potential=1.0,
                durability=80.0,
                salary=8.0,  # 总薪资 = 120M < 189M
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        
        valid, violations = validate_roster(roster)
        
        assert valid
        assert len(violations) == 0
    
    def test_roster_too_small(self):
        """阵容过小验证失败"""
        roster = {}
        for i in range(10):  # 只有 10 人
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=2,
                pps=60.0,
                potential=1.0,
                durability=80.0,
                salary=5.0,
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        
        valid, violations = validate_roster(roster, min_size=14)
        
        assert not valid
        assert any("过小" in v for v in violations)
    
    def test_roster_over_apron(self):
        """超硬上限验证失败"""
        roster = {}
        for i in range(15):
            roster[f"P{i:02d}"] = PlayerState(
                player_id=f"P{i:02d}",
                name=f"Player {i}",
                position=Position.PG,
                age=25,
                experience=2,
                pps=60.0,
                potential=1.0,
                durability=80.0,
                salary=15.0,  # 总薪资 = 225M > 189M
                remaining_years=2,
                contract_type=ContractType.STANDARD,
            )
        
        valid, violations = validate_roster(roster, apron=189.0)
        
        assert not valid
        assert any("硬上限" in v for v in violations)
