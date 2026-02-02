# 研究：媒体战略优化

**功能**: `005-media-strategy-opt`
**状态**: 研究阶段
**日期**: 2026-02-02

## 1. 技术背景与未知点

"媒体战略"功能需要将新的决策变量 ($r_{stream}$, $n_{spon}$) 集成到现有的财务和状态转移模型中。

### 已解决的未知点

#### Q1: 成本函数形式？
**决策**: 对流媒体使用 **凸成本函数**，对赞助使用 **线性成本**。
**理由**:
- **流媒体 ($r_{stream}$)**: 提高流媒体质量/覆盖范围 ($r_{stream} > 1.0$) 通常需要在技术、营销和内容制作上进行指数级投资。二次形式 $C_{stream} = C_{base} \cdot (r_{stream})^2$ 捕捉了这种投资回报递减的特性。
- **赞助 ($n_{spon}$)**: 每个赞助商都增加了不同的服务成本（客户管理、活动激活）。每个赞助商的线性边际成本是标准的。$C_{spon} = C_{per\_partner} \cdot n_{spon}$。

#### Q2: 品牌反馈循环 (FanBase 动态学)？
**决策**: 在 FanBase 衰减模型中添加一个加法项。
**理由**:
- 当前 FanBase 模型 (T1): 可能是 $F_{t+1} = \gamma F_t + \text{Performance}$。
- 新模型 (T4): $F_{t+1} = \gamma F_t + \text{Performance} + \beta_{media} \cdot r_{stream}$。
- 这确保了当表现不佳（摆烂/重建）时，高媒体投资可以抵消对 FanBase 的负面影响，满足“稳定器”的要求。

#### Q3: 报告的风险指标？
**决策**: 使用现有风险模块的 **CVaR 数值** ($CVaR_{\alpha}$)。
**理由**:
- CVaR 影子价格 ($\lambda_{CVaR}$) 是风险约束的拉格朗日乘子。虽然理论上精确，但从某些求解器中提取它很困难。
- 风险本身的 *价值*（最坏情况损失的量级）与影子价格完全相关（约束变紧 -> 价格上升）。
- 我们将报告 $CVaR_{\alpha}(Profit)$ 并展示其与 $r_{stream}$ 的相关性。

## 2. 技术选择

- **语言**: Python 3.10+ (与仓库一致)。
- **库**: `numpy` 用于向量化计算, `matplotlib` 用于 T4 特定图表。
- **数据模型**: 扩展 `Decision` 数据类 (变量已存在，需要激活逻辑)。

## 3. 最佳实践与模式

- **关注点分离**:
    - **逻辑**: 所有数学公式在 `src/models/finance` 和 `src/models/dynamics` 中。
    - **优化**: 求解器应将这些视为标准的目标函数项。
    - **报告**: 为生成“一页战略”提供单独的脚本。
- **参数**: 将硬编码的系数（如弹性）移动到 `src/core/params.py` 或 `src/data/config/` 的 `MediaConfig` 对象中，以允许简单的敏感性分析（用户故事 2）。

## 4. 实施战略

1.  **配置**: 将 `MediaParameters` 添加到 `ExpansionParameters` 或新的 `MediaParams` 类中。
2.  **模型扩展**:
    - 修改 `compute_total_revenue`：将 `include_extensions=True` 提升为默认逻辑或由标志控制。
    - 修改 `compute_total_cost`：添加 `compute_media_cost`。
    - 修改 `state_transition`：用媒体影响更新 FanBase。
3.  **求解器更新**: 确保 `x_merc` 变量在优化循环中是自由变量。
4.  **报告**: 创建 `analyze_media_strategy.py`。
