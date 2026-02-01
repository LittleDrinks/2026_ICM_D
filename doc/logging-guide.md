# 财务模型日志使用说明

财务模型 (`src/models/finance.py`) 现已集成详细的日志输出，可以帮助你追踪所有中间变量和计算过程。

## 如何启用日志

### 方法1：在脚本中启用（推荐）

在运行脚本前添加日志配置：

```python
import logging

# 启用DEBUG级别日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(levelname)-8s [%(name)s] %(message)s'
)

# 然后运行你的代码
# python run_acquisition.py --demo
```

### 方法2：修改运行脚本

在 `run_acquisition.py` 或 `run_engine.py` 顶部添加：

```python
import logging
logging.basicConfig(level=logging.DEBUG, format='%(levelname)-8s %(message)s')
```

### 方法3：仅查看特定模块

```python
import logging

# 仅查看财务模型的日志
logging.getLogger('src.models.finance').setLevel(logging.DEBUG)
logging.basicConfig(level=logging.INFO)  # 其他模块用INFO
```

## 日志内容

启用日志后，你会看到以下中间变量：

### 收入部分

```
DEBUG [Revenue] 胜场=45.2 → 饱和度 S_sat=0.5234
DEBUG [Gate] 胜场效应: wins=45.2 → 乘数=1.904
DEBUG [Gate] 票价=1.05, 饱和度=0.623, 需求=0.589 → 月度=3.45M
DEBUG [Merc] 价格=1.02, 品牌=3200.00M, 需求=0.612 → 月度=2.87M
DEBUG [Revenue] 门票=3.45M, 商品=2.87M
DEBUG [Revenue] TV月收入=8.50M
DEBUG [StarRevenue] 15名球员 → 年度=12.34M, 月度=1.03M
DEBUG [Revenue] 明星收入 R_star=1.03M
DEBUG [Revenue] 基础收入=14.82M (TV+Gate+Merc)
INFO  [Revenue] 总收入=8.78M (调制=7.75M + 明星=1.03M, M_macro=1.000)
```

### 成本部分

```
DEBUG [Cost] 薪资成本: 年薪=156.30M → 月度=13.03M (15人)
DEBUG [Cost] 运营成本: 维护=48.00M + 球员成本=7.50M → 月度=4.63M
DEBUG [Cost] 奢侈税: 薪资=156.30M ≤ 阈值=170.00M, 无税
INFO  [Cost] 总成本=17.95M (薪资=13.03M + 死钱=0.00M + 运营=4.63M + 奢侈税=0.00M + 利息=0.29M)
```

### 利润总结

```
INFO  [Profit] 利润=-9.17M (收入=8.78M - 成本=17.95M)
WARNING [Profit] ⚠️ 亏损 9.17M
```

## 日志级别说明

- **DEBUG**: 详细的计算过程和中间变量
- **INFO**: 关键结果汇总（收入、成本、利润）
- **WARNING**: 异常情况（如亏损）

## 示例：发现问题

通过日志可以快速定位问题：

**案例1：收入异常低**
```
DEBUG [Revenue] 胜场=3.5 → 饱和度 S_sat=0.0036
INFO  [Revenue] 总收入=1.00M (调制=0.04M + 明星=0.95M)
```
→ **问题**：胜场太少 → S_sat极低 → 调制收入几乎为0

**案例2：奢侈税过高**
```
DEBUG [Cost] 奢侈税: 超出=25.65M (薪资=195.65M - 阈值=170.00M)
DEBUG [Cost] 奢侈税: 年度=52.31M → 月度=4.36M
```
→ **问题**：薪资超出奢侈税线太多 → 需要裁员或交易

**案例3：运营成本异常**
```
DEBUG [Cost] 运营成本: 维护=85.00M + 球员成本=10.00M → 月度=7.92M
```
→ **问题**：维护预算(b_maint)设置过高

## 在优化中使用

在运行优化时启用日志可以看到每次迭代的财务变化：

```bash
# 启用详细日志运行
export LOGLEVEL=DEBUG  # Linux/Mac
set LOGLEVEL=DEBUG     # Windows

python run_engine.py --fast
```

这样你可以观察优化器如何调整决策以改善财务状况。

## 关闭日志

如果日志输出太多，可以调整级别：

```python
import logging
logging.basicConfig(level=logging.WARNING)  # 只显示警告和错误
```

或在运行脚本时重定向：

```bash
python run_acquisition.py --demo 2>logs.txt  # 日志保存到文件
python run_acquisition.py --demo 2>nul       # 忽略日志（Windows）
```
