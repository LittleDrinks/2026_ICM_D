# API Contract: 阵容转移

**Date**: 2026-02-01  
**Module**: `src/utils/roster_transition.py` (新增)  
**Equations**: Eq. 9-12 (状态动力学)  

---

## RosterTransition Class

**Purpose**: 封装阵容变更操作

### apply_acquisition

**Signature**:
```python
@staticmethod
def apply_acquisition(
    decision: AcquisitionDecision,
    roster: Dict[str, PlayerState],
    generator: PlayerGenerator,
) -> Tuple[Dict[str, PlayerState], RosterChange]:
```

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| `decision` | `AcquisitionDecision` | 引援决策 |
| `roster` | `Dict[str, PlayerState]` | 当前阵容 |
| `generator` | `PlayerGenerator` | 球员生成器 |

**Returns**:
| Type | Description |
|------|-------------|
| `Dict[str, PlayerState]` | 更新后阵容 |
| `RosterChange` | 变更记录 |

**Behavior**:
```python
if decision.y_star == 1:
    # 生成明星球员
    star = generator.generate(salary=35.0, position="F")
    new_roster = {**roster, star.player_id: star}
    return new_roster, RosterChange(added=[star.player_id])

if decision.r_rookie > 0:
    # 根据概率决定是否获得新秀
    if random.random() < decision.r_rookie:
        rookie = generator.generate(salary=5.0, position=random.choice(["G", "F", "C"]))
        new_roster = {**roster, rookie.player_id: rookie}
        return new_roster, RosterChange(added=[rookie.player_id])

return roster, RosterChange()
```

**Preconditions**:
- `len(roster) < 15` (阵容未满)

**Postconditions**:
- `len(new_roster) <= 15`

---

### apply_trade

**Signature**:
```python
@staticmethod
def apply_trade(
    decision: TradeDecision,
    roster: Dict[str, PlayerState],
    generator: PlayerGenerator,
    *,
    trade_candidates: Optional[List[str]] = None,
) -> Tuple[Dict[str, PlayerState], RosterChange]:
```

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| `decision` | `TradeDecision` | 交易决策 |
| `roster` | `Dict[str, PlayerState]` | 当前阵容 |
| `generator` | `PlayerGenerator` | 球员生成器 |
| `trade_candidates` | `Optional[List[str]]` | 可交易球员列表 |

**Returns**:
| Type | Description |
|------|-------------|
| `Dict[str, PlayerState]` | 更新后阵容 |
| `RosterChange` | 变更记录 |

**Behavior**:
```python
if decision.n_st == 0:
    return roster, RosterChange()

# 选择交易出去的球员 (优先低 PPS 或即将到期)
if trade_candidates is None:
    trade_candidates = select_trade_candidates(roster, n=decision.n_st)

removed_ids = trade_candidates[:decision.n_st]

# 移除球员
new_roster = {k: v for k, v in roster.items() if k not in removed_ids}

# 生成换入球员 (相似薪资水平)
for old_id in removed_ids:
    old_player = roster[old_id]
    new_player = generator.generate(
        salary=old_player.salary * random.uniform(0.9, 1.1),
        position=old_player.position,
    )
    new_roster[new_player.player_id] = new_player

return new_roster, RosterChange(added=[...], removed=removed_ids)
```

**Preconditions**:
- `decision.n_st <= len(roster) - 14` (交易后阵容不低于 14)

**Postconditions**:
- `14 <= len(new_roster) <= 15`
- 阵容人数变化 = 0 (交易平衡)

---

### apply_contract_extension

**Signature**:
```python
@staticmethod
def apply_contract_extension(
    decision: ContractDecision,
    roster: Dict[str, PlayerState],
) -> Tuple[Dict[str, PlayerState], RosterChange]:
```

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| `decision` | `ContractDecision` | 合同决策 |
| `roster` | `Dict[str, PlayerState]` | 当前阵容 |

**Returns**:
| Type | Description |
|------|-------------|
| `Dict[str, PlayerState]` | 更新后阵容 |
| `RosterChange` | 变更记录 |

**Behavior**:
```python
if decision.y_ext == 0 or not decision.extension_targets:
    return roster, RosterChange()

new_roster = dict(roster)
extended_ids = []

for player_id in decision.extension_targets:
    if player_id in new_roster:
        player = new_roster[player_id]
        player.remaining_years += decision.y_ext
        extended_ids.append(player_id)

return new_roster, RosterChange(extended=extended_ids)
```

**Preconditions**:
- 所有 `extension_targets` 在 `roster` 中存在

**Postconditions**:
- 目标球员 `remaining_years` 增加

---

### apply_minimum_signing

**Signature**:
```python
@staticmethod
def apply_minimum_signing(
    decision: ContractDecision,
    roster: Dict[str, PlayerState],
    generator: PlayerGenerator,
) -> Tuple[Dict[str, PlayerState], RosterChange]:
```

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| `decision` | `ContractDecision` | 合同决策 |
| `roster` | `Dict[str, PlayerState]` | 当前阵容 |
| `generator` | `PlayerGenerator` | 球员生成器 |

**Returns**:
| Type | Description |
|------|-------------|
| `Dict[str, PlayerState]` | 更新后阵容 |
| `RosterChange` | 变更记录 |

**Behavior**:
```python
if decision.n_min == 0:
    return roster, RosterChange()

new_roster = dict(roster)
added_ids = []

for _ in range(min(decision.n_min, 15 - len(new_roster))):
    min_player = generator.generate(
        salary=2.0,  # 底薪约 $2M
        position=random.choice(["G", "F", "C"]),
    )
    new_roster[min_player.player_id] = min_player
    added_ids.append(min_player.player_id)

return new_roster, RosterChange(added=added_ids)
```

---

## PlayerGenerator Class

### generate

**Signature**:
```python
def generate(
    self,
    salary: float,
    position: str,
    *,
    seed: Optional[int] = None,
) -> PlayerState:
```

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| `salary` | `float` | 目标薪资 ($M) |
| `position` | `str` | 位置 (G/F/C) |
| `seed` | `Optional[int]` | 随机种子 |

**Returns**:
| Type | Description |
|------|-------------|
| `PlayerState` | 生成的球员 |

**Algorithm**:
```python
# 1. 确定薪资层级
tier = self._get_tier(salary)

# 2. 采样基础 PPS
pps_lo, pps_hi = self.pps_ranges[tier]
base_pps = np.random.uniform(pps_lo, pps_hi)

# 3. 生成属性 (围绕 base_pps 波动)
modifiers = self.position_modifiers[position]
attributes = {
    "offense": base_pps * modifiers.get("offense", 1.0) * np.random.normal(1.0, 0.1),
    "impact": base_pps * modifiers.get("impact", 1.0) * np.random.normal(1.0, 0.1),
    "playmaking": base_pps * modifiers.get("playmaking", 1.0) * np.random.normal(1.0, 0.1),
    "defense": base_pps * modifiers.get("defense", 1.0) * np.random.normal(1.0, 0.1),
    "rebounding": base_pps * modifiers.get("rebounding", 1.0) * np.random.normal(1.0, 0.1),
    "athleticism": base_pps * modifiers.get("athleticism", 1.0) * np.random.normal(1.0, 0.1),
    "brand": base_pps * 0.7 * np.random.normal(1.0, 0.15),
}

# 4. 裁剪到有效范围
for k in attributes:
    attributes[k] = np.clip(attributes[k], 0, 100)

# 5. 计算 PPS (使用 compute_pps 验证)
pps = compute_pps(PlayerState(...), attributes=attributes)

return PlayerState(
    player_id=f"gen_{uuid4().hex[:8]}",
    name=f"Generated Player",
    position=position,
    age=np.random.randint(22, 32),
    salary=salary,
    pps=pps,
    **attributes,
)
```

---

## RosterChange Data Class

```python
@dataclass
class RosterChange:
    """阵容变更记录"""
    added: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)
    extended: List[str] = field(default_factory=list)
    
    @property
    def changed(self) -> bool:
        return bool(self.added or self.removed or self.extended)
    
    @property
    def net_change(self) -> int:
        return len(self.added) - len(self.removed)
```

---

## Integration with step_state

```python
def step_state(state, decision, ...) -> State:
    # ... 现有逻辑
    
    # 阵容转移 (FR-C06)
    roster_change = RosterChange()
    generator = PlayerGenerator()
    
    # 引援
    state.roster, acq_change = RosterTransition.apply_acquisition(
        decision.acquisition, state.roster, generator
    )
    roster_change.added.extend(acq_change.added)
    
    # 交易
    state.roster, trade_change = RosterTransition.apply_trade(
        decision.trade, state.roster, generator
    )
    roster_change.added.extend(trade_change.added)
    roster_change.removed.extend(trade_change.removed)
    
    # 续约
    state.roster, ext_change = RosterTransition.apply_contract_extension(
        decision.contract, state.roster
    )
    roster_change.extended.extend(ext_change.extended)
    
    # 底薪签约
    state.roster, min_change = RosterTransition.apply_minimum_signing(
        decision.contract, state.roster, generator
    )
    roster_change.added.extend(min_change.added)
    
    # 更新阵容稳定性
    roster_changed = roster_change.changed
    
    # ... 继续现有逻辑
```

---

## Test Cases

### TC-RST-001: 引援添加球员

```python
def test_acquisition_adds_star():
    roster = create_test_roster(14)
    decision = AcquisitionDecision(y_star=1)
    generator = PlayerGenerator()
    
    new_roster, change = RosterTransition.apply_acquisition(decision, roster, generator)
    
    assert len(new_roster) == 15
    assert len(change.added) == 1
```

### TC-RST-002: 续约延长合同

```python
def test_extension_increases_years():
    roster = {"p1": PlayerState(remaining_years=1, ...)}
    decision = ContractDecision(y_ext=3, extension_targets=["p1"])
    
    new_roster, change = RosterTransition.apply_contract_extension(decision, roster)
    
    assert new_roster["p1"].remaining_years == 4
    assert "p1" in change.extended
```

### TC-RST-003: 交易保持阵容平衡

```python
def test_trade_maintains_roster_size():
    roster = create_test_roster(15)
    decision = TradeDecision(n_st=2)
    generator = PlayerGenerator()
    
    new_roster, change = RosterTransition.apply_trade(decision, roster, generator)
    
    assert len(new_roster) == 15
    assert len(change.removed) == 2
    assert len(change.added) == 2
```
