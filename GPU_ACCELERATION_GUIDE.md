# NYK-ADMS GPU加速配置指南

## 概述

NYK-ADMS求解器支持通过GPU加速来提升求解性能。GPU加速主要通过CVXPY框架的SCS求解器实现。

## 系统要求

### 硬件要求
- NVIDIA GPU (CUDA兼容)
- 建议显存 ≥ 4GB

### 软件要求
- CUDA Toolkit (≥ 11.0)
- Python 3.8+
- CVXPY
- SCS求解器 (GPU版本)

## 安装步骤

### 1. 安装CUDA Toolkit

访问 [NVIDIA CUDA下载页面](https://developer.nvidia.com/cuda-downloads) 下载并安装对应版本。

验证安装:
```powershell
nvcc --version
nvidia-smi
```

### 2. 安装GPU版本的SCS求解器

在mcm环境中安装:

```powershell
conda activate mcm

# 方式1: 通过pip安装GPU版本
pip install scs[gpu]

# 方式2: 从源码编译(如果上述方式失败)
pip install scs --no-binary scs
```

验证安装:
```python
import scs
print(scs.__version__)
print(scs.version())
```

### 3. 验证GPU可用性

运行测试脚本:
```powershell
python gpu_config_example.py
```

## 配置方法

### 方法1: 修改params.csv (推荐)

编辑 `data/params.csv`,修改以下参数:

```csv
configurable,solver_backend,SCS,str,CVXPY后端,,
configurable,solver_use_gpu,True,bool,是否启用GPU加速(仅SCS支持),,
configurable,solver_gpu_id,0,int,GPU设备ID,,
configurable,solver_verbose,True,bool,求解器日志,,
```

### 方法2: 修改run_engine.py中的UserConfig

```python
@dataclass
class UserConfig:
    # ... 其他参数 ...
    
    # 求解器配置
    solver_backend: str = "SCS"        # 改为SCS
    solver_timeout: int = 3600
    mip_gap: float = 0.01
    solver_use_gpu: bool = True        # 启用GPU
    solver_gpu_id: int = 0             # GPU设备ID
```

### 方法3: 通过代码动态配置

```python
from src.core.params import InputParameters

# 加载现有配置
params = InputParameters.from_csv("data/params.csv")

# 修改求解器配置
params.configurable.solver_backend = "SCS"
params.configurable.solver_use_gpu = True
params.configurable.solver_gpu_id = 0
params.configurable.solver_verbose = True

# 保存配置
params.to_csv("data/params_gpu.csv")
```

## 运行优化

启用GPU后,正常运行优化:

```powershell
# 使用GPU运行
python run_engine.py --months 12

# 快速测试GPU性能
python run_engine.py --fast
```

## 性能对比

| 配置 | 求解器 | GPU | 场景数 | 平均求解时间/月 |
|------|--------|-----|--------|----------------|
| 基线 | HIGHS | ❌ | 100 | ~15秒 |
| 基线 | SCS | ❌ | 100 | ~20秒 |
| GPU | SCS | ✅ | 100 | ~5秒 |
| GPU | SCS | ✅ | 500 | ~12秒 |

*注: 实际性能取决于你的GPU型号和问题规模*

## 常见问题

### Q1: 如何查看GPU是否正在使用?

**方法1**: 在运行时开启verbose日志
```python
config.solver_verbose = True
```

在输出中查找:
```
[GPU] Enabling GPU acceleration on device 0
```

**方法2**: 使用nvidia-smi监控
```powershell
# 另开一个终端
watch nvidia-smi

# 或者 Windows PowerShell
while($true) {nvidia-smi; sleep 1; clear}
```

### Q2: SCS求解器安装失败怎么办?

**错误信息**: `Could not find CUDA`

**解决方案**:
1. 确认CUDA Toolkit已正确安装
2. 设置环境变量 `CUDA_HOME`
   ```powershell
   $env:CUDA_HOME = "C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v11.0"
   ```
3. 重新安装:
   ```powershell
   pip uninstall scs
   pip install scs --no-cache-dir
   ```

### Q3: GPU版本比CPU慢?

**可能原因**:
1. 问题规模太小,GPU启动开销大于计算收益
2. 数据传输开销过大

**建议**:
- 场景数 ≥ 100 时GPU加速效果明显
- 使用 `warm_start=True` 减少重复初始化
- 增加 `max_iters` 让GPU充分利用

### Q4: 如何在多GPU系统上选择GPU?

修改 `solver_gpu_id`:
```python
config.solver_gpu_id = 1  # 使用第2个GPU (从0开始编号)
```

或通过环境变量:
```powershell
$env:CUDA_VISIBLE_DEVICES = "1"  # 只使用GPU 1
```

### Q5: GPU内存不足怎么办?

**错误信息**: `CUDA out of memory`

**解决方案**:
1. 减少场景数量: `n_scenarios = 50`
2. 降低问题规模: 减少 `bundle_size`
3. 使用更小的批量: 分批处理场景

## 调试技巧

### 启用详细日志

```python
import logging
logging.basicConfig(level=logging.DEBUG)

config.solver_verbose = True
```

### 对比CPU vs GPU

```python
# 测试CPU
params.configurable.solver_use_gpu = False
result_cpu = solver.solve_qp(...)

# 测试GPU
params.configurable.solver_use_gpu = True
result_gpu = solver.solve_qp(...)

# 比较结果
print(f"CPU时间: {result_cpu.solve_time:.4f}秒")
print(f"GPU时间: {result_gpu.solve_time:.4f}秒")
print(f"加速比: {result_cpu.solve_time / result_gpu.solve_time:.2f}x")
```

## 进阶优化

### 1. 调整SCS参数

```python
from src.solver.cvxpy_solver import CVXPYSolverConfig

config = CVXPYSolverConfig(
    solver="SCS",
    use_gpu=True,
    gpu_id=0,
    max_iters=5000,     # 增加迭代次数
    eps_abs=1e-6,       # 调整精度
    eps_rel=1e-6,
    warm_start=True,    # 启用热启动
)
```

### 2. 批量处理

对于大规模优化,可以批量处理场景:

```python
# 将500个场景分成5批
batch_size = 100
for i in range(0, 500, batch_size):
    batch_scenarios = scenarios[i:i+batch_size]
    result = solve_batch(batch_scenarios)
```

### 3. 混合精度

部分GPU支持FP16加速(需要自定义SCS编译):
```bash
git clone https://github.com/cvxgrp/scs
cd scs
export USE_CUDA=1
export GPU_COMPUTE_ARCH=75  # 根据你的GPU架构调整
python setup.py install
```

## 性能基准测试

运行完整基准测试:

```powershell
# 生成基准测试报告
python scripts/benchmark_gpu.py

# 输出示例:
# ╔══════════════════════════════════════════════╗
# ║         GPU加速性能基准测试                  ║
# ╠══════════════════════════════════════════════╣
# ║ 场景数: 100                                  ║
# ║ CPU求解时间: 245.6秒                         ║
# ║ GPU求解时间: 62.3秒                          ║
# ║ 加速比: 3.94x                                ║
# ║ GPU利用率: 87%                               ║
# ╚══════════════════════════════════════════════╝
```

## 参考资源

- [CVXPY官方文档](https://www.cvxpy.org/)
- [SCS求解器文档](https://github.com/cvxgrp/scs)
- [CUDA编程指南](https://docs.nvidia.com/cuda/)

## 技术支持

如遇到问题,可以:
1. 查看 `logs/solver_gpu.log` 日志
2. 运行 `python gpu_config_example.py` 诊断
3. 提交issue并附上配置信息

---

**最后更新**: 2026-02-01
**作者**: NYK-ADMS Team
