
## 回答

### 1. 论文中提到的相关内容

**是的，论文提到了这些机制，但只定义了接口，没有给出具体实现**：

| 论文位置                         | 内容                                      | 定义方式                                                                            |
| -------------------------------- | ----------------------------------------- | ----------------------------------------------------------------------------------- |
| **Section 5.1 决策变量**   | `x_acq: y_star ∈ {0,1}, r_rookie`      | 只定义变量符号                                                                      |
| **Section 5.1 决策变量**   | `x_trade: n_st, n_pick_keep, n_pick_up` | 只定义变量符号                                                                      |
| **Table A1 (附录)**        | **阵容转移规则**                    | `"给定交易/签约 x_t 更新 I_{t+1} 的规则"` → **标记为"函数"，需要用户提供** |
| **Eq. 7 (DaysStable更新)** | `如果阵容在月份 t 未改变`               | 隐含需要知道阵容是否变化                                                            |

论文的设计哲学是**模块化**的：

> "这些规则故意设计为模块化的：球队可以插入自己的更新函数（仍需显式参数化）"

也就是说，**论文只定义了 y_star、n_st 等变量存在，但具体如何影响阵容 I_t → I_{t+1} 是留给实现者的**。

---

### 2. 代码中的留空/占位实现

#### 位置1: dynamics.py - 续约逻辑

```python
# src/models/dynamics.py, line 437
extended_years=decision.contract.y_ext if player_id in [] else 0,  # TODO: 具体续约逻辑
```

**问题**：`player_id in []` 始终为 False，所以 `y_ext` 从不生效。

#### 位置2: engine.py - 阵容变化检测

```python
# src/engine/engine.py, line 228
roster_changed = (decision.trade.n_st > 0 or 
                 decision.acquisition.y_star or
                 decision.contract.y_ext > 0)
```

**问题**：只检测"是否变化"，但**并没有实际执行**：

- 不添加新球员到 roster
- 不删除旧球员
- 不更新 PPS/薪资

#### 位置3: step_state 中没有处理 y_star

```python
# src/models/dynamics.py, step_state 函数
# 搜索整个函数：没有 acquisition、y_star、trade、roster 的处理逻辑
```

#### 完整调用链分析

```
run_engine.py
  └─ engine.solve(state)
       └─ 求解器找到最优 decision (包含 y_star=1 或 0)
  └─ engine.step(state, decision, scenario)
       └─ 调用 step_state(...)
            └─ 更新财务 ✓
            └─ 更新化学反应 ✓
            └─ 更新球员 PPS/耐久性 ✓ (但只更新现有球员)
            └─ 添加/删除球员 ✗ (未实现)
```

---

### 总结

| 决策变量     | 论文定义     | 代码实现                       | 缺失                   |
| ------------ | ------------ | ------------------------------ | ---------------------- |
| `y_star`   | 是否引进明星 | 只影响 `roster_changed` 标志 | 不添加球员、不扣费用   |
| `n_st`     | 交易数量     | 只影响 `roster_changed` 标志 | 不执行交易             |
| `r_rookie` | 新秀投入比例 | 完全未使用                     | 不影响任何状态         |
| `y_ext`    | 续约年数     | 有 TODO，永不执行              | 不更新 remaining_years |
| `n_min`    | 底薪合同数   | 未使用                         | 不添加底薪球员         |

这就是为什么 **w* 始终等于 1.0**：决策变量只影响商业收入，不改变竞争力（阵容 PPS）。



审计已开始并完成首轮对照。结论：当前实现非 1:1 复刻论文模型，存在多处偏差/占位/未接入。问题清单（含行级证据）如下：

1) 公式映射表自相矛盾（总公式数 33 vs 38），导致“100%覆盖”不可验证

- formula-mapping.md 与 formula-mapping.md
- formula-mapping.md 与 formula-mapping.md

2) Eq.22–25 链路断裂：饱和度函数已定义，但总收入直接读状态的 market_saturation，未由 Wins_t 计算

- 饱和度定义：performance.py
- 总收入使用 state.market.market_saturation：finance.py

3) Eq.13 PPS 依赖的 O/I/P/D/R/A/B 与权重未要求外部输入，默认权重+属性推断（启发式）

- performance.py

4) Eq.15 期望上场时间 $\mathbb{E}[Min]$ 采用启发式分配而非 Table A1 输入

- performance.py

5) Eq.17 DRO 伤病系数接口存在但未接入；引擎调用未传 ambiguity_set，use_dro 未起作用

- DRO 接口：performance.py
- 引擎 use_dro 配置仅定义：engine.py
- 实际调用未传 ambiguity_set：engine.py

6) Eq.32–33 CVaR 预算约束实现但未集成到约束检查；当前仅对“利润”计算 CVaR

- 预算约束函数：constraints.py
- 约束构建仅用 cvar_value(利润)：constraints.py

7) 竞争力约束计算错误：将 `ts_adj` 直接作为 `compute_competitiveness` 输入（该函数期望 wins），且伤病/员工效应被固定为 1

- 约束计算：constraints.py
- 竞争力函数定义：performance.py

8) Eq.30 目标函数缺少时域累积与折现；当前仅单期期望，终端价值折现也与论文不一致

- objective.py

9) Eq.29 终端价值使用品牌值乘 5% 的启发式 FCF，而非论文 DCF 定义

- finance.py

10) Eq.5 现金更新使用 borrowing/repayment 形式，未显式建模 DebtService；Eq.12 续约逻辑为空占位

- 现金更新：dynamics.py
- 续约占位：dynamics.py

11) 论文算法与实现不一致：主流程未使用 Lagrangian 子问题与可行性泵

- 主 solve： bundle.py
- Lagrangian 子问题仅定义未调用： bundle.py
- 可行性泵仅定义未调用： bundle.py

12) Table A1 大量输入未在参数结构中体现（仅有限固定/可配置参数）

- 参数定义范围：params.py

如需继续，我可以输出第二轮审计（逐公式/模块扩展清单）或按你的偏好补充证据与影响评估。
