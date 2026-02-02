# 快速开始：运行媒体战略优化 (任务 4)

## 先决条件

- 激活环境: `conda activate mcm`
- 确保已安装依赖: `pip install -e .`

## 1. 运行优化

要启用媒体战略（任务 4 模式）运行完整仿真，请使用带有新标志 `--task4` 的 `run_engine.py` 脚本。

```bash
# 运行任务 4 仿真 (10 年)
python scripts/main/run_engine.py --years 10 --task4 --output outputs/task4_results.json
```

## 2. 生成战略报告

仿真结束后，生成一页的可视化分析。

```bash
# 生成分析图表
python scripts/analysis/analyze_media_strategy.py --input outputs/task4_results.json
```

## 3. 对比分析 (高 vs 低 波动性)

为了演示“对冲”行为，运行两个场景：

```bash
# 场景 A: 低波动性 (基线)
python scripts/main/run_engine.py --task4 --volatility 0.05 --output outputs/task4_low_vol.json

# 场景 B: 高波动性 (伤病/表现方差)
python scripts/main/run_engine.py --task4 --volatility 0.20 --output outputs/task4_high_vol.json

# 对比
python scripts/analysis/compare_media_strategy.py --files outputs/task4_low_vol.json outputs/task4_high_vol.json
```

## 4. 关键输出

- **媒体投资图**: $r_{stream}$ 随时间的变化。
- **风险相关性**: $CVaR_{Profit}$ vs $r_{stream}$ 的散点图。
- **收入组合**: 堆叠柱状图，显示在高风险年份流媒体/赞助份额的增加。
