"""
GPU加速配置示例

使用说明:
1. 确保已安装支持GPU的SCS求解器: pip install scs[gpu]
2. 在params.csv中设置 solver_backend=SCS, solver_use_gpu=True
3. 或在代码中直接配置
"""

from src.core.params import ConfigurableParameters
from src.solver.cvxpy_solver import CVXPYSolverConfig, CVXPYSolverWrapper

# 方法1: 修改ConfigurableParameters
def get_gpu_config_params() -> ConfigurableParameters:
    """获取启用GPU的配置参数"""
    config = ConfigurableParameters()
    
    # 设置求解器为SCS(支持GPU)
    config.solver_backend = "SCS"
    
    # 启用GPU加速
    config.solver_use_gpu = True
    config.solver_gpu_id = 0  # 使用第0号GPU
    
    # 调整求解器参数以适应GPU
    config.solver_verbose = True  # 开启详细日志以查看GPU状态
    config.solver_timeout = 3600
    
    return config


# 方法2: 直接创建CVXPYSolverConfig
def get_gpu_solver_config() -> CVXPYSolverConfig:
    """获取GPU求解器配置"""
    return CVXPYSolverConfig(
        solver="SCS",           # 使用SCS求解器
        verbose=True,           # 输出详细信息
        timeout=3600.0,
        max_iters=10000,
        eps_abs=1e-8,
        eps_rel=1e-8,
        warm_start=True,
        use_gpu=True,           # 启用GPU加速
        gpu_id=0,               # GPU设备ID
    )


# 方法3: 从params.csv加载并修改
def load_and_enable_gpu(params_file: str = "data/params.csv"):
    """从CSV加载参数并启用GPU"""
    from src.core.params import InputParameters
    
    # 加载配置
    params = InputParameters.from_csv(params_file)
    
    # 修改求解器设置
    params.configurable.solver_backend = "SCS"
    params.configurable.solver_use_gpu = True
    params.configurable.solver_gpu_id = 0
    params.configurable.solver_verbose = True
    
    # 保存修改后的配置
    params.to_csv("data/params_gpu.csv")
    
    return params


# 测试GPU求解器
def test_gpu_solver():
    """测试GPU求解器是否正常工作"""
    import numpy as np
    
    print("="*60)
    print("测试GPU求解器配置")
    print("="*60)
    
    # 创建GPU求解器配置
    config = get_gpu_solver_config()
    solver = CVXPYSolverWrapper(config)
    
    print(f"求解器: {config.solver}")
    print(f"GPU加速: {config.use_gpu}")
    print(f"GPU设备: {config.gpu_id}")
    print()
    
    # 测试简单的QP问题
    print("求解测试QP问题...")
    n = 100
    Q = np.eye(n)
    c = -np.ones(n)
    lb = np.zeros(n)
    ub = np.ones(n)
    
    result = solver.solve_qp(Q, c, lb=lb, ub=ub)
    
    print(f"求解状态: {result.status}")
    print(f"求解时间: {result.solve_time:.4f}秒")
    print(f"迭代次数: {result.iterations}")
    print(f"最优值: {result.optimal_value:.6f}")
    print()
    
    if result.is_optimal:
        print("✓ GPU求解器测试成功!")
    else:
        print("✗ 求解失败，请检查配置")
    
    print("="*60)


# 在run_engine.py中使用GPU配置
def integrate_with_engine():
    """集成到run_engine.py的示例代码"""
    code_snippet = '''
# 在run_engine.py中添加以下代码:

from src.core.params import InputParameters, ConfigurableParameters
from src.solver.cvxpy_solver import CVXPYSolverConfig

# 加载参数
params = InputParameters.from_csv("data/params.csv")

# 启用GPU加速
params.configurable.solver_backend = "SCS"
params.configurable.solver_use_gpu = True
params.configurable.solver_gpu_id = 0
params.configurable.solver_verbose = True  # 查看GPU状态

# 创建求解器配置
solver_config = CVXPYSolverConfig(
    solver=params.configurable.solver_backend,
    verbose=params.configurable.solver_verbose,
    timeout=float(params.configurable.solver_timeout),
    use_gpu=params.configurable.solver_use_gpu,
    gpu_id=params.configurable.solver_gpu_id,
)

# 传递配置给Bundle求解器
from src.solver.bundle import BundleConfig
bundle_config = BundleConfig(use_cvxpy=True)  # 确保使用CVXPY
'''
    return code_snippet


if __name__ == "__main__":
    # 运行测试
    test_gpu_solver()
    
    print("\n使用方法:")
    print("1. 安装GPU版SCS: pip install scs[gpu]")
    print("2. 使用get_gpu_config_params()获取配置")
    print("3. 或直接修改data/params.csv中的配置项")
    print("\n集成代码:")
    print(integrate_with_engine())
