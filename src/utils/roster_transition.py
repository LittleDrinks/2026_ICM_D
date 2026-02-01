"""
阵容转移逻辑 (FR-C01 ~ FR-C07)

论文章节: Section 3.2 (State Dynamics), Eq. 12

公式映射:
- apply_acquisition(): 引援操作 (y_star, r_rookie)
- apply_trade(): 交易操作 (n_st)
- apply_contract_extension(): 续约操作 (y_ext, extension_targets)
- apply_minimum_signing(): 底薪签约 (n_min)

本模块封装阵容变更逻辑，确保决策变量能够实际更新阵容和薪资状态。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Literal, Tuple
import numpy as np

from src.core.state import PlayerState, DeadMoneyItem
from src.core.types import Position, ContractType, Decision


@dataclass
class RosterTransition:
    """
    阵容转移操作封装 (FR-C01)
    
    记录单次阵容变更的元数据。
    
    Attributes:
        operation: 操作类型 ("acquisition", "trade", "extension", "minimum")
        players_added: 新增球员 ID 列表
        players_removed: 移除球员 ID 列表
        timestamp: 操作时间 (月份)
        source: 操作来源描述
    """
    operation: Literal["acquisition", "trade", "extension", "minimum", "waive"]
    players_added: List[str] = field(default_factory=list)
    players_removed: List[str] = field(default_factory=list)
    timestamp: int = 0
    source: str = ""
    
    def summary(self) -> str:
        """生成操作摘要"""
        added = ", ".join(self.players_added) if self.players_added else "无"
        removed = ", ".join(self.players_removed) if self.players_removed else "无"
        return f"[{self.operation}] +{added} -{removed} @ month {self.timestamp}"


@dataclass
class PlayerGenerator:
    """
    新球员生成器 (FR-C07)
    
    参数化生成新球员，用于引援和交易模拟。
    
    Attributes:
        salary_tiers: 薪资档位定义 {tier_name: (min_salary, max_salary)}
        pps_ranges: 各档位 PPS 范围 {tier_name: (min_pps, max_pps)}
        position_modifiers: 位置属性修正 {position: {attr: modifier}}
        seed: 随机种子
    """
    salary_tiers: Dict[str, Tuple[float, float]] = field(default_factory=lambda: {
        "star": (30.0, float("inf")),      # $30M+
        "starter": (15.0, 30.0),           # $15-30M
        "rotation": (5.0, 15.0),           # $5-15M
        "bench": (0.0, 5.0),               # <$5M
    })
    
    pps_ranges: Dict[str, Tuple[float, float]] = field(default_factory=lambda: {
        "star": (75, 90),
        "starter": (60, 75),
        "rotation": (45, 60),
        "bench": (30, 45),
    })
    
    position_modifiers: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "G": {"playmaking": 1.2, "athleticism": 1.1, "rebounding": 0.8},
        "F": {"offense": 1.0, "defense": 1.0, "rebounding": 1.0},
        "C": {"rebounding": 1.3, "defense": 1.2, "athleticism": 0.9},
    })
    
    seed: Optional[int] = None
    
    def __post_init__(self):
        self._rng = np.random.default_rng(self.seed)
        self._player_counter = 0
    
    def _get_tier(self, salary: float) -> str:
        """根据薪资确定档位"""
        for tier, (min_sal, max_sal) in self.salary_tiers.items():
            if min_sal <= salary < max_sal:
                return tier
        return "bench"
    
    def generate_player(
        self,
        salary: float,
        position: Optional[Position] = None,
        age: Optional[int] = None,
    ) -> PlayerState:
        """
        生成新球员 (FR-C07)
        
        根据薪资档位生成具有合理属性的球员。
        
        Args:
            salary: 年薪 ($M)
            position: 位置 (若为 None，随机选择)
            age: 年龄 (若为 None，随机生成)
            
        Returns:
            PlayerState: 生成的新球员
        """
        self._player_counter += 1
        player_id = f"gen_{self._player_counter:04d}"
        
        # 确定档位
        tier = self._get_tier(salary)
        pps_min, pps_max = self.pps_ranges.get(tier, (40, 60))
        
        # 生成基础 PPS
        base_pps = self._rng.uniform(pps_min, pps_max)
        
        # 随机位置
        if position is None:
            position = self._rng.choice([Position.PG, Position.SG, Position.SF, Position.PF, Position.C])
        
        # 随机年龄 (基于档位)
        if age is None:
            if tier == "star":
                age = int(self._rng.integers(25, 32))
            elif tier == "starter":
                age = int(self._rng.integers(24, 30))
            elif tier == "rotation":
                age = int(self._rng.integers(22, 28))
            else:
                age = int(self._rng.integers(20, 26))
        
        # 计算经验年
        experience = max(0, age - 19)
        
        # 生成 7 个属性 (FR-B01)
        pos_key = "G" if position in [Position.PG, Position.SG] else ("C" if position == Position.C else "F")
        modifiers = self.position_modifiers.get(pos_key, {})
        
        offense = float(np.clip(base_pps * modifiers.get("offense", 1.0) + self._rng.normal(0, 5), 0, 100))
        impact = float(np.clip(base_pps * 0.9 + self._rng.normal(0, 5), 0, 100))
        playmaking = float(np.clip(base_pps * 0.85 * modifiers.get("playmaking", 1.0) + self._rng.normal(0, 5), 0, 100))
        defense = float(np.clip(base_pps * 0.8 * modifiers.get("defense", 1.0) + self._rng.normal(0, 5), 0, 100))
        rebounding = float(np.clip(base_pps * 0.75 * modifiers.get("rebounding", 1.0) + self._rng.normal(0, 5), 0, 100))
        athleticism = float(np.clip(max(50, 100 - age * 1.5) * modifiers.get("athleticism", 1.0) + self._rng.normal(0, 5), 0, 100))
        brand = float(np.clip(base_pps * 0.7 + experience * 2 + self._rng.normal(0, 10), 0, 100))
        
        # 预期上场时间 (基于档位)
        if tier == "star":
            expected_minutes = float(self._rng.uniform(32, 38))
        elif tier == "starter":
            expected_minutes = float(self._rng.uniform(26, 34))
        elif tier == "rotation":
            expected_minutes = float(self._rng.uniform(16, 26))
        else:
            expected_minutes = float(self._rng.uniform(5, 16))
        
        # 合同年限 (基于薪资)
        if tier == "star":
            remaining_years = int(self._rng.integers(3, 6))
        elif tier == "starter":
            remaining_years = int(self._rng.integers(2, 5))
        else:
            remaining_years = int(self._rng.integers(1, 4))
        
        return PlayerState(
            player_id=player_id,
            name=f"Player {self._player_counter}",
            position=position,
            age=age,
            experience=experience,
            pps=base_pps,
            potential=float(np.clip(1.0 + (30 - age) * 0.02, 0.5, 1.5)),
            durability=float(self._rng.uniform(70, 95)),
            salary=salary,
            remaining_years=remaining_years,
            contract_type=ContractType.STANDARD,
            is_injured=False,
            injury_severity=0.0,
            # Table 1 属性 (FR-B01)
            offense=offense,
            impact=impact,
            playmaking=playmaking,
            defense=defense,
            rebounding=rebounding,
            athleticism=athleticism,
            brand=brand,
            expected_minutes=expected_minutes,
        )
    
    def generate_star_player(self) -> PlayerState:
        """生成明星球员 ($30M+ 薪资)"""
        salary = float(self._rng.uniform(30.0, 50.0))
        return self.generate_player(salary=salary)
    
    def generate_minimum_player(self) -> PlayerState:
        """生成底薪球员 (~$1.2M 薪资)"""
        return self.generate_player(salary=1.2)


def apply_acquisition(
    roster: Dict[str, PlayerState],
    decision: Decision,
    generator: PlayerGenerator,
    apron: float = 189.0,
) -> Tuple[Dict[str, PlayerState], RosterTransition]:
    """
    应用引援决策 (FR-C02)
    
    根据 y_star 和 r_rookie 决策引进新球员。
    
    Args:
        roster: 当前阵容
        decision: 决策
        generator: 球员生成器
        apron: 硬上限 ($M)
        
    Returns:
        (new_roster, transition): 更新后阵容和转移记录
    """
    new_roster = roster.copy()
    added = []
    
    # 检查阵容空间
    current_size = len(new_roster)
    max_size = 15
    
    # y_star = 1: 引进明星球员
    if decision.acquisition.y_star and current_size < max_size:
        # 检查薪资空间
        current_salary = sum(p.salary for p in new_roster.values())
        if current_salary < apron - 30.0:  # 至少有 $30M 空间
            new_player = generator.generate_star_player()
            new_roster[new_player.player_id] = new_player
            added.append(new_player.player_id)
    
    # r_rookie: 新秀比例（未来选秀权使用）
    # 这里简化为不立即产生效果
    
    transition = RosterTransition(
        operation="acquisition",
        players_added=added,
        players_removed=[],
        source="y_star decision",
    )
    
    return new_roster, transition


def apply_trade(
    roster: Dict[str, PlayerState],
    decision: Decision,
    generator: PlayerGenerator,
    apron: float = 189.0,
) -> Tuple[Dict[str, PlayerState], RosterTransition]:
    """
    应用交易决策 (FR-C03)
    
    根据 n_st 执行短期交易，移除低效球员并引入替代者。
    
    Args:
        roster: 当前阵容
        decision: 决策
        generator: 球员生成器
        apron: 硬上限
        
    Returns:
        (new_roster, transition): 更新后阵容和转移记录
    """
    n_trades = decision.trade.n_st
    if n_trades == 0:
        return roster, RosterTransition(operation="trade")
    
    new_roster = roster.copy()
    added = []
    removed = []
    
    # 按 PPS/薪资比排序，识别低效球员
    players_sorted = sorted(
        new_roster.values(),
        key=lambda p: p.pps / max(p.salary, 0.1),
    )
    
    # 交易前 n_trades 个低效球员
    for i in range(min(n_trades, len(players_sorted))):
        player_to_trade = players_sorted[i]
        
        # 移除球员
        del new_roster[player_to_trade.player_id]
        removed.append(player_to_trade.player_id)
        
        # 引入替代球员 (薪资接近)
        replacement = generator.generate_player(
            salary=player_to_trade.salary * 0.9,  # 略低薪资
            position=player_to_trade.position,
        )
        new_roster[replacement.player_id] = replacement
        added.append(replacement.player_id)
    
    transition = RosterTransition(
        operation="trade",
        players_added=added,
        players_removed=removed,
        source=f"n_st={n_trades} trades",
    )
    
    return new_roster, transition


def apply_contract_extension(
    roster: Dict[str, PlayerState],
    decision: Decision,
    extension_years: int = 3,
) -> Tuple[Dict[str, PlayerState], RosterTransition]:
    """
    应用续约决策 (FR-C04, FR-C05)
    
    根据 y_ext 和 extension_targets 延长目标球员的合同年限。
    
    Args:
        roster: 当前阵容
        decision: 决策
        extension_years: 默认续约年数
        
    Returns:
        (new_roster, transition): 更新后阵容和转移记录
    """
    if decision.contract.y_ext == 0:
        return roster, RosterTransition(operation="extension")
    
    new_roster = roster.copy()
    extended = []
    
    # 获取续约目标 (FR-C05)
    targets = decision.contract.extension_targets or []
    
    # 如果没有指定目标，选择即将到期的高 PPS 球员
    if not targets:
        expiring = [
            p for p in new_roster.values()
            if p.remaining_years <= 1
        ]
        # 按 PPS 排序，选择最高的
        expiring_sorted = sorted(expiring, key=lambda p: p.pps, reverse=True)
        targets = [p.player_id for p in expiring_sorted[:decision.contract.y_ext]]
    
    # 执行续约
    for player_id in targets:
        if player_id in new_roster:
            player = new_roster[player_id]
            # 延长合同年限
            new_remaining = min(player.remaining_years + extension_years, 5)
            new_roster[player_id] = PlayerState(
                player_id=player.player_id,
                name=player.name,
                position=player.position,
                age=player.age,
                experience=player.experience,
                pps=player.pps,
                potential=player.potential,
                durability=player.durability,
                salary=player.salary * 1.1,  # 续约通常涨薪
                remaining_years=new_remaining,
                contract_type=ContractType.EXTENSION,
                is_injured=player.is_injured,
                injury_severity=player.injury_severity,
                offense=player.offense,
                impact=player.impact,
                playmaking=player.playmaking,
                defense=player.defense,
                rebounding=player.rebounding,
                athleticism=player.athleticism,
                brand=player.brand,
                expected_minutes=player.expected_minutes,
            )
            extended.append(player_id)
    
    transition = RosterTransition(
        operation="extension",
        players_added=extended,  # 技术上是"更新"而非新增
        players_removed=[],
        source=f"y_ext={decision.contract.y_ext}, targets={len(extended)}",
    )
    
    return new_roster, transition


def apply_minimum_signing(
    roster: Dict[str, PlayerState],
    decision: Decision,
    generator: PlayerGenerator,
) -> Tuple[Dict[str, PlayerState], RosterTransition]:
    """
    应用底薪签约 (FR-C03)
    
    根据 n_min 签入底薪球员填充阵容。
    
    Args:
        roster: 当前阵容
        decision: 决策
        generator: 球员生成器
        
    Returns:
        (new_roster, transition): 更新后阵容和转移记录
    """
    n_min = decision.contract.n_min
    if n_min == 0:
        return roster, RosterTransition(operation="minimum")
    
    new_roster = roster.copy()
    added = []
    
    current_size = len(new_roster)
    max_size = 15
    
    # 签入底薪球员直到达到上限或满足 n_min
    for _ in range(min(n_min, max_size - current_size)):
        new_player = generator.generate_minimum_player()
        new_roster[new_player.player_id] = new_player
        added.append(new_player.player_id)
    
    transition = RosterTransition(
        operation="minimum",
        players_added=added,
        players_removed=[],
        source=f"n_min={n_min} signings",
    )
    
    return new_roster, transition


def apply_waive(
    roster: Dict[str, PlayerState],
    decision: Decision,
    *,
    min_size: int = 14,
) -> Tuple[Dict[str, PlayerState], RosterTransition, List[DeadMoneyItem]]:
    """
    应用裁员/放弃合同 (真实成本)
    
    根据 n_waive 移除球员，并记录 dead money。
    
    Args:
        roster: 当前阵容
        decision: 决策
        min_size: 最小阵容人数
        
    Returns:
        (new_roster, transition, dead_money_items)
    """
    n_waive = decision.contract.n_waive
    if n_waive <= 0:
        return roster, RosterTransition(operation="waive"), []
    
    current_size = len(roster)
    max_removable = max(0, current_size - min_size)
    n_remove = min(n_waive, max_removable)
    if n_remove == 0:
        return roster, RosterTransition(operation="waive"), []
    
    # 按低 PPS、低薪资优先裁员
    candidates = sorted(
        roster.values(),
        key=lambda p: (p.pps, p.salary),
    )
    removed_players = candidates[:n_remove]
    removed_ids = [p.player_id for p in removed_players]
    
    new_roster = {pid: p for pid, p in roster.items() if pid not in removed_ids}
    
    dead_money_items = []
    for player in removed_players:
        months_remaining = max(0, int(player.remaining_years * 12))
        if months_remaining > 0:
            dead_money_items.append(
                DeadMoneyItem(
                    annual_hit=player.salary,
                    months_remaining=months_remaining,
                )
            )
    
    transition = RosterTransition(
        operation="waive",
        players_added=[],
        players_removed=removed_ids,
        source=f"n_waive={n_waive}",
    )
    
    return new_roster, transition, dead_money_items


def apply_all_roster_changes(
    roster: Dict[str, PlayerState],
    decision: Decision,
    generator: Optional[PlayerGenerator] = None,
    apron: float = 189.0,
    timestamp: int = 0,
) -> Tuple[Dict[str, PlayerState], List[RosterTransition], List[DeadMoneyItem]]:
    """
    应用所有阵容变更 (FR-C06)
    
    按顺序执行引援、交易、续约、底薪签约操作。
    
    Args:
        roster: 当前阵容
        decision: 决策
        generator: 球员生成器 (若为 None，创建默认生成器)
        apron: 硬上限
        timestamp: 当前月份
        
    Returns:
        (new_roster, transitions, dead_money_items): 更新后阵容、转移记录、死钱记录
    """
    if generator is None:
        generator = PlayerGenerator()
    
    transitions = []
    current_roster = roster.copy()
    
    # 1. 引援 (y_star)
    current_roster, t1 = apply_acquisition(current_roster, decision, generator, apron)
    t1.timestamp = timestamp
    if t1.players_added or t1.players_removed:
        transitions.append(t1)
    
    # 2. 交易 (n_st)
    current_roster, t2 = apply_trade(current_roster, decision, generator, apron)
    t2.timestamp = timestamp
    if t2.players_added or t2.players_removed:
        transitions.append(t2)
    
    # 3. 裁员 (n_waive)
    current_roster, t3, dead_money_items = apply_waive(current_roster, decision)
    t3.timestamp = timestamp
    if t3.players_removed:
        transitions.append(t3)
    
    # 4. 续约 (y_ext, extension_targets)
    current_roster, t3 = apply_contract_extension(current_roster, decision)
    t3.timestamp = timestamp
    if t3.players_added:
        transitions.append(t3)
    
    # 5. 底薪签约 (n_min)
    current_roster, t4 = apply_minimum_signing(current_roster, decision, generator)
    t4.timestamp = timestamp
    if t4.players_added:
        transitions.append(t4)
    
    return current_roster, transitions, dead_money_items


def validate_roster(
    roster: Dict[str, PlayerState],
    min_size: int = 14,
    max_size: int = 15,
    apron: float = 189.0,
) -> Tuple[bool, List[str]]:
    """
    验证阵容约束 (Eq. 35-36)
    
    Args:
        roster: 阵容
        min_size: 最小阵容人数
        max_size: 最大阵容人数
        apron: 薪资硬上限
        
    Returns:
        (is_valid, violations): 是否有效和违规列表
    """
    violations = []
    
    # 阵容大小约束 (Eq. 36)
    size = len(roster)
    if size < min_size:
        violations.append(f"阵容过小: {size} < {min_size}")
    if size > max_size:
        violations.append(f"阵容过大: {size} > {max_size}")
    
    # 薪资硬上限 (Eq. 35)
    total_salary = sum(p.salary for p in roster.values())
    if total_salary > apron:
        violations.append(f"超过硬上限: ${total_salary:.1f}M > ${apron:.1f}M")
    
    return len(violations) == 0, violations
