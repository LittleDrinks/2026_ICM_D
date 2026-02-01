# Research: NYK-ADMS 技术决策与研究

**Feature Branch**: `001-nyk-adms-model`  
**Date**: 2026-02-01

---

## 1. 优化求解器选择

### 决策
**CVXPY + HiGHS**

### 理由
1. **开源免费**：无需商业许可证（用户明确要求）
2. **能力匹配**：支持 LP、QP、MIP（混合整数规划）
3. **生态集成**：CVXPY 提供 Python 原生建模语言
4. **性能可接受**：中等规模问题（~1000 变量）求解时间 < 60 秒

### 备选方案评估
| 求解器 | 优点 | 缺点 | 结论 |
|--------|------|------|------|
| Gurobi | 性能最佳 | 商业许可 | ❌ 排除 |
| CPLEX | 性能优秀 | 商业许可 | ❌ 排除 |
| SCIP | 开源 | 建模复杂，文档少 | 备选 |
| GLPK | 开源 | 性能较弱 | ❌ 排除 |
| HiGHS | 开源，性能接近商业 | 较新，社区较小 | ✅ 选择 |

### 实施细节
```python
# 安装
pip install cvxpy highspy

# 使用
import cvxpy as cp
problem = cp.Problem(objective, constraints)
problem.solve(solver=cp.HIGHS)
```

---

## 2. 场景生成策略

### 决策
**Latin Hypercube Sampling (LHS) + 矩匹配**

### 理由
1. **覆盖性**：LHS 保证参数空间均匀覆盖
2. **效率**：100 个场景即可达到良好收敛（论文验证）
3. **矩约束**：可施加均值/方差约束以构造 DRO 模糊集

### 场景参数
| 随机参数 | 分布假设 | 来源 |
|----------|----------|------|
| 球员伤病 $\xi_{inj}$ | Beta(2, 5) | 模拟（历史伤病率） |
| 宏观收入波动 $\xi_{macro}$ | Normal(0, 0.1) | 模拟（经济周期） |
| 选秀新秀成长 $\xi_{rookie}$ | Uniform(0.5, 1.5) | 模拟（不确定性大） |
| 市场需求波动 $\xi_{demand}$ | Lognormal(0, 0.2) | 模拟（球迷基数稳定） |

### 实现
```python
from scipy.stats import qmc

sampler = qmc.LatinHypercube(d=4)  # 4 维随机向量
sample = sampler.random(n=100)
# 逆 CDF 变换到目标分布
```

---

## 3. 数据来源策略

### 决策
**混合策略：核心 NBA 参数使用公开数据 + 其他模拟**

### 真实数据（手动整理）
| 数据 | 来源 | 格式 | 更新频率 |
|------|------|------|----------|
| 工资帽历史 | Basketball-Reference | CSV | 年度 |
| 奢侈税阈值 | NBA CBA 文档 | 硬编码 | 赛季 |
| 尼克斯当前阵容薪资 | Spotrac | CSV | 赛季 |
| 最低/顶薪规则 | NBA CBA | 函数 | 赛季 |

### 模拟数据
| 数据 | 生成策略 | 参数范围 |
|------|----------|----------|
| 球员 PPS | Uniform(60, 90) | 基于 NBA 2K 评分 |
| 球员潜力 Pot | Uniform(0.8, 1.2) | 中心化 1.0 |
| 球员耐久性 Dur | Beta(8, 2) * 100 | 均值 80 |
| 票务基准收入 | $150M ± 20% | MSG 收入估算 |
| 赞助基准收入 | $50M ± 30% | 联盟平均估算 |

### 数据接口设计
```python
# 抽象加载器
class DataLoader(ABC):
    @abstractmethod
    def load(self) -> pd.DataFrame:
        pass

# 模拟实现
class MockPlayerLoader(DataLoader):
    def load(self):
        return generate_mock_players(n=15)

# 真实数据实现
class NBACapLoader(DataLoader):
    def load(self):
        return pd.read_csv("data/nba_salary_cap_history.csv")
```

---

## 4. 占位符函数形式

### 决策
**使用标准函数形式（线性/logistic）+ 可配置参数**

### 函数规范
| 函数 | 默认形式 | 参数 | 论文参考 |
|------|----------|------|----------|
| $f_{perf}(TS_{adj})$ | Logistic | k=1.0, x0=50 | Section 3.2 |
| $f_{gate}(x_{tick}, s_{sat})$ | 线性乘数 | base=100M | Section 4.1 |
| $f_{merc}(x_{merc}, s_{sat})$ | 线性乘数 | base=50M | Section 4.1 |
| $g(L_{inj})$ | 指数衰减 | kappa=0.1 | Section 3.3 |

### 设计原则
1. 每个函数有 `# 可修改` 注释
2. 参数通过 `config.yaml` 可覆盖
3. 函数签名固定，实现可替换
4. 单元测试覆盖默认实现

---

## 5. 验证策略

### 决策
**三层验证体系**

### 第一层：公式单元测试
```python
def test_eq2_pps():
    """Eq. 2: PPS = base + growth * experience"""
    result = compute_pps(base=70, growth=0.5, exp=4)
    assert result == pytest.approx(72.0, rel=1e-6)
```

### 第二层：模块集成测试
```python
def test_dynamics_state_update():
    """State S_{t+1} = f(S_t, x_t, xi_t)"""
    s0 = create_initial_state()
    x = create_test_decision()
    xi = create_test_scenario()
    s1 = update_state(s0, x, xi)
    # 验证状态约束
    assert s1.cash >= 0
    assert len(s1.roster) <= 15
```

### 第三层：基线对比
```python
def test_baseline_comparison():
    """M1: 10 年累积税后利润 > B2 利润最大化"""
    result = engine.run_horizon(s0, H=120)
    b2_result = run_profit_first_baseline(s0, H=120)
    assert result.total_profit >= b2_result.total_profit * 0.95
```

### 公式-代码映射表
在 `docs/formula-mapping.md` 中维护，格式：
```markdown
| Eq. | 公式 | 文件:行号 | 测试 |
|-----|------|-----------|------|
| 2   | PPS_{i,t} = ... | models/performance.py:45 | test_performance.py::test_eq2_pps |
```

---

## 6. 性能与内存估算

### 问题规模
- 决策变量：6 模块 × 3-5 变量 = ~20 变量/月
- 滚动窗口：H = 120 月
- 场景数：|Ω| = 100
- 总变量数（单次子问题）：~20 × 100 = 2,000

### 内存估算
- 状态向量：15 球员 × 5 属性 × 8 bytes = 600 bytes
- 场景矩阵：100 × 4 × 8 bytes = 3.2 KB
- CVXPY 问题矩阵：~10 MB（稀疏）
- **峰值内存**：< 500 MB

### 求解时间估算
- 单次 MIP 子问题：< 10 秒
- Proximal Bundle 迭代：~10-50 次
- 单月优化总时间：< 10 分钟
- 120 月滚动优化：< 20 小时

---

## 7. 风险与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| HiGHS 不支持特定约束 | 低 | 高 | 备选 SCIP；简化约束 |
| Bundle Method 不收敛 | 中 | 高 | 添加可行性泵；调整步长 |
| 场景数不足导致解不稳定 | 低 | 中 | 可配置场景数；增加至 500 |
| 真实数据获取困难 | 中 | 低 | 模拟数据足以验证模型 |

---

## 8. 未解决问题

本阶段无未解决问题。所有技术决策已根据用户澄清确定。
