"""
基线对比模块 (T033)

论文章节: Section 7 (Baselines Comparison)
任务: T033, T139

运行全部基线策略并输出 M1, M2, M3 与 λ_CVaR 对比结果。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np
import time

from src.core.state import State
from src.core.params import InputParameters
from src.scenarios.generator import ScenarioSet
from src.solver.objective import SolverResult
from src.baselines.greedy_win import GreedyWinBaseline
from src.baselines.profit_first import ProfitFirstBaseline
from src.baselines.deterministic import DeterministicBaseline
from src.baselines.metrics import (
    compute_m1_expected_profit,
    compute_m2_win_probability,
    compute_m3_cvar_ratio,
    compute_cvar_activation_rate,
    compute_lambda_cvar_average,
    compute_risk_diagnostics,
)


@dataclass
class BaselineResult:
    """
    单个基线的运行结果 (T033 更新)
    
    Attributes:
        name: 基线名称
        w: 权重值
        results: 各月求解结果
        m1_profit: M1 期望累计利润
        m2_win_prob: M2 盈利概率
        m3_cvar_ratio: M3 CVaR/期望比率
        cvar_activation_rate: CVaR 激活率 (T033)
        lambda_cvar: CVaR 影子价格 (T033)
        run_time: 运行时间
    """
    name: str
    w: float
    results: List[SolverResult]
    m1_profit: float
    m2_win_prob: float
    m3_cvar_ratio: float
    cvar_activation_rate: float = 0.0  # T033
    lambda_cvar: float = 0.0           # T033
    run_time: float = 0.0


@dataclass
class ComparisonResult:
    """
    全部基线对比结果 (T033 更新)
    
    Attributes:
        baseline_results: 各基线结果
        best_m1: M1 最优基线名称
        best_m2: M2 最优基线名称
        best_m3: M3 最优基线名称
        summary: 对比摘要表格
        risk_report: 风险诊断报告 (T033)
    """
    baseline_results: Dict[str, BaselineResult] = field(default_factory=dict)
    best_m1: str = ""
    best_m2: str = ""
    best_m3: str = ""
    summary: str = ""
    risk_report: str = ""  # T033


class BaselineComparison:
    """
    基线对比类
    
    运行全部三种基线策略 (B1, B2, B3) 并计算评估指标。
    """
    
    def __init__(
        self,
        params: InputParameters,
        n_months: int = 12,
        verbose: bool = True,
    ):
        """
        初始化对比器
        
        Args:
            params: 输入参数
            n_months: 运行月数
            verbose: 是否输出详细信息
        """
        self.params = params
        self.n_months = n_months
        self.verbose = verbose
        
        # 初始化三种基线
        self.baselines = {
            'B1': GreedyWinBaseline(params),
            'B2': ProfitFirstBaseline(params),
            'B3': DeterministicBaseline(params),
        }
    
    def run_baseline(
        self,
        baseline_name: str,
        initial_state: State,
        scenario_set: ScenarioSet,
    ) -> BaselineResult:
        """
        运行单个基线
        
        Args:
            baseline_name: 基线名称 ('B1', 'B2', 'B3')
            initial_state: 初始状态
            scenario_set: 场景集
            
        Returns:
            BaselineResult: 基线运行结果
        """
        if baseline_name not in self.baselines:
            raise ValueError(f"未知基线: {baseline_name}")
        
        baseline = self.baselines[baseline_name]
        start_time = time.time()
        
        if self.verbose:
            print(f"\n[{baseline_name}] 运行 {baseline.name}")
        
        # 运行滚动优化
        results = baseline.run_horizon(
            initial_state=initial_state,
            scenario_set=scenario_set,
            n_months=self.n_months,
        )
        
        run_time = time.time() - start_time
        
        # 计算评估指标
        m1 = compute_m1_expected_profit(results)
        m2 = compute_m2_win_probability(results)
        m3 = compute_m3_cvar_ratio(results)
        
        # CVaR 诊断 (T033)
        cvar_activation = compute_cvar_activation_rate(results)
        lambda_cvar = compute_lambda_cvar_average(results)
        
        if self.verbose:
            print(f"  M1 (期望利润): ${m1:.2f}M")
            print(f"  M2 (盈利概率): {m2:.1%}")
            print(f"  M3 (CVaR比率): {m3:.3f}")
            print(f"  CVaR 激活率: {cvar_activation:.1%}")
            print(f"  λ_CVaR: {lambda_cvar:.3f}")
            print(f"  运行时间: {run_time:.2f}s")
        
        return BaselineResult(
            name=baseline.name,
            w=baseline.w,
            results=results,
            m1_profit=m1,
            m2_win_prob=m2,
            m3_cvar_ratio=m3,
            cvar_activation_rate=cvar_activation,  # T033
            lambda_cvar=lambda_cvar,               # T033
            run_time=run_time,
        )
    
    def run_all(
        self,
        initial_state: State,
        scenario_set: ScenarioSet,
    ) -> ComparisonResult:
        """
        运行全部基线并对比
        
        Args:
            initial_state: 初始状态
            scenario_set: 场景集
            
        Returns:
            ComparisonResult: 对比结果
        """
        if self.verbose:
            print("\n" + "=" * 60)
            print("NYK-ADMS 基线对比实验")
            print("=" * 60)
            print(f"运行月数: {self.n_months}")
            print(f"场景数量: {scenario_set.size}")
        
        # 运行全部基线
        results = {}
        for name in ['B1', 'B2', 'B3']:
            results[name] = self.run_baseline(
                baseline_name=name,
                initial_state=initial_state,
                scenario_set=scenario_set,
            )
        
        # 找出各指标最优
        best_m1 = max(results.keys(), key=lambda k: results[k].m1_profit)
        best_m2 = max(results.keys(), key=lambda k: results[k].m2_win_prob)
        best_m3 = max(results.keys(), key=lambda k: results[k].m3_cvar_ratio)
        
        # 生成摘要表格
        summary = self._generate_summary_table(results, best_m1, best_m2, best_m3)
        
        if self.verbose:
            print("\n" + summary)
        
        return ComparisonResult(
            baseline_results=results,
            best_m1=best_m1,
            best_m2=best_m2,
            best_m3=best_m3,
            summary=summary,
        )
    
    def _generate_summary_table(
        self,
        results: Dict[str, BaselineResult],
        best_m1: str,
        best_m2: str,
        best_m3: str,
    ) -> str:
        """生成摘要表格 (T033 更新)"""
        lines = [
            "\n" + "=" * 70,
            "对比结果摘要",
            "=" * 70,
            "",
            "| 基线 | w | M1 (利润) | M2 (盈利率) | M3 (CVaR比) | CVaR激活率 | λ_CVaR |",
            "|------|------|----------|------------|------------|-----------|--------|",
        ]
        
        for name in ['B1', 'B2', 'B3']:
            r = results[name]
            m1_mark = "★" if name == best_m1 else ""
            m2_mark = "★" if name == best_m2 else ""
            m3_mark = "★" if name == best_m3 else ""
            
            lines.append(
                f"| {name} | {r.w:.1f} | ${r.m1_profit:.1f}M{m1_mark} | "
                f"{r.m2_win_prob:.1%}{m2_mark} | {r.m3_cvar_ratio:.3f}{m3_mark} | "
                f"{r.cvar_activation_rate:.1%} | {r.lambda_cvar:.3f} |"
            )
        
        lines.extend([
            "",
            "★ = 该指标最优",
            "",
            "风险诊断说明 (论文 Section 8.2):",
            "  CVaR激活率: CVaR 约束实际绑定的月份比例",
            "  λ_CVaR: CVaR 约束的平均影子价格（边际风险成本）",
            "",
            "基线说明:",
            "  B1 (Greedy Win):  w=0, 仅最大化绩效",
            "  B2 (Profit First): w=1, 仅最大化利润",
            "  B3 (Deterministic): 使用期望值，无 DRO/CVaR",
        ])
        
        return "\n".join(lines)


def run_baseline_comparison(
    initial_state: State,
    scenario_set: ScenarioSet,
    params: InputParameters,
    n_months: int = 12,
    verbose: bool = True,
) -> ComparisonResult:
    """
    便捷函数：运行全部基线对比
    
    Args:
        initial_state: 初始状态
        scenario_set: 场景集
        params: 输入参数
        n_months: 运行月数
        verbose: 是否输出详细信息
        
    Returns:
        ComparisonResult: 对比结果
    """
    comparison = BaselineComparison(
        params=params,
        n_months=n_months,
        verbose=verbose,
    )
    
    return comparison.run_all(
        initial_state=initial_state,
        scenario_set=scenario_set,
    )
