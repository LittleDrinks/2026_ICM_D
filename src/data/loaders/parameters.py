"""
数据加载器: 参数加载

从 YAML 文件加载参数。
"""

from typing import Optional
from pathlib import Path
import yaml

from src.core.params import InputParameters


def load_parameters(
    config_path: Optional[str] = None,
) -> InputParameters:
    """
    加载参数
    
    Args:
        config_path: 配置文件路径，None 则使用默认
        
    Returns:
        InputParameters: 输入参数
    """
    if config_path is None:
        # 使用默认配置
        default_path = Path(__file__).parent.parent / "config" / "defaults.yaml"
        if default_path.exists():
            config_path = str(default_path)
        else:
            # 返回默认参数
            return InputParameters()
    
    return InputParameters.from_yaml(config_path)


def load_and_validate_parameters(
    config_path: str,
    strict: bool = True,
) -> InputParameters:
    """
    加载并验证参数
    
    Args:
        config_path: 配置文件路径
        strict: 严格模式（失败则抛出异常）
        
    Returns:
        InputParameters: 验证后的参数
        
    Raises:
        ValueError: 验证失败（严格模式）
    """
    params = load_parameters(config_path)
    is_valid, errors = params.validate()
    
    if not is_valid:
        error_msg = "\n".join(errors)
        if strict:
            raise ValueError(f"参数验证失败:\n{error_msg}")
        else:
            print(f"警告: 参数验证问题:\n{error_msg}")
    
    return params


def save_parameters(
    params: InputParameters,
    output_path: str,
) -> None:
    """
    保存参数到 YAML
    
    Args:
        params: 输入参数
        output_path: 输出路径
    """
    params.to_yaml(output_path)


def merge_parameters(
    base: InputParameters,
    override: InputParameters,
) -> InputParameters:
    """
    合并参数（override 覆盖 base）
    
    Args:
        base: 基础参数
        override: 覆盖参数
        
    Returns:
        InputParameters: 合并后参数
    """
    # 简单实现：序列化后合并字典
    base_dict = {
        'fixed': base.fixed.__dict__.copy(),
        'configurable': base.configurable.__dict__.copy(),
        'initial': base.initial.__dict__.copy() if base.initial else {},
    }
    
    override_dict = {
        'fixed': override.fixed.__dict__.copy(),
        'configurable': override.configurable.__dict__.copy(),
        'initial': override.initial.__dict__.copy() if override.initial else {},
    }
    
    # 合并
    for key in ['fixed', 'configurable', 'initial']:
        base_dict[key].update(override_dict[key])
    
    from src.core.params import (
        FixedParameters, ConfigurableParameters, InitialStateParameters
    )
    
    return InputParameters(
        fixed=FixedParameters(**base_dict['fixed']),
        configurable=ConfigurableParameters(**base_dict['configurable']),
        initial=InitialStateParameters(**base_dict['initial']) if base_dict['initial'] else None,
    )
