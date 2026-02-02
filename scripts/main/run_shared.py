#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS 共享运行逻辑

抽取 run_engine / run_acquisition / run_expansion 共享的核心逻辑。
"""

import sys
import os
import time
import numpy as np
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Callable
from datetime import datetime

# 修复 Windows 编码
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# 添加项目根目录到 sys.path
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(Path(__file__).parent))


# =============================================================================
# 共享配置基类
# =============================================================================

@dataclass
class BaseConfig:
    """基础配置 - 所有问题共享"""
    
    # 规划周期
    H: int = 120
    delta_t: int = 1
    T0: int = 24
    gamma: float = 0.99
    
    # CVaR 风险参数
    alpha: float = 0.95
    eta: float = 0.25
    tau: float = 0.5
    
    # 竞争力约束
    S_min: float = 0.48
    
    # 胜场映射
    a0: float = -55.0
    a1: float = 0.25
    
    # 市场饱和度
    K: float = 1.0
    r: float = 0.15
    W0: float = 41.0
    
    # 化学反应
    gamma_1: float = 0.02
    gamma_2: float = 0.05
    
    # 教练/员工
    coach_score: float = 1.0
    alpha_s: float = 0.1
    
    # 伤病
    kappa: float = 0.1
    
    # 财务约束
    C_min: float = 10.0
    D_max: float = 500.0
    psi_DSCR: float = 1.2
    r_debt: float = 0.05
    
    # 薪资帽
    cap_2026: float = 140.588
    luxury_threshold: float = 170.814
    apron_level: float = 250.0
    cap_growth: float = 0.05
    
    # 收入模型
    baseline_di: float = 70000.0
    delta_alt: float = 0.1
    beta_star: float = 5.0
    B_ref: float = 100.0
    base_gate_revenue: float = 80.0
    base_merch_revenue: float = 30.0
    base_sponsor_per: float = 3.0
    
    # 成本模型
    C_fixed: float = 50.0
    tax_rate_1: float = 1.5
    tax_rate_2: float = 1.75
    tax_rate_3: float = 2.5
    tax_bracket_1: float = 5.0
    tax_bracket_2: float = 10.0
    
    # 终值
    r_WACC: float = 0.08
    g_growth: float = 0.03
    
    # 阵容约束
    roster_min: int = 13
    roster_max: int = 18
    
    # 初始状态
    initial_cash: float = 50.0
    initial_debt: float = 0.0
    initial_days_stable: int = 90
    initial_streak: int = 3
    initial_win_rate: float = 0.6
    initial_fan_satisfaction: float = 0.7
    initial_brand_value: float = 3000.0
    
    # 场景/求解器
    n_scenarios: int = 100
    random_seed: int = 42
    solver_backend: str = "HIGHS"
    solver_timeout: int = 3600
    mip_gap: float = 0.01
    solver_use_gpu: bool = False
    solver_gpu_id: int = 0
    
    # Bundle Method
    bundle_max_iter: int = 100
    bundle_tol: float = 1e-4
    bundle_mu: float = 1.0
    bundle_size: int = 20
    
    # Lagrangian
    lagrangian_max_iter: int = 50
    lagrangian_step_init: float = 1.0
    lagrangian_step_decay: float = 0.95
    
    # w 网格搜索
    w_grid_min: float = 0.0
    w_grid_max: float = 1.0
    w_grid_step: float = 0.1
    
    # DRO
    rho_mu: float = 0.1
    rho_sigma: float = 0.2
    
    # PPS 权重
    w_O: float = 0.25
    w_I: float = 0.15
    w_P: float = 0.15
    w_D: float = 0.15
    w_R: float = 0.10
    w_A: float = 0.10
    w_B: float = 0.10
    
    # 阵容文件
    roster_file: Optional[str] = None


def apply_fast_mode(config: BaseConfig, months: int = 2) -> int:
    """应用快速模式设置，返回调整后的月数"""
    config.w_grid_step = 0.5  # 只有 3 个点: 0, 0.5, 1
    config.n_scenarios = 10
    config.bundle_max_iter = 10
    return min(months, 2)


# =============================================================================
# 参数转换函数
# =============================================================================

def convert_config_to_params(config: BaseConfig, expansion_params=None):
    """将配置转换为内部参数格式"""
    from src.core.params import InputParameters, FixedParameters, ConfigurableParameters, InitialStateParameters, ExpansionParameters
    
    fixed = FixedParameters(
        H=config.H,
        delta_t=config.delta_t,
        T0=config.T0,
        alpha=config.alpha,
        eta=config.eta,
        S_min=config.S_min,
        r_debt=config.r_debt,
        min_dscr=config.psi_DSCR,
        D_max=config.D_max,
        roster_min=config.roster_min,
        roster_max=config.roster_max,
    )
    
    configurable = ConfigurableParameters(
        a0=config.a0,
        a1=config.a1,
        chem_base=1.0,
        chem_streak=config.gamma_1,
        chem_stability=config.gamma_2,
        coach_effect=config.coach_score,
        sat_alpha=config.K,
        sat_beta=config.r,
        n_scenarios=config.n_scenarios,
        random_seed=config.random_seed,
        solver_backend=config.solver_backend,
        solver_verbose=False,
        solver_use_gpu=config.solver_use_gpu,
        solver_gpu_id=config.solver_gpu_id,
        solver_timeout=config.solver_timeout,
        mip_gap=config.mip_gap,
        bundle_max_iter=config.bundle_max_iter,
        bundle_tol=config.bundle_tol,
        bundle_mu=config.bundle_mu,
        bundle_size=config.bundle_size,
        lagrangian_max_iter=config.lagrangian_max_iter,
        lagrangian_step_init=config.lagrangian_step_init,
        lagrangian_step_decay=config.lagrangian_step_decay,
        w_grid_min=config.w_grid_min,
        w_grid_max=config.w_grid_max,
        w_grid_step=config.w_grid_step,
    )
    
    initial = InitialStateParameters(
        initial_cash=config.initial_cash,
        initial_debt=config.initial_debt,
        cap_2026=config.cap_2026,
        cap_growth=config.cap_growth,
        roster_file=config.roster_file,
        initial_fan_sat=config.initial_fan_satisfaction,
        initial_brand=config.initial_brand_value,
    )
    
    # 扩军参数
    if expansion_params is None:
        expansion = ExpansionParameters(ENABLED=False)
    else:
        expansion = expansion_params
    
    return InputParameters(fixed=fixed, configurable=configurable, initial=initial, expansion=expansion)


def create_initial_state(config: BaseConfig):
    """创建初始状态 S_0"""
    from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
    from src.core.types import Position
    import pandas as pd
    
    # 加载阵容
    roster = None
    pos_map = {'PG': Position.PG, 'SG': Position.SG, 'SF': Position.SF, 'PF': Position.PF, 'C': Position.C}
    
    def load_from_csv(csv_path):
        df = pd.read_csv(csv_path)
        r = {}
        for _, row in df.iterrows():
            age = int(row['age'])
            if age <= 23: potential = 1.3
            elif age <= 26: potential = 1.1
            elif age <= 29: potential = 0.9
            else: potential = 0.7
            
            player = PlayerState(
                player_id=row['player_id'],
                name=row['name'],
                position=pos_map[row['position']],
                age=age,
                experience=max(1, age - 19),
                pps=float(row['pps']),
                potential=potential,
                durability=float(row['durability']),
                salary=float(row['salary_m']),
                remaining_years=3,
            )
            r[player.player_id] = player
        return r
    
    if config.roster_file:
        roster_path = Path(__file__).parent / config.roster_file
        if roster_path.exists():
            roster = load_from_csv(roster_path)
    
    if roster is None:
        default_csv = Path(__file__).parent / "data" / "nyk_roster_2026.csv"
        if default_csv.exists():
            roster = load_from_csv(default_csv)
        else:
            from src.data.mock.players import generate_nyk_roster
            roster_list = generate_nyk_roster(seed=config.random_seed)
            roster = {p.player_id: p for p in roster_list}
    
    return State(
        t=0,
        roster=roster,
        chemistry=ChemistryState(
            days_stable=config.initial_days_stable,
            streak=config.initial_streak,
            win_rate_recent=config.initial_win_rate,
            roster_changes=0,
        ),
        finance=FinancialState(
            cash=config.initial_cash,
            debt=config.initial_debt,
            cumulative_profit=0.0,
            salary_cap=config.cap_2026,
            luxury_tax_threshold=config.luxury_threshold,
            apron=config.apron_level,
        ),
        market=MarketState(
            tv_revenue=100.0,
            fan_satisfaction=config.initial_fan_satisfaction,
            market_saturation=0.6,
            brand_value=config.initial_brand_value,
        ),
        uncertainty=UncertaintyEstimates(
            mu_hat=np.zeros(10),
            sigma_hat=np.ones(10) * 0.1,
            rho_mu=np.ones(10) * config.rho_mu,
            rho_sigma=np.ones(10) * config.rho_sigma,
        ),
    )


# =============================================================================
# 核心优化循环
# =============================================================================

def run_optimization_loop(
    config: BaseConfig,
    params,
    initial_state,
    engine,
    scenarios,
    n_months: int,
    problem_name: str = "NYK-ADMS",
    on_month_start: Optional[Callable] = None,
    on_month_end: Optional[Callable] = None,
    verbose: bool = True,
    log_file: Optional[Path] = None,
) -> List:
    """
    核心优化循环 - 所有问题共享
    
    Args:
        config: 配置
        params: InputParameters
        initial_state: 初始状态
        engine: NYKADMSEngine
        scenarios: ScenarioSet
        n_months: 运行月数
        problem_name: 问题名称（用于日志）
        on_month_start: 月初回调 (state, t) -> None
        on_month_end: 月末回调 (state, result, t) -> None
        verbose: 是否输出详细日志
        log_file: 可选的日志文件路径
    
    Returns:
        results: SolverResult 列表
    """
    from src.models.performance import compute_ts_raw
    from src.utils.compact_logger import CompactLogger
    
    # 初始化日志
    compact_logger = None
    if log_file:
        compact_logger = CompactLogger(log_file)
    
    results = []
    state = initial_state.copy()
    
    print(f"\n{'='*70}")
    print(f"  {problem_name} - 滚动时域优化 ({n_months} 个月)")
    print(f"{'='*70}")
    
    for t in range(n_months):
        state.t = t
        month_start = time.time()
        
        print(f"\n[月 {t+1}/{n_months}] ", end="", flush=True)
        
        # 日志: 月份分隔符
        if compact_logger:
            compact_logger.month_separator(t+1, n_months)
        
        if on_month_start:
            on_month_start(state, t)
        
        try:
            # 创建网格搜索回调函数（用于详细日志）
            grid_callback = None
            if compact_logger:
                def grid_callback(metrics):
                    """网格搜索中每个 w 值的回调"""
                    # 网格点头
                    compact_logger.grid_point(metrics['w'], metrics['i'] + 1, metrics['n_total'])
                    
                    # 目标函数
                    compact_logger.objective_compact({
                        'w': metrics['w'],
                        'e_profit': metrics['result'].expected_profit,
                        'cvar': metrics['result'].cvar_profit,
                        'worst': metrics['result'].worst_case_profit,
                        'objective': metrics['result'].objective_value,
                    })
                    
                    # 绩效模型
                    compact_logger.performance_compact({
                        'ts_raw': metrics['ts_raw'],
                        'c_chem': metrics['c_chem'],
                        'streak': state.chemistry.streak,
                        'days': state.chemistry.days_stable,
                        'wr': state.chemistry.win_rate_recent,
                        'dro_inj': metrics['dro_inj'],
                        'e_effect': metrics['e_effect'],
                        'coach': 1.0,
                        'ts_adj': metrics['ts_adj'],
                        'wins': metrics['wins'],
                        's_sat': metrics['s_sat'],
                    })
                    
                    # 财务模型
                    compact_logger.finance_compact({
                        'revenue': metrics['revenue'],
                        'cost': metrics['cost'],
                        'profit': metrics['profit'],
                        'e_profit': metrics['result'].expected_profit,
                        'cvar': metrics['result'].cvar_profit,
                    })
                    
                    # 约束检查
                    compact_logger.constraints_compact({
                        'comp': metrics['constraint_comp'],
                        's_sat': metrics['s_sat'],
                        's_min': metrics['s_min'],
                        'salary': metrics['constraint_cap'],
                        'total_salary': metrics['total_salary'],
                        'cap': metrics['hard_cap'],
                        'roster': metrics['constraint_roster'],
                        'roster_size': metrics['roster_size'],
                        'min_roster': metrics['roster_min'],
                        'max_roster': metrics['roster_max'],
                        'cash': metrics['constraint_cash'],
                        'current_cash': metrics['current_cash'],
                        'min_cash': metrics['c_min'],
                        'debt': metrics['constraint_debt'],
                        'current_debt': metrics['current_debt'],
                        'max_debt': metrics['d_max'],
                        'all_satisfied': metrics['all_constraints_met'],
                    })
                    
                    # 决策变量
                    d = metrics['result'].decision
                    compact_logger.decision_compact({
                        'p_reg': d.ticketing.p_reg,
                        'd_sea': d.ticketing.d_sea,
                        'm_prem': d.ticketing.m_prem,
                        'p_merc': d.merch.p_merc,
                        'n_spon': d.merch.n_spon,
                        'r_stream': d.merch.r_stream,
                        'n_ads': d.venue.n_ads,
                        'b_maint': d.venue.b_maint,
                        'y_star': 1.0 if d.acquisition.y_star else 0.0,
                        'r_rookie': d.acquisition.r_rookie,
                        'n_st': d.trade.n_st,
                        'y_ext': d.contract.y_ext,
                        'n_min': d.contract.n_min,
                    })
                    
                    # 结果状态
                    compact_logger.result_status(is_best=metrics['is_new_best'], is_feasible=metrics['is_feasible'])
            
            # 求解（带回调以记录网格搜索过程）
            result = engine.solve(state, w=None, callback=grid_callback)
            results.append(result)
            
            if not result.is_feasible:
                print(f"无可行解")
                if compact_logger:
                    compact_logger.info(f"月{t+1}: 无可行解")
                continue
            
            d = result.decision
            month_time = time.time() - month_start
            
            # 简洁输出
            print(f"w*={engine.w_star:.1f} | J={result.objective_value:.2f} | E[π]=${result.expected_profit:.1f}M | t={month_time:.1f}s")
            
            # 日志: 本月最优决策总结
            if compact_logger:
                from src.models.performance import (
                    compute_ts_raw, compute_chemistry, compute_injury_dro,
                    compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
                )
                
                # 计算绩效中间量
                ts_raw = compute_ts_raw(state.roster)
                chem = compute_chemistry(state.chemistry)
                median_idx = scenarios.size // 2
                injury_dro = compute_injury_dro(
                    roster=state.roster,
                    scenario_injury_rates=scenarios.scenarios[median_idx].injury_rates,
                )
                staff = compute_staff_effect(coach_score=1.0, win_rate_recent=state.chemistry.win_rate_recent)
                ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
                wins = wins_from_strength(ts_adj, a0=-55.0, a1=0.25)
                s_sat = compute_competitiveness(wins)
                
                # 输出本月最优决策总结
                compact_logger.best_w_summary({
                    'w_star': engine.w_star,
                    'objective': result.objective_value,
                    'e_profit': result.expected_profit,
                    'cvar': result.cvar_profit,
                    'worst': result.worst_case_profit,
                    'ts_adj': ts_adj,
                    'wins': wins,
                    's_sat': s_sat,
                    'decision': {
                        'p_reg': d.ticketing.p_reg,
                        'd_sea': d.ticketing.d_sea,
                        'm_prem': d.ticketing.m_prem,
                        'p_merc': d.merch.p_merc,
                        'n_spon': d.merch.n_spon,
                        'r_stream': d.merch.r_stream,
                        'n_ads': d.venue.n_ads,
                        'b_maint': d.venue.b_maint,
                        'y_star': 1.0 if d.acquisition.y_star else 0.0,
                        'r_rookie': d.acquisition.r_rookie,
                        'n_st': d.trade.n_st,
                        'y_ext': d.contract.y_ext,
                        'n_min': d.contract.n_min,
                    }
                })
            
            if on_month_end:
                on_month_end(state, result, t)
            
            # 记录旧状态（用于日志）
            old_state = {
                'cash': state.finance.cash,
                'debt': state.finance.debt,
                'roster': len(state.roster),
                'salary': state.total_salary,
                'streak': state.chemistry.streak,
                'days': state.chemistry.days_stable,
                'wr': state.chemistry.win_rate_recent,
            }
            
            # 状态转移
            realized_scenario = np.random.randint(0, scenarios.size)
            state = engine.step(state, result.decision, realized_scenario)
            
            # 日志: 状态转移
            if compact_logger:
                compact_logger.state_transition({
                    'old_cash': old_state['cash'],
                    'new_cash': state.finance.cash,
                    'd_cash': state.finance.cash - old_state['cash'],
                    'old_debt': old_state['debt'],
                    'new_debt': state.finance.debt,
                    'd_debt': state.finance.debt - old_state['debt'],
                    'old_roster': old_state['roster'],
                    'new_roster': len(state.roster),
                    'd_roster': len(state.roster) - old_state['roster'],
                    'old_salary': old_state['salary'],
                    'new_salary': state.total_salary,
                    'd_salary': state.total_salary - old_state['salary'],
                    'old_streak': old_state['streak'],
                    'new_streak': state.chemistry.streak,
                    'd_streak': state.chemistry.streak - old_state['streak'],
                    'old_days': old_state['days'],
                    'new_days': state.chemistry.days_stable,
                    'd_days': state.chemistry.days_stable - old_state['days'],
                    'old_wr': old_state['wr'],
                    'new_wr': state.chemistry.win_rate_recent,
                    'd_wr': (state.chemistry.win_rate_recent - old_state['wr']) * 100,
                })
            
        except Exception as e:
            print(f"错误: {e}")
            if compact_logger:
                compact_logger.info(f"月{t+1}: 错误 - {e}")
            import traceback
            traceback.print_exc()
            break
    
    # 输出摘要
    print(f"\n{'='*70}")
    feasible = [r for r in results if r.is_feasible]
    total_profit = sum(r.expected_profit for r in feasible)
    print(f"  完成! 可行解 {len(feasible)}/{len(results)}, 累计期望利润 ${total_profit:.2f}M")
    print(f"{'='*70}")
    
    return results


def setup_engine(params, use_dro: bool = True, use_cvar: bool = True, verbose: bool = False):
    """创建并初始化引擎"""
    from src.engine import NYKADMSEngine, EngineConfig
    
    engine_config = EngineConfig(
        use_dro=use_dro,
        use_cvar=use_cvar,
        use_grid_search=True,
        verbose=verbose,
        save_history=True,
    )
    engine = NYKADMSEngine(engine_config)
    engine.load_inputs(params)
    return engine


def generate_scenario_set(engine, initial_state, seed: int):
    """生成场景集"""
    player_ids = list(initial_state.roster.keys())
    return engine.generate_scenarios(player_ids, seed=seed)


# =============================================================================
# CLI 辅助
# =============================================================================

def add_common_args(parser):
    """添加共用的命令行参数"""
    parser.add_argument("--months", "-m", type=int, default=12, help="运行月数")
    parser.add_argument("--fast", action="store_true", help="快速模式: 3个w, 10个场景, <=2个月")
    parser.add_argument("--scenarios", "-s", type=int, help="覆盖场景数量")
    parser.add_argument("--step", type=float, help="w网格步长")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    return parser


def apply_args_to_config(args, config: BaseConfig) -> int:
    """将命令行参数应用到配置，返回调整后的月数"""
    months = args.months
    
    if args.fast:
        months = apply_fast_mode(config, months)
        print(f"[快速模式] w_step=0.5, n_scenarios=10, months={months}")
    
    if args.scenarios:
        config.n_scenarios = args.scenarios
    
    if args.step is not None:
        config.w_grid_step = args.step
    
    return months
