"""
数据输入输出工具
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import yaml
from datetime import datetime

from src.solver.objective import SolverResult
from src.core.state import State


def save_results(
    results: List[SolverResult],
    output_dir: str,
    prefix: str = "nyk_adms",
) -> str:
    """
    保存优化结果
    
    Args:
        results: 结果列表
        output_dir: 输出目录
        prefix: 文件前缀
        
    Returns:
        str: 输出文件路径
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_results_{timestamp}.json"
    filepath = output_path / filename
    
    # 序列化结果
    data = {
        'timestamp': timestamp,
        'n_periods': len(results),
        'results': [_serialize_result(r) for r in results],
        'summary': _compute_summary(results),
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return str(filepath)


def load_results(filepath: str) -> List[SolverResult]:
    """
    加载优化结果
    
    Args:
        filepath: 文件路径
        
    Returns:
        List[SolverResult]: 结果列表
    """
    from src.core.types import Decision, SolverStatus
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    results = []
    for r in data['results']:
        result = SolverResult(
            t=r['t'],
            status=SolverStatus[r['status']],
            decision=Decision(),  # 简化
            objective_value=r['objective_value'],
            iterations=r['iterations'],
            solve_time=r['solve_time'],
            expected_profit=r.get('expected_profit', 0),
            cvar_profit=r.get('cvar_profit', 0),
            worst_case_profit=r.get('worst_case_profit', 0),
        )
        results.append(result)
    
    return results


def _serialize_result(result: SolverResult) -> Dict[str, Any]:
    """序列化单个结果"""
    return {
        't': result.t,
        'status': result.status.name,
        'objective_value': result.objective_value,
        'iterations': result.iterations,
        'solve_time': result.solve_time,
        'expected_profit': result.expected_profit,
        'cvar_profit': result.cvar_profit,
        'worst_case_profit': result.worst_case_profit,
        'is_feasible': result.is_feasible,
    }


def _compute_summary(results: List[SolverResult]) -> Dict[str, Any]:
    """计算结果摘要"""
    if not results:
        return {}
    
    feasible = [r for r in results if r.is_feasible]
    
    return {
        'total_periods': len(results),
        'feasible_periods': len(feasible),
        'total_expected_profit': sum(r.expected_profit for r in feasible),
        'total_cvar_profit': sum(r.cvar_profit for r in feasible),
        'total_solve_time': sum(r.solve_time for r in results),
        'avg_iterations': sum(r.iterations for r in results) / len(results),
    }


def save_state_trajectory(
    states: List[State],
    output_path: str,
) -> None:
    """
    保存状态轨迹
    
    Args:
        states: 状态列表
        output_path: 输出路径
    """
    data = []
    for s in states:
        data.append({
            't': s.t,
            'cash': s.financial.cash,
            'debt': s.financial.debt,
            'roster_size': len(s.roster),
            'total_salary': s.total_salary,
            'streak': s.chemistry.streak,
        })
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def export_decision_csv(
    results: List[SolverResult],
    output_path: str,
) -> None:
    """
    导出决策为 CSV
    
    Args:
        results: 结果列表
        output_path: 输出路径
    """
    import csv
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            '期数', '状态', '目标值', '期望利润', 'CVaR利润',
            '迭代次数', '求解时间'
        ])
        
        for r in results:
            writer.writerow([
                r.t,
                r.status.name,
                f"{r.objective_value:.2f}",
                f"{r.expected_profit:.2f}",
                f"{r.cvar_profit:.2f}",
                r.iterations,
                f"{r.solve_time:.3f}",
            ])


def load_yaml_config(filepath: str) -> Dict[str, Any]:
    """
    加载 YAML 配置
    
    Args:
        filepath: 文件路径
        
    Returns:
        Dict: 配置字典
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def save_yaml_config(config: Dict[str, Any], filepath: str) -> None:
    """
    保存 YAML 配置
    
    Args:
        config: 配置字典
        filepath: 文件路径
    """
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
