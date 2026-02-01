# API Contract: DRO 接口

**Date**: 2026-02-01  
**Module**: `src/scenarios/ambiguity.py`, `src/engine/engine.py`  
**Equations**: Eq. 17, 30  

---

## MomentAmbiguitySet (现有)

**Purpose**: 矩基模糊集定义，用于 DRO 计算

### Constructor

**Signature**:
```python
class MomentAmbiguitySet:
    def __init__(
        self,
        mu_bar: float,
        sigma_bar: float,
        rho_mu: float = 0.1,
        rho_sigma: float = 0.1,
    ):
```

**Parameters**:
| Name | Type | Default | Description |
|------|------|---------|-------------|
| `mu_bar` | `float` | required | 均值估计 (伤病率中心) |
| `sigma_bar` | `float` | required | 标准差估计 |
| `rho_mu` | `float` | 0.1 | 均值置信半径 |
| `rho_sigma` | `float` | 0.1 | 标准差置信半径 |

**Ambiguity Set Definition**:
$$\mathcal{P}_{inj,t} = \left\{ P : \begin{aligned}
&|\mathbb{E}_P[\xi] - \hat{\mu}| \leq \rho_\mu \\
&|\sqrt{\text{Var}_P[\xi]} - \hat{\sigma}| \leq \rho_\sigma
\end{aligned} \right\}$$

---

### worst_case_expectation

**Signature**:
```python
def worst_case_expectation(
    self,
    g: Callable[[np.ndarray], float],
    n_samples: int = 1000,
    maximize: bool = False,
) -> Tuple[float, np.ndarray, float]:
```

**Parameters**:
| Name | Type | Default | Description |
|------|------|---------|-------------|
| `g` | `Callable` | required | 损失函数 |
| `n_samples` | `int` | 1000 | 采样数量 |
| `maximize` | `bool` | False | True=最大化, False=最小化 |

**Returns**:
| Index | Type | Description |
|-------|------|-------------|
| 0 | `float` | 最坏情况期望值 |
| 1 | `np.ndarray` | 最坏情况分布样本 |
| 2 | `float` | 收敛诊断量 |

**Algorithm**:
```
1. 生成 n_samples 个扰动样本 ξ ~ N(0, I)
2. 在模糊集边界上搜索最坏分布:
   - 调整均值: μ' = μ̂ ± ρ_μ
   - 调整标准差: σ' = σ̂ ± ρ_σ
3. 计算 E_{P'}[g(ξ)]
4. 返回最坏情况值
```

---

## Engine DRO Integration

### EngineConfig (扩展)

```python
@dataclass
class EngineConfig:
    # ... 现有字段
    
    # DRO 配置 (FR-A07)
    use_dro: bool = True
    injury_mu_bar: float = 0.10      # 伤病率均值估
    injury_sigma_bar: float = 0.05   # 伤病率标准差估
    injury_rho_mu: float = 0.02      # 均值置信半径
    injury_rho_sigma: float = 0.01   # 标准差置信半径
```

### NYKADMSEngine (修复)

**修复前**:
```python
class NYKADMSEngine:
    def __init__(self, config):
        # DRO 模糊集未创建
        pass
```

**修复后**:
```python
class NYKADMSEngine:
    def __init__(self, config: EngineConfig):
        self.config = config
        
        # 创建 DRO 模糊集 (FR-A07)
        if config.use_dro:
            self.ambiguity_set = MomentAmbiguitySet(
                mu_bar=config.injury_mu_bar,
                sigma_bar=config.injury_sigma_bar,
                rho_mu=config.injury_rho_mu,
                rho_sigma=config.injury_rho_sigma,
            )
        else:
            self.ambiguity_set = None
```

---

## compute_injury_dro (修复调用)

**修复前** (objective.py, constraints.py):
```python
# ambiguity_set 始终为 None
injury_dro = compute_injury_dro(
    roster=state.roster,
    scenario_injury_rates=scenario.injury_rates,
)
```

**修复后**:
```python
# 传入模糊集 (FR-A07)
injury_dro = compute_injury_dro(
    roster=state.roster,
    scenario_injury_rates=scenario.injury_rates,
    ambiguity_set=engine.ambiguity_set if engine.config.use_dro else None,
)
```

---

## DRO 在目标函数中的使用 (Eq. 30)

**LaTeX Notation**:
$$J = \max_{\bm{x}} \min_{P \in \mathcal{P}} \mathbb{E}_P\left[\sum_{t=0}^{H-1} \gamma^t (w \cdot \text{Profit}_t + (1-w) \cdot \text{Perf}_t)\right]$$

**Implementation** (compute_objective):
```python
def compute_objective(..., use_dro: bool, ambiguity_set: Optional[MomentAmbiguitySet]):
    # 计算各场景加权值
    weighted_values = w * profits + (1 - w) * perfs
    
    # 普通期望
    expected = np.dot(probs, weighted_values)
    
    if use_dro and ambiguity_set is not None:
        # DRO 最坏期望 (Eq. 30 内层)
        def loss_fn(xi):
            perturbed = weighted_values * (1 + 0.1 * xi[:len(weighted_values)])
            return float(np.dot(probs, perturbed))
        
        worst_exp, _, _ = ambiguity_set.worst_case_expectation(
            g=loss_fn,
            n_samples=500,
            maximize=False,  # min_{P}
        )
        return worst_exp
    else:
        return expected
```

---

## DRO vs Non-DRO 对比

| Aspect | Non-DRO | DRO |
|--------|---------|-----|
| 伤病系数 | 场景平均 | 最坏情况期望 |
| 结果特性 | 乐观 | 保守 |
| 计算成本 | O(|Ω|) | O(|Ω| × n_samples) |
| 适用场景 | 风险中性 | 风险规避 |

---

## Test Cases

### TC-DRO-001: 模糊集创建

```python
def test_ambiguity_set_creation():
    config = EngineConfig(use_dro=True, injury_mu_bar=0.1)
    engine = NYKADMSEngine(config)
    
    assert engine.ambiguity_set is not None
    assert engine.ambiguity_set.mu_bar == 0.1
```

### TC-DRO-002: 最坏期望更保守

```python
def test_dro_more_conservative():
    roster = create_test_roster()
    scenario_rates = {"p1": 0.1}
    
    # 无 DRO
    coef_normal = compute_injury_dro(roster, scenario_rates, ambiguity_set=None)
    
    # 有 DRO
    ambiguity_set = MomentAmbiguitySet(0.1, 0.05, 0.02, 0.01)
    coef_dro = compute_injury_dro(roster, scenario_rates, ambiguity_set=ambiguity_set)
    
    # DRO 应更保守 (系数更低)
    assert coef_dro <= coef_normal
```

### TC-DRO-003: 配置关闭 DRO

```python
def test_dro_disabled():
    config = EngineConfig(use_dro=False)
    engine = NYKADMSEngine(config)
    
    assert engine.ambiguity_set is None
```

---

## CVaR 约束中的 DRO (Eq. 32-33)

CVaR 约束计算 **不直接使用** DRO 模糊集，但：
- 耐久性场景本身可由模糊集边界参数化
- `durability_scenarios` 可根据 `ambiguity_set` 边界生成

```python
def generate_durability_scenarios(
    roster: Dict[str, PlayerState],
    ambiguity_set: MomentAmbiguitySet,
    n_scenarios: int = 100,
) -> np.ndarray:
    """根据模糊集生成耐久性场景"""
    # 边界情况：最坏耐久性
    mu_worst = ambiguity_set.mu_bar + ambiguity_set.rho_mu
    sigma_worst = ambiguity_set.sigma_bar + ambiguity_set.rho_sigma
    
    # 生成场景
    durability = np.zeros((n_scenarios, len(roster)))
    for i, player in enumerate(roster.values()):
        base_dur = player.durability / 100.0
        noise = np.random.normal(0, sigma_worst, n_scenarios)
        durability[:, i] = np.clip(base_dur - mu_worst + noise, 0, 1)
    
    return durability
```
