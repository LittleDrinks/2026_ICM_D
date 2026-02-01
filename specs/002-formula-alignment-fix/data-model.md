# Data Model: 公式实现对齐修复

**Date**: 2026-02-01  
**Status**: Phase 1 Design  

---

## Entity Extensions

### 1. PlayerState (扩展)

**现有字段保留，新增 Optional 属性字段**

| Field | Type | Constraint | Source | Description |
|-------|------|------------|--------|-------------|
| `player_id` | `str` | required | existing | 球员唯一标识 |
| `name` | `str` | required | existing | 球员姓名 |
| `position` | `str` | required | existing | 位置 (G/F/C) |
| `age` | `int` | required | existing | 年龄 |
| `salary` | `float` | required | existing | 年薪 ($M) |
| `pps` | `float` | required | existing | 基础 PPS (回退用) |
| `potential` | `float` | required | existing | 潜力值 |
| `durability` | `float` | required | existing | 耐久性 [0, 100] |
| `remaining_years` | `int` | required | existing | 剩余合同年 |
| `experience` | `int` | required | existing | NBA 经验年 |
| `is_injured` | `bool` | required | existing | 当前是否受伤 |
| `injury_severity` | `float` | required | existing | 伤病严重程度 |
| **`offense`** | `Optional[float]` | **new** | Table 1 / infer | 进攻评分 O_{i,t} [0, 100] |
| **`impact`** | `Optional[float]` | **new** | Table 1 / infer | 影响力评分 I_{i,t} [0, 100] |
| **`playmaking`** | `Optional[float]` | **new** | Table 1 / infer | 组织评分 P_{i,t} [0, 100] |
| **`defense`** | `Optional[float]` | **new** | Table 1 / infer | 防守评分 D_{i,t} [0, 100] |
| **`rebounding`** | `Optional[float]` | **new** | Table 1 / infer | 篮板评分 R_{i,t} [0, 100] |
| **`athleticism`** | `Optional[float]` | **new** | Table 1 / infer | 运动能力 A_{i,t} [0, 100] |
| **`brand`** | `Optional[float]` | **new** | Table 1 / infer | 品牌价值 B_{i,t} [0, 100] |
| **`expected_minutes`** | `Optional[float]` | **new** | Table 1 / infer | 预期上场时间 E[Min_{i,t}] |

**回退逻辑** (FR-B01, FR-B02):
- 若 7 属性缺失，从 `pps` 字段推导并记录警告
- 若 `expected_minutes` 缺失，使用薪资启发式并记录警告

**验证规则**:
- 所有属性范围 [0, 100]
- `expected_minutes` 范围 [0, 48]
- `salary` >= 0

---

### 2. ContractDecision (扩展)

**新增 extension_targets 字段**

| Field | Type | Constraint | Default | Description |
|-------|------|------------|---------|-------------|
| `y_ext` | `int` | existing | 0 | 续约年数 |
| `n_min` | `int` | existing | 0 | 底薪签约数 |
| `r_bonus` | `float` | existing | 0.0 | 签约奖金比例 |
| **`extension_targets`** | `Optional[List[str]]` | **new** | `[]` | 续约目标球员 ID 列表 |

**验证规则**:
- `extension_targets` 中的 player_id 必须存在于当前阵容
- `len(extension_targets)` 应与 `y_ext > 0` 时的实际续约操作一致

---

### 3. RosterTransition (新增)

**封装阵容变更逻辑**

```python
@dataclass
class RosterTransition:
    """阵容转移操作封装"""
    
    # 操作类型
    operation: Literal["acquisition", "trade", "extension", "minimum"]
    
    # 操作参数
    players_added: List[str] = field(default_factory=list)
    players_removed: List[str] = field(default_factory=list)
    
    # 元数据
    timestamp: int = 0  # 月份
    source: str = ""    # 操作来源描述
```

**方法定义**:

| Method | Input | Output | Description |
|--------|-------|--------|-------------|
| `apply_acquisition` | `decision`, `roster`, `generator` | `roster'` | 引援操作 |
| `apply_trade` | `decision`, `roster`, `generator` | `roster'` | 交易操作 |
| `apply_contract_extension` | `decision`, `roster` | `roster'` | 续约操作 |
| `apply_minimum_signing` | `decision`, `roster`, `generator` | `roster'` | 底薪签约 |

---

### 4. PlayerGenerator (新增)

**参数化生成新球员**

```python
@dataclass
class PlayerGenerator:
    """新球员生成器"""
    
    # 配置参数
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
```

**生成逻辑**:
1. 根据薪资确定 tier
2. 从 tier 对应的 PPS 范围采样基础 PPS
3. 根据位置应用属性修正因子
4. 生成 7 个属性值

---

### 5. EngineConfig (扩展)

**新增 DRO 模糊集参数**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `use_dro` | `bool` | `True` | 是否启用 DRO |
| `injury_mu_bar` | `float` | 0.1 | 伤病率均值估 |
| `injury_sigma_bar` | `float` | 0.05 | 伤病率标准差估 |
| `injury_rho_mu` | `float` | 0.02 | 均值置信半径 |
| `injury_rho_sigma` | `float` | 0.01 | 标准差置信半径 |

---

## State Transitions

### 阵容变更状态机

```
┌─────────────────────────────────────────────────────────────────┐
│                         Current Roster                          │
│                        (14-15 players)                         │
└────────────────────────────┬────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
   ┌───────────┐      ┌───────────┐       ┌───────────┐
   │ y_star=1  │      │  n_st>0   │       │  y_ext>0  │
   │ Acquire   │      │  Trade    │       │ Extension │
   │  Star     │      │ Players   │       │  Contract │
   └─────┬─────┘      └─────┬─────┘       └─────┬─────┘
         │                  │                   │
         ▼                  ▼                   ▼
   ┌───────────┐      ┌───────────┐       ┌───────────┐
   │ +1 player │      │ -n, +n    │       │ +years to │
   │ (star)    │      │ players   │       │ targets   │
   └─────┬─────┘      └─────┬─────┘       └─────┬─────┘
         │                  │                   │
         └──────────────────┼───────────────────┘
                            │
                            ▼
         ┌───────────────────────────────────────┐
         │           Updated Roster              │
         │   (validate 14 ≤ size ≤ 15)          │
         └───────────────────────────────────────┘
```

---

## Validation Rules

### 阵容约束 (Eq. 36)

```python
def validate_roster_size(roster: Dict[str, PlayerState]) -> bool:
    """14 ≤ |I_t| ≤ 15"""
    return 14 <= len(roster) <= 15
```

### 薪资约束 (Eq. 35)

```python
def validate_salary_apron(roster: Dict[str, PlayerState], apron: float) -> bool:
    """TotalSalary ≤ Apron"""
    total = sum(p.salary for p in roster.values())
    return total <= apron
```

### 续约目标验证

```python
def validate_extension_targets(targets: List[str], roster: Dict[str, PlayerState]) -> bool:
    """所有续约目标必须在阵容中"""
    return all(pid in roster for pid in targets)
```

---

## Migration Notes

### 数据加载器更新

1. CSV 加载器检测新增列 (offense, impact, etc.)
2. 缺失列时使用回退逻辑
3. 记录警告日志

### 向后兼容

- 现有数据文件无需修改
- 新字段自动填充默认值
- API 签名保持兼容

---

## Example Data

### 扩展后的球员数据

```python
PlayerState(
    player_id="player_001",
    name="Jalen Brunson",
    position="G",
    age=28,
    salary=36.0,  # $36M
    pps=82.0,
    potential=85.0,
    durability=78.0,
    remaining_years=3,
    experience=6,
    is_injured=False,
    injury_severity=0.0,
    # 新增属性
    offense=85.0,
    impact=82.0,
    playmaking=88.0,
    defense=70.0,
    rebounding=45.0,
    athleticism=75.0,
    brand=80.0,
    expected_minutes=36.0,
)
```

### 扩展后的合同决策

```python
ContractDecision(
    y_ext=3,
    n_min=2,
    r_bonus=0.1,
    extension_targets=["player_001", "player_005"],
)
```
