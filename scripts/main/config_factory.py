#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
通用配置工厂模块 - 解决脚本间重复代码问题

用途:
1. 统一模块间的参数转换和初始状态创建逻辑
2. 减少各个run_xx.py脚本中的重复代码
3. 提供一致的配置接口

作者: NYK-ADMS Team
日期: 2026-02
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any, Union

# 添加项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.core.params import InputParameters, FixedParameters, ConfigurableParameters, InitialStateParameters, ExpansionParameters, MediaParameters
from src.core.state import State, PlayerState, ChemistryState, FinancialState, MarketState, UncertaintyEstimates  
from src.core.types import Position, ContractType
from src.engine import NYKADMSEngine, EngineConfig


# =============================================================================
# 统一配置基类
# =============================================================================

@dataclass 
class UnifiedConfig:
    """
    统一配置基类 - 整合所有脚本共用的参数
    作为单一数据源，避免各脚本重复定义参数
    """
    
    # =========================================================================
    # 一、时间与规划周期参数
    # =========================================================================
    H: int = 120                # 规划期限 (月)
    delta_t: int = 1            # 时间步长 (月)
    T0: int = 24                # 竞争力约束窗口 (月)
    gamma: float = 0.99         # 月度折现因子
    
    # =========================================================================
    # 二、CVaR 风险参数
    # =========================================================================
    alpha: float = 0.95         # CVaR 置信水平
    eta: float = 0.25           # CVaR 风险预算
    tau: float = 0.5            # 伤病严重性阈值
    
    # =========================================================================
    # 三、竞争力约束参数
    # =========================================================================
    S_min: float = 0.48         # 最低竞争力阈值
    
    # =========================================================================
    # 四、胜场映射参数
    # =========================================================================
    a0: float = -55.0           # 胜场映射截距
    a1: float = 0.25            # 胜场映射斜率
    
    # =========================================================================
    # 五、市场饱和度参数
    # =========================================================================
    K: float = 1.0              # 饱和度最大值
    r: float = 0.15             # 饱和度曲线斜率
    W0: float = 41.0            # 饱和度曲线中心
    
    # =========================================================================
    # 六、化学反应参数
    # =========================================================================
    gamma_1: float = 0.02       # 连胜效应系数
    gamma_2: float = 0.05       # 稳定期效应系数
    
    # =========================================================================
    # 七、教练/员工效应参数
    # =========================================================================
    coach_score: float = 1.0    # 教练评分
    alpha_s: float = 0.1        # 员工投入系数
    
    # =========================================================================
    # 八、伤病 DRO 参数
    # =========================================================================
    kappa: float = 0.1          # 伤病损失指数
    
    # =========================================================================
    # 九、财务约束参数
    # =========================================================================
    C_min: float = 10.0         # 最低流动性 (百万美元)
    D_max: float = 500.0        # 最大债务限额 (百万美元)
    psi_DSCR: float = 1.2       # 最低偿债覆盖率
    r_debt: float = 0.05        # 年化债务利率
    
    # =========================================================================  
    # 十、薪资帽参数
    # =========================================================================
    cap_2026: float = 140.588   # 2025-26 薪资帽 (百万美元)
    luxury_threshold: float = 170.814  # 2025-26 奢侈税线 (百万美元)
    apron_level: float = 250.0  # 围裙线 (硬上限)
    
    # =========================================================================
    # 十一、收入模型参数
    # =========================================================================
    baseline_di: float = 70000.0  # 基准可支配收入 (美元/年)
    delta_alt: float = 0.1        # 替代运动竞争强度
    beta_star: float = 5.0        # 明星收入系数 (百万美元)
    B_ref: float = 100.0          # 参考品牌分
    base_gate_revenue: float = 80.0   # 基础门票收入 (百万美元/年)
    base_merch_revenue: float = 30.0  # 基础周边收入 (百万美元/年)
    base_sponsor_per: float = 3.0     # 每个赞助商收入 (百万美元/年)
    
    # =========================================================================
    # 十二、成本模型参数
    # =========================================================================
    C_fixed: float = 50.0       # 固定运营成本 (百万美元/年)
    tax_rate_1: float = 1.5     # 第一档税率
    tax_rate_2: float = 1.75    # 第二档税率
    tax_rate_3: float = 2.5     # 第三档税率
    tax_bracket_1: float = 5.0  # 第一档区间 (百万美元)
    tax_bracket_2: float = 10.0 # 第二档区间
    
    # =========================================================================
    # 十三、终值 DCF 参数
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
    initial_debt: float = 0.0         # 初始债务 (百万美元)
    initial_days_stable: int = 90     # 初始稳定期 (天)
    initial_streak: int = 3           # 初始连胜/连败
    initial_win_rate: float = 0.6     # 初始近期胜率
    initial_fan_satisfaction: float = 0.7   # 初始球迷满意度
    initial_brand_value: float = 3000.0     # 初始品牌价值 (百万美元)
    
    # =========================================================================
    # 十六、场景生成与求解器配置
    # =========================================================================
    n_scenarios: int = 100      # 场景数量
    random_seed: int = 42       # 随机种子
    solver_backend: str = "HIGHS"  # 后端
    solver_timeout: int = 3600     # 超时 (秒)
    mip_gap: float = 0.01          # MIP 相对间隙
    solver_use_gpu: bool = False   # 是否启用GPU加速
    solver_gpu_id: int = 0         # GPU设备ID
    
    # Bundle Method 配置
    bundle_max_iter: int = 100     # Bundle 最大迭代
    bundle_tol: float = 1e-4       # 收敛容差
    bundle_mu: float = 1.0         # 近端参数
    bundle_size: int = 20          # 最大 Bundle 大小
    
    # Lagrangian 配置
    lagrangian_max_iter: int = 50
    lagrangian_step_init: float = 1.0
    lagrangian_step_decay: float = 0.95
    
    # w* 网格搜索
    w_grid_min: float = 0.0
    w_grid_max: float = 1.0
    w_grid_step: float = 0.1
    
    # DRO 模糊集参数
    rho_mu: float = 0.1         # 均值偏差半径
    rho_sigma: float = 0.2      # 标准差偏差半径
    
    # PPS 权重
    w_O: float = 0.25           # 进攻权重
    w_I: float = 0.15           # 影响力权重
    w_P: float = 0.15           # 潜力权重
    w_D: float = 0.15           # 防守权重
    w_R: float = 0.10           # 篮板权重
    w_A: float = 0.10           # 助攻权重
    w_B: float = 0.10           # 品牌权重
    
    # 阵容文件路径
    roster_file: Optional[str] = None
    
    # 扩军参数
    expansion_enabled: bool = False
    
    # 媒体策略参数  
    media_enabled: bool = False
    base_streaming_rev: float = 15.0
    streaming_elasticity: float = 0.5
    
    @classmethod
    def from_csv(cls, csv_path: Union[str, Path]) -> "UnifiedConfig":
        """从CSV文件加载配置"""
        config = cls()
        
        if not Path(csv_path).exists():
            print(f"[WARN] 配置文件不存在: {csv_path}")
            return config
            
        df = pd.read_csv(csv_path)
        type_converters = {
            'int': int,
            'float': float,
            'bool': lambda x: str(x).lower() in ('true', '1', 'yes'),
            'str': str,
        }
        
        for _, row in df.iterrows():
            name = row['name']
            value_str = row['value']
            value_type = row.get('type', 'str')
            
            # 跳过空值
            if pd.isna(value_str) or value_str == '':
                continue
                
            # 类型转换
            converter = type_converters.get(value_type, str)
            try:
                value = converter(value_str)
                if hasattr(config, name):
                    setattr(config, name, value)
            except (ValueError, TypeError) as e:
                print(f"[WARN] 参数 {name} 转换失败: {e}")
                
        return config
    
    def apply_fast_mode(self) -> None:
        """应用快速模式设置"""
        self.w_grid_step = 0.5  # 只有 3 个点: 0, 0.5, 1
        self.n_scenarios = 10
        self.bundle_max_iter = 10


# =============================================================================
# 通用转换和初始化函数
# =============================================================================

def create_input_parameters(config: UnifiedConfig, expansion_params: Optional[ExpansionParameters] = None, media_params: Optional[MediaParameters] = None) -> InputParameters:
    """将UnifiedConfig转换为InputParameters"""
    
    fixed = FixedParameters(
        H=config.H,
        delta_t=config.delta_t,
        T0=config.T0,
        alpha=config.alpha,
        eta=config.eta,
        S_min=config.S_min,
        r_debt=config.r_debt,
        min_dscr=config.psi_DSCR,
        C_min=config.C_min,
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
        luxury_tax_threshold=config.luxury_threshold,
        apron=config.apron_level,
        roster_file=config.roster_file,
        initial_fan_sat=config.initial_fan_satisfaction,
        initial_brand=config.initial_brand_value,
    )
    
    # 使用传入的扩军参数或创建默认的
    if expansion_params is None:
        expansion = ExpansionParameters(ENABLED=config.expansion_enabled)
    else:
        expansion = expansion_params
        
    # 使用传入的媒体参数或创建默认的
    if media_params is None:
        media = MediaParameters(
            base_streaming_rev=config.base_streaming_rev,
            streaming_elasticity=config.streaming_elasticity,
        )
    else:
        media = media_params
    
    return InputParameters(
        fixed=fixed,
        configurable=configurable,
        initial=initial,
        expansion=expansion,
        media=media,
    )


def create_initial_state(config: UnifiedConfig, sample_data_path: Optional[str] = None) -> State:
    """创建初始状态S_0
    
    Args:
        config: 统一配置
        sample_data_path: 示例数据目录路径（可选），用于加载 macro.csv 等真实数据
    """
    
    # 加载阵容
    roster = {}
    pos_map = {'PG': Position.PG, 'SG': Position.SG, 'SF': Position.SF, 'PF': Position.PF, 'C': Position.C}
    
    # 尝试从文件加载阵容
    if config.roster_file:
        roster_path = PROJECT_ROOT / config.roster_file
        if roster_path.exists():
            df = pd.read_csv(roster_path)
            for _, row in df.iterrows():
                age = int(row['age'])
                if age <= 23: potential = 1.3
                elif age <= 26: potential = 1.1
                elif age <= 29: potential = 0.9
                else: potential = 0.7
                
                player = PlayerState(
                    player_id=row['player_id'],
                    name=row['name'],
                    position=pos_map.get(row['position'], Position.SG),
                    age=age,
                    experience=max(1, age - 19),
                    pps=float(row['pps']),
                    potential=potential,
                    durability=float(row.get('durability', 80.0)),
                    salary=float(row['salary_m']),
                    remaining_years=int(row.get('remaining_years', 3)),
                    contract_type=ContractType.STANDARD,
                    is_injured=False,
                    injury_severity=0.0,
                    expected_minutes=float(row.get('expected_minutes', 20.0)),
                )
                roster[player.player_id] = player
    
    # 如果没有加载到阵容，使用默认或模拟数据
    if not roster:
        default_csv = PROJECT_ROOT / "data" / "nyk_roster_2026.csv"
        if default_csv.exists():
            df = pd.read_csv(default_csv)
            for _, row in df.iterrows():
                age = int(row['age'])
                if age <= 23: potential = 1.3
                elif age <= 26: potential = 1.1
                elif age <= 29: potential = 0.9
                else: potential = 0.7
                
                player = PlayerState(
                    player_id=row['player_id'],
                    name=row['name'],
                    position=pos_map.get(row['position'], Position.SG),
                    age=age,
                    experience=max(1, age - 19),
                    pps=float(row['pps']),
                    potential=potential,
                    durability=float(row.get('durability', 80.0)),
                    salary=float(row['salary_m']),
                    remaining_years=int(row.get('remaining_years', 3)),
                )
                roster[player.player_id] = player
        else:
            # 使用模拟数据
            from src.data.mock.players import generate_nyk_roster
            roster_list = generate_nyk_roster(seed=config.random_seed)
            roster = {p.player_id: p for p in roster_list}
    
    # 加载宏观经济数据 (macro.csv)
    # 默认值
    disp_income = config.baseline_di  # 使用基准值
    unemployment = 0.04
    alt_sports_attn = 0.10
    tv_revenue_from_macro = None
    
    # 尝试从示例数据目录加载
    if sample_data_path:
        sample_path = Path(sample_data_path)
    else:
        sample_path = PROJECT_ROOT / "data" / "demo"
    
    macro_csv = sample_path / "macro.csv"
    if macro_csv.exists():
        try:
            macro_df = pd.read_csv(macro_csv)
            if len(macro_df) > 0:
                # 使用第一行数据作为初始值（或可按月份选择）
                row = macro_df.iloc[0]
                disp_income = float(row.get('disp_income', config.baseline_di))
                unemployment = float(row.get('unemployment', 0.04))
                alt_sports_attn = float(row.get('alt_sports_attn', 0.10))
                tv_revenue_from_macro = float(row.get('tv_revenue_m', 15.0)) * 12  # 年度化
                print(f"[Config] 已加载宏观数据: disp_income={disp_income}, unemployment={unemployment:.2%}")
        except Exception as e:
            print(f"[Config] 加载 macro.csv 失败: {e}, 使用默认值")
    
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
            tv_revenue=tv_revenue_from_macro if tv_revenue_from_macro else 100.0,
            fan_satisfaction=config.initial_fan_satisfaction,
            market_saturation=0.6,
            brand_value=config.initial_brand_value,
            # 宏观经济数据 (Eq.20 M_macro)
            disp_income=disp_income,
            baseline_di=config.baseline_di,
            unemployment=unemployment,
            alt_sports_attn=alt_sports_attn,
        ),
        uncertainty=UncertaintyEstimates(
            mu_hat=np.zeros(10),
            sigma_hat=np.ones(10) * 0.1,
            rho_mu=np.ones(10) * config.rho_mu,
            rho_sigma=np.ones(10) * config.rho_sigma,
        ),
    )


def create_engine(params: InputParameters, use_dro: bool = True, use_cvar: bool = True, verbose: bool = False) -> NYKADMSEngine:
    """创建优化引擎"""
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


def generate_scenarios(engine: NYKADMSEngine, initial_state: State, seed: int):
    """生成场景集"""
    player_ids = list(initial_state.roster.keys())
    return engine.generate_scenarios(player_ids, seed=seed)


# =============================================================================
# 参数差异分析和统一化
# =============================================================================


# =============================================================================
# 便利函数
# =============================================================================

def get_default_config() -> UnifiedConfig:
    """获取默认配置"""
    return UnifiedConfig()


def load_config_from_csv(csv_path: Union[str, Path]) -> UnifiedConfig:
    """从CSV加载配置"""
    return UnifiedConfig.from_csv(csv_path)


def get_fast_config() -> UnifiedConfig:
    """获取快速模式配置"""
    config = UnifiedConfig()
    config.apply_fast_mode()
    return config


def create_full_setup(config: UnifiedConfig, use_dro: bool = True, use_cvar: bool = True, verbose: bool = False):
    """一站式创建引擎、状态和场景集"""
    params = create_input_parameters(config)
    initial_state = create_initial_state(config)
    engine = create_engine(params, use_dro, use_cvar, verbose)
    scenarios = generate_scenarios(engine, initial_state, config.random_seed)
    
    return {
        'config': config,
        'params': params,
        'initial_state': initial_state,
        'engine': engine,
        'scenarios': scenarios,
    }