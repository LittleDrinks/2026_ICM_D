#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS 决策引擎 - 统一入口

论文模型实现的完整入口脚本。
所有需要用户手动配置的参数都集中在本文件的 CONFIG 区域。

使用方法:
    conda activate mcm
    python run_engine.py                    # 运行完整优化
    python run_engine.py --months 12        # 指定运行月数
    python run_engine.py --compare          # 运行基线对比
    python run_engine.py --demo             # 仅演示输出

作者: NYK-ADMS Team
日期: 2026-02
"""

import sys
import os
import argparse
import numpy as np
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime

# 修复 Windows 编码
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))


# =============================================================================
# =========== 【用户配置区】: 所有需要手动输入的参数都在这里 ====================
# =============================================================================
# 以下参数对应论文 Table 1 (Appendix A) 的必需输入参数

@dataclass
class UserConfig:
    """
    用户可配置参数汇总
    
    对应论文 Table 1 (Appendix A) 中标记为 "required input" 的参数。
    修改这些参数后重新运行脚本即可。
    """
    
    # =========================================================================
    # 一、时间与规划周期参数
    # =========================================================================
    H: int = 120                # 规划期限 (月), 论文: 120 = 10年
    delta_t: int = 1            # 时间步长 (月)
    T0: int = 24                # 竞争力约束窗口 (月), 论文: 24 = 2赛季
    gamma: float = 0.99         # 月度折现因子 (论文公式 Eq.21)
    
    # =========================================================================
    # 二、CVaR 风险参数 (论文 Eq.17-18, Section 5.4)
    # =========================================================================
    alpha: float = 0.95         # CVaR 置信水平 (95% 尾部风险)
    eta: float = 0.25           # CVaR 风险预算 (占工资帽比例)
    tau: float = 0.5            # 伤病严重性阈值 (CVaR 预算约束中使用)
    
    # =========================================================================
    # 三、竞争力约束参数 (论文 Eq.2)
    # =========================================================================
    S_min: float = 0.48         # 最低竞争力阈值 (对应约 39-40 胜)
    
    # =========================================================================
    # 四、胜场映射参数 (论文 Eq.3)
    # Wins_t ≈ a0 + a1 * TS_adj,t
    # =========================================================================
    a0: float = -55.0           # 胜场映射截距
    a1: float = 0.25            # 胜场映射斜率
    # 校准说明: TS_adj ∈ [300, 500] 映射到 Wins ∈ [20, 70]
    
    # =========================================================================
    # 五、市场饱和度参数 (论文 Eq.12)
    # S_sat(Wins) = K / (1 + exp(-r * (Wins - W0)))
    # =========================================================================
    K: float = 1.0              # 饱和度最大值
    r: float = 0.15             # 饱和度曲线斜率
    W0: float = 41.0            # 饱和度曲线中心 (41 胜 = 联盟平均)
    
    # =========================================================================
    # 六、化学反应参数 (论文 Eq.5, Eq.16)
    # C_chem = 1 + gamma_1 * Streak + gamma_2 * ln(DaysStable + e)
    # =========================================================================
    gamma_1: float = 0.02       # 连胜效应系数
    gamma_2: float = 0.05       # 稳定期效应系数
    
    # =========================================================================
    # 七、教练/员工效应参数 (论文 Eq.7, Eq.19)
    # E_effect = CoachScore * WinRate_recent + alpha_s * ln(E_staff)
    # =========================================================================
    coach_score: float = 1.0    # 教练评分 (0-2)
    alpha_s: float = 0.1        # 员工投入系数
    
    # =========================================================================
    # 八、伤病 DRO 参数 (论文 Eq.17)
    # DRO_inj = exp(-kappa * L_inj)
    # =========================================================================
    kappa: float = 0.1          # 伤病损失指数
    
    # =========================================================================
    # 九、财务约束参数 (论文 Section 5.5)
    # =========================================================================
    C_min: float = 10.0         # 最低流动性 (百万美元)
    D_max: float = 500.0        # 最大债务限额 (百万美元)
    psi_DSCR: float = 1.2       # 最低偿债覆盖率
    r_debt: float = 0.05        # 年化债务利率
    
    # =========================================================================
    # 十、薪资帽参数 (2025-26 赛季)
    # =========================================================================
    cap_2026: float = 140.588   # 2025-26 薪资帽 (百万美元)
    luxury_threshold: float = 170.814  # 2025-26 奢侈税线 (百万美元)
    apron_level: float = 189.0  # 围裙线 (第一档)
    cap_growth: float = 0.05    # 年均工资帽增长率
    
    # =========================================================================
    # 十一、收入模型参数 (论文 Eq.8-11, Eq.21-23)
    # =========================================================================
    # 宏观经济乘数 (Eq.8)
    baseline_di: float = 70000.0  # 基准可支配收入 (美元/年)
    delta_alt: float = 0.1      # 替代运动竞争强度
    
    # 明星效应 (Eq.10)
    beta_star: float = 5.0      # 明星收入系数 (百万美元)
    B_ref: float = 100.0        # 参考品牌分
    
    # 门票收入基数
    base_gate_revenue: float = 80.0   # 基础门票收入 (百万美元/年)
    base_merch_revenue: float = 30.0  # 基础周边收入 (百万美元/年)
    base_sponsor_per: float = 3.0     # 每个赞助商收入 (百万美元/年)
    
    # =========================================================================
    # 十二、成本模型参数 (论文 Eq.24-26)
    # =========================================================================
    C_fixed: float = 50.0       # 固定运营成本 (百万美元/年)
    
    # 奢侈税参数
    tax_rate_1: float = 1.5     # 第一档税率
    tax_rate_2: float = 1.75    # 第二档税率
    tax_rate_3: float = 2.5     # 第三档税率
    tax_bracket_1: float = 5.0  # 第一档区间 (百万美元)
    tax_bracket_2: float = 10.0 # 第二档区间
    
    # =========================================================================
    # 十三、终值 DCF 参数 (论文 Eq.27)
    # =========================================================================
    r_WACC: float = 0.08        # 加权平均资本成本
    g_growth: float = 0.03      # 终值增长率
    
    # =========================================================================
    # 十四、阵容约束
    # =========================================================================
    roster_min: int = 14        # 最少阵容人数
    roster_max: int = 15        # 最多阵容人数
    
    # =========================================================================
    # 十五、初始状态参数
    # =========================================================================
    initial_cash: float = 50.0        # 初始现金 (百万美元)
    initial_debt: float = 100.0       # 初始债务 (百万美元)
    initial_days_stable: int = 90     # 初始稳定期 (天)
    initial_streak: int = 3           # 初始连胜/连败
    initial_win_rate: float = 0.6     # 初始近期胜率
    initial_fan_satisfaction: float = 0.7   # 初始球迷满意度
    initial_brand_value: float = 3000.0     # 初始品牌价值 (百万美元)
    
    # =========================================================================
    # 十六、场景生成与求解器配置
    # =========================================================================
    n_scenarios: int = 100      # 场景数量 |Ω|
    random_seed: int = 42       # 随机种子
    
    # 求解器配置
    solver_backend: str = "HIGHS"  # 后端: HIGHS, ECOS, SCS, OSQP
    solver_timeout: int = 3600     # 超时 (秒)
    mip_gap: float = 0.01          # MIP 相对间隙
    
    # Bundle Method 配置 (Eq.31-34)
    bundle_max_iter: int = 100     # Bundle 最大迭代
    bundle_tol: float = 1e-4       # 收敛容差
    bundle_mu: float = 1.0         # 近端参数
    bundle_size: int = 20          # 最大 Bundle 大小
    
    # Lagrangian 配置 (Eq.32)
    lagrangian_max_iter: int = 50
    lagrangian_step_init: float = 1.0
    lagrangian_step_decay: float = 0.95
    
    # w* 网格搜索
    w_grid_min: float = 0.0
    w_grid_max: float = 1.0
    w_grid_step: float = 0.05
    
    # =========================================================================
    # 十七、DRO 模糊集参数 (论文 Eq.27, Eq.30)
    # =========================================================================
    rho_mu: float = 0.1         # 均值偏差半径
    rho_sigma: float = 0.2      # 标准差偏差半径
    
    # =========================================================================
    # 十八、PPS 权重 (论文 Eq.3)
    # PPS = w_O*O + w_I*I + w_P*P + w_D*D + w_R*R + w_A*A + w_B*B
    # =========================================================================
    w_O: float = 0.25           # 进攻权重
    w_I: float = 0.15           # 影响力权重
    w_P: float = 0.15           # 潜力权重
    w_D: float = 0.15           # 防守权重
    w_R: float = 0.10           # 篮板权重
    w_A: float = 0.10           # 助攻权重
    w_B: float = 0.10           # 品牌权重
    
    # =========================================================================
    # 十九、阵容文件路径 (可选，为空则使用模拟数据)
    # =========================================================================
    roster_file: Optional[str] = None  # CSV 文件路径，如 "data/nyk_roster_2026.csv"


# 【创建用户配置实例】- 在这里修改参数
USER_CONFIG = UserConfig()


# =============================================================================
# =========== 【系统实现】: 以下代码通常不需要修改 ==============================
# =============================================================================

def convert_config_to_params(config: UserConfig):
    """将 UserConfig 转换为内部参数格式"""
    from src.core.params import InputParameters, FixedParameters, ConfigurableParameters, InitialStateParameters
    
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
    
    return InputParameters(fixed=fixed, configurable=configurable, initial=initial)


def create_initial_state(config: UserConfig):
    """创建初始状态 S_0"""
    from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
    from src.core.types import Position
    import pandas as pd
    
    # 加载阵容
    if config.roster_file:
        roster_path = Path(__file__).parent / config.roster_file
        if roster_path.exists():
            df = pd.read_csv(roster_path)
            roster = {}
            pos_map = {'PG': Position.PG, 'SG': Position.SG, 'SF': Position.SF, 'PF': Position.PF, 'C': Position.C}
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
                roster[player.player_id] = player
        else:
            print(f"警告: 阵容文件 {roster_path} 不存在，使用模拟数据")
            from src.data.mock.players import generate_nyk_roster
            roster_list = generate_nyk_roster(seed=config.random_seed)
            roster = {p.player_id: p for p in roster_list}
    else:
        # 使用默认 CSV
        default_csv = Path(__file__).parent / "data" / "nyk_roster_2026.csv"
        if default_csv.exists():
            df = pd.read_csv(default_csv)
            roster = {}
            pos_map = {'PG': Position.PG, 'SG': Position.SG, 'SF': Position.SF, 'PF': Position.PF, 'C': Position.C}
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
                roster[player.player_id] = player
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


def print_config_summary(config: UserConfig):
    """打印配置摘要"""
    print("\n" + "=" * 70)
    print("  NYK-ADMS 用户配置参数汇总")
    print("=" * 70)
    
    sections = [
        ("一、规划周期", [
            ("H (规划期限)", f"{config.H} 月 = {config.H//12} 年"),
            ("T0 (竞争力窗口)", f"{config.T0} 月"),
            ("γ (折现因子)", f"{config.gamma}"),
        ]),
        ("二、CVaR 风险参数", [
            ("α (置信水平)", f"{config.alpha}"),
            ("η (风险预算)", f"{config.eta}"),
        ]),
        ("三、竞争力约束", [
            ("S_min (最低竞争力)", f"{config.S_min}"),
        ]),
        ("四、胜场映射 (Eq.3)", [
            ("a0 (截距)", f"{config.a0}"),
            ("a1 (斜率)", f"{config.a1}"),
        ]),
        ("五、化学反应 (Eq.5)", [
            ("γ1 (连胜系数)", f"{config.gamma_1}"),
            ("γ2 (稳定系数)", f"{config.gamma_2}"),
        ]),
        ("六、财务约束", [
            ("C_min (最低现金)", f"${config.C_min}M"),
            ("D_max (最大债务)", f"${config.D_max}M"),
            ("DSCR (偿债覆盖率)", f"{config.psi_DSCR}"),
        ]),
        ("七、薪资帽 (2025-26)", [
            ("工资帽", f"${config.cap_2026}M"),
            ("奢侈税线", f"${config.luxury_threshold}M"),
        ]),
        ("八、初始状态", [
            ("初始现金", f"${config.initial_cash}M"),
            ("初始债务", f"${config.initial_debt}M"),
            ("初始胜率", f"{config.initial_win_rate:.0%}"),
        ]),
        ("九、场景/求解器", [
            ("场景数量", f"{config.n_scenarios}"),
            ("求解器", config.solver_backend),
            ("随机种子", f"{config.random_seed}"),
        ]),
    ]
    
    for title, items in sections:
        print(f"\n  {title}")
        print("  " + "-" * 40)
        for name, value in items:
            print(f"    {name}: {value}")
    
    print("\n" + "=" * 70)


def run_optimization(config: UserConfig, n_months: int = 12, verbose: bool = True):
    """运行主优化"""
    import time
    import logging
    import sys
    from src.engine import NYKADMSEngine, EngineConfig
    from src.scenarios.generator import generate_scenarios
    
    # 设置日志 - 使用 StreamHandler 确保实时输出
    logger = logging.getLogger('NYK-ADMS')
    logger.setLevel(logging.INFO)
    
    # 清除已有的 handlers
    logger.handlers.clear()
    
    # 创建 handler，输出到 stdout
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    # 打印函数
    def log(msg):
        print(msg, flush=True)
    
    log("\n" + "=" * 70)
    log("  NYK-ADMS 决策引擎 - 主优化")
    log("=" * 70)
    
    # 转换配置
    log("[INFO] 加载配置参数...")
    params = convert_config_to_params(config)
    
    # 创建初始状态
    log("[INFO] 创建初始状态 S_0...")
    initial_state = create_initial_state(config)
    log(f"\n[1] 初始状态 S_0")
    log(f"    阵容人数: {len(initial_state.roster)}")
    log(f"    总薪资: ${initial_state.total_salary:.1f}M")
    log(f"    现金: ${initial_state.finance.cash:.1f}M")
    log(f"    债务: ${initial_state.finance.debt:.1f}M")
    
    # 创建引擎
    log("[INFO] 初始化决策引擎...")
    engine_config = EngineConfig(
        use_dro=True,
        use_cvar=True,
        use_grid_search=True,
        verbose=verbose,
        save_history=True,
    )
    engine = NYKADMSEngine(engine_config)
    engine.load_inputs(params)
    
    # 生成场景
    log(f"\n[2] 场景生成")
    log(f"[INFO] 生成 {config.n_scenarios} 个场景...")
    player_ids = list(initial_state.roster.keys())
    scenarios = engine.generate_scenarios(player_ids, seed=config.random_seed)
    log(f"    生成 {scenarios.size} 个场景")
    
    # 运行优化
    log(f"\n[3] 滚动时域优化 ({n_months} 个月)")
    log("-" * 70)
    
    log(f"[INFO] 开始 {n_months} 个月滚动优化...")
    log(f"[INFO] 网格搜索配置: w 范围 [{config.w_grid_min}, {config.w_grid_max}], 步长 {config.w_grid_step}")
    n_w_points = int((config.w_grid_max - config.w_grid_min) / config.w_grid_step) + 1
    log(f"[INFO] 预计每月求解 {n_w_points} 个 w 值")
    
    # 使用自定义循环以显示进度
    results = []
    state = initial_state.copy()
    total_start = time.time()
    
    for t in range(n_months):
        state.t = t
        month_start = time.time()
        
        log(f"\n[月 {t+1}/{n_months}] 开始求解...")
        
        try:
            # 网格搜索 w
            log(f"  -> 网格搜索 w* ...")
            result = engine.solve(state, w=None)  # 网格搜索
            
            results.append(result)
            
            month_time = time.time() - month_start
            
            if result.is_feasible:
                log(f"  -> 求解成功!")
                log(f"     目标值: {result.objective_value:.4f}")
                log(f"     期望利润: ${result.expected_profit:.2f}M")
                log(f"     CVaR: ${result.cvar_profit:.2f}M")
                log(f"     最优权重 w*: {engine.w_star:.2f}")
                log(f"     迭代次数: {result.iterations}")
                log(f"     耗时: {month_time:.1f}s")
            else:
                log(f"  -> 无可行解, 耗时={month_time:.1f}s")
            
            # 模拟实际场景（随机选择）
            realized_scenario = np.random.randint(0, scenarios.size)
            
            # 状态更新
            if result.is_feasible:
                # 记录状态转移前的状态
                old_cash = state.finance.cash
                old_debt = state.finance.debt
                old_roster_count = len(state.roster)
                old_salary = state.total_salary
                old_streak = state.chemistry.streak
                old_days_stable = state.chemistry.days_stable
                old_win_rate = state.chemistry.win_rate_recent
                
                log(f"\n  [状态转移 S_{t} -> S_{t+1}]")
                log(f"  ──────────────────────────────────────────────────────────────────")
                log(f"  决策执行:")
                d = result.decision
                log(f"    票价: p_reg={d.ticketing.p_reg:.2f}, d_sea={d.ticketing.d_sea:.2f}, m_prem={d.ticketing.m_prem:.2f}")
                log(f"    商品: p_merc={d.merch.p_merc:.2f}, n_spon={d.merch.n_spon}, r_stream={d.merch.r_stream:.2f}")
                log(f"    场馆: n_ads={d.venue.n_ads}, b_maint={d.venue.b_maint:.2f}, p_food={d.venue.p_food:.2f}")
                log(f"    引援: y_star={d.acquisition.y_star}, r_rookie={d.acquisition.r_rookie:.2f}")
                log(f"    交易: n_st={d.trade.n_st}, n_pick_keep={d.trade.n_pick_keep}, n_pick_up={d.trade.n_pick_up}")
                log(f"    合同: y_ext={d.contract.y_ext}, n_min={d.contract.n_min}, r_bonus={d.contract.r_bonus:.2f}")
                
                # 执行状态转移
                new_state = engine.step(state, result.decision, realized_scenario)
                
                # 记录状态变化
                delta_cash = new_state.finance.cash - old_cash
                delta_debt = new_state.finance.debt - old_debt
                delta_roster = len(new_state.roster) - old_roster_count
                delta_salary = new_state.total_salary - old_salary
                
                log(f"\n  状态变化:")
                log(f"    现金: ${old_cash:.1f}M  ->  ${new_state.finance.cash:.1f}M  (Δ={delta_cash:+.1f}M)")
                log(f"    债务: ${old_debt:.1f}M  ->  ${new_state.finance.debt:.1f}M  (Δ={delta_debt:+.1f}M)")
                log(f"    阵容: {old_roster_count}人  ->  {len(new_state.roster)}人  (Δ={delta_roster:+d})")
                log(f"    薪资: ${old_salary:.1f}M  ->  ${new_state.total_salary:.1f}M  (Δ={delta_salary:+.1f}M)")
                log(f"    连胜/连败: {old_streak:+d}  ->  {new_state.chemistry.streak:+d}")
                log(f"    阵容稳定天数: {old_days_stable}  ->  {new_state.chemistry.days_stable}")
                log(f"    近期胜率: {old_win_rate:.1%}  ->  {new_state.chemistry.win_rate_recent:.1%}")
                log(f"  ──────────────────────────────────────────────────────────────────")
                
                state = new_state
            
        except Exception as e:
            month_time = time.time() - month_start
            log(f"  -> 错误: {e}, 耗时={month_time:.1f}s")
            import traceback
            traceback.print_exc()
            break
    
    total_time = time.time() - total_start
    log(f"\n[INFO] 优化完成，总耗时: {total_time:.1f}s")
    
    # 输出结果摘要
    print("\n" + "=" * 70)
    print("  优化结果摘要")
    print("=" * 70)
    
    feasible_results = [r for r in results if r.is_feasible]
    total_profit = sum(r.expected_profit for r in feasible_results)
    avg_cvar = np.mean([r.cvar_profit for r in feasible_results]) if feasible_results else 0
    
    print(f"\n    可行解数量: {len(feasible_results)}/{len(results)}")
    print(f"    累计期望利润: ${total_profit:.2f}M")
    print(f"    平均 CVaR: ${avg_cvar:.2f}M")
    print(f"    最优权重 w*: {engine.w_star:.2f}")
    
    # 第一年行动计划
    if n_months >= 12 and len(feasible_results) >= 12:
        print("\n" + "-" * 70)
        print("  第一年行动计划")
        print("-" * 70)
        
        plan = engine.get_year1_plan(initial_state)
        print(plan.to_markdown())
    
    return results


def run_baseline_comparison(config: UserConfig, n_months: int = 12):
    """运行基线对比"""
    from src.scenarios.generator import generate_scenarios
    from src.baselines.comparison import run_baseline_comparison as _run_comparison
    
    print("\n" + "=" * 70)
    print("  NYK-ADMS 基线对比实验")
    print("=" * 70)
    
    # 转换配置
    params = convert_config_to_params(config)
    
    # 创建初始状态
    initial_state = create_initial_state(config)
    
    # 生成场景
    player_ids = list(initial_state.roster.keys())
    scenarios = generate_scenarios(
        n_scenarios=config.n_scenarios,
        player_ids=player_ids,
        seed=config.random_seed,
    )
    
    # 运行对比
    result = _run_comparison(
        initial_state=initial_state,
        scenario_set=scenarios,
        params=params,
        n_months=n_months,
        verbose=True,
    )
    
    return result


def run_demo(config: UserConfig):
    """运行演示模式（不调用优化器，仅展示计算过程）"""
    from src.models.performance import (
        compute_ts_raw, compute_chemistry, compute_injury_dro,
        compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
    )
    from src.models.finance import compute_total_revenue, compute_total_cost
    from src.core.types import Decision
    
    print("\n" + "=" * 70)
    print("  NYK-ADMS 决策引擎 - 演示模式")
    print("=" * 70)
    
    # 创建初始状态
    state = create_initial_state(config)
    
    print(f"\n[1] 阵容信息")
    print("-" * 70)
    print(f"{'ID':<10} {'球员':<20} {'位置':<5} {'年龄':<5} {'PPS':<8} {'薪资':<10}")
    print("-" * 70)
    total_sal = 0
    for pid, p in sorted(state.roster.items()):
        print(f"{pid:<10} {p.name:<20} {p.position.name:<5} {p.age:<5} {p.pps:<8.1f} ${p.salary:.2f}M")
        total_sal += p.salary
    print("-" * 70)
    print(f"共计: {len(state.roster)} 人, 总薪资: ${total_sal:.2f}M")
    
    print(f"\n[2] 绩效模型计算")
    print("-" * 70)
    
    # TS_raw
    ts_raw = compute_ts_raw(state.roster)
    print(f"    TS_raw (球队原始实力): {ts_raw:.4f}")
    
    # Chemistry
    chem = compute_chemistry(state.chemistry)
    print(f"    C_chem (化学反应): {chem:.4f}")
    
    # Injury DRO
    injury_rates = {pid: 0.05 for pid in state.roster.keys()}
    injury_dro = compute_injury_dro(state.roster, injury_rates)
    print(f"    DRO_inj (伤病风险): {injury_dro:.4f}")
    
    # Staff effect
    staff = compute_staff_effect(
        coach_score=config.coach_score, 
        win_rate_recent=state.chemistry.win_rate_recent, 
        alpha_s=config.alpha_s, 
        e_staff=10.0
    )
    print(f"    E_effect (教练效应): {staff:.4f}")
    
    # TS_adj
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    print(f"    TS_adj (调整后实力): {ts_adj:.4f}")
    
    # Wins
    wins = wins_from_strength(ts_adj, a0=config.a0, a1=config.a1)
    print(f"    预测胜场: {wins:.1f} / 82")
    print(f"    预测胜率: {wins/82*100:.1f}%")
    
    # Competitiveness
    comp = compute_competitiveness(wins, K=config.K, r=config.r, W_0=config.W0)
    status = "达标" if comp >= config.S_min else "未达标"
    print(f"    竞争力 S_sat: {comp:.4f} ({status}, 阈值 {config.S_min})")
    
    print(f"\n[3] 财务模型计算")
    print("-" * 70)
    
    # 使用默认决策
    decision = Decision()
    revenue = compute_total_revenue(state, decision, wins)
    cost = compute_total_cost(state, decision)
    profit = revenue - cost
    
    print(f"    总收入: ${revenue:.2f}M")
    print(f"    总成本: ${cost:.2f}M")
    print(f"    月度利润: ${profit:.2f}M")
    
    print("\n" + "=" * 70)
    print("  演示完成！")
    print("=" * 70)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="NYK-ADMS 决策引擎 - 统一入口"
    )
    parser.add_argument(
        "--months", "-m",
        type=int,
        default=12,
        help="运行月数 (默认: 12)"
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="运行基线对比实验"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="演示模式（不运行优化器）"
    )
    parser.add_argument(
        "--show-config",
        action="store_true",
        help="仅显示配置参数"
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="静默模式"
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="快速模式（减少网格搜索点数，加快运行）"
    )
    parser.add_argument(
        "--ultrafast",
        action="store_true",
        help="超快模式（仅3个w值，10个场景，保证1分钟内完成）"
    )
    parser.add_argument(
        "--scenarios", "-s",
        type=int,
        default=None,
        help="覆盖场景数量"
    )
    
    args = parser.parse_args()
    
    # 使用用户配置
    config = USER_CONFIG
    
    # 快速模式：减少网格搜索点数
    if args.fast:
        config.w_grid_step = 0.2  # 从 0.05 改为 0.2，只有 6 个点
        config.bundle_max_iter = 20  # 减少 Bundle 迭代次数
        print("[快速模式] w_grid_step=0.2, bundle_max_iter=20")
    
    # 超快模式：3个w值（0, 0.5, 1），10个场景，保证1分钟内完成
    if args.ultrafast:
        config.w_grid_step = 0.5  # 只有 3 个点: 0, 0.5, 1
        config.n_scenarios = 10  # 大幅减少场景数
        config.bundle_max_iter = 10  # 最少迭代
        args.months = min(args.months, 2)  # 最多2个月
        print(f"[超快模式] w_grid_step=0.5, n_scenarios=10, bundle_max_iter=10, months={args.months})")
    
    # 覆盖场景数量
    if args.scenarios:
        config.n_scenarios = args.scenarios
    
    if args.show_config:
        print_config_summary(config)
        return
    
    if not args.quiet:
        print_config_summary(config)
    
    try:
        if args.demo:
            run_demo(config)
        elif args.compare:
            run_baseline_comparison(config, n_months=args.months)
        else:
            run_optimization(config, n_months=args.months, verbose=not args.quiet)
        
        print("\n运行完成！")
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
